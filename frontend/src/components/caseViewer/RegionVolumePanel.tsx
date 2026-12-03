import { Layers, Wand2 } from "lucide-react";
import type { CaseVolume, SegmentationResult } from "../../lib/api/caseViewer";
import type { MaskSource } from "../../lib/niivueCase";
import type { SegState } from "../../lib/useCaseViewer";

const REGION_META: { key: "ncr" | "ed" | "et"; label: string; color: string }[] = [
  { key: "et", label: "ET · enhancing", color: "#ef4444" },
  { key: "ed", label: "ED · edema", color: "#10b981" },
  { key: "ncr", label: "NCR · necrosis", color: "#f59e0b" },
];

const pct = (part: number, total: number) =>
  total > 0 ? ((part / total) * 100).toFixed(1) : "0.0";

interface RegionVolumePanelProps {
  volumes: CaseVolume;
  maskSource: MaskSource;
  segState: SegState;
  maskBusy: boolean;
  predMetrics: SegmentationResult | null;
  onSwitchMask: (source: MaskSource) => void;
  onRunSegmentation: () => void;
}

/** Per-region volumes with the expert/model mask switch and the segmentation trigger. */
export function RegionVolumePanel({
  volumes,
  maskSource,
  segState,
  maskBusy,
  predMetrics,
  onSwitchMask,
  onRunSegmentation,
}: RegionVolumePanelProps) {
  const busy = maskBusy || segState === "running";
  return (
    <div className="card" style={{ padding: "1rem", background: "#fff" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <p className="eyebrow" style={{ marginTop: 0 }}>TUMOR COMPOSITION</p>
        <div style={{ display: "flex", gap: "0.3rem" }}>
          <button
            className={`btn btn-tiny ${maskSource === "expert" ? "active" : ""}`}
            onClick={() => onSwitchMask("expert")}
            disabled={busy}
          >
            Expert
          </button>
          <button
            className={`btn btn-tiny ${maskSource === "model" ? "active" : ""}`}
            onClick={() => onSwitchMask("model")}
            disabled={busy}
          >
            Model
          </button>
        </div>
      </div>
      {REGION_META.map(({ key, label, color }) => (
        <div key={key} style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.75rem" }}>
          <span style={{ width: 12, height: 12, borderRadius: 3, background: color }} />
          <span style={{ flex: 1 }}>{label}</span>
          <strong>{volumes[key].toFixed(1)} cm³</strong>
          <span className="text-muted" style={{ width: "3rem", textAlign: "right" }}>
            {pct(volumes[key], volumes.total)}%
          </span>
        </div>
      ))}
      <div style={{ borderTop: "1px solid rgba(45,49,66,0.12)", paddingTop: "0.75rem", display: "flex", justifyContent: "space-between" }}>
        <span>Total</span>
        <strong style={{ color: "var(--accent)" }}>{volumes.total.toFixed(1)} cm³</strong>
      </div>

      {maskSource === "expert" ? (
        <button className="btn btn-primary btn-block" style={{ marginTop: "1rem" }} onClick={onRunSegmentation} disabled={busy}>
          <Wand2 size={16} /> {segState === "running" ? "Segmenting… ≈2 min" : "3D segmentation · SwinUNETR"}
        </button>
      ) : (
        <div className="text-muted" style={{ marginTop: "0.75rem", fontSize: "0.8rem" }}>
          Mask from the SwinUNETR model{predMetrics ? ` · ${predMetrics.seconds}s GPU` : ""}
        </div>
      )}
      <div className="text-muted" style={{ marginTop: "0.75rem", fontSize: "0.8rem", display: "flex", gap: "0.4rem", alignItems: "center" }}>
        <Layers size={14} /> {maskSource === "expert" ? "expert segmentation mask" : "predicted mask (inference ~2 min, cached)"}
      </div>
    </div>
  );
}
