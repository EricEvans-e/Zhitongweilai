from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Optional

import numpy as np

# 依赖：scikit-learn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors


# -----------------------------
# Normalization utilities
# -----------------------------
_PUNCT_RE = re.compile(r"[^\w\u4e00-\u9fff]+", flags=re.UNICODE)
_DIGIT_RE = re.compile(r"\d+")
_MULTI_CHAR_RE = re.compile(r"(.)\1{2,}")  # aaa -> aa（最多保留2个）


def normalize_for_template(text: str) -> str:
    """
    用于“模板/重复”判定的保守归一化：
    - 去空白/标点
    - 数字 -> 0（避免“2024/2025”导致不同模板）
    - 连续重复字符压缩（好好好好 -> 好好）
    """
    if text is None:
        return ""
    t = str(text).strip().lower()
    if not t:
        return ""
    t = _DIGIT_RE.sub("0", t)
    t = _PUNCT_RE.sub("", t)
    t = _MULTI_CHAR_RE.sub(r"\1\1", t)
    return t


def md5_short(s: str, n: int = 8) -> str:
    return hashlib.md5(s.encode("utf-8", errors="ignore")).hexdigest()[:n]


def safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if x is None:
            return default
        return float(x)
    except Exception:
        return default


# -----------------------------
# Config
# -----------------------------
@dataclass
class SpamRiskConfig:
    # “极短”评论阈值（归一化后长度）
    short_len_threshold: int = 10

    # “极端情绪”阈值（基于 neg_prob）
    extreme_low: float = 0.05
    extreme_high: float = 0.95

    # 软模板聚类：cosine similarity 阈值（越低越“敏感”）
    sim_threshold: float = 0.86
    # 仅保留达到规模的模板簇（样例太少通常是这里导致）
    min_cluster_size: int = 3
    # 安全上限（防止极端大商品卡住）
    max_reviews_for_clustering: int = 2500

    # 中文推荐 char ngram
    ngram_min: int = 2
    ngram_max: int = 4
    min_df: int = 2

    # Evidence 数量控制
    topk_clusters: int = 12
    topk_samples_per_cluster: int = 6
    topk_duplicates: int = 12
    topk_short: int = 12
    topk_extreme: int = 12

    # 评分权重（解释性强：四项加权）
    w_dup: float = 0.38
    w_cluster: float = 0.38
    w_short: float = 0.12
    w_extreme: float = 0.12


# -----------------------------
# Union-Find for connected components
# -----------------------------
class _DSU:
    def __init__(self, n: int):
        self.p = list(range(n))
        self.sz = [1] * n

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.sz[ra] < self.sz[rb]:
            ra, rb = rb, ra
        self.p[rb] = ra
        self.sz[ra] += self.sz[rb]


def _build_soft_clusters(
    norm_texts: List[str],
    sim_threshold: float,
    min_cluster_size: int,
    vectorizer: Optional[TfidfVectorizer] = None,
) -> Tuple[List[List[int]], Dict[str, Any]]:
    """
    TF-IDF（char ngram）+ cosine 半径邻接图 + 连通分量 = “软模板簇”

    返回：
      clusters: 每个簇是一组索引
      debug: 用于排查“样例太少”的原因
    """
    n = len(norm_texts)
    debug: Dict[str, Any] = {"n": n, "reason": ""}

    if n < min_cluster_size:
        debug["reason"] = "too_few_texts"
        return [], debug

    nonempty_idx = [i for i, t in enumerate(norm_texts) if t]
    if len(nonempty_idx) < min_cluster_size:
        debug["reason"] = "too_few_nonempty_norm_texts"
        return [], debug

    if vectorizer is None:
        vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 4),
            min_df=2,
            lowercase=False,
        )

    X = vectorizer.fit_transform([norm_texts[i] for i in nonempty_idx])
    if X.shape[0] < min_cluster_size or X.shape[1] == 0:
        debug["reason"] = "tfidf_empty"
        return [], debug

    # cosine distance = 1 - cosine_sim
    radius = max(0.0, 1.0 - float(sim_threshold))
    nn = NearestNeighbors(metric="cosine", algorithm="brute")
    nn.fit(X)

    distances_list, indices_list = nn.radius_neighbors(X, radius=radius, return_distance=True)

    dsu = _DSU(len(nonempty_idx))
    for i in range(len(nonempty_idx)):
        distances = distances_list[i]
        indices = indices_list[i]
        for dist, j in zip(distances, indices):
            if i == j:
                continue
            if dist <= radius:
                dsu.union(i, j)

    comp: Dict[int, List[int]] = {}
    for i in range(len(nonempty_idx)):
        r = dsu.find(i)
        comp.setdefault(r, []).append(nonempty_idx[i])

    clusters = [v for v in comp.values() if len(v) >= min_cluster_size]
    clusters.sort(key=len, reverse=True)

    debug["clusters_found"] = len(clusters)
    debug["largest_cluster"] = len(clusters[0]) if clusters else 0
    return clusters, debug


