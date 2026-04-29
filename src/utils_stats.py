# src/utils_stats.py
from __future__ import annotations
from typing import Dict, List, Optional
import numpy as np
import jieba

def load_stopwords(stopwords_path: Optional[str] = None) -> set[str]:
    base = {
        "的","了","和","是","我","也","很","就","都","还","在","有",
        "一个","这","那","你","他","她","它","我们","你们","他们"
    }
    if stopwords_path:
        from pathlib import Path
        p = Path(stopwords_path)
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                w = line.strip()
                if w:
                    base.add(w)
    return base

def compute_stats(texts: List[str], labels: List[int], stopwords: set[str], topk: int = 50) -> Dict:
    char_lens = [len(t) for t in texts]
    token_lens = []
    freq: Dict[str, int] = {}

    for t in texts:
        toks = [w.strip() for w in jieba.lcut(t) if w.strip()]
        toks = [w for w in toks if w not in stopwords]
        token_lens.append(len(toks))
        for w in toks:
            freq[w] = freq.get(w, 0) + 1

    top_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:topk]
    unique_cnt = len(set(texts))
    dup_rate = 1.0 - unique_cnt / max(1, len(texts))

    def pct(arr, p):
        return float(np.percentile(arr, p)) if arr else 0.0

    return {
        "num_samples": int(len(texts)),
        "label_distribution": {"0": int(sum(1 for y in labels if y == 0)),
                               "1": int(sum(1 for y in labels if y == 1))},
        "char_len": {
            "min": int(min(char_lens)) if char_lens else 0,
            "p25": pct(char_lens, 25),
            "p50": pct(char_lens, 50),
            "p75": pct(char_lens, 75),
            "max": int(max(char_lens)) if char_lens else 0,
            "mean": float(np.mean(char_lens)) if char_lens else 0.0
        },
        "token_len": {
            "min": int(min(token_lens)) if token_lens else 0,
            "p25": pct(token_lens, 25),
            "p50": pct(token_lens, 50),
            "p75": pct(token_lens, 75),
            "max": int(max(token_lens)) if token_lens else 0,
            "mean": float(np.mean(token_lens)) if token_lens else 0.0
        },
        "top_words": [{"word": w, "count": int(c)} for w, c in top_words],
        "dup_rate": float(dup_rate)
    }
