import type { ModelInfo } from "../../lib/api/models";
import { Segmented } from "../Segmented";

type InputMode = "file" | "webcam";

const INPUT_MODES: { value: InputMode; label: string }[] = [
  { value: "file", label: "Image file" },
  { value: "webcam", label: "Webcam" },
];

interface ModelControlsProps {
  models: ModelInfo[];
  /** Selected model, null until the catalog has loaded. */
  model: ModelInfo | null;
  onModelChange: (modelType: string) => void;
  useWebcam: boolean;
  onToggleWebcam: () => void;
}

/** Which model runs and where the slice comes from. */
export function ModelControls({
  models,
  model,
  onModelChange,
  useWebcam,
  onToggleWebcam,
}: ModelControlsProps) {
  return (
    <>
      <section className="control">
        <h2 className="control-title">Model</h2>
        {model ? (
          <>
            <Segmented
              block
              label="Model"
              options={models.map((m) => ({ value: m.model_type, label: m.display_name }))}
              value={model.model_type}
              onChange={onModelChange}
            />
            <p className="control-note">
              Version <span className="mono">{model.model_version}</span>.{" "}
              {model.explainable
                ? "Also returns a Grad-CAM heatmap of the regions that drove the result."
                : "This model returns boxes only, no heatmap."}
            </p>
          </>
        ) : (
          <p className="control-note">Loading the model list…</p>
        )}
      </section>

      <section className="control">
        <h2 className="control-title">Input</h2>
        <Segmented
          block
          label="Input"
          options={INPUT_MODES}
          value={useWebcam ? "webcam" : "file"}
          onChange={(mode) => {
            if ((mode === "webcam") !== useWebcam) onToggleWebcam();
          }}
        />
      </section>
    </>
  );
}