def _cluster_canonical_and_sim(
    idxs: List[int],
    texts: List[str],
    norm_texts: List[str],
    cfg: SpamRiskConfig,
) -> Dict[str, Any]:
    """
    对单个簇：
    - canonical_text：选“最像簇中心”的评论作为代表模板
    - normalized_text：canonical 的归一化版本
    - avg_sim：簇内与中心的平均相似度（用于证据强度）
    """
    docs = [norm_texts[i] for i in idxs]
    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(cfg.ngram_min, cfg.ngram_max),
        min_df=1,
        lowercase=False,
    )
    X = vectorizer.fit_transform(docs)

    centroid = X.mean(axis=0)
    centroid_arr = np.asarray(centroid).ravel()
    centroid_norm = np.linalg.norm(centroid_arr) + 1e-12

    sims = []
    for row in X:
        v = row.toarray().ravel()
        vn = np.linalg.norm(v) + 1e-12
        sims.append(float(np.dot(v, centroid_arr) / (vn * centroid_norm)))

    avg_sim = float(np.mean(sims)) if sims else 0.0
    best_k = int(np.argmax(sims)) if sims else 0

    canonical_text = str(texts[idxs[best_k]])
    normalized_text = str(norm_texts[idxs[best_k]])
    template_key = md5_short(normalized_text, 8)

    return {
        "template_key": template_key,
        "count": len(idxs),
        "avg_sim": avg_sim,
        "canonical_text": canonical_text,
        "normalized_text": normalized_text,
    }


