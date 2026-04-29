# src/risk_price.py
from __future__ import annotations
from typing import Dict, List
import numpy as np

def price_risk(price_series: List[Dict], topk_evidence: int = 3) -> Dict:
    """
    price_series: [{date, price, tag}]
    输出：
      - 先涨后降：活动前均价显著上升，活动价接近活动前基准价
      - 异常高价：当前价高于历史均价+2std
    """
    if not price_series:
        return {"score": 0.0, "evidence": []}

    # 按时间排序（假设 date 可排序字符串 YYYY-MM-DD）
    series = sorted(price_series, key=lambda x: x["date"])
    prices = np.array([float(x["price"]) for x in series], dtype=float)
    tags = [x.get("tag", "normal") for x in series]

    n = len(prices)
    if n < 14:
        # 太短就简单异常高价
        mean = float(prices.mean())
        std = float(prices.std() + 1e-6)
        cur = float(prices[-1])
        high = cur > mean + 2 * std
        if high:
            z = (cur - mean) / max(1e-6, std)
            high_strength = min(1.0, max(0.0, (z - 2.0) / 3.0))
            score = 0.4 + 0.6 * high_strength
        else:
            score = 0.0
        return {"score": float(score), "evidence": [{"type": "high_price", "cur": cur, "mean": mean, "std": std}]}

    # 划分窗口：前段(历史基准)、中段(活动前)、后段(活动期/当前)
    # 你合成数据时一般 60 天，这个规则有效
    base = prices[:20]
    pre = prices[20:40]
    cur = prices[40:]

    base_mean = float(base.mean())
    pre_mean = float(pre.mean())
    cur_mean = float(cur.mean())
    cur_price = float(prices[-1])
    all_mean = float(prices.mean())
    all_std = float(prices.std() + 1e-6)

    # 先涨后降：pre_mean 比 base_mean 涨幅明显，且 cur_mean 接近 base_mean
    inc = (pre_mean - base_mean) / max(1e-6, base_mean)
    back = abs(cur_mean - base_mean) / max(1e-6, base_mean)

    fake_discount = (inc >= 0.15) and (back <= 0.08)  # 可调阈值

    # 异常高价
    high_price = cur_price > all_mean + 2 * all_std

    score = 0.0
    evidence = []
    if fake_discount:
        # ?????????????????????????? 0.7?
        inc_strength = min(1.0, max(0.0, (inc - 0.15) / 0.35))
        back_strength = min(1.0, max(0.0, (0.08 - back) / 0.08))
        fake_strength = inc_strength * back_strength
        score = max(score, 0.4 + 0.6 * fake_strength)
        evidence.append({
            "type": "fake_discount",
            "base_mean": base_mean,
            "pre_mean": pre_mean,
            "cur_mean": cur_mean,
            "inc_ratio": float(inc),
            "back_ratio": float(back)
        })
    if high_price:
        # ?????z ???????????? 0.7?
        z = (cur_price - all_mean) / max(1e-6, all_std)
        high_strength = min(1.0, max(0.0, (z - 2.0) / 3.0))
        score = max(score, 0.4 + 0.6 * high_strength)
        evidence.append({
            "type": "high_price",
            "cur_price": cur_price,
            "all_mean": all_mean,
            "all_std": all_std
        })

    if not evidence:
        score = 0.0
        evidence.append({"type": "normal", "cur_price": cur_price, "all_mean": all_mean})

    return {"score": float(score), "evidence": evidence[:topk_evidence]}
