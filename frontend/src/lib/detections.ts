/* Client-side view of a PredictionResult: threshold filtering and label semantics.

The server returns every detection with score >= min(requested threshold, 0.1),
so the threshold slider can filter locally anywhere in [SCORE_FLOOR, THRESHOLD_MAX].
Labels follow the dataset vocabulary ("negative" / "positive"); a box is not
necessarily a tumor.
*/

import type { PredictionResult } from "./api/predict";

/** Lowest score the server is guaranteed to return; the slider must not go below it. */
export const SCORE_FLOOR = 0.1;
export const THRESHOLD_MAX = 0.95;
export const THRESHOLD_STEP = 0.05;
export const DEFAULT_THRESHOLD = 0.5;

export interface VisibleDetection {
  index: number;
  labelName: string;
  score: number;
}

export function labelNameAt(
  result: { labels: number[]; label_names?: (string | undefined)[] },
  index: number,
): string {
  return result.label_names?.[index] || `Class ${result.labels[index] ?? 0}`;
}

/** Detections that are not explicitly negative count as tumors. */
export function isTumor(labelName: string): boolean {
  return labelName.toLowerCase() !== "negative";
}

export function displayLabel(labelName: string): string {
  const lower = labelName.toLowerCase();
  if (lower === "negative") return "Negative";
  if (lower === "positive") return "Tumor";
  return labelName;
}

export function visibleDetections(
  result: PredictionResult,
  threshold: number,
): VisibleDetection[] {
  const visible: VisibleDetection[] = [];
  result.boxes.forEach((_, index) => {
    const score = result.scores[index] ?? 0;
    if (score >= threshold) {
      visible.push({ index, labelName: labelNameAt(result, index), score });
    }
  });
  return visible;
}

export interface DetectionSummary {
  visible: VisibleDetection[];
  tumorCount: number;
  /** Mean score in percent with one decimal; null when nothing is visible. */
  avgConfidence: string | null;
  /** Display label of the highest-scoring detection; null when nothing is visible. */
  topLabel: string | null;
}

export function summarizeDetections(
  result: PredictionResult | null,
  threshold: number,
): DetectionSummary {
  const visible = result ? visibleDetections(result, threshold) : [];
  const top = visible.reduce<VisibleDetection | null>(
    (best, d) => (!best || d.score > best.score ? d : best),
    null,
  );
  return {
    visible,
    tumorCount: visible.filter((d) => isTumor(d.labelName)).length,
    avgConfidence:
      visible.length > 0
        ? ((visible.reduce((sum, d) => sum + d.score, 0) / visible.length) * 100).toFixed(1)
        : null,
    topLabel: top ? displayLabel(top.labelName) : null,
  };
}