def spam_risk(
    reviews: List[Dict[str, Any]],
    neg_prob_key: str = "neg_prob",
    topk_evidence: int = 8,
    config: Optional[SpamRiskConfig] = None,
) -> Dict[str, Any]:
    """
    异常评论/水军风险（证据导向、可解释）：
    1) 完全重复（Exact Duplicate）
    2) 软模板簇（TF-IDF + cosine）
    3) 极短评论
    4) 极端情绪（neg_prob 极端）

    输出字段（稳定）：
      score, stats, template_clusters, duplicate_examples, short_examples, extreme_examples
      templates（兼容旧 UI 的扁平模板样例）
    """
    cfg = config or SpamRiskConfig()

    texts: List[str] = []
    neg_probs: List[float] = []
    review_ids: List[Any] = []

    for i, r in enumerate(reviews):
        if not isinstance(r, dict):
            continue
        t = str(r.get("text", "")).strip()
        if not t:
            continue
        texts.append(t)
        neg_probs.append(safe_float(r.get(neg_prob_key, 0.0)))
        review_ids.append(r.get("review_id", r.get("id", i)))

    n = len(texts)
    if n == 0:
        return {
            "score": 0.0,
            "stats": {"n_reviews": 0, "dup_ratio": 0.0, "cluster_ratio": 0.0, "short_ratio": 0.0, "extreme_ratio": 0.0},
            "template_clusters": [],
            "duplicate_examples": [],
            "short_examples": [],
            "extreme_examples": [],
            "templates": [],
            "debug": {"reason": "no_texts"},
        }

    norm_texts = [normalize_for_template(t) for t in texts]

    # ========== A) 完全重复 ==========
    from collections import Counter
    cnt = Counter(norm_texts)
    dup_texts = {k: v for k, v in cnt.items() if k and v >= 2}
    dup_count = sum(v for v in dup_texts.values())
    dup_ratio = float(dup_count) / float(n)

    duplicate_examples: List[Dict[str, Any]] = []
    if dup_texts:
        top_dups = sorted(dup_texts.items(), key=lambda kv: kv[1], reverse=True)[: cfg.topk_duplicates]
        for k, v in top_dups:
            idx = next((i for i, nt in enumerate(norm_texts) if nt == k), None)
            if idx is None:
                continue
            duplicate_examples.append({
                "template_key": md5_short(k, 8),
                "count": int(v),
                "neg_prob": float(neg_probs[idx]),
                "text": texts[idx],
                "normalized": k,
                "review_id": review_ids[idx],
            })

    # ========== B) 极短评论 ==========
    short_idx = [i for i, t in enumerate(norm_texts) if len(t) < cfg.short_len_threshold]
    short_ratio = float(len(short_idx)) / float(n)
    short_examples = [{
        "review_id": review_ids[i],
        "neg_prob": float(neg_probs[i]),
        "text": texts[i],
        "normalized": norm_texts[i],
        "len_norm": len(norm_texts[i]),
    } for i in short_idx[: cfg.topk_short]]

    # ========== C) 极端情绪 ==========
    extreme_idx = [i for i, p in enumerate(neg_probs) if (p <= cfg.extreme_low or p >= cfg.extreme_high)]
    extreme_ratio = float(len(extreme_idx)) / float(n)
    extreme_idx = sorted(extreme_idx, key=lambda i: abs(neg_probs[i] - 0.5), reverse=True)
    extreme_examples = [{
        "review_id": review_ids[i],
        "neg_prob": float(neg_probs[i]),
        "text": texts[i],
        "normalized": norm_texts[i],
    } for i in extreme_idx[: cfg.topk_extreme]]

    # ========== D) 软模板聚类 ==========
    if n > cfg.max_reviews_for_clustering:
        keep = np.linspace(0, n - 1, cfg.max_reviews_for_clustering).astype(int).tolist()
        norm_clf = [norm_texts[i] for i in keep]
        idx_map = keep
    else:
        norm_clf = norm_texts
        idx_map = list(range(n))

    clusters, debug = _build_soft_clusters(
        norm_texts=norm_clf,
        sim_threshold=cfg.sim_threshold,
        min_cluster_size=cfg.min_cluster_size,
        vectorizer=TfidfVectorizer(
            analyzer="char",
            ngram_range=(cfg.ngram_min, cfg.ngram_max),
            min_df=cfg.min_df,
            lowercase=False,
        ),
    )

    template_clusters: List[Dict[str, Any]] = []
    for c_idxs in clusters[: cfg.topk_clusters]:
        orig_idxs = [idx_map[i] for i in c_idxs]
        info = _cluster_canonical_and_sim(orig_idxs, texts, norm_texts, cfg)
        info["ratio"] = float(info["count"]) / float(n)
        info["samples"] = [{
            "review_id": review_ids[i],
            "neg_prob": float(neg_probs[i]),
            "text": texts[i],
            "normalized": norm_texts[i],
        } for i in orig_idxs[: cfg.topk_samples_per_cluster]]
        template_clusters.append(info)

    cluster_ratio = float(sum(c["count"] for c in template_clusters)) / float(n) if template_clusters else 0.0

    # ========== Score（可解释加权） ==========
    score = (
        cfg.w_dup * min(1.0, dup_ratio / 0.15) +
        cfg.w_cluster * min(1.0, cluster_ratio / 0.25) +
        cfg.w_short * min(1.0, short_ratio / 0.20) +
        cfg.w_extreme * min(1.0, extreme_ratio / 0.80)
    )
    score = float(max(0.0, min(1.0, score)))

    # 兼容旧 UI：扁平化模板证据
    templates_flat: List[Dict[str, Any]] = []
    for cl in template_clusters:
        tkey = cl["template_key"]
        for s in cl.get("samples", [])[:topk_evidence]:
            templates_flat.append({
                "template_key": tkey,
                "neg_prob": float(s.get("neg_prob", 0.0)),
                "text": s.get("text", ""),
                "review_id": s.get("review_id", ""),
            })
    templates_flat = templates_flat[: max(topk_evidence, 8)]

    return {
        "score": score,
        "stats": {
            "n_reviews": int(n),
            "dup_ratio": float(dup_ratio),
            "cluster_ratio": float(cluster_ratio),
            "short_ratio": float(short_ratio),
            "extreme_ratio": float(extreme_ratio),
            "soft_sim_threshold": float(cfg.sim_threshold),
            "min_cluster_size": int(cfg.min_cluster_size),
        },
        "template_clusters": template_clusters,
        "duplicate_examples": duplicate_examples,
        "short_examples": short_examples,
        "extreme_examples": extreme_examples,
        "templates": templates_flat,
        "debug": debug,
    }
