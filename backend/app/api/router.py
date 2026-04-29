from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.routes.dashboard import router as dashboard_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.products import router as products_router

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
router.include_router(products_router, prefix="/products", tags=["products"])
