from __future__ import annotations

from typing import List

from backend.app.core.logging import get_logger
from backend.app.core.settings import Settings, get_settings

logger = get_logger(__name__)

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - optional dependency
    OpenAI = None


class LlmProvider:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    @property
    def enabled(self) -> bool:
        return bool(self.settings.llm_enabled and self.settings.llm_api_key and OpenAI is not None)

    def _build_client(self):
        kwargs = {"api_key": self.settings.llm_api_key, "timeout": self.settings.llm_timeout_seconds}
        if self.settings.llm_base_url:
            kwargs["base_url"] = self.settings.llm_base_url
        return OpenAI(**kwargs)

    def generate_summary(self, product_text: str, evidence_list: List[dict], risk_level: str) -> str:
        if not self.enabled:
            return ""

        evidence_text = []
        for idx, item in enumerate(evidence_list[:5], start=1):
            text = str(item.get("text") or item.get("matched_review_sentence") or "")[:180]
            similarity = float(item.get("similarity", 0.0))
            evidence_text.append(f"{idx}. 相似度 {similarity:.2f}: {text}")

        system_prompt = (
            "你是严谨的电商风控分析员。基于商品宣传、评论证据和风险等级，"
            "输出一段客观、简洁、可执行的风险摘要，不超过200字。"
        )
        user_prompt = (
            f"商品宣传：{product_text[:300]}\n"
            f"系统风险等级：{risk_level}\n"
            f"证据：\n" + "\n".join(evidence_text or ["暂无明显证据"]) + "\n"
            "要求：直接指出最核心的风险点；证据不足时明确说明未发现明显异常。"
        )

        try:
            client = self._build_client()
            response = client.chat.completions.create(
                model=self.settings.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=220,
            )
            content = response.choices[0].message.content if response.choices else ""
            return (content or "").strip()
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("LLM summary generation failed: %s", exc)
            return ""

    def answer_question(self, question: str, context: str, history: list[dict] | None = None) -> str:
        if not self.enabled:
            return "LLM 功能未启用或未正确配置。"

        messages = [{"role": "system", "content": "你是电商风控分析助手，只能基于给定上下文回答。"}]
        for message in history or []:
            role = str(message.get("role", "")).strip()
            content = str(message.get("content", "")).strip()
            if role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content[:1000]})
        messages.append({"role": "user", "content": f"上下文：\n{context}\n\n问题：{question}"})

        try:
            client = self._build_client()
            response = client.chat.completions.create(
                model=self.settings.llm_model,
                messages=messages,
                temperature=0.1,
                max_tokens=320,
            )
            content = response.choices[0].message.content if response.choices else ""
            return (content or "").strip() or "未获得有效回答。"
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("LLM QA failed: %s", exc)
            return "LLM 调用失败。"
