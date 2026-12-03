import { FileText, RotateCcw } from "lucide-react";

interface ScanActionsProps {
  loading: boolean;
  /** False until the model catalog has loaded. */
  canDetect: boolean;
  hasResults: boolean;
  canDownloadReport: boolean;
  onReset: () => void;
  onDetect: () => void;
  onDownloadReport: () => void;
}

export function ScanActions({
  loading,
  canDetect,
  hasResults,
  canDownloadReport,
  onReset,
  onDetect,
  onDownloadReport,
}: ScanActionsProps) {
  return (
    <div className="action-row">
      <button className="btn btn-secondary" onClick={onReset}><RotateCcw size={18} /> Reset</button>
      <button className="btn btn-primary" onClick={onDetect} disabled={loading || !canDetect}>
        {loading ? <><span className="spinner-small" /> Processing&hellip;</> : "Detect"}
      </button>
      {hasResults && (
        <button className="btn btn-secondary" onClick={onDownloadReport} disabled={!canDownloadReport}>
          <FileText size={18} /> Report
        </button>
      )}
    </div>
  );
}
