import { useCallback, useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { deleteImage, downloadReport, fetchImageBlob, listImages, type ScanInfo } from "./api/images";
import { predict } from "./api/predict";
import { filterHistory, otherModel, type HistoryFilters } from "./historyList";
import { useImageBlobUrls } from "./useImageBlobUrls";
import { useModels } from "./useModels";

const DEFAULT_FILTERS: HistoryFilters = {
  search: "",
  model: "all",
  detections: "all",
  sort: "newest",
};

/** Scan history: loading, filtering, and the per-row delete / report / re-run actions. */
export function useHistory() {
  const { models, error: modelsError } = useModels();
  const [scans, setScans] = useState<ScanInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  // Row-level failures (delete, report, re-run) must not hide the loaded list.
  const [actionError, setActionError] = useState("");
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [rerunningId, setRerunningId] = useState<number | null>(null);

  const load = useCallback(() => {
    listImages()
      .then(setScans)
      .catch((err) => setError(messageOf(err, "Failed to load images")))
      .finally(() => setLoading(false));
  }, []);

  // The first load starts from the initial `loading` state; only reloads reset it.
  useEffect(load, [load]);

  const reload = useCallback((showSpinner = true) => {
    if (showSpinner) setLoading(true);
    setError("");
    load();
  }, [load]);

  const thumbnails = useImageBlobUrls(scans.map((scan) => scan.id));

  const updateFilters = (patch: Partial<HistoryFilters>) =>
    setFilters((prev) => ({ ...prev, ...patch }));

  const remove = async (id: number) => {
    if (!window.confirm("Delete this scan? This action cannot be undone.")) return;
    setDeletingId(id);
    try {
      await deleteImage(id);
      setScans((prev) => prev.filter((scan) => scan.id !== id));
    } catch (err) {
      setActionError(messageOf(err, "Failed to delete image"));
    } finally {
      setDeletingId(null);
    }
  };

  const downloadScanReport = async (id: number) => {
    try {
      await downloadReport(id);
    } catch (err) {
      setActionError(messageOf(err, "Failed to generate report"));
    }
  };

  const rerunTarget = (scan: ScanInfo) => otherModel(models, scan.model_type);

  const rerun = async (scan: ScanInfo) => {
    const target = rerunTarget(scan);
    if (!target) return;
    setRerunningId(scan.id);
    setActionError("");
    try {
      const blob = await fetchImageBlob(scan.id);
      const file = new File([blob], scan.original_name, {
        type: scan.mime_type || "image/png",
      });
      await predict(file, scan.threshold ?? 0.5, target.model_type);
      reload(false);
    } catch (err) {
      setActionError(messageOf(err, "Re-run failed"));
    } finally {
      setRerunningId(null);
    }
  };

  return {
    scans,
    models,
    modelsError,
    filtered: filterHistory(scans, filters),
    hasFilters:
      Boolean(filters.search.trim()) || filters.model !== "all" || filters.detections !== "all",
    loading,
    error,
    actionError,
    dismissActionError: () => setActionError(""),
    reload,
    filters,
    updateFilters,
    thumbnails,
    deletingId,
    rerunningId,
    remove,
    downloadScanReport,
    rerunTarget,
    rerun,
  };
}
