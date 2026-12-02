import { Server } from "lucide-react";

interface ScanMetadataProps {
  scanId: number | null;
  fileName: string;
  model: string;
  version: string | null | undefined;
}

export function ScanMetadata({ scanId, fileName, model, version }: ScanMetadataProps) {
  const items: [string, string][] = [
    ["Scan ID", scanId ? `IMG-${String(scanId).padStart(6, "0")}` : "—"],
    ["File", fileName || "—"],
    ["Model", model],
    ["Version", version || "—"],
  ];
  return (
    <div className="metadata-card">
      <div className="metadata-title">
        <Server size={14} />
        Scan
      </div>
      <div className="metadata-grid">
        {items.map(([key, value]) => (
          <div key={key} className="metadata-item">
            <span className="metadata-key">{key}</span>
            <span className="metadata-value">{value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
