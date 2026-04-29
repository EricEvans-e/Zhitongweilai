from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class SummaryStats(BaseModel):
    total_products: int
    total_reviews: int
    average_risk_score: float
    risk_distribution: Dict[str, int]
    top_risk_product_ids: List[str]
    generated_at: Optional[str] = None
    report_updated_at: Optional[str] = None


class ProductSummary(BaseModel):
    product_id: str
    cat: str
    promo_text: str
    review_count: int
    total_score: float
    risk_level: str
    risk_level_label: str
    confidence: float = 0.0


class ModuleScore(BaseModel):
    name: str
    score: float
    risk_level: str
    risk_level_label: str


class RiskModuleBreakdown(BaseModel):
    consistency: ModuleScore
    spam: ModuleScore
    price: ModuleScore


class RiskReportItem(BaseModel):
    product_id: str
    cat: str
    promo_text: str
    total_score: float
    risk_level: str
    risk_level_label: str
    confidence: float = 0.0
    strategy: str = ""
    llm_insight: str = ""
    modules: Dict[str, Any] = Field(default_factory=dict)


class ProductDetail(BaseModel):
    product: ProductSummary
    risk: RiskReportItem
    module_breakdown: RiskModuleBreakdown
    review_samples: List[Dict[str, Any]]
    price_history: List[Dict[str, Any]]
    raw_report_item: Dict[str, Any]


class ConsistencyPreview(BaseModel):
    product_id: str
    sim_threshold: float
    topn: int
    consistency_score: float
    risk_level: str
    risk_level_label: str
    semantic_signal: float
    semantic_score: float
    candidates_kept: int
    weights: Dict[str, float]
    semantic_evidence: List[Dict[str, Any]]


class LlmAnswer(BaseModel):
    product_id: str
    enabled: bool
    answer: str
    source: str


class ProductListResponse(BaseModel):
    items: List[ProductSummary]
    total: int
    page: int
    page_size: int


class QABody(BaseModel):
    question: str = Field(min_length=1, max_length=600)
    history: List[Dict[str, str]] = Field(default_factory=list)
