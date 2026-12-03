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

/** NiiVue canvas card: back button, 3D/Slices switch, load overlays. */
export function VolumeCanvas({ caseId, canvasRef, loadState, view3d, onSetView, onBack }: VolumeCanvasProps) {
  return (
    <div className="card">
      <div className="card-header volume-header">
        <button className="btn btn-tiny" onClick={onBack}>
          ← All cases
        </button>
        <div className="btn-group">
          <button className={`btn btn-tiny ${view3d ? "active" : ""}`} onClick={() => onSetView(true)}>3D</button>
          <button className={`btn btn-tiny ${!view3d ? "active" : ""}`} onClick={() => onSetView(false)}>Slices</button>
        </div>
        <strong>{caseId}</strong>
      </div>

      <div className="volume-stage">
        <canvas ref={canvasRef} className="volume-canvas" />
        {loadState === "loading" && (
          <div className="loading-screen volume-overlay">
            <div className="spinner" />
            <p className="volume-overlay-text">Loading volume…</p>
          </div>
        )}
        {loadState === "error" && (
          <div className="loading-screen volume-overlay">
            <p className="volume-overlay-text error">Could not load volume</p>
          </div>
        )}
      </div>
      <p className="text-muted volume-hint panel-note-row">
        <Boxes size={14} /> left drag = rotate · scroll = zoom · right drag = pan
      </p>
    </div>
  );
}
