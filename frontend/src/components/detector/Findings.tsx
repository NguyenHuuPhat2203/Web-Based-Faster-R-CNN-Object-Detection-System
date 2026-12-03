import type { PredictionResult } from "../../lib/api/predict";
import { displayLabel, isTumor, type DetectionSummary } from "../../lib/detections";
import { percent } from "../../lib/format";

interface FindingsProps {
  results: PredictionResult | null;
  summary: DetectionSummary;
  threshold: number;
}

/** Every box above the threshold, strongest first, with its score and size. */
export function Findings({ results, summary, threshold }: FindingsProps) {
  const { visible, tumorCount, avgConfidence } = summary;
  const rows = [...visible].sort((a, b) => b.score - a.score);
  const cutoff = `${Math.round(threshold * 100)}%`;

  return (
    <section className="control" aria-live="polite">
      <div className="control-head">
        <h2 className="control-title">Findings</h2>
        {results && <span className="control-value num">{visible.length}</span>}
      </div>

      {!results ? (
        <p className="control-note">Detect a loaded scan to list what the model finds.</p>
      ) : rows.length === 0 ? (
        <p className="control-note">
          No box at or above {cutoff}. Lower the threshold to see weaker boxes.
        </p>
      ) : (
        <>
          <ul className="finding-list">
            {rows.map((d) => {
              const [x1, y1, x2, y2] = results.boxes[d.index];
              return (
                <li key={d.index}>
                  <span className={isTumor(d.labelName) ? "dot dot-finding" : "dot"} />
                  <span className="finding-name">{displayLabel(d.labelName)}</span>
                  <span className="num">{percent(d.score)}</span>
                  <span className="finding-size num">
                    {Math.round(x2 - x1)} × {Math.round(y2 - y1)} px
                  </span>
                </li>
              );
            })}
          </ul>
          <p className="control-note">
            {tumorCount === 0 ? `No tumor at or above ${cutoff}. ` : ""}
            Average confidence {avgConfidence}%.
          </p>
        </>
      )}
    </section>
  );
}
