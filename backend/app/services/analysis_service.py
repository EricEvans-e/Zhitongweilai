from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from backend.app.core.errors import AppError
from backend.app.core.settings import Settings, get_settings
from backend.app.domain.utils.reporting import ensure_dict, risk_level_label, score_to_level
from backend.app.providers.llm_provider import LlmProvider
from backend.app.repositories.demo_repository import DemoRepository
from backend.app.schemas.api import (
    ConsistencyPreview,
    LlmAnswer,
    ModuleScore,
    ProductDetail,
    ProductSummary,
    RiskModuleBreakdown,
    RiskReportItem,
    SummaryStats,
)


@dataclass
class AnalysisService:
    repository: DemoRepository = field(default_factory=DemoRepository)
    settings: Settings = field(default_factory=get_settings)
    llm_provider: LlmProvider = field(default_factory=LlmProvider)

    def _report_items(self) -> List[Dict[str, Any]]:
        return self.repository.get_report().get("items", [])

    def _report_index(self) -> Dict[str, Dict[str, Any]]:
        items = self._report_items()
        return {
            str(item.get("product_id")): item
            for item in items
            if isinstance(item, dict) and str(item.get("product_id", "")).strip()
        }

    def _build_module_score(self, name: str, score: float) -> ModuleScore:
        level = score_to_level(score)
        return ModuleScore(name=name, score=score, risk_level=level, risk_level_label=risk_level_label(level))

    def _build_product_summary(self, row: Dict[str, Any], item: Dict[str, Any], review_count: int) -> ProductSummary:
        risk = ensure_dict(item.get("risk"))
        total_score = float(risk.get("total_score", 0.0))
        level = score_to_level(total_score)
        return ProductSummary(
            product_id=str(row.get("product_id", "")),
            cat=str(row.get("cat", "")),
            promo_text=str(row.get("promo_text", "")),
            review_count=review_count,
            total_score=total_score,
            risk_level=level,
            risk_level_label=risk_level_label(level),
            confidence=float(risk.get("confidence", 0.0) or 0.0),
        )

    def get_summary(self) -> SummaryStats:
        products = self.repository.get_products()
        reviews = self.repository.get_reviews()
        report = self.repository.get_report()
        report_index = self._report_index()
        scores = []
        top_pairs = []
        distribution = {"critical": 0, "high": 0, "middle": 0, "low": 0, "safe": 0}
        for _, row in products.iterrows():
            pid = str(row["product_id"])
            item = report_index.get(pid, {})
            score = float(ensure_dict(item.get("risk")).get("total_score", 0.0))
            level = score_to_level(score)
            distribution[level] += 1
            scores.append(score)
            top_pairs.append((pid, score))

        try:
            report_updated_at = datetime.fromtimestamp(self.settings.report_path.stat().st_mtime).isoformat()
        except Exception:
            report_updated_at = None

        return SummaryStats(
            total_products=int(products.shape[0]),
            total_reviews=int(reviews.shape[0]),
            average_risk_score=float(sum(scores) / len(scores)) if scores else 0.0,
            risk_distribution=distribution,
            top_risk_product_ids=[pid for pid, _ in sorted(top_pairs, key=lambda pair: pair[1], reverse=True)[:8]],
            generated_at=ensure_dict(report.get("meta")).get("generated_at"),
            report_updated_at=report_updated_at,
        )

    def list_products(
        self,
        category: str | None = None,
        risk_levels: list[str] | None = None,
        search: str | None = None,
        min_score: float = 0.0,
        sort_by: str = "score",
        page: int = 1,
        page_size: int | None = None,
    ) -> tuple[list[ProductSummary], int]:
        page_size = page_size or self.settings.default_page_size
        page_size = max(1, min(page_size, self.settings.max_page_size))
        products = self.repository.get_products()
        reviews = self.repository.get_reviews()
        review_counts = reviews.groupby("product_id").size().to_dict()
        report_index = self._report_index()

        rows: list[ProductSummary] = []
        for _, row in products.iterrows():
            pid = str(row["product_id"])
            item = report_index.get(pid, {})
            summary = self._build_product_summary(row.to_dict(), item, int(review_counts.get(pid, 0)))
            rows.append(summary)

        if category:
            rows = [row for row in rows if row.cat == category]
        if risk_levels:
            level_set = {level.strip().lower() for level in risk_levels if level.strip()}
            rows = [row for row in rows if row.risk_level in level_set]
        if search:
            query = search.strip().lower()
            rows = [
                row for row in rows
                if query in row.product_id.lower() or query in row.promo_text.lower() or query in row.cat.lower()
            ]
        rows = [row for row in rows if row.total_score >= min_score]

        if sort_by == "reviews":
            rows.sort(key=lambda row: (row.review_count, row.total_score), reverse=True)
        elif sort_by == "product_id":
            rows.sort(key=lambda row: row.product_id)
        else:
            rows.sort(key=lambda row: (row.total_score, row.review_count), reverse=True)

        total = len(rows)
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return rows[start:end], total

    def _get_product_row(self, product_id: str) -> Dict[str, Any]:
        products = self.repository.get_products()
        match = products[products["product_id"].astype(str) == str(product_id)]
        if match.empty:
            raise AppError(f"Product not found: {product_id}", status_code=404, code="product_not_found")
        return match.iloc[0].to_dict()

    def get_product_risk(self, product_id: str) -> RiskReportItem:
        product = self._get_product_row(product_id)
        item = self._report_index().get(str(product_id))
        if not item:
            raise AppError(f"Risk report not found for product: {product_id}", status_code=404, code="risk_not_found")
        risk = ensure_dict(item.get("risk"))
        level = score_to_level(float(risk.get("total_score", 0.0)))
        return RiskReportItem(
            product_id=str(product_id),
            cat=str(product.get("cat", "")),
            promo_text=str(product.get("promo_text", "")),
            total_score=float(risk.get("total_score", 0.0)),
            risk_level=level,
            risk_level_label=risk_level_label(level),
            confidence=float(risk.get("confidence", 0.0) or 0.0),
            strategy=str(risk.get("strategy", "")),
            llm_insight=str(risk.get("llm_insight", "")),
            modules=ensure_dict(risk.get("modules")),
        )

    def get_product_detail(self, product_id: str) -> ProductDetail:
        product = self._get_product_row(product_id)
        report_index = self._report_index()
        item = report_index.get(str(product_id))
        if not item:
            raise AppError(f"Risk report not found for product: {product_id}", status_code=404, code="risk_not_found")

        risk = self.get_product_risk(product_id)
        reviews = self.repository.get_reviews()
        price_history = self.repository.get_price_history()
        product_reviews = reviews[reviews["product_id"].astype(str) == str(product_id)].head(20).to_dict("records")
        product_prices = price_history[price_history["product_id"].astype(str) == str(product_id)].to_dict("records")
        modules = ensure_dict(ensure_dict(item.get("risk")).get("modules"))
        breakdown = RiskModuleBreakdown(
            consistency=self._build_module_score("consistency", float(ensure_dict(modules.get("consistency")).get("score", 0.0))),
            spam=self._build_module_score("spam", float(ensure_dict(modules.get("spam")).get("score", 0.0))),
            price=self._build_module_score("price", float(ensure_dict(modules.get("price")).get("score", 0.0))),
        )
        summary = self._build_product_summary(product, item, len(product_reviews))
        return ProductDetail(
            product=summary,
            risk=risk,
            module_breakdown=breakdown,
            review_samples=product_reviews,
            price_history=product_prices,
            raw_report_item=item,
        )

    def get_consistency_preview(self, product_id: str, sim_threshold: float, topn: int) -> ConsistencyPreview:
        risk_item = self.get_product_risk(product_id)
        cmod = ensure_dict(risk_item.modules.get("consistency"))
        weights = ensure_dict(ensure_dict(cmod.get("scoring_config")).get("weights"))
        w_claim = float(weights.get("w_claim", weights.get("claim_strength", 0.14)))
        w_adverse = float(weights.get("w_adverse", weights.get("adverse_ratio", 0.40)))
        w_neg = float(weights.get("w_neg", weights.get("neg_ratio", 0.32)))
        w_semantic = float(weights.get("w_semantic", weights.get("semantic", 0.24)))
        claim_strength = float(cmod.get("claim_strength", 0.0) or 0.0)
        adverse_ratio = float(cmod.get("adverse_ratio", 0.0) or 0.0)
        neg_ratio = float(cmod.get("neg_ratio", 0.0) or 0.0)
        candidates = cmod.get("semantic_candidates")
        if not isinstance(candidates, list):
            candidates = []
        filtered = [
            candidate for candidate in candidates
            if float(ensure_dict(candidate).get("similarity", 0.0)) >= sim_threshold
        ]
        filtered.sort(key=lambda candidate: float(ensure_dict(candidate).get("semantic_value", 0.0)), reverse=True)
        filtered = filtered[: max(1, topn)]
        semantic_signal = (
            sum(float(ensure_dict(candidate).get("semantic_value", 0.0)) for candidate in filtered) / len(filtered)
            if filtered else 0.0
        )
        semantic_score = min(1.0, semantic_signal * 2.0)
        score = min(1.0, max(0.0, (w_claim * claim_strength) + (w_adverse * adverse_ratio) + (w_neg * neg_ratio) + (w_semantic * semantic_score)))
        level = score_to_level(score)
        return ConsistencyPreview(
            product_id=product_id,
            sim_threshold=sim_threshold,
            topn=topn,
            consistency_score=float(score),
            risk_level=level,
            risk_level_label=risk_level_label(level),
            semantic_signal=float(semantic_signal),
            semantic_score=float(semantic_score),
            candidates_kept=len(filtered),
            weights={
                "w_claim": w_claim,
                "w_adverse": w_adverse,
                "w_neg": w_neg,
                "w_semantic": w_semantic,
            },
            semantic_evidence=filtered,
        )

    def answer_question(self, product_id: str, question: str, history: list[dict] | None = None) -> LlmAnswer:
        detail = self.get_product_detail(product_id)
        context = (
            f"商品ID: {detail.product.product_id}\n"
            f"类目: {detail.product.cat}\n"
            f"宣传文案: {detail.product.promo_text}\n"
            f"总风险分: {detail.product.total_score:.4f} ({detail.product.risk_level_label})\n"
            f"离线摘要: {detail.risk.llm_insight or '无'}\n"
            f"风险模块: {detail.risk.modules}\n"
            f"评论样本: {detail.review_samples[:6]}\n"
            f"价格样本: {detail.price_history[:10]}\n"
        )
        answer = self.llm_provider.answer_question(question=question, context=context, history=history)
        return LlmAnswer(
            product_id=product_id,
            enabled=self.llm_provider.enabled,
            answer=answer,
            source="llm" if self.llm_provider.enabled else "disabled",
        )
