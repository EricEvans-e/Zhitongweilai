import { ReactNode } from "react";

export function MetricCard({ title, value, note }: { title: string; value: ReactNode; note?: string }) {
  return (
    <div className="metric-card">
      <div className="metric-title">{title}</div>
      <div className="metric-value">{value}</div>
      {note ? <div className="metric-note">{note}</div> : null}
    </div>
  );
}
