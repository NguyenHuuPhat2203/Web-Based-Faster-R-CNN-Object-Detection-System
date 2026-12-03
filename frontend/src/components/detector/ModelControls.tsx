import { Activity, Camera, Cpu } from "lucide-react";
import type { ModelInfo } from "../../lib/api/models";

interface ModelControlsProps {
  models: ModelInfo[];
  /** Selected model, null until the catalog has loaded. */
  model: ModelInfo | null;
  onModelChange: (modelType: string) => void;
  useWebcam: boolean;
  onToggleWebcam: () => void;
  processing: boolean;
}

/** Architecture picker, upload/webcam switch and processing status. */
export function ModelControls({
  models,
  model,
  onModelChange,
  useWebcam,
  onToggleWebcam,
  processing,
}: ModelControlsProps) {
  return (
    <div className="control-group">
      <div className="control-group-title">
        <Cpu size={14} />
        Model &amp; Hardware
      </div>
      <div className="control-row">
        <span className="control-label">Architecture</span>
        <select
          className="control-select"
          value={model?.model_type ?? ""}
          disabled={!model}
          onChange={(e) => onModelChange(e.target.value)}
        >
          {models.map((m) => (
            <option key={m.model_type} value={m.model_type}>{m.display_name}</option>
          ))}
        </select>
      </div>
      <div className="control-row">
        <span className="control-label">
          <Camera size={12} />
          Input Mode
        </span>
        <button
          className={`btn btn-tiny mode-toggle ${useWebcam ? "active" : ""}`}
          onClick={onToggleWebcam}
        >
          {useWebcam ? "Upload" : "Webcam"}
        </button>
      </div>
      {processing && (
        <div className="control-row">
          <span className="control-label">
            <Activity size={12} />
            Status
          </span>
          <span className="control-value sm">
            processing…
          </span>
        </div>
      )}
    </div>
  );
}
