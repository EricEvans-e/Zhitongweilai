from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from backend.app.core.logging import get_logger
from backend.app.core.settings import Settings, get_settings
from backend.app.domain.nlp.inference import SentenceEmbedder, SentimentInfer
from backend.app.domain.risk.modules import consistency_risk_semantic, fuse_risk, price_risk, spam_risk
from backend.app.providers.llm_provider import LlmProvider

logger = get_logger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ReportGenerationService:
    settings: Settings = field(default_factory=get_settings)
    llm_provider: LlmProvider = field(default_factory=LlmProvider)

    def load_inputs(self) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        products_df = pd.read_csv(self.settings.products_path).fillna("")
        reviews_df = pd.read_csv(self.settings.reviews_path).fillna("")
        if self.settings.price_history_path.exists():
            price_df = pd.read_csv(self.settings.price_history_path).fillna("")
        else:
            price_df = pd.DataFrame(columns=["product_id", "date", "price", "tag"])
        return products_df, reviews_df, price_df

    def build_runtime(self) -> tuple[SentimentInfer, SentenceEmbedder]:
        sentiment_path = self.settings.model_dir if self.settings.model_dir.exists() else "hfl/chinese-roberta-wwm-ext"
        inferencer = SentimentInfer(sentiment_path)
        embedder = SentenceEmbedder("BAAI/bge-small-zh-v1.5")
        return inferencer, embedder

    def _index_records(self, df: pd.DataFrame, key: str) -> Dict[str, List[Dict[str, Any]]]:
        result: Dict[str, List[Dict[str, Any]]] = {}
        for record in df.to_dict("records"):
            group_key = str(record.get(key, ""))
            result.setdefault(group_key, []).append(record)
        return result

    def generate_report(self, output_path: Path | None = None) -> Dict[str, Any]:
        products_df, reviews_df, price_df = self.load_inputs()
        inferencer, embedder = self.build_runtime()

        pid2reviews = self._index_records(reviews_df, "product_id")
        pid2prices = self._index_records(price_df, "product_id")
        items = []

        for _, product in products_df.iterrows():
            pid = str(product["product_id"])
            cat = str(product.get("cat", ""))
            promo_text = str(product.get("promo_text", ""))
            rev_list = pid2reviews.get(pid, [])
            price_list = pid2prices.get(pid, [])

            texts_to_infer = [r.get("text", "") for r in rev_list if "neg_prob" not in r]
            if texts_to_infer:
                probs = inferencer.predict_neg_prob(texts_to_infer, batch_size=32)
                idx = 0
                for review in rev_list:
                    if "neg_prob" not in review:
                        review["neg_prob"] = float(probs[idx])
                        idx += 1

            rc = consistency_risk_semantic(
                promo_text=promo_text,
                reviews=rev_list,
                embedder=embedder,
                neg_prob_key="neg_prob",
                topk_evidence=6,
                topk_per_promo=6,
                sim_threshold=self.settings.default_consistency_threshold,
                max_review_sentences=800,
                store_candidates=30,
            )
            rs = spam_risk(reviews=rev_list, neg_prob_key="neg_prob", topk_evidence=8)
            rp = price_risk(price_series=price_list, topk_evidence=3)
            fused = fuse_risk(
                consistency=rc,
                spam=rs,
                price=rp,
                meta_info={"cat": cat, "n_reviews": len(rev_list)},
            )

            llm_insight = ""
            if self.llm_provider.enabled and fused["total_score"] >= 0.4:
                llm_insight = self.llm_provider.generate_summary(
                    product_text=promo_text,
                    evidence_list=rc.get("semantic_evidence", []) or rp.get("evidence", []) or rs.get("template_clusters", []),
                    risk_level=fused["level"],
                )

            items.append(
                {
                    "product_id": pid,
                    "cat": cat,
                    "promo_text": promo_text,
                    "risk": {
                        "total_score": fused["total_score"],
                        "level": fused["level"],
                        "level_code": fused["level_code"],
                        "confidence": fused["confidence"],
                        "strategy": fused["strategy"],
                        "llm_insight": llm_insight,
                        "modules": {"consistency": rc, "spam": rs, "price": rp},
                    },
                }
            )

        report = {
            "meta": {
                "generated_at": _utc_now_iso(),
                "git_commit": "unknown",
                "data_stats": {"products": len(products_df), "reviews": len(reviews_df)},
            },
            "items": items,
        }

        final_output = output_path or self.settings.report_path
        final_output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("Risk report written to %s", final_output)
        return report
