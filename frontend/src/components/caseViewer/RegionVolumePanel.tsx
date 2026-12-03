import { Layers, Wand2 } from "lucide-react";
import type { CaseVolume, SegmentationResult } from "../../lib/api/caseViewer";
import type { MaskSource } from "../../lib/niivueCase";
import type { SegState } from "../../lib/useCaseViewer";

/** `key` doubles as the swatch's CSS class, which maps it to a theme color. */
const REGION_META: { key: "ncr" | "ed" | "et"; label: string }[] = [
  { key: "et", label: "ET · enhancing" },
  { key: "ed", label: "ED · edema" },
  { key: "ncr", label: "NCR · necrosis" },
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
    <div className="card">
      <div className="card-header">
        <p className="eyebrow">TUMOR COMPOSITION</p>
        <div className="btn-group">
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
      {REGION_META.map(({ key, label }) => (
        <div key={key} className="region-row">
          <span className={`region-swatch ${key}`} />
          <span className="region-label">{label}</span>
          <strong>{volumes[key].toFixed(1)} cm³</strong>
          <span className="text-muted region-pct">
            {pct(volumes[key], volumes.total)}%
          </span>
        </div>
      ))}
      <div className="region-total">
        <span>Total</span>
        <strong className="text-accent">{volumes.total.toFixed(1)} cm³</strong>
      </div>

      {maskSource === "expert" ? (
        <button className="btn btn-primary region-run" onClick={onRunSegmentation} disabled={busy}>
          <Wand2 size={16} /> {segState === "running" ? "Segmenting… ≈2 min" : "3D segmentation · SwinUNETR"}
        </button>
      ) : (
        <div className="text-muted panel-note">
          Mask from the SwinUNETR model{predMetrics ? ` · ${predMetrics.seconds}s GPU` : ""}
        </div>
      )}
      <div className="text-muted panel-note panel-note-row">
        <Layers size={14} /> {maskSource === "expert" ? "expert segmentation mask" : "predicted mask (inference ~2 min, cached)"}
      </div>
    </div>
  );
}
