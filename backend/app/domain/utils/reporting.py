from __future__ import annotations

from typing import Any, Dict


def score_to_level(score: float) -> str:
    if score >= 0.8:
        return "critical"
    if score >= 0.55:
        return "high"
    if score >= 0.4:
        return "middle"
    if score >= 0.2:
        return "low"
    return "safe"


def risk_level_label(level_code: str) -> str:
    mapping = {
        "critical": "熔断",
        "high": "高风险",
        "middle": "中风险",
        "low": "低风险",
        "safe": "安全",
    }
    return mapping.get(level_code, "未知")


def ensure_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}
