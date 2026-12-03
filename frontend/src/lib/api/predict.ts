import { authFetch } from "../session";
import { errorDetail } from "./http";

export interface PredictionResult {
  /** xyxy in original image pixels. */
  boxes: number[][];
  labels: number[];
  scores: number[];
  label_names: string[];
  heatmap?: string | null; // base64 PNG, only from explainable models
  model_type?: string | null;
  model_version?: string | null;
  image_id?: number | null;
}

/** Server-defined model id (`model_type` of a catalog entry, see `listModels`). */
export type ModelType = string;

export interface PredictOptions {
  /** Grad-CAM heatmap, only for explainable models. Webcam should pass false. */
  explain?: boolean;
}

function formatPredictError(message: string, res: Response): Error {
  const correlationId = res.headers.get("x-correlation-id");
  if (correlationId) {
    return new Error(`${message} (correlation_id=${correlationId})`);
  }
  return new Error(message);
}

function unwrapPrediction(data: unknown, res: Response): PredictionResult {
  if (!data || typeof data !== "object") {
    throw formatPredictError("Invalid prediction response", res);
  }
  const body = data as {
    status?: string;
    result?: PredictionResult;
    error?: { code?: string; message?: string };
  };
  if (body.status === "ok" && body.result) {
    return body.result;
  }
  if (body.status === "error") {
    const code = body.error?.code ? `[${body.error.code}] ` : "";
    const message = body.error?.message || "Prediction failed";
    throw formatPredictError(`${code}${message}`, res);
  }
  throw formatPredictError("Unexpected prediction response shape", res);
}

/** Predict endpoint with its query string. The server reads threshold only from the query. */
export function predictEndpoint(model: ModelType, threshold: number, explain: boolean): string {
  const params = new URLSearchParams({
    threshold: String(threshold),
    explain: String(explain),
  });
  return `/predict/${encodeURIComponent(model)}?${params}`;
}

export async function predict(
  file: File,
  threshold: number,
  model: ModelType,
  options: PredictOptions = {},
): Promise<PredictionResult> {
  const endpoint = predictEndpoint(model, threshold, options.explain ?? false);
  const formData = new FormData();
  formData.append("file", file);

  const res = await authFetch(endpoint, { method: "POST", body: formData });

  if (!res.ok) {
    throw formatPredictError(await errorDetail(res, "Prediction failed"), res);
  }

  return unwrapPrediction(await res.json(), res);
}
