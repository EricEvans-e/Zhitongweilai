from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas.api import SummaryStats
from backend.app.services.analysis_service import AnalysisService

router = APIRouter()


def get_service() -> AnalysisService:
    return AnalysisService()


@router.get("/summary", response_model=SummaryStats)
def dashboard_summary(service: AnalysisService = Depends(get_service)) -> SummaryStats:
    return service.get_summary()
