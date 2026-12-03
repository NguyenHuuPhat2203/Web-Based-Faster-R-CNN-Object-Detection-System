import { useEffect, useRef, useState } from "react";
import { X, Download, FileText } from "lucide-react";
import { type PredictionResult } from "../lib/api/predict";
import { DEFAULT_THRESHOLD, displayLabel, isTumor, visibleDetections } from "../lib/detections";
import { downloadBlob } from "../lib/download";
import { drawScan, isAnnotated } from "../lib/drawScan";
import { count, percent, scanNumber } from "../lib/format";
import { useScanImage } from "../lib/useScanImage";
import { ThresholdSlider } from "./ThresholdSlider";

interface ScanLightboxProps {
  scanId: number;
  results: PredictionResult | null;
  onClose: () => void;
}

/** A stored scan, full size on the dark stage, with its boxes at an adjustable threshold. */
export function ScanLightbox({ scanId, results, onClose }: ScanLightboxProps) {
  const [decodedUrl, setDecodedUrl] = useState<string | null>(null);
  const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const closeRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  // Keyboard focus starts inside the dialog and the page behind it stops scrolling.
  useEffect(() => {
    closeRef.current?.focus();
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, []);

  const { blobUrl, loading, error, results: effectiveResults, downloadScanReport } = useScanImage(scanId, results);
  const visible = effectiveResults ? visibleDetections(effectiveResults, threshold) : [];
  const strongest = visible.reduce<(typeof visible)[number] | null>(
    (best, d) => (!best || d.score > best.score ? d : best),
    null,
  );

  // A new image (new object URL) must decode again before it can be drawn.
  const imageReady = blobUrl !== null && decodedUrl === blobUrl;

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
    const annotated = effectiveResults && isAnnotated({ scores: effectiveResults.scores, threshold });
    const kind = annotated ? "annotated" : "original";
    canvasRef.current?.toBlob((blob) => {
      if (blob) downloadBlob(blob, `${scanNumber(scanId)}-${kind}.png`);
    });
  };

  return (
    <div className="lightbox" onClick={onClose}>
      <div
        className="lightbox-panel stage"
        role="dialog"
        aria-modal="true"
        aria-labelledby="lightbox-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="stage-bar">
          <h2 className="stage-title mono" id="lightbox-title">
            {scanNumber(scanId)}
          </h2>
          <div className="lightbox-tools">
            <label className="lightbox-threshold">
              Threshold
              <ThresholdSlider value={threshold} onChange={setThreshold} />
              <output className="num">{Math.round(threshold * 100)}%</output>
            </label>
            <button className="btn btn-sm" onClick={handleDownloadAnnotated} disabled={!imageReady}>
              <Download size={16} /> Download PNG
            </button>
            <button className="btn btn-sm" onClick={downloadScanReport}>
              <FileText size={16} /> Download report
            </button>
            <button ref={closeRef} className="btn btn-sm btn-icon" onClick={onClose} aria-label="Close">
              <X size={18} />
            </button>
          </div>
        </div>

        <div className="lightbox-view">
          {loading && <span className="spinner spinner-lg" role="status" aria-label="Loading the scan" />}
          {error && (
            <p className="notice notice-error" role="alert">
              {error}
            </p>
          )}
          {blobUrl && (
            <>
              <img ref={imgRef} src={blobUrl} alt="" hidden onLoad={() => setDecodedUrl(blobUrl)} />
              <canvas ref={canvasRef} role="img" aria-label={`Scan ${scanNumber(scanId)} with its detections`} />
            </>
          )}
        </div>

        <div className="stage-bar lightbox-foot" aria-live="polite">
          {strongest ? (
            <span className="finding-label">
              <span className={isTumor(strongest.labelName) ? "dot dot-finding" : "dot"} />
              {displayLabel(strongest.labelName)} {percent(strongest.score)}
              <span className="muted">
                {count(visible.length, "detection")} at or above {Math.round(threshold * 100)}%
              </span>
            </span>
          ) : (
            <span className="muted">
              {effectiveResults ? `No detection at or above ${Math.round(threshold * 100)}%.` : "Loading detections…"}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
