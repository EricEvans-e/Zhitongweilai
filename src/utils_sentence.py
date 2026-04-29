# src/utils_sentence.py
from __future__ import annotations
import re
from typing import List
from .utils_text import clean_text

# 兼顾中文与常见英文标点
_SENT_SPLIT_RE = re.compile(r"[。！？!?；;]+|\n+")

def split_sentences(text: str, min_len: int = 2) -> List[str]:
    """
    将文本切分成句子（用于语义匹配）。
    - 会清洗空白
    - 过滤过短句
    """
    text = clean_text(text)
    if not text:
        return []
    parts = [p.strip() for p in _SENT_SPLIT_RE.split(text)]
    parts = [p for p in parts if len(p) >= min_len]
    return parts[:200]  # 防极端长文本
