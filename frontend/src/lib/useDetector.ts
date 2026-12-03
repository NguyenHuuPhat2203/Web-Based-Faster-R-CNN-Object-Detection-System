import { useCallback, useEffect, useRef, useState } from "react";
import { messageOf } from "./api/http";
import { downloadReport } from "./api/images";
import { predict, type PredictionResult } from "./api/predict";
import { DEFAULT_CONFIDENCE } from "./detections";
import { useModels } from "./useModels";

/** State and actions of the detector page: selected scan, prediction lifecycle, report download. */
export function useDetector() {
  const [useWebcam, setUseWebcam] = useState(false);
  const [scan, setScan] = useState<{ file: File; url: string } | null>(null);
  const [loadingPred, setLoadingPred] = useState(false);
  const [results, setResults] = useState<PredictionResult | null>(null);
  const [detectError, setDetectError] = useState("");
  const [threshold, setThreshold] = useState(DEFAULT_CONFIDENCE);
  const { models, error: modelsError } = useModels();
  const [modelId, setModelId] = useState<string | null>(null);
  // The server lists models by preference: the first is the default until the user picks one.
  const model = models.find((m) => m.model_type === modelId) ?? models[0] ?? null;
  const [latestImageId, setLatestImageId] = useState<number | null>(null);
  const image = scan?.file ?? null;
  const preview = scan?.url ?? null;
  const imageFileName = scan?.file.name ?? "";
  // Identifies the latest detect request so a stale response cannot overwrite a newer scan.
  const runId = useRef(0);

  // The selected file's object URL lives until the file is replaced, cleared or the page unmounts.
  useEffect(() => (scan ? () => URL.revokeObjectURL(scan.url) : undefined), [scan]);

  const clearOutcome = () => {
    runId.current += 1;
    setLoadingPred(false);
    setResults(null);
    setDetectError("");
    setLatestImageId(null);
  };

  const loadFile = (file: File) => {
    clearOutcome();
    setScan({ file, url: URL.createObjectURL(file) });
  };

  const reset = () => {
    clearOutcome();
    setScan(null);
  };

  const toggleWebcam = () => {
    setUseWebcam(!useWebcam);
    reset();
  };

  const acceptResult = useCallback((result: PredictionResult) => {
    setResults(result);
    setLatestImageId(result.image_id ?? null);
  }, []);

  const detect = async () => {
    if (!image || !model) return;
    const id = ++runId.current;
    setDetectError("");
    setLoadingPred(true);
    setLatestImageId(null);
    try {
      const data = await predict(image, threshold, model.model_type, {
        explain: model.explainable,
      });
      if (id !== runId.current) return;
      acceptResult(data);
    } catch (err) {
      if (id === runId.current) setDetectError(messageOf(err, "Detection failed"));
    } finally {
      if (id === runId.current) setLoadingPred(false);
    }
  };

  const downloadLatestReport = async () => {
    if (!latestImageId) return;
    try {
      await downloadReport(latestImageId);
    } catch (err) {
      setDetectError(messageOf(err, "Failed to generate report"));
    }
  };

  return {
    useWebcam,
    toggleWebcam,
    preview,
    imageFileName,
    loadingPred,
    results,
    detectError,
    setDetectError,
    threshold,
    setThreshold,
    model,
    models,
    modelsError,
    setModel: setModelId,
    latestImageId,
    loadFile,
    reset,
    acceptResult,
    detect,
    downloadLatestReport,
  };
}
