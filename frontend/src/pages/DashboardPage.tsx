import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { getConsistencyPreview, getProductDetail, getProducts, getSummary } from "../api/client";
import type { ProductSummary, RiskLevel } from "../api/types";
import { InsightPanel } from "../components/InsightPanel";
import { LazyChart } from "../components/LazyChart";
import { MetricCard } from "../components/MetricCard";
import { ProductTable } from "../components/ProductTable";
import { RiskBadge } from "../components/RiskBadge";

type TabKey = "overview" | "consistency" | "spam" | "price" | "raw";

const TAB_ITEMS: Array<{ key: TabKey; label: string }> = [
  { key: "overview", label: "总览" },
  { key: "consistency", label: "宣传一致性" },
  { key: "spam", label: "水军 / 异常评论" },
  { key: "price", label: "价格风险" },
  { key: "raw", label: "原始输出" }
];

const RISK_LEVEL_OPTIONS: Array<{ value: RiskLevel; label: string }> = [
  { value: "critical", label: "熔断" },
  { value: "high", label: "高风险" },
  { value: "middle", label: "中风险" },
  { value: "low", label: "低风险" },
  { value: "safe", label: "安全" }
];

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
}

function asList(value: unknown): Array<Record<string, unknown>> {
  return Array.isArray(value) ? value.map((item) => asRecord(item)) : [];
}

function scoreText(score: unknown) {
  const numeric = Number(score ?? 0);
  return Number.isFinite(numeric) ? numeric.toFixed(3) : "0.000";
}

function renderEvidenceList(items: Array<Record<string, unknown>>, emptyText: string) {
  if (!items.length) {
    return <div className="empty-tip">{emptyText}</div>;
  }

  return (
    <div className="evidence-list">
      {items.map((item, index) => (
        <article className="evidence-card" key={`${String(item.review_id ?? item.template_key ?? index)}-${index}`}>
          <div className="evidence-meta">
            <span>{String(item.review_id ?? item.template_key ?? `evidence-${index + 1}`)}</span>
            {"neg_prob" in item ? <span>负向概率 {Number(item.neg_prob ?? 0).toFixed(3)}</span> : null}
            {"similarity" in item ? <span>相似度 {Number(item.similarity ?? 0).toFixed(3)}</span> : null}
          </div>
          <p>{String(item.text ?? item.matched_review_sentence ?? item.review_text_full ?? item.canonical_text ?? item.type ?? "")}</p>
        </article>
      ))}
    </div>
  );
}

function renderKvGrid(items: Array<{ label: string; value: string }>) {
  return (
    <div className="kv-grid">
      {items.map((item) => (
        <div className="kv-card" key={item.label}>
          <span className="kv-label">{item.label}</span>
          <strong className="kv-value">{item.value}</strong>
        </div>
      ))}
    </div>
  );
}

