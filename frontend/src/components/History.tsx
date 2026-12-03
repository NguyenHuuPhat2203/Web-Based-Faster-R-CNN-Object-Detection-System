import { Image as ImageIcon, Upload } from "lucide-react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { imageToPredictionResult } from "../lib/api/images";
import { useHistory } from "../lib/useHistory";
import type { LayoutOutletContext } from "./DashboardLayout";
import { StatusBanner } from "./StatusBanner";
import { HistoryToolbar } from "./history/HistoryToolbar";
import { HistoryRow } from "./history/HistoryRow";

export function History() {
  const navigate = useNavigate();
  const { onViewImage } = useOutletContext<LayoutOutletContext>();
  const h = useHistory();

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title" style={{ marginBottom: "0.25rem" }}>Scan History</h1>
          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
            Review and manage clinical diagnostic records.
          </p>
        </div>
        {!h.loading && h.images.length > 0 && (
          <HistoryToolbar filters={h.filters} onChange={h.updateFilters} />
        )}
      </div>

      {(h.error || h.actionError) && (
        <StatusBanner
          spaced
          action={
            <button
              className="btn btn-ghost"
              onClick={h.error ? () => h.reload() : h.dismissActionError}
              style={{ marginLeft: "auto", width: "auto", padding: "0.3rem 0.8rem" }}
            >
              {h.error ? "Retry" : "Dismiss"}
            </button>
          }
        >
          {h.error || h.actionError}
        </StatusBanner>
      )}

      {h.loading && (
        <div className="loading-state" style={{ padding: "3rem" }}>
          <div className="spinner" />
          <p>Loading history&hellip;</p>
        </div>
      )}

      {!h.loading && !h.error && h.filtered.length === 0 && (
        <div className="empty-state">
          <ImageIcon size={48} />
          <p>{h.hasFilters ? "No images match your filters." : "No scans yet. Upload an MRI to get started."}</p>
          {!h.hasFilters && (
            <button className="btn btn-primary" onClick={() => navigate("/detector")}>
              <Upload size={16} /> Upload Your First Scan
            </button>
          )}
        </div>
      )}

      {!h.loading && h.filtered.length > 0 && (
        <div className="history-list">
          {h.filtered.map((img) => (
            <HistoryRow
              key={img.id}
              image={img}
              thumbnailUrl={h.thumbnails[img.id]}
              rerunning={h.rerunningId === img.id}
              deleting={h.deletingId === img.id}
              onOpen={() => onViewImage(img.id, imageToPredictionResult(img))}
              onRerun={() => h.rerun(img)}
              onDownloadReport={() => h.downloadImageReport(img.id)}
              onDelete={() => h.remove(img.id)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
