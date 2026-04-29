from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    project_root: Path
    demo_dir: Path
    report_path: Path
    products_path: Path
    reviews_path: Path
    price_history_path: Path
    model_dir: Path
    api_prefix: str
    allow_origins: list[str]
    allow_origin_regex: str
    llm_enabled: bool
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    llm_timeout_seconds: int
    default_page_size: int
    max_page_size: int
    default_consistency_threshold: float
    default_consistency_topn: int


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    project_root = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[3])).resolve()
    demo_dir = Path(os.getenv("DEMO_DIR", project_root / "data" / "demo")).resolve()
    report_path = Path(os.getenv("RISK_REPORT_PATH", demo_dir / "risk_report.json")).resolve()
    products_path = Path(os.getenv("PRODUCTS_CSV_PATH", demo_dir / "products.csv")).resolve()
    reviews_path = Path(os.getenv("REVIEWS_CSV_PATH", demo_dir / "reviews.csv")).resolve()
    price_history_path = Path(os.getenv("PRICE_HISTORY_CSV_PATH", demo_dir / "price_history.csv")).resolve()
    model_dir = Path(os.getenv("MODEL_DIR", project_root / "models" / "clf")).resolve()
    api_prefix = os.getenv("API_PREFIX", "/api")
    allow_origins_env = os.getenv("ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    allow_origins = [origin.strip() for origin in allow_origins_env.split(",") if origin.strip()]
    allow_origin_regex = os.getenv("ALLOW_ORIGIN_REGEX", r"https?://(localhost|127\.0\.0\.1)(:\d+)?$")

    return Settings(
        project_root=project_root,
        demo_dir=demo_dir,
        report_path=report_path,
        products_path=products_path,
        reviews_path=reviews_path,
        price_history_path=price_history_path,
        model_dir=model_dir,
        api_prefix=api_prefix,
        allow_origins=allow_origins,
        allow_origin_regex=allow_origin_regex,
        llm_enabled=_truthy(os.getenv("LLM_ENABLED"), default=False),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_base_url=os.getenv("LLM_BASE_URL", "").strip(),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini").strip(),
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "45")),
        default_page_size=int(os.getenv("DEFAULT_PAGE_SIZE", "20")),
        max_page_size=int(os.getenv("MAX_PAGE_SIZE", "100")),
        default_consistency_threshold=float(os.getenv("DEFAULT_CONSISTENCY_THRESHOLD", "0.45")),
        default_consistency_topn=int(os.getenv("DEFAULT_CONSISTENCY_TOPN", "6")),
    )
