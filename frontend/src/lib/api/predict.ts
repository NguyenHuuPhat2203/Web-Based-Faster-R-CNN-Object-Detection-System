import { authFetch } from "../session";
import { errorDetail } from "./http";

export interface PredictionResult {
  /** xyxy in original image pixels. */
  boxes: number[][];
  labels: number[];
  scores: number[];
  label_names: string[];
  heatmap?: string | null; // base64 PNG, only for Faster R-CNN
  model_type?: string | null;
  model_version?: string | null;
  image_id?: number | null;
}

export type ModelType = "faster-rcnn" | "yolov8";

type ApiVersion = "v1" | "v2";

/** Backend API contract version. Default v2; set VITE_API_VERSION=v1 to rollback. */
const API_VERSION: ApiVersion =
  import.meta.env.VITE_API_VERSION === "v1" ? "v1" : "v2";

export interface PredictOptions {
  /** Grad-CAM for Faster R-CNN on v2 only. Webcam should pass false. */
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

export async function predict(
  file: File,
  threshold = 0.5,
  model: ModelType = "faster-rcnn",
  options: PredictOptions = {},
): Promise<PredictionResult> {
  const formData = new FormData();
  formData.append("file", file);

  // The server reads threshold only from the query string, on every endpoint.
  const params = new URLSearchParams({ threshold: String(threshold) });
  let path: string;
  if (API_VERSION === "v2") {
    if (model === "faster-rcnn") {
      params.set("explain", options.explain ? "true" : "false");
      path = "/v2/predict";
    } else {
      path = "/v2/predict/yolo";
    }
  } else {
    path = model === "yolov8" ? "/predict-yolo" : "/predict";
  }
  const endpoint = `${path}?${params.toString()}`;

  const res = await authFetch(endpoint, { method: "POST", body: formData });

  if (!res.ok) {
    throw formatPredictError(await errorDetail(res, "Prediction failed"), res);
  }

  const data = await res.json();
  return API_VERSION === "v2"
    ? unwrapV2Prediction(data, res)
    : (data as PredictionResult);
}
