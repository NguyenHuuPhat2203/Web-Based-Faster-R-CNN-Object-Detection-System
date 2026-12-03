import type { RegionCode } from "../regions";
import { requestBlob, requestJson } from "./http";

/** Tumor volumes in cm³ per region code and in total; every v2 case-viewer body uses this shape. */
export interface RegionVolumes {
  volumes_cm3: Record<RegionCode, number>;
  total_cm3: number;
}

export interface CaseViewerCase extends RegionVolumes {
  case_id: string;
  slices: number;
}

export interface SegmentationResult extends RegionVolumes {
  case_id: string;
  seconds: number;
}

export type CaseVolumeType = "t1ce" | "seg" | "pred";

export async function listCaseViewerCases(): Promise<CaseViewerCase[]> {
  const data = await requestJson<{ cases: CaseViewerCase[] }>(
    "/v2/case-viewer/cases",
    "Failed to fetch cases",
  );
  return data.cases;
}

export function getCaseViewerVolume(caseId: string, type: CaseVolumeType): Promise<Blob> {
  return requestBlob(
    `/case-viewer/cases/${encodeURIComponent(caseId)}/volume?type=${type}`,
    `Failed to fetch ${type} volume`,
  );
}

/** Run SwinUNETR on a case; the server keeps the mask until it restarts. */
export function segmentCaseViewerCase(caseId: string): Promise<SegmentationResult> {
  return requestJson<SegmentationResult>(
    `/v2/case-viewer/cases/${encodeURIComponent(caseId)}/segment`,
    "Failed to segment case",
    { method: "POST" },
  );
}
