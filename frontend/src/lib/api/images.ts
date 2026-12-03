import { downloadBlob } from "../download";
import { scanNumber } from "../format";
import { requestBlob, requestJson, requestVoid } from "./http";
import type { PredictionResult } from "./predict";

export interface DetectionInfo {
  label: number;
  label_name: string;
  score: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface ScanInfo {
  id: number;
  original_name: string;
  mime_type: string;
  uploaded_at: string;
  width: number | null;
  height: number | null;
  file_size: number | null;
  model_type: string | null;
  model_version: string | null;
  threshold: number | null;
  detections: DetectionInfo[];
}

/**
 * Detections the user's threshold confirmed. The server stores everything down to
 * its 0.1 floor, so lists, counts and reports must apply the scan's own threshold.
 */
export function confirmedDetections(scan: ScanInfo): DetectionInfo[] {
  const min = scan.threshold ?? 0;
  return scan.detections.filter((d) => d.score >= min);
}

/** Highest-scoring confirmed detection, the one lists show for a scan; null when none. */
export function strongestDetection(scan: ScanInfo): DetectionInfo | null {
  return confirmedDetections(scan).reduce<DetectionInfo | null>(
    (best, d) => (!best || d.score > best.score ? d : best),
    null,
  );
}

/** Stored scan detections in the PredictionResult shape used by the viewers. */
export function scanToPredictionResult(scan: ScanInfo): PredictionResult {
  const detections = confirmedDetections(scan);
  return {
    boxes: detections.map((d) => [d.x1, d.y1, d.x2, d.y2]),
    labels: detections.map((d) => d.label),
    scores: detections.map((d) => d.score),
    label_names: detections.map((d) => d.label_name),
  };
}

export async function listImages(): Promise<ScanInfo[]> {
  const data = await requestJson<{ images: ScanInfo[] }>("/images", "Failed to fetch images");
  return data.images;
}

/** Image file as a blob; protected, so it cannot be used directly as an <img src>. */
export function fetchImageBlob(scanId: number): Promise<Blob> {
  return requestBlob(`/images/${scanId}`, "Failed to load image");
}

export function deleteImage(scanId: number): Promise<void> {
  return requestVoid(`/images/${scanId}`, "Failed to delete image", { method: "DELETE" });
}

/** Fetch the PDF report with the Bearer token and hand it to the browser as a download. */
export async function downloadReport(scanId: number): Promise<void> {
  const blob = await requestBlob(`/images/${scanId}/report`, "Failed to generate report");
  downloadBlob(blob, `${scanNumber(scanId)}-report.pdf`);
}
