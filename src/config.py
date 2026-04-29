# src/config.py
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Paths:
    project_root: Path
    data_raw: Path
    data_processed: Path
    data_stats: Path
    models_dir: Path
    models_mlm_encoder: Path
    models_clf: Path

def build_paths(project_root: str) -> Paths:
    root = Path(project_root).resolve()
    data_raw = root / "data" / "raw"
    data_processed = root / "data" / "processed"
    data_stats = root / "data" / "stats"
    models_dir = root / "models"
    return Paths(
        project_root=root,
        data_raw=data_raw,
        data_processed=data_processed,
        data_stats=data_stats,
        models_dir=models_dir,
        models_mlm_encoder=models_dir / "mlm_encoder",
        models_clf=models_dir / "clf",
    )

@dataclass
class TrainConfig:
    base_model: str = "hfl/chinese-roberta-wwm-ext"
    max_length: int = 128
    seed: int = 42

    # MLM（可选）
    do_mlm: bool = False
    mlm_epochs: int = 1
    mlm_batch_size: int = 32

    # 分类训练
    clf_epochs: int = 3
    clf_batch_size: int = 16
    lr: float = 2e-5

    # 数据
    dataset1_excel: str = "dataset3.xlsx"
    dataset1_sheet: str = "online_shopping_10_cats"
    dataset2_excel: str = "dataset2.xlsx"
    dataset4_excel: str = "dataset4.xlsx"
    dataset4_sheet: str = "dataset"
    posneg_dir: str = "jd_4000"
    stopwords_path: str | None = None
