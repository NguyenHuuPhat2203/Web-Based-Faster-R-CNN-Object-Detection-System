import { useRef, useEffect, type ReactNode } from "react";
import { Camera, CameraOff, AlertCircle, RotateCcw } from "lucide-react";
import type { PredictionResult, ModelType } from "../lib/api/predict";
import { drawDetections } from "../lib/drawScan";
import { useWebcamDetection } from "../lib/useWebcamDetection";
import { useWebcamStream } from "../lib/useWebcamStream";

interface WebcamCaptureProps {
  /** Null until the model catalog has loaded. */
  model: ModelType | null;
  threshold: number;
  onResult: (result: PredictionResult) => void;
  onError: (error: string) => void;
}

/** Message and Retry button shown when the camera cannot be used. */
function CameraProblem({ icon, title, hint, onRetry }: {
  icon: ReactNode;
  title: string;
  hint: string;
  onRetry: () => void;
}) {
  return (
    <div className="webcam-status">
      {icon}
      <p><strong>{title}</strong></p>
      <p className="text-muted">{hint}</p>
      <button className="btn btn-secondary webcam-retry" onClick={onRetry}>
        <RotateCcw size={16} /> Retry
      </button>
    </div>
  );
}

export function WebcamCapture({ model, threshold, onResult, onError }: WebcamCaptureProps) {
  const { state, videoRef, start, stop } = useWebcamStream();
  const { capturing, shot, capture, clearShot } = useWebcamDetection({ model, threshold, onResult, onError });
  const canvasOverlayRef = useRef<HTMLCanvasElement | null>(null);

  const stopCamera = () => {
    stop();
    clearShot();
  };

  const captureAndPredict = () => {
    if (videoRef.current) capture(videoRef.current);
  };

  /* ── Overlay: redraw on capture and whenever the confidence slider moves ── */

  useEffect(() => {
    const overlay = canvasOverlayRef.current;
    const ctx = overlay?.getContext("2d");
    if (!overlay || !ctx || !shot) return;
    overlay.width = shot.width; // also clears the previous drawing
    overlay.height = shot.height;
    drawDetections(ctx, { ...shot.result, threshold });
  }, [shot, threshold, state]);

  /* ── Render ────────────────────────────────────────────────────── */

  if (state === "init") {
    return (
      <div className="webcam-init">
        <button className="btn btn-primary" onClick={start}>
          <Camera size={20} /> Start Webcam
        </button>
      </div>
    );
  }

  if (state === "requesting") {
    return (
      <div className="webcam-status">
        <div className="spinner" />
        <p>Requesting camera access&hellip;</p>
      </div>
    );
  }

  if (state === "denied") {
    return (
      <CameraProblem
        icon={<CameraOff size={32} />}
        title="Camera access denied"
        hint="Please allow camera access in your browser settings and reload."
        onRetry={stop}
      />
    );
  }

  if (state === "error") {
    return (
      <CameraProblem
        icon={<AlertCircle size={32} />}
        title="Camera unavailable"
        hint="No camera found or a hardware error occurred."
        onRetry={stop}
      />
    );
  }

  return (
    <div className="webcam-active">
      <div className="webcam-viewfinder">
        <video ref={videoRef} autoPlay playsInline muted className="webcam-video" />
        <canvas ref={canvasOverlayRef} className="webcam-overlay" />
      </div>
      <div className="webcam-controls">
        <button
          className="btn btn-primary"
          onClick={captureAndPredict}
          disabled={capturing || !model}
        >
          {capturing ? (
            <><span className="spinner-small" /> Analyzing&hellip;</>
          ) : (
            <><Camera size={18} /> Capture & Detect</>
          )}
        </button>
        <button className="btn btn-secondary" onClick={stopCamera}>
          Stop Camera
        </button>
      </div>
    </div>
  );
}
