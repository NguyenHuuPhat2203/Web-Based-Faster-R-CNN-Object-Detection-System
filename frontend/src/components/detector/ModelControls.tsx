import { Activity, Camera, Cpu } from "lucide-react";
import type { ModelType } from "../../lib/api/predict";

const MODELS: { value: ModelType; label: string }[] = [
  { value: "faster-rcnn", label: "Faster R-CNN" },
  { value: "yolov8", label: "YOLOv8" },
];

interface ModelControlsProps {
  model: ModelType;
  onModelChange: (model: ModelType) => void;
  useWebcam: boolean;
  onToggleWebcam: () => void;
  processing: boolean;
}

/** Architecture picker, upload/webcam switch and processing status. */
export function ModelControls({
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
          value={model}
          onChange={(e) => onModelChange(e.target.value as ModelType)}
        >
          {MODELS.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
        </select>
      </div>
      <div className="control-row">
        <span className="control-label">
          <Camera size={12} />
          Input Mode
        </span>
        <button
          className={`btn btn-tiny ${useWebcam ? "active" : ""}`}
          onClick={onToggleWebcam}
          style={{ fontSize: "0.72rem" }}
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
          <span className="control-value" style={{ fontSize: "0.75rem" }}>
            processing…
          </span>
        </div>
      )}
    </div>
  );
}
