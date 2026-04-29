# src/risk_consistency_semantic.py
from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np

from .risk_consistency import STRONG_CLAIMS, ADVERSE_WORDS
from .utils_sentence import split_sentences


def _contains_any(text: str, keywords: List[str]) -> List[str]:
    return [k for k in keywords if k in text]


def _cosine_topk(promo_vecs: np.ndarray, review_vecs: np.ndarray, topk: int = 3) -> List[List[Tuple[int, float]]]:
    if promo_vecs.ndim != 2 or review_vecs.ndim != 2:
        return [[] for _ in range(promo_vecs.shape[0] if promo_vecs.ndim == 2 else 0)]
    if promo_vecs.size == 0 or review_vecs.size == 0:
        return [[] for _ in range(promo_vecs.shape[0])]

    sims = promo_vecs @ review_vecs.T  # (P,R)
    res = []
    for i in range(sims.shape[0]):
        row = sims[i]
        k = min(topk, row.shape[0])
        if k <= 0:
            res.append([])
            continue
        idx = np.argpartition(-row, kth=k - 1)[:k]
        idx = idx[np.argsort(-row[idx])]
        res.append([(int(j), float(row[j])) for j in idx])
    return res


def consistency_risk_semantic(
    promo_text: str,
    reviews: List[Dict],
    embedder,
    neg_prob_key: str = "neg_prob",
    topk_evidence: int = 6,
    topk_per_promo: int = 3,
    sim_threshold: float = 0.45,
    max_review_sentences: int = 800,
    store_candidates: int = 30,
) -> Dict:
    promo = promo_text or ""
    promo_sents = split_sentences(promo, min_len=2)
    if not promo_sents:
        promo_sents = [promo.strip()] if promo.strip() else []

    claim_hits = _contains_any(promo, STRONG_CLAIMS)
    claim_strength = min(1.0, len(claim_hits) / 3.0)

    total = len(reviews)
    if total == 0:
        return {
            "score": 0.0,
            "claim_hits": claim_hits,
            "claim_strength": float(claim_strength),
            "promo_sentences": promo_sents,
            "neg_ratio": 0.0,
            "adverse_ratio": 0.0,
            "semantic_signal": 0.0,
            "semantic_candidates": [],
            "semantic_evidence": [],
            "max_similarity": 0.0,
            "max_semantic_value": 0.0,
            "evidence": [],
            "scoring_config": {
                "sim_threshold": float(sim_threshold),
                "topk_per_promo": int(topk_per_promo),
                "store_candidates": int(store_candidates),
                "semantic_scale": 2.0,
                "weights": {
                # 统一前端读取的键名
                "w_claim": 0.14,
                "w_adverse": 0.40,
                "w_neg": 0.32,
                "w_semantic": 0.24,

                # 兼容旧键名
                "claim_strength": 0.14,
                "adverse_ratio": 0.40,
                "neg_ratio": 0.32,
                "semantic": 0.24,
            }
            }
        }

    neg_probs = [float(r.get(neg_prob_key, 0.0)) for r in reviews]
    neg_ratio = sum(1 for p in neg_probs if p >= 0.5) / total

    adverse_records = []
    for r in reviews:
        t = str(r.get("text", ""))
        negp = float(r.get(neg_prob_key, 0.0))
        hits = _contains_any(t, ADVERSE_WORDS)
        if hits:
            adverse_records.append((negp, hits, t))
    adverse_ratio = len(adverse_records) / total

    # ===== Build review sentence pool (keep mapping to original review) =====
    reviews_sorted = sorted(reviews, key=lambda x: float(x.get(neg_prob_key, 0.0)), reverse=True)

    review_sent_pool: List[str] = []
    review_sent_meta: List[Dict] = []

    for r in reviews_sorted:
        negp = float(r.get(neg_prob_key, 0.0))
        review_id = r.get("review_id", None)
        review_text_full = str(r.get("text", ""))

        sents = split_sentences(review_text_full, min_len=2)
        for s in sents:
            review_sent_pool.append(s)
            review_sent_meta.append({
                "neg_prob": float(negp),
                "adverse_hits": _contains_any(s, ADVERSE_WORDS),
                "review_id": review_id,
                "review_text_full": review_text_full,
            })

        if len(review_sent_pool) >= max_review_sentences:
            break

    # fallback: if sentence split produces nothing, use full reviews
    if not review_sent_pool:
        for r in reviews_sorted[: min(200, len(reviews_sorted))]:
            negp = float(r.get(neg_prob_key, 0.0))
            review_id = r.get("review_id", None)
            review_text_full = str(r.get("text", "")).strip()
            if not review_text_full:
                continue
            review_sent_pool.append(review_text_full)
            review_sent_meta.append({
                "neg_prob": float(negp),
                "adverse_hits": _contains_any(review_text_full, ADVERSE_WORDS),
                "review_id": review_id,
                "review_text_full": review_text_full,
            })

    # ===== Encode (prefer BGE query/passage) =====
    if hasattr(embedder, "encode_query"):
        promo_vecs = embedder.encode_query(promo_sents, max_length=64, batch_size=64, normalize=True)
    else:
        promo_vecs = embedder.encode(promo_sents, max_length=64, batch_size=64, normalize=True)

    if hasattr(embedder, "encode_passage"):
        review_vecs = embedder.encode_passage(review_sent_pool, max_length=64, batch_size=128, normalize=True)
    else:
        review_vecs = embedder.encode(review_sent_pool, max_length=64, batch_size=128, normalize=True)

    top_matches = _cosine_topk(promo_vecs, review_vecs, topk=topk_per_promo)

    # ===== Build candidates (no threshold filtering) =====
    candidates: List[Dict] = []
    for i, promo_s in enumerate(promo_sents):
        for ridx, sim in top_matches[i]:
            meta = review_sent_meta[ridx]
            negp = float(meta["neg_prob"])
            adverse_hits = meta["adverse_hits"]
            review_s = review_sent_pool[ridx]
            semantic_value = float(sim * negp)

            candidates.append({
                "promo_sentence": promo_s,
                "matched_review_sentence": review_s,
                "similarity": float(sim),
                "neg_prob": float(negp),
                "semantic_value": semantic_value,
                "adverse_hits": adverse_hits,

                # NEW: show original full review in UI
                "review_id": meta.get("review_id", None),
                "review_text_full": meta.get("review_text_full", ""),
            })

    max_similarity = max((c["similarity"] for c in candidates), default=0.0)
    max_semantic_value = max((c["semantic_value"] for c in candidates), default=0.0)

    # ===== semantic_signal computed by threshold hits =====
    hit_values = [c["semantic_value"] for c in candidates if c["similarity"] >= sim_threshold]
    semantic_signal = float(np.mean(hit_values)) if hit_values else 0.0
    semantic_score = min(1.0, semantic_signal * 2.0)

    # ===== final consistency score =====
    W = {"w_claim": 0.14, "w_adverse": 0.40, "w_neg": 0.32, "w_semantic": 0.24}
    score = (
        W["w_claim"] * claim_strength +
        W["w_adverse"] * adverse_ratio +
        W["w_neg"] * neg_ratio +
        W["w_semantic"] * semantic_score
    )

    score = max(0.0, min(1.0, score))

    # adverse evidence
    adverse_records.sort(key=lambda x: (x[0], len(x[1])), reverse=True)
    evidence = [{"neg_prob": float(negp), "adverse_hits": hits, "review_text": text}
                for negp, hits, text in adverse_records[: min(5, len(adverse_records))]]

    # sort candidates by semantic_value
    candidates_sorted = sorted(candidates, key=lambda x: x["semantic_value"], reverse=True)
    semantic_candidates = candidates_sorted[: store_candidates]
    semantic_evidence = [c for c in candidates_sorted if c["similarity"] >= sim_threshold][: topk_evidence]

    return {
        "score": float(score),
        "claim_hits": claim_hits,
        "claim_strength": float(claim_strength),
        "promo_sentences": promo_sents,
        "neg_ratio": float(neg_ratio),
        "adverse_ratio": float(adverse_ratio),

        "semantic_signal": float(semantic_signal),
        "semantic_candidates": semantic_candidates,
        "semantic_evidence": semantic_evidence,
        "max_similarity": float(max_similarity),
        "max_semantic_value": float(max_semantic_value),

        "evidence": evidence,

        "scoring_config": {
            "sim_threshold": float(sim_threshold),
            "topk_per_promo": int(topk_per_promo),
            "store_candidates": int(store_candidates),
            "semantic_scale": 2.0,
            "weights": {
                "w_claim": 0.14,
                "w_adverse": 0.40,
                "w_neg": 0.32,
                "w_semantic": 0.24,

                "claim_strength": 0.14,
                "adverse_ratio": 0.40,
                "neg_ratio": 0.32,
                "semantic": 0.24,
            }
        }
    }
