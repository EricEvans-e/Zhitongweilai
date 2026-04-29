import { Suspense } from "react";
import { Link, Outlet, useLocation } from "react-router-dom";

export function Layout() {
  const location = useLocation();
  const isHome = location.pathname === "/";
  const isDashboard = location.pathname.startsWith("/dashboard");
  const isReportCenter = location.pathname.startsWith("/report-center");

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">ZhiFuture</p>
          <h1>智能消费风控天眼</h1>
          <p className="topbar-subtitle">宣传一致性 · 水军异常评论 · 动态价格风险 · 证据链可追溯</p>
        </div>
        <nav className="nav-links">
          <Link className={isHome ? "active" : ""} to="/">
            首页
          </Link>
          <Link className={isDashboard ? "active" : ""} to="/dashboard">
            风控驾驶舱
          </Link>
          <Link className={isReportCenter ? "active" : ""} to="/report-center">
            报告中心
          </Link>
        </nav>
      </header>
      <main className="main-content">
        <Suspense fallback={<div className="loading-state">页面加载中...</div>}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  );
}
