# src/risk_fusion.py
from __future__ import annotations
from typing import Dict, Any, Optional
import math

# =============================================================================
# 1. 策略配置库 (Strategy Config Store)
# =============================================================================
# 默认通用权重：相对均衡
DEFAULT_WEIGHTS = {"consistency": 0.4, "spam": 0.3, "price": 0.3}

# 类目差异化策略 (根据赛题与业务逻辑定制)
CATEGORY_STRATEGIES = {
    # 【硬核参数类】：计算机/手机/平板
    # 痛点：配置虚标、价格欺诈
    # 策略：重 一致性(50%) + 价格(30%)，轻 水军
    "计算机": {"consistency": 0.5, "spam": 0.2, "price": 0.3},
    "平板":   {"consistency": 0.5, "spam": 0.2, "price": 0.3},
    "手机":   {"consistency": 0.5, "spam": 0.2, "price": 0.3},

    # 【体验敏感类】：美妆/食品/个护
    # 痛点：过敏/假货/副作用（一致性），以及大量刷单
    # 策略：重 一致性(50%) + 水军(40%)，价格相对不敏感
    "美妆":   {"consistency": 0.5, "spam": 0.4, "price": 0.1},
    "食品":   {"consistency": 0.5, "spam": 0.4, "price": 0.1},

    # 【内容/服务类】：书籍/酒店
    # 痛点：刷好评严重
    # 策略：书籍重水军(60%)；酒店重一致性(60%)
    "书籍":   {"consistency": 0.2, "spam": 0.6, "price": 0.2},
    "酒店":   {"consistency": 0.6, "spam": 0.3, "price": 0.1},
}

# =============================================================================
# 2. 辅助函数
# =============================================================================
def _confidence_calibration(n_reviews: int, threshold: int = 30) -> float:
    """
    置信度校准：基于威尔逊区间的简化思想
    当样本量 n_reviews < threshold 时，置信度 < 1.0。
    用于在前端提示用户：“该商品评论过少，风险评分仅供参考”。
    """
    if n_reviews <= 0: return 0.0
    if n_reviews >= threshold: return 1.0
    # 使用平方根函数让置信度增长平滑
    return round(math.sqrt(n_reviews / threshold), 2)

# =============================================================================
# 3. 核心融合逻辑
# =============================================================================
def fuse_risk(
    consistency: Dict[str, Any],
    spam: Dict[str, Any],
    price: Dict[str, Any],
    meta_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    高级风险融合引擎 (v2.0)：
    1. 动态权重路由 (Dynamic Category Weights)
    2. 五级精细化分级 (5-Level Grading)
    3. 样本置信度输出 (Confidence Score)

    注意：已移除“一票否决”机制，仅进行加权计算。
    """
    if meta_info is None:
        meta_info = {}

    cat = str(meta_info.get("cat", "通用")).strip()
    n_reviews = int(meta_info.get("n_reviews", 0))

    # --- Step 1: 获取各模块原始分 ---
    s_cons = float(consistency.get("score", 0.0))
    s_spam = float(spam.get("score", 0.0))
    s_price = float(price.get("score", 0.0))

    # --- Step 2: 动态权重路由 ---
    # 默认使用通用策略
    weights = DEFAULT_WEIGHTS.copy()
    strategy_name = "default"

    # 模糊匹配类目（只要包含关键词即可）
    for key, w_conf in CATEGORY_STRATEGIES.items():
        if key in cat:
            weights = w_conf
            strategy_name = f"adaptive_{key}"
            break

    # --- Step 3: 加权计算 ---
    # 纯线性加权，无熔断逻辑
    final_score = (
        weights["consistency"] * s_cons +
        weights["spam"] * s_spam +
        weights["price"] * s_price
    )

    # 归一化防止溢出
    final_score = min(1.0, max(0.0, final_score))

    scale = 1.35
    bias = 0.08
    final_score = final_score * scale + bias
    final_score = max(0.0, min(1.0, final_score))

    # --- Step 4: 五级精细化分级 ---
    # 0.0 - 0.2: 安全
    # 0.2 - 0.4: 低风险
    # 0.4 - 0.6: 警示
    # 0.6 - 0.8: 高风险
    # 0.8 - 1.0: 熔断/极高
    if final_score >= 0.8:
        level = "熔断 (Critical)"
        level_code = 5
    elif final_score >= 0.55:
        level = "高风险 (High)"
        level_code = 4
    elif final_score >= 0.4:
        level = "中风险 (Middle)"
        level_code = 3
    elif final_score >= 0.2:
        level = "低风险 (Low)"
        level_code = 2
    else:
        level = "安全 (Safe)"
        level_code = 1

    # --- Step 5: 计算置信度 ---
    confidence = _confidence_calibration(n_reviews)

    return {
        "total_score": float(f"{final_score:.4f}"),
        "level": level,
        "level_code": level_code,
        "confidence": confidence,       # 新增：置信度
        "strategy": strategy_name,      # 新增：使用的策略名称
        "weights_used": weights,        # 新增：实际使用的权重
        "components": {
            "consistency": s_cons,
            "spam": s_spam,
            "price": s_price
        }
    }