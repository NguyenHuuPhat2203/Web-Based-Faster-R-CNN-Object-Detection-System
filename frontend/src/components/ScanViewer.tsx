import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Download, Ruler, Thermometer } from "lucide-react";
import type { PredictionResult } from "../lib/api/predict";
import { downloadBlob } from "../lib/download";
import { drawScan, isAnnotated } from "../lib/drawScan";
import { scanNumber } from "../lib/format";
import {
  canvasPointFromEvent,
  clearMeasurements,
  measureClick,
  type MeasureState,
} from "../lib/scanViewer";
import { Segmented } from "./Segmented";

type ViewMode = "original" | "annotated" | "split";

const VIEW_MODES: { value: ViewMode; label: string }[] = [
  { value: "annotated", label: "Annotated" },
  { value: "original", label: "Original" },
  { value: "split", label: "Side by side" },
];

const EMPTY_MEASURE: MeasureState = { start: null, list: [] };

interface ScanViewerProps {
  imageUrl: string;
  results: PredictionResult | null;
  threshold: number;
  fileName: string;
  /** Saved scan id; null until the detector has stored it. */
  scanId: number | null;
  /** Model and version that produced `results`, for the corner readout. */
  modelLabel: string;
}

// The parent re-keys this component per scan, so every state below starts fresh for a new image.
export function ScanViewer({ imageUrl, results, threshold, fileName, scanId, modelLabel }: ScanViewerProps) {
  const [viewMode, setViewMode] = useState<ViewMode>("annotated");
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [decodedHeatmap, setDecodedHeatmap] = useState<{ src: string; img: HTMLImageElement } | null>(null);
  const [measuring, setMeasuring] = useState(false);
  const [measure, setMeasure] = useState<MeasureState>(EMPTY_MEASURE);
  const [size, setSize] = useState<{ width: number; height: number } | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);

  // Decode the heatmap once per result instead of on every redraw.
  const heatmap = results?.heatmap;
  useEffect(() => {
    if (!heatmap) return;
    let cancelled = false;
    const img = new window.Image();
    img.onload = () => {
      if (!cancelled) setDecodedHeatmap({ src: heatmap, img });
    };
    img.src = `data:image/png;base64,${heatmap}`;
    return () => {
      cancelled = true;
    };
  }, [heatmap]);
  const heatmapImg = heatmap && decodedHeatmap?.src === heatmap ? decodedHeatmap.img : null;

  // Everything drawn except the live measurement preview.
  const overlays = useMemo(
    () => ({
      boxes: results?.boxes ?? [],
      labels: results?.labels ?? [],
      scores: results?.scores ?? [],
      label_names: results?.label_names,
      threshold,
      heatmap: showHeatmap ? heatmapImg : null,
      measurements: measure.list,
    }),
    [results, threshold, showHeatmap, heatmapImg, measure.list],
  );

  const render = useCallback((current?: { x: number; y: number }) => {
    const img = imgRef.current;
    const ctx = canvasRef.current?.getContext("2d");
    if (!img || !img.naturalWidth || !ctx) return;
    const start = measure.start;
    drawScan(ctx, img, {
      ...overlays,
      measureStart: start
        ? { x1: start.x, y1: start.y, x2: current?.x ?? start.x, y2: current?.y ?? start.y }
        : null,
    });
  }, [overlays, measure.start]);

  // viewMode is not read by render: switching it shows or hides the canvas, which needs a redraw.
  useEffect(() => {
    render();
  }, [render, viewMode]);

  const handleImageLoad = () => {
    const img = imgRef.current;
    if (img) setSize({ width: img.naturalWidth, height: img.naturalHeight });
    render();
  };

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!measuring || !canvasRef.current) return;
    setMeasure((prev) => measureClick(prev, canvasPointFromEvent(e, canvasRef.current!)));
  };

  const handleCanvasMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!measuring || !measure.start || !canvasRef.current) return;
    render(canvasPointFromEvent(e, canvasRef.current));
  };

  const downloadPng = () => {
    // Named by the saved scan number; "scan" until the detector has stored it.
    const name = scanId ? scanNumber(scanId) : "scan";
    const kind = isAnnotated(overlays) ? "annotated" : "original";
    canvasRef.current?.toBlob((blob) => {
      if (blob) downloadBlob(blob, `${name}-${kind}.png`);
    });
  };

  const showCanvas = Boolean(results) && viewMode !== "original";
  const showImage = !results || viewMode !== "annotated";

  return (
    <>
      <div className="stage-bar">
        <span className="stage-title">{fileName}</span>
        {results && (
          <Segmented label="View" options={VIEW_MODES} value={viewMode} onChange={setViewMode} />
        )}
      </div>

      <div className={`stage-view${viewMode === "split" && results ? " split" : ""}`}>
        <img
          ref={imgRef}
          src={imageUrl}
          alt={`MRI slice ${fileName}`}
          hidden={!showImage}
          onLoad={handleImageLoad}
        />
        <canvas
          ref={canvasRef}
          hidden={!showCanvas}
          className={measuring ? "measuring" : undefined}
          onClick={handleCanvasClick}
          onMouseMove={handleCanvasMove}
        />
        {results && (
          <>
            <span className="readout readout-tl">{scanId ? scanNumber(scanId) : "Not saved"}</span>
            <span className="readout readout-tr">{modelLabel}</span>
            {size && (
              <span className="readout readout-bl">
                {size.width} × {size.height} px
              </span>
            )}
            <span className="readout readout-br">Threshold {Math.round(threshold * 100)}%</span>
          </>
        )}
      </div>

      {results && (
        <div className="stage-bar stage-tools">
          {results.heatmap && (
            <button
              className="btn btn-sm"
              aria-pressed={showHeatmap}
              onClick={() => setShowHeatmap(!showHeatmap)}
            >
              <Thermometer size={16} /> Heatmap
            </button>
          )}
          <button
            className="btn btn-sm"
            aria-pressed={measuring}
            onClick={() => {
              setMeasuring(!measuring);
              setMeasure((prev) => ({ ...prev, start: null }));
            }}
          >
            <Ruler size={16} /> Measure
          </button>
          {measure.list.length > 0 && (
            <button className="btn btn-sm" onClick={() => setMeasure(clearMeasurements())}>
              Clear measurements
            </button>
          )}
          <button className="btn btn-sm stage-tools-end" onClick={downloadPng}>
            <Download size={16} /> Download PNG
          </button>
        </div>
      )}
    </>
  );
}
