import { Link, useOutletContext } from "react-router-dom";
import { scanToPredictionResult } from "../lib/api/images";
import { count } from "../lib/format";
import { useHistory } from "../lib/useHistory";
import type { LayoutOutletContext } from "./DashboardLayout";
import { StatusBanner } from "./StatusBanner";
import { HistoryToolbar } from "./history/HistoryToolbar";
import { HistoryRow } from "./history/HistoryRow";

export function History() {
  const { onViewScan } = useOutletContext<LayoutOutletContext>();
  const h = useHistory();

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1 className="page-title">History</h1>
          <p className="lede">
            Every scan you analyzed. Open one to review it at any threshold, run it again with
            another model, or download its PDF report.
          </p>
        </div>
      </header>

      {(h.error || h.actionError) && (
        <StatusBanner
          spaced
          action={
            <button
              className="btn btn-sm"
              onClick={h.error ? () => h.reload() : h.dismissActionError}
            >
              {h.error ? "Try again" : "Dismiss"}
            </button>
          }
        >
          {h.error || h.actionError}
        </StatusBanner>
      )}

      {h.modelsError && <StatusBanner spaced>{h.modelsError}</StatusBanner>}

      {h.loading && (
        <div className="loading-row" role="status">
          <span className="spinner" /> Loading your scans…
        </div>
      )}

      {!h.loading && !h.error && h.scans.length === 0 && (
        <section className="empty reticle">
          <h2 className="panel-title">No scans yet</h2>
          <p>Scans you run in the detector are listed here with their results and reports.</p>
          <Link className="btn" to="/detector">
            Open the detector
          </Link>
        </section>
      )}

      {!h.loading && h.scans.length > 0 && (
        <section aria-labelledby="history-count">
          <HistoryToolbar models={h.models} filters={h.filters} onChange={h.updateFilters} />
          <p className="history-count muted" id="history-count">
            {h.hasFilters
              ? `${h.filtered.length} of ${count(h.scans.length, "scan")}`
              : count(h.scans.length, "scan")}
          </p>

          {h.filtered.length === 0 ? (
            <p className="history-none">No scan matches these filters.</p>
          ) : (
            <>
              <div className="history-head" aria-hidden="true">
                <span />
                <span>File</span>
                <span>Strongest detection</span>
                <span>Model</span>
                <span>Date</span>
                <span />
              </div>
              <ul>
                {h.filtered.map((scan) => (
                  <HistoryRow
                    key={scan.id}
                    scan={scan}
                    thumbnailUrl={h.thumbnails[scan.id]}
                    modelName={
                      h.models.find((m) => m.model_type === scan.model_type)?.display_name ??
                      scan.model_type
                    }
                    rerunning={h.rerunningId === scan.id}
                    deleting={h.deletingId === scan.id}
                    onOpen={() => onViewScan(scan.id, scanToPredictionResult(scan))}
                    rerunModel={h.rerunTarget(scan)}
                    onRerun={() => h.rerun(scan)}
                    onDownloadReport={() => h.downloadScanReport(scan.id)}
                    onDelete={() => h.remove(scan.id)}
                  />
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </div>
  );
}
