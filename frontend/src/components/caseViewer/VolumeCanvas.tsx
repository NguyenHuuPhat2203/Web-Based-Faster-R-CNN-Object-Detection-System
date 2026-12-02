import type { RefObject } from "react";
import { Boxes } from "lucide-react";
import type { LoadState } from "../../lib/useCaseViewer";

interface VolumeCanvasProps {
  caseId: string;
  canvasRef: RefObject<HTMLCanvasElement>;
  loadState: LoadState;
  view3d: boolean;
  onSetView: (to3d: boolean) => void;
  onBack: () => void;
}

const OVERLAY_STYLE = { position: "absolute", inset: 0, background: "rgba(15,17,21,0.7)" } as const;

/** NiiVue canvas card: back button, 3D/Slices switch, load overlays. */
export function VolumeCanvas({ caseId, canvasRef, loadState, view3d, onSetView, onBack }: VolumeCanvasProps) {
  return (
    <div className="card" style={{ padding: "1rem", background: "#fff" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
        <button className="btn btn-tiny" onClick={onBack}>
          ← All cases
        </button>
        <div style={{ display: "flex", gap: "0.4rem" }}>
          <button className={`btn btn-tiny ${view3d ? "active" : ""}`} onClick={() => onSetView(true)}>3D</button>
          <button className={`btn btn-tiny ${!view3d ? "active" : ""}`} onClick={() => onSetView(false)}>Slices</button>
        </div>
        <strong>{caseId}</strong>
      </div>

      <div style={{ position: "relative", background: "#0f1115", borderRadius: "6px", overflow: "hidden" }}>
        <canvas ref={canvasRef} style={{ width: "100%", height: "calc(100vh - 15rem)", minHeight: "28rem", display: "block" }} />
        {loadState === "loading" && (
          <div className="loading-screen" style={OVERLAY_STYLE}>
            <div className="spinner" />
            <p style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Loading volume…</p>
          </div>
        )}
        {loadState === "error" && (
          <div className="loading-screen" style={OVERLAY_STYLE}>
            <p style={{ color: "#f87171", fontSize: "0.85rem" }}>Could not load volume</p>
          </div>
        )}
      </div>
      <p className="text-muted" style={{ fontSize: "0.75rem", marginTop: "0.5rem", display: "flex", gap: "0.4rem", alignItems: "center" }}>
        <Boxes size={14} /> left drag = rotate · scroll = zoom · right drag = pan
      </p>
    </div>
  );
}
