import { requestJson } from "./http";

/** One entry of the server's detection-model catalog. */
export interface ModelInfo {
  /** Id used in routes, history filters and `PredictionResult.model_type`. */
  model_type: string;
  model_version: string;
  display_name: string;
  /** The model can return a Grad-CAM heatmap. */
  explainable: boolean;
}

// One request per page load; a failed request is forgotten so the next caller retries.
let catalog: Promise<ModelInfo[]> | null = null;

/** Models in the server's order of preference (first = default). */
export function listModels(): Promise<ModelInfo[]> {
  if (!catalog) {
    catalog = requestJson<{ models: ModelInfo[] }>("/v2/models", "Failed to load models")
      .then((body) => body.models)
      .catch((err) => {
        catalog = null;
        throw err;
      });
  }
  return catalog;
}
