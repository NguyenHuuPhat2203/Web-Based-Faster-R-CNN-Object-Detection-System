import type { ReactNode } from "react";

interface MetricCardProps {
  icon: ReactNode;
  tone: "green" | "cyan" | "amber";
  value: ReactNode;
  label: string;
  /** Small line under the label; omitted when empty. */
  sub?: ReactNode;
  smallValue?: boolean;
}

export function MetricCard({ icon, tone, value, label, sub, smallValue }: MetricCardProps) {
  return (
    <div className="metric-card">
      <div className={`metric-card-icon ${tone}`}>{icon}</div>
      <div className="metric-card-body">
        <div className={`metric-card-value${smallValue ? " sm" : ""}`}>{value}</div>
        <div className="metric-card-label">{label}</div>
        {sub && <div className="metric-card-label-sub">{sub}</div>}
      </div>
    </div>
  );
}
