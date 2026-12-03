import { confirmedDetections, type ImageInfo } from "./api/images";
import { type ModelInfo } from "./api/models";

/** "all" or the `model_type` of a catalog model. */
export type HistoryModelFilter = string;
export type HistoryDetectionFilter = "all" | "with" | "without";
export type HistorySort = "newest" | "oldest";

export interface HistoryFilters {
  search: string;
  model: HistoryModelFilter;
  detections: HistoryDetectionFilter;
  sort: HistorySort;
}

/** Model a re-run switches to: the catalog's most preferred one that differs from `current`. */
export function otherModel(
  models: ModelInfo[],
  current: string | null | undefined,
): ModelInfo | undefined {
  return models.find((m) => m.model_type !== current);
}

const SCAN_TYPES = [
  { pattern: "t1", badge: "neuro-t1", label: "NEURO_T1" },
  { pattern: "t2", badge: "neuro-t2", label: "NEURO_T2" },
  { pattern: "flair", badge: "flair", label: "FLAIR" },
  { pattern: "diff", badge: "diffusion", label: "DIFFUSION" },
  { pattern: "contrast", badge: "contrast", label: "CONTRAST" },
] as const;

/** Badge for the MRI sequence named in a filename (first match wins), or null. */
export function scanBadge(filename: string): { badge: string; label: string } | null {
  const lower = filename.toLowerCase();
  for (const st of SCAN_TYPES) {
    if (lower.includes(st.pattern)) return { badge: st.badge, label: st.label };
  }
  return null;
}

export function filterHistory(
  images: ImageInfo[],
  filters: HistoryFilters,
): ImageInfo[] {
  const query = filters.search.trim().toLowerCase();
  const filtered = images.filter((image) => {
    if (query && !image.original_name.toLowerCase().includes(query)) {
      return false;
    }
    if (filters.model !== "all" && image.model_type !== filters.model) {
      return false;
    }
    const hasDetections = confirmedDetections(image).length > 0;
    if (filters.detections === "with" && !hasDetections) return false;
    if (filters.detections === "without" && hasDetections) return false;
    return true;
  });
  return [...filtered].sort((a, b) => {
    const delta = Date.parse(a.uploaded_at) - Date.parse(b.uploaded_at);
    return filters.sort === "oldest" ? delta : -delta;
  });
}
