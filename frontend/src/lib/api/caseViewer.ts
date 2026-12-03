import { requestBlob, requestJson } from "./http";

export interface CaseVolume {
  ncr: number;
  ed: number;
  et: number;
  total: number;
}

export interface CaseViewerCase {
  case_id: string;
  slices: number;
  volumes_cm3: CaseVolume;
}

export interface SegmentationResult {
  seconds: number;
  volumes_cm3: CaseVolume;
}

export type CaseVolumeType = "t1ce" | "seg" | "pred";

export async function listCaseViewerCases(): Promise<CaseViewerCase[]> {
  const data = await requestJson<{ cases: CaseViewerCase[] }>(
    "/case-viewer/cases",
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

/** Run model segmentation; the server reports region volumes keyed NCR/ED/ET. */
export async function segmentCaseViewerCase(caseId: string): Promise<SegmentationResult> {
  const data = await requestJson<{ seconds: number; volumes_cm3: Record<string, number> }>(
    `/case-viewer/cases/${encodeURIComponent(caseId)}/segment`,
    "Failed to segment case",
    { method: "POST" },
  );
  const v = data.volumes_cm3;
  const ncr = v.NCR ?? v.ncr ?? 0;
  const ed = v.ED ?? v.ed ?? 0;
  const et = v.ET ?? v.et ?? 0;
  return { seconds: data.seconds, volumes_cm3: { ncr, ed, et, total: ncr + ed + et } };
}
