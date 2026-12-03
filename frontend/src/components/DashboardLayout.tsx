import { useCallback, useState } from "react";
import { Outlet, useSearchParams } from "react-router-dom";
import { AppHeader } from "./AppHeader";
import { ScanLightbox } from "./ScanLightbox";
import { type PredictionResult } from "../lib/api/predict";

export interface LayoutOutletContext {
  onViewScan: (scanId: number, results: PredictionResult | null) => void;
}

export function DashboardLayout() {
  const [searchParams, setSearchParams] = useSearchParams();
  // In-memory annotations for scans opened this session; URL only carries the id.
  const [resultsCache, setResultsCache] = useState<
    Record<number, PredictionResult | null>
  >({});

  // Ignore malformed ?view= values instead of mounting a viewer for NaN.
  const viewParam = Number(searchParams.get("view"));
  const viewId = Number.isInteger(viewParam) && viewParam > 0 ? viewParam : null;

  const handleViewScan = useCallback(
    (scanId: number, results: PredictionResult | null) => {
      setResultsCache((prev) => ({ ...prev, [scanId]: results }));
      setSearchParams({ view: String(scanId) }, { replace: true });
    },
    [setSearchParams],
  );

  const closeViewer = useCallback(() => {
    setSearchParams({}, { replace: true });
    setResultsCache((prev) => {
      if (viewId == null) return prev;
      const next = { ...prev };
      delete next[viewId];
      return next;
    });
  }, [setSearchParams, viewId]);

  return (
    <div className="app">
      <AppHeader />
      <main className="app-main" id="main">
        <Outlet context={{ onViewScan: handleViewScan }} />
      </main>
      {viewId != null && (
        <ScanLightbox
          scanId={viewId}
          results={resultsCache[viewId] ?? null}
          onClose={closeViewer}
        />
      )}
    </div>
  );
}
