import { Suspense, lazy } from "react";

const ReactECharts = lazy(() => import("echarts-for-react"));

export function LazyChart({ option, height = 320 }: { option: unknown; height?: number }) {
  return (
    <Suspense fallback={<div className="loading-state">图表加载中...</div>}>
      <ReactECharts option={option} style={{ height }} />
    </Suspense>
  );
}
