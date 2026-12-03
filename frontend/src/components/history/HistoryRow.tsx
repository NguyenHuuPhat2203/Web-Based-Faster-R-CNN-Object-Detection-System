import { FileText, RotateCcw, Trash2 } from "lucide-react";
import type { ScanInfo } from "../../lib/api/images";
import type { ModelInfo } from "../../lib/api/models";
import { scanDate } from "../../lib/format";
import { sequenceLabel } from "../../lib/historyList";
import { FindingLabel, ScanThumb } from "../ScanThumb";

interface HistoryRowProps {
  scan: ScanInfo;
  thumbnailUrl: string | undefined;
  /** Display name of the model that produced the stored result. */
  modelName: string | null;
  rerunning: boolean;
  deleting: boolean;
  onOpen: () => void;
  /** Model a re-run would switch to; none when the catalog offers no alternative. */
  rerunModel: ModelInfo | undefined;
  onRerun: () => void;
  onDownloadReport: () => void;
  onDelete: () => void;
}

export function HistoryRow({
  scan,
  thumbnailUrl,
  modelName,
  rerunning,
  deleting,
  onOpen,
  rerunModel,
  onRerun,
  onDownloadReport,
  onDelete,
}: HistoryRowProps) {
  const sequence = sequenceLabel(scan.original_name);
  return (
    <li className="history-row">
      <ScanThumb scan={scan} url={thumbnailUrl} />
      <div className="history-main">
        {/* Stretched over the whole row; the action buttons sit above it. */}
        <button className="history-open" onClick={onOpen}>
          {scan.original_name}
        </button>
        {sequence && <span className="chip">{sequence}</span>}
      </div>
      <FindingLabel scan={scan} />
      <span className="history-model">
        {modelName ?? "Unknown model"}
        {scan.model_version && <span className="mono"> {scan.model_version}</span>}
      </span>
      <span className="history-date">{scanDate(scan.uploaded_at)}</span>
      <div className="history-actions">
        <button
          className="btn btn-sm btn-icon"
          onClick={onRerun}
          disabled={rerunning || !rerunModel}
          aria-label={rerunModel ? `Run again with ${rerunModel.display_name}` : "No other model to run"}
          title={rerunModel ? `Run again with ${rerunModel.display_name}` : "No other model to run"}
        >
          {rerunning ? <span className="spinner spinner-sm" /> : <RotateCcw size={16} />}
        </button>
        <button
          className="btn btn-sm btn-icon"
          onClick={onDownloadReport}
          aria-label="Download PDF report"
          title="Download PDF report"
        >
          <FileText size={16} />
        </button>
        <button
          className="btn btn-sm btn-icon btn-danger"
          onClick={onDelete}
          disabled={deleting}
          aria-label="Delete scan"
          title="Delete scan"
        >
          {deleting ? <span className="spinner spinner-sm" /> : <Trash2 size={16} />}
        </button>
      </div>
    </li>
  );
}
