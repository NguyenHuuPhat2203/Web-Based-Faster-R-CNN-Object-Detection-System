import { FileText } from "lucide-react";
import { scanNumber } from "../../lib/format";

interface ScanDetailsProps {
  scanId: number | null;
  fileName: string;
  model: string;
  version: string | null | undefined;
  onDownloadReport: () => void;
}

/** Saved scan's number, file and model, with its PDF report once it has one. */
export function ScanDetails({ scanId, fileName, model, version, onDownloadReport }: ScanDetailsProps) {
  return (
    <section className="control">
      <h2 className="control-title">Scan</h2>
      <dl className="facts">
        <dt>Number</dt>
        <dd className={scanId ? "mono" : undefined}>{scanId ? scanNumber(scanId) : "Not saved yet"}</dd>
        <dt>File</dt>
        <dd>{fileName || "None"}</dd>
        <dt>Model</dt>
        <dd>{model}</dd>
        <dt>Version</dt>
        <dd className={version ? "mono" : undefined}>{version || "Not run yet"}</dd>
      </dl>
      {scanId && (
        <button className="btn btn-block control-report" onClick={onDownloadReport}>
          <FileText size={18} /> Download PDF report
        </button>
      )}
    </section>
  );
}
