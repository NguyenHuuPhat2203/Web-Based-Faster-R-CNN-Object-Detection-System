import { useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { downloadReport, fetchImageBlob, imageToPredictionResult, listImages } from "./api/images";
import type { PredictionResult } from "./api/predict";

/**
 * A stored scan for the viewer: its protected image as an object URL, its detections
 * (the given in-memory results, else those persisted on the backend) and the report download.
 */
export function useScanImage(imageId: number, results: PredictionResult | null) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [fallbackResults, setFallbackResults] = useState<PredictionResult | null>(null);

  // When opened via URL (deep link / refresh) no in-memory results exist;
  // fall back to the detections persisted on the backend.
  useEffect(() => {
    setFallbackResults(null);
    if (results) return;
    let cancelled = false;
    listImages()
      .then((images) => {
        const img = images.find((i) => i.id === imageId);
        if (!cancelled && img) {
          setFallbackResults(imageToPredictionResult(img));
        }
      })
      .catch(() => {
        // Annotations are optional; the raw image still renders.
      });
    return () => {
      cancelled = true;
    };
  }, [imageId, results]);

  // Protected image: fetch with the Bearer token and own the object URL's lifetime.
  useEffect(() => {
    let cancelled = false;
    let url: string | null = null;
    setBlobUrl(null);
    setError("");
    setLoading(true);
    fetchImageBlob(imageId)
      .then((blob) => {
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        setBlobUrl(url);
      })
      .catch((err) => {
        if (!cancelled) setError(messageOf(err, "Failed to load image"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [imageId]);

  const downloadImageReport = async () => {
    try {
      await downloadReport(imageId);
    } catch (err) {
      setError(messageOf(err, "Failed to generate report"));
    }
  };

  return { blobUrl, loading, error, results: results ?? fallbackResults, downloadImageReport };
}
