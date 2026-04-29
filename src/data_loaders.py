# src/data_loaders.py
from __future__ import annotations
from pathlib import Path
from typing import List
import pandas as pd

from .utils_text import clean_text, read_text_file, merge_multiline_text

def _pick_col(columns, candidates: List[str]) -> str:
    cols = list(columns)
    lower_map = {str(c).lower(): c for c in cols}
    for cand in candidates:
        if cand in cols:
            return cand
        c_low = str(cand).lower()
        if c_low in lower_map:
            return lower_map[c_low]
    return ""

def load_dataset_xlsx_labeled(xlsx_path: Path, sheet: str) -> pd.DataFrame:
    """
    dataset.xlsx: sheet=online_shopping_10_cats, columns: cat,label,review
    输出：text,label,source,cat
    """
    df = pd.read_excel(xlsx_path, sheet_name=sheet)
    required = {"cat", "label", "review"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{xlsx_path.name}:{sheet} 缺少列 {missing}，实际列：{df.columns.tolist()}")

    df = df.copy()
    df["text"] = df["review"].apply(clean_text)
    df["label"] = df["label"].astype(int)
    df["cat"] = df["cat"].astype(str)
    df["source"] = "online_shopping_10_cats"
    df = df[["text", "label", "source", "cat"]]
    df = df[df["text"].str.len() > 0]
    df = df[df["label"].isin([0, 1])]
    return df.reset_index(drop=True)

def load_excel_unlabeled_corpus(xlsx_path: Path) -> List[str]:
    """
    商品评论数据集.xlsx：多为第0列文本；少量为(key,value)
    输出：无监督语料行列表（去重）
    """
    df = pd.read_excel(xlsx_path, header=None)
    texts: List[str] = []

    for _, row in df.iterrows():
        a = row.iloc[0] if len(row) > 0 else None
        b = row.iloc[1] if len(row) > 1 else None
        a = clean_text(a)
        b = clean_text(b)
        t = f"{a}: {b}" if (a and b) else a
        t = clean_text(t)
        if len(t) >= 2:
            texts.append(t)

    seen = set()
    uniq = []
    for t in texts:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq

def load_excel_unlabeled_product_reviews(xlsx_path: Path, sheet: str | None = None) -> List[str]:
    """
    Read product review Excel with headers (e.g. 商品名称/评论数据).
    Output: unlabeled text lines, optionally "product: review".
    """
    df = pd.read_excel(xlsx_path, sheet_name=sheet)
    if isinstance(df, dict):
        if not df:
            return []
        if sheet and sheet in df:
            df = df[sheet]
        else:
            df = next(iter(df.values()))
    if df.empty:
        return []

    review_col = _pick_col(
        df.columns,
        ["评论数据", "评论", "review", "text", "content", "comment", "comment_text", "review_text"],
    )
    product_col = _pick_col(
        df.columns,
        ["商品名称", "商品", "product", "title", "name", "product_name", "item_name"],
    )
    if not review_col:
        review_col = df.columns[0]

    texts: List[str] = []
    for _, row in df.iterrows():
        review = clean_text(row.get(review_col, ""))
        product = clean_text(row.get(product_col, "")) if product_col else ""
        if product and review:
            t = f"{product}: {review}"
        else:
            t = review or product
        t = clean_text(t)
        if len(t) >= 2:
            texts.append(t)

    seen = set()
    uniq = []
    for t in texts:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq

def load_posneg_folder(posneg_root: Path) -> pd.DataFrame:
    """
    jd_4000/
      pos/*.txt -> label=1
      neg/*.txt -> label=0
    输出：text,label,source,id
    """
    records = []
    for sub, label in (("pos", 1), ("neg", 0)):
        folder = posneg_root / sub
        if not folder.is_dir():
            raise FileNotFoundError(f"找不到目录：{folder}（请确认结构为 pos/neg）")
        for fp in folder.iterdir():
            if fp.is_file() and fp.suffix.lower() == ".txt":
                raw = read_text_file(fp)
                text = merge_multiline_text(raw)
                if not text:
                    continue
                records.append({
                    "text": text,
                    "label": int(label),
                    "source": "jd_posneg_txt",
                    "id": fp.stem
                })
    return pd.DataFrame(records)