from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from backend.app.core.errors import AppError
from backend.app.core.settings import Settings, get_settings


@dataclass
class _CacheEntry:
    mtime: float
    value: Any


@dataclass
class DemoRepository:
    settings: Settings = field(default_factory=get_settings)
    _cache: Dict[str, _CacheEntry] = field(default_factory=dict)

    def _read_cached(self, key: str, path: Path, loader) -> Any:
        if not path.exists():
            raise AppError(f"Required demo file not found: {path}", status_code=404, code="file_not_found")
        mtime = path.stat().st_mtime
        entry = self._cache.get(key)
        if entry and entry.mtime == mtime:
            return entry.value
        value = loader(path)
        self._cache[key] = _CacheEntry(mtime=mtime, value=value)
        return value

    def get_products(self) -> pd.DataFrame:
        def _loader(path: Path) -> pd.DataFrame:
            df = pd.read_csv(path).fillna("")
            for col in ["product_id", "cat", "promo_text"]:
                if col not in df.columns:
                    df[col] = ""
                df[col] = df[col].astype(str)
            return df

        return self._read_cached("products", self.settings.products_path, _loader)

    def get_reviews(self) -> pd.DataFrame:
        def _loader(path: Path) -> pd.DataFrame:
            df = pd.read_csv(path).fillna("")
            if "text" not in df.columns:
                for alt in ["review", "content", "comment"]:
                    if alt in df.columns:
                        df["text"] = df[alt]
                        break
            if "review_id" not in df.columns:
                for alt in ["rid", "id"]:
                    if alt in df.columns:
                        df["review_id"] = df[alt]
                        break
            if "product_id" not in df.columns:
                df["product_id"] = ""
            if "review_id" not in df.columns:
                df["review_id"] = range(len(df))
            df["product_id"] = df["product_id"].astype(str)
            df["review_id"] = df["review_id"].astype(str)
            df["text"] = df["text"].astype(str)
            return df

        return self._read_cached("reviews", self.settings.reviews_path, _loader)

    def get_price_history(self) -> pd.DataFrame:
        def _loader(path: Path) -> pd.DataFrame:
            df = pd.read_csv(path).fillna("")
            if "product_id" not in df.columns:
                df["product_id"] = ""
            if "date" in df.columns:
                try:
                    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
                except Exception:
                    df["date"] = df["date"].astype(str)
            return df

        if not self.settings.price_history_path.exists():
            return pd.DataFrame(columns=["product_id", "date", "price", "tag"])
        return self._read_cached("prices", self.settings.price_history_path, _loader)

    def get_report(self) -> Dict[str, Any]:
        def _loader(path: Path) -> Dict[str, Any]:
            return json.loads(path.read_text(encoding="utf-8"))

        report = self._read_cached("report", self.settings.report_path, _loader)
        if not isinstance(report, dict):
            raise AppError("Risk report must be a JSON object", status_code=500, code="invalid_report")
        if "items" not in report or not isinstance(report["items"], list):
            raise AppError("Risk report missing 'items' list", status_code=500, code="invalid_report")
        return report
