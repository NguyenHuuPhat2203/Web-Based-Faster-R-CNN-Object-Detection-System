import type React from "react";
import { FileText, RotateCcw, Trash2 } from "lucide-react";
import { confirmedDetections, type ImageInfo } from "../../lib/api/images";
import { otherModel, scanBadge } from "../../lib/historyList";

interface HistoryRowProps {
  image: ImageInfo;
  thumbnailUrl: string | undefined;
  rerunning: boolean;
  deleting: boolean;
  onOpen: () => void;
  onRerun: () => void;
  onDownloadReport: () => void;
  onDelete: () => void;
}

const separator = <span style={{ color: "var(--text-secondary)" }}>•</span>;

/** Stop the click reaching the row's own open handler. */
const stop = (action: () => void) => (e: React.MouseEvent) => {
  e.stopPropagation();
  action();
};

export function HistoryRow({
  image,
  thumbnailUrl,
  rerunning,
  deleting,
  onOpen,
  onRerun,
  onDownloadReport,
  onDelete,
}: HistoryRowProps) {
  const badge = scanBadge(image.original_name);
  return (
    <div className="history-list-item" onClick={onOpen}>
      {thumbnailUrl ? (
        <img src={thumbnailUrl} alt={image.original_name} className="history-list-thumb" />
      ) : (
        <div className="history-list-thumb" />
      )}
      <div className="history-list-body">
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span className="history-list-name">{image.original_name}</span>
          {badge && <span className={`scan-badge ${badge.badge}`}>{badge.label}</span>}
        </div>
        <div className="history-list-meta">
          <span>{new Date(image.uploaded_at).toLocaleDateString()}</span>
          {separator}
          <span>{confirmedDetections(image).length} detections</span>
          {image.model_type && (
            <>
              {separator}
              <span>
                {image.model_type}
                {image.model_version ? ` ${image.model_version}` : ""}
              </span>
            </>
          )}
        </div>
      </div>
      <div className="history-list-actions">
        <button
          className="btn btn-tiny"
          onClick={stop(onRerun)}
          disabled={rerunning}
          title={`Re-run with ${otherModel(image.model_type)}`}
        >
          {rerunning ? <span className="spinner-small" /> : <RotateCcw size={14} />}
        </button>
        <button className="btn btn-tiny" onClick={stop(onDownloadReport)} title="Download Report">
          <FileText size={14} />
        </button>
        <button
          className="btn btn-tiny btn-danger"
          onClick={stop(onDelete)}
          disabled={deleting}
          title="Delete"
        >
          {deleting ? <span className="spinner-small" /> : <Trash2 size={14} />}
        </button>
      </div>
    </div>
  );
}
