import type { RiskLevel } from "../api/types";

const LABELS: Record<RiskLevel, string> = {
  critical: "熔断",
  high: "高风险",
  middle: "中风险",
  low: "低风险",
  safe: "安全"
};

export function RiskBadge({ level, score }: { level: RiskLevel; score?: number }) {
  return (
    <span className={`risk-badge risk-${level}`}>
      {LABELS[level]}
      {typeof score === "number" ? ` ${score.toFixed(3)}` : ""}
    </span>
  );
}
