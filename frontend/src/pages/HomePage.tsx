import { Link } from "react-router-dom";

export function HomePage() {
  return (
    <div className="page-grid">
      <section className="hero-panel landing-hero">
        <div>
          <p className="eyebrow">Home</p>
          <h2>智能消费风控天眼</h2>
          <p className="hero-copy">
            保留原项目的风控逻辑、训练流程与报告语义，同时把展示层升级为更清晰的站点化结构。
          </p>
        </div>
        <div className="hero-actions">
          <Link className="hero-link primary" to="/dashboard">
            进入风控驾驶舱
          </Link>
          <Link className="hero-link" to="/report-center">
            打开报告中心
          </Link>
        </div>
      </section>

      <section className="landing-grid">
        <article className="panel landing-card">
          <h3>风控驾驶舱</h3>
          <p>沿用原 Streamlit 的“控制台 + 当前商品 + 多标签分析”结构，适合快速研判。</p>
          <Link className="text-link" to="/dashboard">
            立即进入
          </Link>
        </article>
        <article className="panel landing-card">
          <h3>报告中心</h3>
          <p>查看筛选后的商品清单、风险分布与高风险入口，适合从全局视角做排查。</p>
          <Link className="text-link" to="/report-center">
            查看列表
          </Link>
        </article>
        <article className="panel landing-card">
          <h3>单商品详情</h3>
          <p>通过驾驶舱或报告中心进入详情页，查看动态一致性分析、价格证据和原始报告。</p>
          <Link className="text-link" to="/dashboard">
            从驾驶舱进入
          </Link>
        </article>
      </section>
    </div>
  );
}
