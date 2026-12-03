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

type ApiVersion = "v1" | "v2";

/** Backend API contract version. Default v2; set VITE_API_VERSION=v1 to rollback. */
const API_VERSION: ApiVersion =
  import.meta.env.VITE_API_VERSION === "v1" ? "v1" : "v2";

export interface PredictOptions {
  /** Grad-CAM heatmap, v2 only and only for explainable models. Webcam should pass false. */
  explain?: boolean;
}

function formatPredictError(message: string, res: Response): Error {
  const correlationId = res.headers.get("x-correlation-id");
  if (correlationId) {
    return new Error(`${message} (correlation_id=${correlationId})`);
  }
  return new Error(message);
}

function unwrapV2Prediction(data: unknown, res: Response): PredictionResult {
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

/** The v1 rollback only knows the two models that existed before the generic route. */
const V1_PATHS = new Map([
  ["faster-rcnn", "/predict"],
  ["yolov8", "/predict-yolo"],
]);

/** Predict endpoint with its query string. The server reads threshold only from the query. */
export function predictEndpoint(
  version: ApiVersion,
  model: ModelType,
  threshold: number,
  explain: boolean,
): string {
  const params = new URLSearchParams({ threshold: String(threshold) });
  if (version === "v2") {
    params.set("explain", String(explain));
    return `/v2/predict/${encodeURIComponent(model)}?${params}`;
  }
  const path = V1_PATHS.get(model);
  if (!path) throw new Error(`Model "${model}" is not available on the v1 API`);
  return `${path}?${params}`;
}

export async function predict(
  file: File,
  threshold: number,
  model: ModelType,
  options: PredictOptions = {},
): Promise<PredictionResult> {
  const endpoint = predictEndpoint(API_VERSION, model, threshold, options.explain ?? false);
  const formData = new FormData();
  formData.append("file", file);

  const res = await authFetch(endpoint, { method: "POST", body: formData });

  if (!res.ok) {
    throw formatPredictError(await errorDetail(res, "Prediction failed"), res);
  }

  const data = await res.json();
  return API_VERSION === "v2"
    ? unwrapV2Prediction(data, res)
    : (data as PredictionResult);
}
