import { Activity, Brain, CheckCircle } from "lucide-react";
import type { DetectionSummary } from "../../lib/detections";
import { MetricCard } from "./MetricCard";

interface DetectionMetricsProps {
  summary: DetectionSummary;
  hasResults: boolean;
}

export function DetectionMetrics({ summary, hasResults }: DetectionMetricsProps) {
  const { visible, tumorCount, avgConfidence, topLabel } = summary;
  return (
    <>
      <MetricCard
        icon={<CheckCircle size={20} />}
        tone="green"
        value={hasResults ? visible.length : "—"}
        label="Detections Found"
        sub={
          tumorCount > 0 && (
            <>
              <CheckCircle size={10} />
              {tumorCount} tumor region{tumorCount === 1 ? "" : "s"}
            </>
          )
        }
      />
      <MetricCard
        icon={<Activity size={20} />}
        tone="cyan"
        value={avgConfidence ? `${avgConfidence}%` : "—"}
        label="Avg Confidence"
        sub={
          topLabel && (
            <>
              <Brain size={10} />
              Primary: {topLabel}
            </>
          )
        }
      />
      {topLabel && (
        <MetricCard
          icon={<Brain size={20} />}
          tone="amber"
          value={topLabel}
          label="Primary Classification"
          smallValue
        />
      )}
    </>
  );
}
