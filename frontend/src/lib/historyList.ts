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

const SEQUENCES = [
  { pattern: "t1", label: "T1" },
  { pattern: "t2", label: "T2" },
  { pattern: "flair", label: "FLAIR" },
  { pattern: "diff", label: "Diffusion" },
  { pattern: "contrast", label: "Contrast" },
] as const;

/** MRI sequence named in a filename (first match wins), or null. */
export function sequenceLabel(filename: string): string | null {
  const lower = filename.toLowerCase();
  return SEQUENCES.find((s) => lower.includes(s.pattern))?.label ?? null;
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
