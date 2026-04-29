import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { getProducts, getSummary } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { ProductTable } from "../components/ProductTable";

export function ReportCenterPage() {
  const summaryQuery = useQuery({
    queryKey: ["report-center-summary"],
    queryFn: getSummary
  });

  const productsQuery = useQuery({
    queryKey: ["report-center-products"],
    queryFn: () =>
      getProducts({
        sort_by: "score",
        page_size: 200
      })
  });

  const topItems = useMemo(
    () => (productsQuery.data?.items ?? []).slice(0, 6),
    [productsQuery.data?.items]
  );

  if (summaryQuery.isLoading || productsQuery.isLoading) {
    return <div className="loading-state">正在加载报告中心...</div>;
  }

  if (summaryQuery.isError || productsQuery.isError || !summaryQuery.data || !productsQuery.data) {
    return (
      <div className="error-panel">
        {(summaryQuery.error as Error | undefined)?.message ??
          (productsQuery.error as Error | undefined)?.message ??
          "报告中心加载失败"}
      </div>
    );
  }

  const summary = summaryQuery.data;

  return (
    <div className="page-grid">
      <section className="hero-panel">
        <div>
          <p className="eyebrow">Report Center</p>
          <h2>风险报告中心</h2>
          <p className="hero-copy">适合先从全局清单入手，再进入单商品证据链分析。</p>
        </div>
      </section>

      <section className="metrics-grid">
        <MetricCard title="商品总数" value={summary.total_products} />
        <MetricCard title="评论总数" value={summary.total_reviews} />
        <MetricCard title="平均风险分" value={summary.average_risk_score.toFixed(3)} />
      </section>

      <section className="panel">
        <div className="panel-title-row">
          <h2>高风险快捷入口</h2>
          <span className="panel-caption">优先查看风险分最高的商品</span>
        </div>
        <div className="landing-grid">
          {topItems.map((item) => (
            <Link className="panel landing-card compact-card" key={item.product_id} to={`/products/${item.product_id}`}>
              <strong>{item.product_id}</strong>
              <span>{item.cat || "-"}</span>
              <span>综合分 {item.total_score.toFixed(3)}</span>
            </Link>
          ))}
        </div>
      </section>

      <ProductTable items={productsQuery.data.items} />
    </div>
  );
}
