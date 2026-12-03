import { useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { downloadReport, fetchImageBlob, imageToPredictionResult, listImages } from "./api/images";
import type { PredictionResult } from "./api/predict";

/** Outcome of loading one image; ignored once the viewer shows a different `id`. */
interface LoadedImage {
  id: number;
  blobUrl: string | null;
  error: string;
}

/**
 * A stored scan for the viewer: its protected image as an object URL, its detections
 * (the given in-memory results, else those persisted on the backend) and the report download.
 */
export function useScanImage(imageId: number, results: PredictionResult | null) {
  const [loaded, setLoaded] = useState<LoadedImage | null>(null);
  const [fallback, setFallback] = useState<{ id: number; results: PredictionResult } | null>(null);

  // When opened via URL (deep link / refresh) no in-memory results exist;
  // fall back to the detections persisted on the backend.
  useEffect(() => {
    if (results) return;
    let cancelled = false;
    listImages()
      .then((images) => {
        const img = images.find((i) => i.id === imageId);
        if (!cancelled && img) {
          setFallback({ id: imageId, results: imageToPredictionResult(img) });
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
    fetchImageBlob(imageId)
      .then((blob) => {
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        setLoaded({ id: imageId, blobUrl: url, error: "" });
      })
      .catch((err) => {
        if (!cancelled) {
          setLoaded({ id: imageId, blobUrl: null, error: messageOf(err, "Failed to load image") });
        }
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
      const error = messageOf(err, "Failed to generate report");
      setLoaded((prev) => ({ id: imageId, blobUrl: prev?.id === imageId ? prev.blobUrl : null, error }));
    }
  };

  const current = loaded?.id === imageId ? loaded : null;
  const persisted = fallback?.id === imageId ? fallback.results : null;
  return {
    blobUrl: current?.blobUrl ?? null,
    loading: !current,
    error: current?.error ?? "",
    results: results ?? persisted,
    downloadImageReport,
  };
}