export function DashboardPage() {
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("score");
  const [selectedLevels, setSelectedLevels] = useState<RiskLevel[]>(["critical", "high", "middle", "low", "safe"]);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [simThreshold, setSimThreshold] = useState(0.45);
  const [topn, setTopn] = useState(6);
  const [activeTab, setActiveTab] = useState<TabKey>("overview");

  const summaryQuery = useQuery({
    queryKey: ["summary"],
    queryFn: getSummary
  });

  const productsQuery = useQuery({
    queryKey: ["products", category, selectedLevels, search, sortBy],
    queryFn: () =>
      getProducts({
        category: category || undefined,
        risk_levels: selectedLevels,
        search: search || undefined,
        sort_by: sortBy,
        page_size: 200
      })
  });

  const filteredItems = productsQuery.data?.items ?? [];

  useEffect(() => {
    if (!filteredItems.length) {
      setSelectedProductId("");
      return;
    }
    if (!selectedProductId || !filteredItems.some((item) => item.product_id === selectedProductId)) {
      setSelectedProductId(filteredItems[0].product_id);
    }
  }, [filteredItems, selectedProductId]);

  const detailQuery = useQuery({
    queryKey: ["dashboard-product-detail", selectedProductId],
    queryFn: () => getProductDetail(selectedProductId),
    enabled: Boolean(selectedProductId)
  });

  const previewQuery = useQuery({
    queryKey: ["dashboard-consistency-preview", selectedProductId, simThreshold, topn],
    queryFn: () => getConsistencyPreview(selectedProductId, simThreshold, topn),
    enabled: Boolean(selectedProductId)
  });

  const summaryChartOption = useMemo(() => {
    const distribution = summaryQuery.data?.risk_distribution;
    return {
      tooltip: { trigger: "item" },
      color: ["#ef4444", "#f97316", "#facc15", "#22c55e", "#38bdf8"],
      series: [
        {
          type: "pie",
          radius: ["44%", "72%"],
          label: { color: "#d9f4ff" },
          data: [
            { name: "熔断", value: distribution?.critical ?? 0 },
            { name: "高风险", value: distribution?.high ?? 0 },
            { name: "中风险", value: distribution?.middle ?? 0 },
            { name: "低风险", value: distribution?.low ?? 0 },
            { name: "安全", value: distribution?.safe ?? 0 }
          ]
        }
      ]
    };
  }, [summaryQuery.data?.risk_distribution]);

  const priceChartOption = useMemo(() => {
    const priceHistory = detailQuery.data?.price_history ?? [];
    return {
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: priceHistory.map((item) => String(item.date ?? "")),
        axisLabel: { color: "#cbd5e1" }
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#cbd5e1" }
      },
      series: [
        {
          type: "line",
          smooth: true,
          lineStyle: { width: 3, color: "#22c55e" },
          areaStyle: { color: "rgba(34, 197, 94, 0.12)" },
          data: priceHistory.map((item) => Number(item.price ?? 0))
        }
      ]
    };
  }, [detailQuery.data?.price_history]);

  const topHighRiskItems = useMemo(
    () => [...filteredItems].sort((left, right) => right.total_score - left.total_score).slice(0, 8),
    [filteredItems]
  );

  const selectedProduct = filteredItems.find((item) => item.product_id === selectedProductId);
  const detail = detailQuery.data;
  const preview = previewQuery.data;

  const modules = asRecord(detail?.risk.modules);
  const consistencyModule = asRecord(modules.consistency);
  const spamModule = asRecord(modules.spam);
  const priceModule = asRecord(modules.price);

  const summary = summaryQuery.data;
  const isLoading = summaryQuery.isLoading || productsQuery.isLoading || (selectedProductId && (detailQuery.isLoading || previewQuery.isLoading));
  const isError = summaryQuery.isError || productsQuery.isError || detailQuery.isError || previewQuery.isError;

  function toggleRiskLevel(level: RiskLevel) {
    setSelectedLevels((current) =>
      current.includes(level) ? current.filter((item) => item !== level) : [...current, level]
    );
  }

  function stepProduct(direction: -1 | 1) {
    if (!filteredItems.length || !selectedProductId) {
      return;
    }
    const index = filteredItems.findIndex((item) => item.product_id === selectedProductId);
    if (index < 0) {
      return;
    }
    const nextIndex = Math.min(filteredItems.length - 1, Math.max(0, index + direction));
    setSelectedProductId(filteredItems[nextIndex].product_id);
  }

  if (isLoading) {
    return <div className="loading-state">正在加载智能消费风控天眼...</div>;
  }

  if (isError || !summary || !detail || !preview || !selectedProduct) {
    return (
      <div className="error-panel">
        {(summaryQuery.error as Error | undefined)?.message ??
          (productsQuery.error as Error | undefined)?.message ??
          (detailQuery.error as Error | undefined)?.message ??
          (previewQuery.error as Error | undefined)?.message ??
          "页面加载失败"}
      </div>
    );
  }

  const highCount = summary.risk_distribution.high + summary.risk_distribution.critical;
  const middleCount = summary.risk_distribution.middle;
  const lowCount = summary.risk_distribution.low + summary.risk_distribution.safe;
  const spamStats = asRecord(spamModule.stats);
  const spamClusters = asList(spamModule.template_clusters);
  const spamDupes = asList(spamModule.duplicate_examples);
  const spamShorts = asList(spamModule.short_examples);
  const spamExtreme = asList(spamModule.extreme_examples);
  const priceEvidence = asList(priceModule.evidence);
  const semanticEvidence = asList(preview.semantic_evidence);
  const dynamicTotal = 0.5 * Number(preview.consistency_score ?? 0) + 0.25 * Number(detail.module_breakdown.spam.score ?? 0) + 0.25 * Number(detail.module_breakdown.price.score ?? 0);

  const consistencyClaims = Array.isArray(consistencyModule.claim_hits)
    ? consistencyModule.claim_hits.map((item) => String(item))
    : [];
  const promoSentences = Array.isArray(consistencyModule.promo_sentences)
    ? consistencyModule.promo_sentences.map((item) => String(item))
    : [];
  const consistencyCandidates = asList(consistencyModule.semantic_candidates).slice(0, topn);

  return (
    <div className="streamlit-shell">
      <aside className="control-sidebar">
        <div className="sidebar-heading">
          <h2>智能消费风控天眼控制台</h2>
          <p>筛选、动态参数、快捷入口、当前商品切换</p>
        </div>

        <section className="sidebar-card">
          <h3>筛选与搜索</h3>
          <label>
            类目
            <input value={category} onChange={(event) => setCategory(event.target.value)} placeholder="输入类目关键字" />
          </label>
          <label>
            搜索
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="商品 ID / 宣传文案" />
          </label>
          <div className="choice-group">
            <span>风险等级</span>
            <div className="chip-group">
              {RISK_LEVEL_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  className={selectedLevels.includes(option.value) ? "chip active" : "chip"}
                  type="button"
                  onClick={() => toggleRiskLevel(option.value)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="sidebar-card">
          <h3>一致性动态参数</h3>
          <label>
            语义相似度阈值 {simThreshold.toFixed(2)}
            <input
              type="range"
              min="0.1"
              max="0.95"
              step="0.01"
              value={simThreshold}
              onChange={(event) => setSimThreshold(Number(event.target.value))}
            />
          </label>
          <label>
            证据展示条数 {topn}
            <input
              type="range"
              min="1"
              max="20"
              step="1"
              value={topn}
              onChange={(event) => setTopn(Number(event.target.value))}
            />
          </label>
          <p className="sidebar-note">只影响展示和动态一致性预览，不改写离线 risk_report.json。</p>
        </section>

        <section className="sidebar-card">
          <h3>排序与列表</h3>
          <label>
            排序方式
            <select value={sortBy} onChange={(event) => setSortBy(event.target.value)}>
              <option value="score">综合风险分（高到低）</option>
              <option value="reviews">评论数（多到少）</option>
              <option value="product_id">商品 ID（字典序）</option>
            </select>
          </label>
          <div className="sidebar-stats">
            <span>筛选后商品：{filteredItems.length}</span>
            <span>
              高 / 中 / 低：{highCount} / {middleCount} / {lowCount}
            </span>
          </div>
        </section>

        <section className="sidebar-card">
          <h3>当前商品</h3>
          <label>
            商品选择
            <select value={selectedProductId} onChange={(event) => setSelectedProductId(event.target.value)}>
              {filteredItems.map((item) => (
                <option key={item.product_id} value={item.product_id}>
                  [{item.risk_level_label}] {item.product_id} · {item.cat || "-"} · {item.total_score.toFixed(3)}
                </option>
              ))}
            </select>
          </label>
          <div className="nav-pair">
            <button type="button" onClick={() => stepProduct(-1)}>
              上一个
            </button>
            <button type="button" onClick={() => stepProduct(1)}>
              下一个
            </button>
          </div>
        </section>

        <section className="sidebar-card">
          <h3>快捷入口（Top 8 高风险）</h3>
          <div className="quick-entry-list">
            {topHighRiskItems.map((item) => (
              <button key={item.product_id} type="button" className="quick-entry" onClick={() => setSelectedProductId(item.product_id)}>
                <span>{item.product_id}</span>
                <strong>{item.total_score.toFixed(2)}</strong>
              </button>
            ))}
          </div>
        </section>

        <section className="sidebar-card">
          <h3>运行提示</h3>
          <p className="sidebar-note">训练入口：python run.py</p>
          <p className="sidebar-note">报告生成：python scripts/run_risk_report.py</p>
          <p className="sidebar-note">后端：uvicorn backend.app.main:app --reload</p>
          <p className="sidebar-note">前端：cd frontend && npm run dev</p>
        </section>
      </aside>

      <section className="workbench-area">
        <section className="hero-panel">
          <div>
            <p className="eyebrow">风险驾驶舱</p>
            <h2>智能消费风控天眼 · 交互式页面</h2>
            <p className="hero-copy">宣传一致性 · 水军异常评论 · 动态价格风险 · 证据链可追溯</p>
          </div>
          <div className="hero-meta">
            <span>报告生成时间：{summary.generated_at ?? "-"}</span>
            <span>文件更新时间：{summary.report_updated_at ?? "-"}</span>
          </div>
        </section>

        <section className="metrics-grid metrics-grid-wide">
          <MetricCard title="商品总数" value={summary.total_products} />
          <MetricCard title="高风险" value={highCount} />
          <MetricCard title="中风险" value={middleCount} />
          <MetricCard title="低风险" value={lowCount} />
          <MetricCard title="平均风险分" value={summary.average_risk_score.toFixed(3)} />
        </section>

        {detail.risk.llm_insight ? (
          <section className="llm-banner">
            <div>
              <p className="eyebrow">AI 风控研判</p>
              <h3>离线智能摘要</h3>
            </div>
            <p>{detail.risk.llm_insight}</p>
          </section>
        ) : null}

        <section className="headline-grid">
          <div className="panel">
            <div className="panel-title-row">
              <h2>当前商品</h2>
              <RiskBadge level={selectedProduct.risk_level} score={selectedProduct.total_score} />
            </div>
            <div className="product-hero">
              <div>
                <div className="panel-caption">商品 ID</div>
                <div className="product-title">{selectedProduct.product_id}</div>
                <div className="panel-caption">类目：{selectedProduct.cat || "-"}</div>
              </div>
              <div className="product-meta">
                <span>评论数：{selectedProduct.review_count}</span>
                <span>置信度：{selectedProduct.confidence.toFixed(2)}</span>
              </div>
            </div>
            <div className="promo-block">
              <div className="panel-caption">宣传文案</div>
              <p>{selectedProduct.promo_text || "暂无宣传文案"}</p>
            </div>
          </div>

          <div className="panel">
            <div className="panel-title-row">
              <h2>模块分解</h2>
              <span className="panel-caption">离线报告输出</span>
            </div>
            <div className="module-stack">
              <div className="module-row">
                <span>宣传一致性</span>
                <strong>{scoreText(detail.module_breakdown.consistency.score)}</strong>
              </div>
              <div className="module-bar">
                <span style={{ width: `${Number(detail.module_breakdown.consistency.score) * 100}%` }} />
              </div>
              <div className="module-row">
                <span>水军 / 异常评论</span>
                <strong>{scoreText(detail.module_breakdown.spam.score)}</strong>
              </div>
              <div className="module-bar">
                <span style={{ width: `${Number(detail.module_breakdown.spam.score) * 100}%` }} />
              </div>
              <div className="module-row">
                <span>价格风险</span>
                <strong>{scoreText(detail.module_breakdown.price.score)}</strong>
              </div>
              <div className="module-bar">
                <span style={{ width: `${Number(detail.module_breakdown.price.score) * 100}%` }} />
              </div>
            </div>
          </div>
        </section>

        <section className="tab-strip">
          {TAB_ITEMS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              className={activeTab === tab.key ? "tab-chip active" : "tab-chip"}
              onClick={() => setActiveTab(tab.key)}
            >
              {tab.label}
            </button>
          ))}
        </section>

        {activeTab === "overview" ? (
          <section className="tab-grid">
            <div className="panel">
              <div className="panel-title-row">
                <h2>当前商品风险摘要</h2>
                <span className="panel-caption">离线融合结果、动态一致性和模块拆解放在同一屏里</span>
              </div>
              <div className="metrics-grid">
                <MetricCard title="综合风险（离线）" value={selectedProduct.total_score.toFixed(3)} />
                <MetricCard title="一致性（动态）" value={preview.consistency_score.toFixed(3)} />
                <MetricCard title="综合风险（动态）" value={dynamicTotal.toFixed(3)} />
                <MetricCard title="语义信号" value={preview.semantic_signal.toFixed(3)} />
                <MetricCard title="证据条数" value={preview.candidates_kept} />
              </div>
              <div className="overview-note">
                当前商品使用策略：{detail.risk.strategy || "default"}，原始风险等级：{detail.risk.risk_level_label}
              </div>
              <div className="subsection-block">
                <h3>风险画像</h3>
                <div className="module-stack">
                  <div className="module-row">
                    <span>宣传一致性</span>
                    <strong>{scoreText(detail.module_breakdown.consistency.score)}</strong>
                  </div>
                  <div className="module-bar">
                    <span style={{ width: `${Number(detail.module_breakdown.consistency.score) * 100}%` }} />
                  </div>
                  <div className="module-row">
                    <span>水军 / 异常评论</span>
                    <strong>{scoreText(detail.module_breakdown.spam.score)}</strong>
                  </div>
                  <div className="module-bar">
                    <span style={{ width: `${Number(detail.module_breakdown.spam.score) * 100}%` }} />
                  </div>
                  <div className="module-row">
                    <span>价格风险</span>
                    <strong>{scoreText(detail.module_breakdown.price.score)}</strong>
                  </div>
                  <div className="module-bar">
                    <span style={{ width: `${Number(detail.module_breakdown.price.score) * 100}%` }} />
                  </div>
                </div>
              </div>
            </div>

            <div className="panel">
              <div className="panel-title-row">
                <h2>全局与筛选范围概览</h2>
                <span className="panel-caption">保留原页面“当前商品 + 全局概览”并排阅读的方式</span>
              </div>
              <LazyChart option={summaryChartOption} />
              {renderKvGrid([
                { label: "筛选后商品数", value: String(filteredItems.length) },
                { label: "高风险商品", value: String(highCount) },
                { label: "中风险商品", value: String(middleCount) },
                { label: "低风险商品", value: String(lowCount) }
              ])}
            </div>
          </section>
        ) : null}

        {activeTab === "consistency" ? (
          <section className="tab-grid">
            <div className="panel">
              <div className="panel-title-row">
                <h2>宣传一致性分析</h2>
                <span className="panel-caption">
                  相似度阈值 ≥ {simThreshold.toFixed(2)} · topn = {topn} · 与旧版动态重算逻辑对齐
                </span>
              </div>
              {renderKvGrid([
                { label: "一致性得分", value: preview.consistency_score.toFixed(3) },
                { label: "语义分数", value: preview.semantic_score.toFixed(3) },
                { label: "语义信号", value: preview.semantic_signal.toFixed(3) },
                { label: "保留证据", value: String(preview.candidates_kept) },
                { label: "负向比例", value: scoreText(consistencyModule.neg_ratio) },
                { label: "不良词比例", value: scoreText(consistencyModule.adverse_ratio) }
              ])}
              <div className="subsection-block">
                <h3>宣传句与强主张</h3>
                {promoSentences.length ? (
                  <div className="sentence-list">
                    {promoSentences.map((sentence) => (
                      <div className="sentence-chip" key={sentence}>
                        {sentence}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="empty-tip">没有可用的宣传句。</div>
                )}
                <div className="sentence-list sentence-list-inline">
                  {consistencyClaims.length ? (
                    consistencyClaims.map((claim) => (
                      <div className="sentence-chip emphasis" key={claim}>
                        {claim}
                      </div>
                    ))
                  ) : (
                    <div className="empty-tip">当前宣传文案未命中强主张关键词。</div>
                  )}
                </div>
              </div>
              <div className="subsection-block">
                <h3>权重配置</h3>
                <pre className="json-block compact-json">{JSON.stringify(preview.weights, null, 2)}</pre>
              </div>
            </div>
            <div className="panel">
              <div className="panel-title-row">
                <h2>一致性证据</h2>
                <span className="panel-caption">宣传语句、评论语句、相似度、负向概率</span>
              </div>
              {renderEvidenceList(semanticEvidence.length ? semanticEvidence : consistencyCandidates, "当前阈值下没有命中一致性证据。")}
            </div>
          </section>
        ) : null}

        {activeTab === "spam" ? (
          <section className="tab-grid">
            <div className="panel">
              <div className="panel-title-row">
                <h2>水军 / 异常评论分析</h2>
                <span className="panel-caption">重复评论、模板化聚类、极短评论、极端情绪四类信号</span>
              </div>
              {renderKvGrid([
                { label: "评论总数", value: String(spamStats.n_reviews ?? 0) },
                { label: "重复比例", value: scoreText(spamStats.dup_ratio) },
                { label: "聚类比例", value: scoreText(spamStats.cluster_ratio) },
                { label: "极短比例", value: scoreText(spamStats.short_ratio) },
                { label: "极端比例", value: scoreText(spamStats.extreme_ratio) }
              ])}
              <div className="subsection-block">
                <h3>模板簇摘要</h3>
                {spamClusters.length ? (
                  <div className="cluster-list">
                    {spamClusters.slice(0, 6).map((cluster, index) => (
                      <article className="cluster-card" key={`${String(cluster.template_key ?? index)}-${index}`}>
                        <div className="evidence-meta">
                          <span>模板键 {String(cluster.template_key ?? `cluster-${index + 1}`)}</span>
                          <span>数量 {String(cluster.count ?? 0)}</span>
                          <span>占比 {Number(cluster.ratio ?? 0).toFixed(3)}</span>
                        </div>
                        <p>{String(cluster.canonical_text ?? "")}</p>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="empty-tip">当前商品没有明显模板簇。</div>
                )}
              </div>
            </div>
            <div className="panel">
              <div className="panel-title-row">
                <h2>异常样本列表</h2>
                <span className="panel-caption">模板簇、重复样本、极短样本、极端样本汇总展示</span>
              </div>
              {renderEvidenceList(
                [...spamClusters, ...spamDupes, ...spamShorts.slice(0, 3), ...spamExtreme.slice(0, 3)],
                "当前商品未发现明显的评论生态异常。"
              )}
            </div>
          </section>
        ) : null}

        {activeTab === "price" ? (
          <section className="tab-grid">
            <div className="panel">
              <div className="panel-title-row">
                <h2>价格风险分析</h2>
                <span className="panel-caption">价格走势 + 风险证据保持同屏阅读</span>
              </div>
              {renderKvGrid([
                { label: "价格风险得分", value: scoreText(detail.module_breakdown.price.score) },
                { label: "证据条数", value: String(priceEvidence.length) }
              ])}
              <LazyChart option={priceChartOption} />
            </div>
            <div className="panel">
              <div className="panel-title-row">
                <h2>价格证据</h2>
                <span className="panel-caption">虚假折扣 / 异常高价等信号说明</span>
              </div>
              {renderEvidenceList(priceEvidence, "当前商品未发现明显价格异常。")}
            </div>
          </section>
        ) : null}

        {activeTab === "raw" ? (
          <section className="tab-grid raw-grid">
            <div className="panel">
              <div className="panel-title-row">
                <h2>原始报告</h2>
                <span className="panel-caption">完整保留 risk_report 输出与模块原始字段</span>
              </div>
              <pre className="json-block">{JSON.stringify(detail.raw_report_item, null, 2)}</pre>
            </div>
            <InsightPanel productId={selectedProductId} insight={detail.risk.llm_insight} />
          </section>
        ) : null}

        {activeTab !== "raw" ? <InsightPanel productId={selectedProductId} insight={detail.risk.llm_insight} /> : null}

        <ProductTable items={filteredItems} />
      </section>
    </div>
  );
}
