import { AlertCircle } from "lucide-react";
import type { DetectionSummary } from "../../lib/detections";

interface ResultStatsProps {
  summary: DetectionSummary;
  threshold: number;
}

/** Stat cards under the viewer, or the "no tumors" notice. */
export function ResultStats({ summary, threshold }: ResultStatsProps) {
  const { visible, tumorCount, avgConfidence, topLabel } = summary;
  return (
    <>
      {visible.length > 0 && (
        <div className="stats">
          <div className="stat-card"><h3>Detections</h3><p className="stat-value">{visible.length}</p></div>
          <div className="stat-card"><h3>Avg Score</h3><p className="stat-value">{avgConfidence}%</p></div>
          {topLabel && (
            <div className="stat-card"><h3>Top Class</h3><p className="stat-value-sm">{topLabel}</p></div>
          )}
        </div>
      )}

      {tumorCount === 0 && (
        <div className="no-detections">
          <AlertCircle size={24} />
          <p><strong>No tumors detected</strong> above {(threshold * 100).toFixed(0)}% confidence.</p>
          <p className="text-muted">Try lowering the threshold or uploading a different scan.</p>
        </div>
      )}
    </>
  );
}
