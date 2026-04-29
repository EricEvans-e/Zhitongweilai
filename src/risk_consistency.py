# src/risk_consistency.py
from __future__ import annotations
from typing import Dict, List, Tuple
import re

STRONG_CLAIMS = [
    "绝无副作用", "无任何副作用", "100%有效", "立刻见效", "包治", "根治",
    "永久", "全网最低", "绝对正品", "假一赔十", "无效退款"
]

ADVERSE_WORDS = [
    "过敏", "不适", "刺痛", "无效", "没用", "假货", "退货", "头晕", "恶心",
    "腹泻", "红肿", "起疹", "差评", "投诉", "欺骗"
]

def _contains_any(text: str, keywords: List[str]) -> List[str]:
    hit = [k for k in keywords if k in text]
    return hit

def consistency_risk(
    promo_text: str,
    reviews: List[Dict],
    neg_prob_key: str = "neg_prob",
    topk_evidence: int = 5
) -> Dict:
    """
    reviews: [{text, neg_prob, ...}]
    输出：risk_score(0~1), evidence(list)
    """
    promo = promo_text or ""
    claim_hits = _contains_any(promo, STRONG_CLAIMS)

    # 评论中负面强度与不良词命中
    total = len(reviews)
    if total == 0:
        return {"score": 0.0, "claim_hits": claim_hits, "evidence": []}

    adverse_records = []
    for r in reviews:
        t = r.get("text", "")
        negp = float(r.get(neg_prob_key, 0.0))
        adverse_hits = _contains_any(t, ADVERSE_WORDS)
        if adverse_hits:
            adverse_records.append((negp, adverse_hits, t, r))

    # 核心逻辑（可解释、可调）：
    # 若宣传包含强承诺 + 评论出现不良反馈（且负面概率高）=> 风险高
    neg_probs = [float(r.get(neg_prob_key, 0.0)) for r in reviews]
    neg_ratio = sum(1 for p in neg_probs if p >= 0.5) / total
    adverse_ratio = len(adverse_records) / total

    # promo 强承诺强度：命中数越多越可疑
    claim_strength = min(1.0, len(claim_hits) / 3.0)  # 命中>=3视为1

    # 风险打分（先简单加权，后续可学习权重）
    score = 0.15 * claim_strength + 0.45 * adverse_ratio + 0.40 * neg_ratio
    score = max(0.0, min(1.0, score))

    # 证据：挑最“负面概率高 + 命中不良词”的评论
    adverse_records.sort(key=lambda x: (x[0], len(x[1])), reverse=True)
    evidence = []
    for negp, hits, text, raw in adverse_records[:topk_evidence]:
        evidence.append({
            "neg_prob": float(negp),
            "adverse_hits": hits,
            "review_text": text
        })

    return {
        "score": float(score),
        "claim_hits": claim_hits,
        "neg_ratio": float(neg_ratio),
        "adverse_ratio": float(adverse_ratio),
        "evidence": evidence
    }
