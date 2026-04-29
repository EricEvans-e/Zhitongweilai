import { FormEvent, useState } from "react";

import { askQuestion } from "../api/client";
import type { LlmAnswer } from "../api/types";

export function InsightPanel({ productId, insight }: { productId: string; insight: string }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<LlmAnswer | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) {
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await askQuestion(productId, question.trim());
      setAnswer(result);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "问答失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel accent-panel">
      <div className="panel-title-row">
        <h2>AI 智能风控研判</h2>
        <span className="panel-caption">保留原本的离线摘要能力，并支持继续追问</span>
      </div>
      <div className="insight-block">
        <h3>离线风险摘要</h3>
        <p>{insight || "当前报告未生成离线 AI 摘要。"}</p>
      </div>
      <form className="qa-form" onSubmit={handleSubmit}>
        <label htmlFor="qa-input">继续追问</label>
        <textarea
          id="qa-input"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="例如：这个商品最主要的风险点是什么？"
        />
        <button type="submit" disabled={loading}>
          {loading ? "分析中..." : "提交问题"}
        </button>
      </form>
      {error ? <p className="error-text">{error}</p> : null}
      {answer ? (
        <div className="insight-block">
          <h3>AI 回答</h3>
          <p>{answer.answer}</p>
          <span className="panel-caption">来源：{answer.source}</span>
        </div>
      ) : null}
    </section>
  );
}
