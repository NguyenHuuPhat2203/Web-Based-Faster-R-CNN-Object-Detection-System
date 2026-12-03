import { useState, useRef, useEffect, useCallback, type ReactNode } from "react";
import { Camera, CameraOff, AlertCircle, RotateCcw } from "lucide-react";
import { messageOf } from "../lib/api/http";
import { predict, type PredictionResult, type ModelType } from "../lib/api/predict";
import { drawDetections } from "../lib/drawScan";
import { useIsMounted } from "../lib/useIsMounted";
import { useWebcamStream } from "../lib/useWebcamStream";

interface WebcamCaptureProps {
  model: ModelType;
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
      <button className="btn btn-secondary" onClick={onRetry}
        style={{ width: "auto", marginTop: "0.5rem" }}>
        <RotateCcw size={16} /> Retry
      </button>
    </div>
  );
}

export function WebcamCapture({ model, threshold, onResult, onError }: WebcamCaptureProps) {
  const { state, videoRef, start, stop } = useWebcamStream();
  const [capturing, setCapturing] = useState(false);
  // Last analysed frame; boxes are in that frame's pixel space.
  const [shot, setShot] = useState<{ result: PredictionResult; width: number; height: number } | null>(null);

  const canvasOverlayRef = useRef<HTMLCanvasElement | null>(null);
  const mountedRef = useIsMounted();

  const stopCamera = () => {
    stop();
    setShot(null);
  };

  /* ── Capture frame and predict ────────────────────────────────── */

  const captureAndPredict = useCallback(async () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || capturing) return;

    setCapturing(true);
    try {
      // Draw the current video frame to a temp canvas → blob
      const tempCanvas = document.createElement("canvas");
      tempCanvas.width = video.videoWidth;
      tempCanvas.height = video.videoHeight;
      const tempCtx = tempCanvas.getContext("2d");
      if (!tempCtx) return;
      tempCtx.drawImage(video, 0, 0);

      const blob = await new Promise<Blob | null>((resolve) =>
        tempCanvas.toBlob(resolve, "image/jpeg", 0.85),
      );
      if (!blob) return;

      const file = new File([blob], `webcam-${Date.now()}.jpg`, { type: "image/jpeg" });
      const result = await predict(file, threshold, model, { explain: false });

      if (!mountedRef.current) return;
      setShot({ result, width: video.videoWidth, height: video.videoHeight });
      onResult(result);
    } catch (err) {
      if (mountedRef.current) onError(messageOf(err, "Detection failed"));
    } finally {
      if (mountedRef.current) setCapturing(false);
    }
  }, [capturing, threshold, model, onResult, onError, videoRef, mountedRef]);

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
          disabled={capturing}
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
