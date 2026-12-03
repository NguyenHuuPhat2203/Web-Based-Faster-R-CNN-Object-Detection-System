import type { RefObject } from "react";
import type { MaskSource } from "../../lib/niivueCase";
import type { LoadState } from "../../lib/useCaseViewer";
import { Segmented } from "../Segmented";

type ViewKind = "3d" | "slices";

const VIEWS: { value: ViewKind; label: string }[] = [
  { value: "3d", label: "3D" },
  { value: "slices", label: "Slices" },
];

interface VolumeCanvasProps {
  canvasRef: RefObject<HTMLCanvasElement>;
  loadState: LoadState;
  maskSource: MaskSource;
  view3d: boolean;
  onSetView: (to3d: boolean) => void;
}

/** NiiVue canvas on the stage: the T1-CE volume with the chosen tumor mask. */
export function VolumeCanvas({ canvasRef, loadState, maskSource, view3d, onSetView }: VolumeCanvasProps) {
  return (
    <section className="stage volume-stage" aria-label="Volume">
      <div className="stage-bar">
        <span className="stage-title">
          T1 contrast-enhanced, {maskSource === "expert" ? "expert mask" : "SwinUNETR mask"}
        </span>
        <Segmented
          label="View"
          options={VIEWS}
          value={view3d ? "3d" : "slices"}
          onChange={(v) => onSetView(v === "3d")}
          disabled={loadState !== "done"}
        />
      </div>

      <div className="volume-view">
        <canvas ref={canvasRef} className="volume-canvas" />
        {loadState === "loading" && (
          <div className="volume-overlay" role="status">
            <span className="spinner spinner-lg" />
            Loading the volume…
          </div>
        )}
        {loadState === "error" && (
          <div className="volume-overlay" role="alert">
            The volume could not be loaded.
          </div>
        )}
      </div>

      <div className="stage-bar stage-tools">
        <span className="muted volume-hint">
          {view3d
            ? "Drag to rotate, scroll to zoom, right-drag to pan."
            : "Click a view to move the crosshair, scroll to step through slices."}
        </span>
      </div>
    </section>
  );
}
