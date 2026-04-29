from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.app.schemas.api import (
    ConsistencyPreview,
    LlmAnswer,
    ProductDetail,
    ProductListResponse,
    QABody,
    RiskReportItem,
)
from backend.app.services.analysis_service import AnalysisService

router = APIRouter()


def get_service() -> AnalysisService:
    return AnalysisService()


@router.get("", response_model=ProductListResponse)
def list_products(
    category: str | None = None,
    risk_levels: list[str] | None = Query(default=None),
    search: str | None = None,
    min_score: float = 0.0,
    sort_by: str = "score",
    page: int = 1,
    page_size: int = 20,
    service: AnalysisService = Depends(get_service),
) -> ProductListResponse:
    items, total = service.list_products(
        category=category,
        risk_levels=risk_levels,
        search=search,
        min_score=min_score,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return ProductListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{product_id}", response_model=ProductDetail)
def product_detail(product_id: str, service: AnalysisService = Depends(get_service)) -> ProductDetail:
    return service.get_product_detail(product_id)


@router.get("/{product_id}/risk", response_model=RiskReportItem)
def product_risk(product_id: str, service: AnalysisService = Depends(get_service)) -> RiskReportItem:
    return service.get_product_risk(product_id)


@router.get("/{product_id}/consistency-preview", response_model=ConsistencyPreview)
def consistency_preview(
    product_id: str,
    sim_threshold: float = Query(0.45, ge=0.1, le=0.95),
    topn: int = Query(6, ge=1, le=30),
    service: AnalysisService = Depends(get_service),
) -> ConsistencyPreview:
    return service.get_consistency_preview(product_id=product_id, sim_threshold=sim_threshold, topn=topn)


@router.post("/{product_id}/qa", response_model=LlmAnswer)
def question_answer(product_id: str, body: QABody, service: AnalysisService = Depends(get_service)) -> LlmAnswer:
    return service.answer_question(product_id=product_id, question=body.question, history=body.history)
