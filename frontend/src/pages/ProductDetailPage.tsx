import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { getConsistencyPreview, getProductDetail } from "../api/client";
import { InsightPanel } from "../components/InsightPanel";
import { LazyChart } from "../components/LazyChart";
import { MetricCard } from "../components/MetricCard";
import { RiskBadge } from "../components/RiskBadge";

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
}

function asList(value: unknown): Array<Record<string, unknown>> {
  return Array.isArray(value) ? value.map((item) => asRecord(item)) : [];
}

export function ProductDetailPage() {
  const { productId = "" } = useParams();
  const [threshold, setThreshold] = useState(0.45);
  const [topn, setTopn] = useState(6);

  const detailQuery = useQuery({
    queryKey: ["product-detail", productId],
    queryFn: () => getProductDetail(productId),
    enabled: Boolean(productId)
  });

  const previewQuery = useQuery({
    queryKey: ["consistency-preview", productId, threshold, topn],
    queryFn: () => getConsistencyPreview(productId, threshold, topn),
    enabled: Boolean(productId)
  });

  const chartOption = useMemo(() => {
    const prices = detailQuery.data?.price_history ?? [];
    return {
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: prices.map((item) => String(item.date ?? "")), axisLabel: { color: "#c6ebff" } },
      yAxis: { type: "value", axisLabel: { color: "#c6ebff" } },
      series: [
        {
          type: "line",
          smooth: true,
          lineStyle: { width: 3, color: "#22c55e" },
          areaStyle: { color: "rgba(34,197,94,0.12)" },
          data: prices.map((item) => Number(item.price ?? 0))
        }
      ]
    };
  }, [detailQuery.data?.price_history]);

  if (detailQuery.isLoading || previewQuery.isLoading) {
    return <div className="loading-state">正在加载商品详情...</div>;
  }

  if (detailQuery.isError || previewQuery.isError || !detailQuery.data || !previewQuery.data) {
    return (
      <div className="error-panel">
        {(detailQuery.error as Error | undefined)?.message ??
          (previewQuery.error as Error | undefined)?.message ??
          "商品详情加载失败"}
      </div>
    );
  }

  const detail = detailQuery.data;
  const preview = previewQuery.data;
  const modules = asRecord(detail.risk.modules);
  const spamModule = asRecord(modules.spam);
  const priceModule = asRecord(modules.price);

  return (
    <div className="detail-layout">
      <div className="detail-header panel">
        <div>
          <Link className="back-link" to="/">
            返回首页
          </Link>
          <span className="detail-sep">/</span>
          <Link className="back-link" to="/dashboard">
            返回驾驶舱
          </Link>
          <h2>{detail.product.product_id}</h2>
          <p className="hero-copy">{detail.product.promo_text || "暂无宣传文案"}</p>
        </div>
        <RiskBadge level={detail.product.risk_level} score={detail.product.total_score} />
      </div>

      <section className="metrics-grid">
        <MetricCard title="类目" value={detail.product.cat || "-"} />
        <MetricCard title="评论数" value={detail.product.review_count} />
        <MetricCard title="置信度" value={detail.product.confidence.toFixed(2)} />
        <MetricCard title="融合策略" value={detail.risk.strategy || "default"} />
      </section>

      <section className="detail-main">
        <div className="left-column">
          <div className="panel">
            <div className="panel-title-row">
              <h2>模块分解</h2>
              <span className="panel-caption">与原项目风控模块一致</span>
            </div>
            <div className="module-grid">
              <MetricCard title="宣传一致性" value={detail.module_breakdown.consistency.score.toFixed(3)} />
              <MetricCard title="水军 / 异常评论" value={detail.module_breakdown.spam.score.toFixed(3)} />
              <MetricCard title="价格风险" value={detail.module_breakdown.price.score.toFixed(3)} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-title-row">
              <h2>动态一致性分析</h2>
              <span className="panel-caption">后端统一计算，避免前端和离线报告漂移</span>
            </div>
            <div className="slider-grid">
              <label>
                相似度阈值 {threshold.toFixed(2)}
                <input
                  type="range"
                  min="0.1"
                  max="0.95"
                  step="0.01"
                  value={threshold}
                  onChange={(event) => setThreshold(Number(event.target.value))}
                />
              </label>
              <label>
                证据条数 {topn}
                <input
                  type="range"
                  min="1"
                  max="20"
                  step="1"
                  value={topn}
                  onChange={(event) => setTopn(Number(event.target.value))}
                />
              </label>
            </div>
            <div className="metric-inline">
              <MetricCard title="一致性得分" value={preview.consistency_score.toFixed(3)} />
              <MetricCard title="语义信号" value={preview.semantic_signal.toFixed(3)} />
              <MetricCard title="保留证据" value={preview.candidates_kept} />
            </div>
            <pre className="json-block">{JSON.stringify(preview.semantic_evidence, null, 2)}</pre>
          </div>

          <div className="panel">
            <div className="panel-title-row">
              <h2>价格证据</h2>
              <span className="panel-caption">价格走势与风险信号</span>
            </div>
            <LazyChart option={chartOption} />
            <pre className="json-block">{JSON.stringify(asList(priceModule.evidence), null, 2)}</pre>
          </div>

          <div className="panel">
            <div className="panel-title-row">
              <h2>评论样本</h2>
              <span className="panel-caption">保持原项目“证据可回看”的使用方式</span>
            </div>
            <div className="sample-list">
              {detail.review_samples.map((sample) => (
                <article className="sample-card" key={String(sample.review_id ?? Math.random())}>
                  <div className="sample-meta">评论 ID: {String(sample.review_id ?? "-")}</div>
                  <p>{String(sample.text ?? "")}</p>
                </article>
              ))}
            </div>
          </div>
        </div>

        <div className="right-column">
          <InsightPanel productId={productId} insight={detail.risk.llm_insight} />
          <div className="panel">
            <div className="panel-title-row">
              <h2>异常评论统计</h2>
              <span className="panel-caption">模板化、重复、极短、极端情绪</span>
            </div>
            <pre className="json-block">{JSON.stringify(asRecord(spamModule.stats), null, 2)}</pre>
          </div>
          <div className="panel">
            <div className="panel-title-row">
              <h2>原始报告</h2>
              <span className="panel-caption">完整保留 risk_report 输出</span>
            </div>
            <pre className="json-block">{JSON.stringify(detail.raw_report_item, null, 2)}</pre>
          </div>
        </div>
      </section>
    </div>
  );
}
