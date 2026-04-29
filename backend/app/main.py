from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.router import router
from backend.app.core.errors import register_exception_handlers
from backend.app.core.logging import setup_logging
from backend.app.core.settings import get_settings

setup_logging()
settings = get_settings()

app = FastAPI(title="ZhiFuture Risk Analysis API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins or ["*"],
    allow_origin_regex=settings.allow_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(router, prefix=settings.api_prefix)
