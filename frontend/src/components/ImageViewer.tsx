import { useEffect, useRef, useState } from "react";
import { X, Download, FileText, AlertCircle } from "lucide-react";
import { type PredictionResult } from "../lib/api/predict";
import { DEFAULT_CONFIDENCE, displayLabel, visibleDetections } from "../lib/detections";
import { downloadBlob } from "../lib/download";
import { drawScan } from "../lib/drawScan";
import { useScanImage } from "../lib/useScanImage";
import { ConfidenceSlider } from "./ConfidenceSlider";

interface ImageViewerProps {
  imageId: number;
  results: PredictionResult | null;
  onClose: () => void;
}

export function ImageViewer({ imageId, results, onClose }: ImageViewerProps) {
  const [imageReady, setImageReady] = useState(false);
  const [threshold, setThreshold] = useState(DEFAULT_CONFIDENCE);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const { blobUrl, loading, error, results: effectiveResults, downloadImageReport } = useScanImage(imageId, results);
  const visible = effectiveResults ? visibleDetections(effectiveResults, threshold) : [];
  const topDetection = visible.reduce<(typeof visible)[number] | null>(
    (best, d) => (!best || d.score > best.score ? d : best),
    null,
  );

  // A new image must decode again before it can be drawn.
  useEffect(() => setImageReady(false), [imageId]);

  // Draw the scan (annotated when results exist) once the image has decoded.
  useEffect(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    const ctx = canvas?.getContext("2d");
    if (!imageReady || !img || !ctx) return;
    drawScan(ctx, img, {
      boxes: effectiveResults?.boxes ?? [],
      labels: effectiveResults?.labels ?? [],
      scores: effectiveResults?.scores ?? [],
      label_names: effectiveResults?.label_names,
      threshold,
    });
  }, [effectiveResults, imageReady, threshold]);

  const handleDownloadAnnotated = () => {
    canvasRef.current?.toBlob((blob) => {
      if (blob) downloadBlob(blob, `scan-${imageId}.png`);
    });
  };

  return (
    <div className="viewer-overlay" onClick={onClose}>
      <div className="viewer-modal" onClick={(e) => e.stopPropagation()}>
        {/* Close button at top-left */}
        <button className="viewer-close" onClick={onClose} title="Close">
          <X size={20} />
        </button>

        {/* Toolbar */}
        <div className="viewer-toolbar">
          <button className="btn btn-tiny" onClick={handleDownloadAnnotated} title="Download Annotated">
            <Download size={14} /> Download
          </button>
          <button className="btn btn-tiny" onClick={downloadImageReport} title="Download Report">
            <FileText size={14} /> Report
          </button>
          <label className="threshold-label" style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            Conf: <strong>{(threshold * 100).toFixed(0)}%</strong>
            <ConfidenceSlider value={threshold} onChange={setThreshold} style={{ width: "7rem" }} />
          </label>
        </div>

        {/* Image area */}
        <div className="viewer-content">
          {loading && (
            <div className="viewer-status">
              <div className="spinner" />
              <p>Loading image&hellip;</p>
            </div>
          )}
          {error && (
            <div className="viewer-status">
              <AlertCircle size={24} />
              <p>{error}</p>
            </div>
          )}
          {blobUrl && (
            <>
              <img
                ref={imgRef}
                src={blobUrl}
                alt="Scan"
                style={{ display: "none" }}
                onLoad={() => setImageReady(true)}
              />
              <canvas ref={canvasRef} className="viewer-canvas" />
            </>
          )}
        </div>

        {/* Detection summary */}
        {topDetection && (
          <div className="viewer-summary">
            <p><strong>{visible.length}</strong> detection{visible.length !== 1 ? "s" : ""}</p>
            <p>Top class: <strong>{displayLabel(topDetection.labelName)}</strong></p>
          </div>
        )}
      </div>
    </div>
  );
}
