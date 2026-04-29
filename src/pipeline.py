# src/pipeline.py
from __future__ import annotations
from pathlib import Path
import json
import pandas as pd

from .config import Paths, TrainConfig
from .utils_seed import set_seed
from .utils_stats import load_stopwords, compute_stats
from .data_loaders import (
    load_dataset_xlsx_labeled,
    load_excel_unlabeled_corpus,
    load_excel_unlabeled_product_reviews,
    load_posneg_folder
)
from .data_split import stratified_split
from .train_mlm import train_mlm_encoder
from .train_clf import train_classifier, evaluate_classifier

def ensure_dirs(paths: Paths):
    paths.data_processed.mkdir(parents=True, exist_ok=True)
    paths.data_stats.mkdir(parents=True, exist_ok=True)
    paths.models_dir.mkdir(parents=True, exist_ok=True)
    paths.models_mlm_encoder.mkdir(parents=True, exist_ok=True)
    paths.models_clf.mkdir(parents=True, exist_ok=True)

def _resolve_data_path(paths: Paths, path_str: str | None, extra_dirs: list[Path] | None = None) -> Path:
    if not path_str:
        return Path("")
    p = Path(path_str)
    if p.is_absolute():
        return p

    candidates = [paths.project_root / p, paths.data_raw / p]
    if extra_dirs:
        candidates.extend([d / p for d in extra_dirs])

    for cand in candidates:
        if cand.exists():
            return cand
    return candidates[0]

def prepare_data(paths: Paths, cfg: TrainConfig) -> dict:
    """
    读取三份数据 -> 合并监督数据 -> 分层划分 8/1/1 -> 保存 -> 统计 -> 无监督语料保存
    """
    ensure_dirs(paths)

    # 监督1：dataset.xlsx
    df1 = load_dataset_xlsx_labeled(paths.data_raw / cfg.dataset1_excel, cfg.dataset1_sheet)

    # 监督3：pos/neg txt
    df3 = load_posneg_folder(paths.data_raw / cfg.posneg_dir)

    labeled_all = pd.concat([df1, df3], axis=0, ignore_index=True)
    labeled_all = labeled_all.dropna(subset=["text", "label"])
    labeled_all["text"] = labeled_all["text"].astype(str)
    labeled_all["label"] = labeled_all["label"].astype(int)
    labeled_all = labeled_all[labeled_all["text"].str.len() > 0]
    labeled_all = labeled_all[labeled_all["label"].isin([0, 1])]

    # 保存合并后的监督数据
    labeled_path = paths.data_processed / "labeled_all.csv"
    labeled_all.to_csv(labeled_path, index=False, encoding="utf-8-sig")

    # 划分
    train_df, val_df, test_df = stratified_split(labeled_all, seed=cfg.seed)
    train_df.to_csv(paths.data_processed / "train.csv", index=False, encoding="utf-8-sig")
    val_df.to_csv(paths.data_processed / "val.csv", index=False, encoding="utf-8-sig")
    test_df.to_csv(paths.data_processed / "test.csv", index=False, encoding="utf-8-sig")

    # 统计
    stopwords = load_stopwords(cfg.stopwords_path)
    stats = compute_stats(
        texts=labeled_all["text"].tolist(),
        labels=labeled_all["label"].tolist(),
        stopwords=stopwords,
        topk=50
    )
    (paths.data_stats / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    # 无监督语料：商品评论数据集.xlsx
    dataset2_path = _resolve_data_path(
        paths,
        cfg.dataset2_excel,
        extra_dirs=[paths.project_root / 'data' / 'dataset2'],
    )
    unlabeled_lines = load_excel_unlabeled_corpus(dataset2_path)

    dataset4_path: Path | None = None
    dataset4_lines: list[str] = []
    if cfg.dataset4_excel:
        dataset4_path = _resolve_data_path(
            paths,
            cfg.dataset4_excel,
            extra_dirs=[paths.project_root / 'data' / 'dataset4'],
        )
        dataset4_lines = load_excel_unlabeled_product_reviews(
            dataset4_path,
            sheet=cfg.dataset4_sheet,
        )
        if dataset4_lines:
            unlabeled_lines.extend(dataset4_lines)
            seen = set()
            uniq = []
            for t in unlabeled_lines:
                if t not in seen:
                    seen.add(t)
                    uniq.append(t)
            unlabeled_lines = uniq
    corpus_path = paths.data_processed / "unlabeled_corpus.txt"
    corpus_path.write_text("\n".join(unlabeled_lines) + "\n", encoding="utf-8")

    return {
        "labeled_path": str(labeled_path),
        "train_path": str(paths.data_processed / "train.csv"),
        "val_path": str(paths.data_processed / "val.csv"),
        "test_path": str(paths.data_processed / "test.csv"),
        "corpus_path": str(corpus_path),
        "num_labeled": int(len(labeled_all)),
        "num_unlabeled_lines": int(len(unlabeled_lines)),
        "stats_path": str(paths.data_stats / "stats.json"),
        "dataset4_path": str(dataset4_path) if dataset4_path else '',
        "num_unlabeled_lines_dataset4": int(len(dataset4_lines)),
    }

def run_all(paths: Paths, cfg: TrainConfig) -> dict:
    set_seed(cfg.seed)

    info = prepare_data(paths, cfg)

    # 读取划分后的数据
    train_df = pd.read_csv(paths.data_processed / "train.csv")
    val_df = pd.read_csv(paths.data_processed / "val.csv")
    test_df = pd.read_csv(paths.data_processed / "test.csv")

    base_for_clf = cfg.base_model

    # 可选：MLM继续预训练
    if cfg.do_mlm:
        corpus_lines = (paths.data_processed / "unlabeled_corpus.txt").read_text(encoding="utf-8").splitlines()
        encoder_dir = train_mlm_encoder(
            corpus_lines=corpus_lines,
            base_model=cfg.base_model,
            out_encoder_dir=paths.models_mlm_encoder,
            max_length=cfg.max_length,
            batch_size=cfg.mlm_batch_size,
            epochs=cfg.mlm_epochs,
            seed=cfg.seed
        )
        base_for_clf = str(encoder_dir)

    # 训练分类模型（GPU自动启用）
    train_classifier(
        train_texts=train_df["text"].astype(str).tolist(),
        train_labels=train_df["label"].astype(int).tolist(),
        val_texts=val_df["text"].astype(str).tolist(),
        val_labels=val_df["label"].astype(int).tolist(),
        base_model_or_dir=base_for_clf,
        out_dir=paths.models_clf,
        max_length=cfg.max_length,
        batch_size=cfg.clf_batch_size,
        epochs=cfg.clf_epochs,
        lr=cfg.lr,
        seed=cfg.seed
    )

    # 测试评估
    test_metrics = evaluate_classifier(
        model_dir=paths.models_clf,
        test_texts=test_df["text"].astype(str).tolist(),
        test_labels=test_df["label"].astype(int).tolist(),
        max_length=cfg.max_length
    )

    result = {
        "data_info": info,
        "model_dir": str(paths.models_clf),
        "test_metrics": test_metrics,
        "base_for_clf": base_for_clf
    }
    (paths.project_root / "run_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    return result