interface ScanActionsProps {
  loading: boolean;
  /** False until the model catalog has loaded. */
  canDetect: boolean;
  hasResults: boolean;
  onReset: () => void;
  onDetect: () => void;
}

export function ScanActions({ loading, canDetect, hasResults, onReset, onDetect }: ScanActionsProps) {
  return (
    <section className="control control-actions">
      <button className="btn btn-primary btn-block" onClick={onDetect} disabled={loading || !canDetect}>
        {loading && <span className="spinner spinner-sm" />}
        {loading ? "Detecting…" : hasResults ? "Detect again" : "Detect tumors"}
      </button>
      <button className="btn btn-block" onClick={onReset}>
        Choose another scan
      </button>
    </section>
  );
}
