from __future__ import annotations

from typing import Dict, List

from backend.app.core.settings import get_settings
from backend.app.providers.llm_provider import LlmProvider


def generate_risk_summary(product_text: str, evidence_list: List[Dict], risk_level: str) -> str:
    settings = get_settings()
    provider = LlmProvider(settings=settings)
    return provider.generate_summary(
        product_text=product_text,
        evidence_list=evidence_list,
        risk_level=risk_level,
    )
