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

/** Stage content while the camera is off or unusable: a message and one action. */
function CameraMessage({ icon, title, hint, children }: {
  icon: ReactNode;
  title: string;
  hint: string;
  children: ReactNode;
}) {
  return (
    <>
      <div className="stage-bar">
        <span className="stage-title muted">Webcam</span>
      </div>
      <div className="stage-view">
        <div className="stage-message">
          {icon}
          <p className="stage-message-title">{title}</p>
          <p className="muted">{hint}</p>
          {children}
        </div>
      </div>
    </>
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
      <CameraMessage
        icon={<Camera size={28} />}
        title="Point the camera at a printed or on-screen slice"
        hint="The browser asks for camera access first. Frames are sent only when you press Capture."
      >
        <button className="btn btn-primary" onClick={start}>
          Start the camera
        </button>
      </CameraMessage>
    );
  }

  if (state === "requesting") {
    return (
      <CameraMessage
        icon={<span className="spinner spinner-lg" />}
        title="Waiting for camera access"
        hint="Allow the camera in the browser prompt."
      >
        {null}
      </CameraMessage>
    );
  }

  if (state === "denied" || state === "error") {
    const denied = state === "denied";
    return (
      <CameraMessage
        icon={denied ? <CameraOff size={28} /> : <AlertCircle size={28} />}
        title={denied ? "Camera access is blocked" : "No camera is available"}
        hint={
          denied
            ? "Allow the camera for this site in the browser settings, then try again."
            : "Connect a camera or close other apps that use it, then try again."
        }
      >
        <button className="btn" onClick={stop}>
          <RotateCcw size={16} /> Try again
        </button>
      </CameraMessage>
    );
  }

  return (
    <>
      <div className="stage-bar">
        <span className="stage-title">Webcam</span>
        <span className="live-badge">Live</span>
      </div>
      <div className="stage-view">
        <div className="webcam-viewfinder">
          <video ref={videoRef} autoPlay playsInline muted />
          <canvas ref={canvasOverlayRef} />
        </div>
      </div>
      <div className="stage-bar stage-tools">
        <button className="btn btn-primary btn-sm" onClick={captureAndPredict} disabled={capturing || !model}>
          {capturing ? <span className="spinner spinner-sm" /> : <Camera size={16} />}
          {capturing ? "Detecting…" : "Capture and detect"}
        </button>
        <button className="btn btn-sm stage-tools-end" onClick={stopCamera}>
          Stop the camera
        </button>
      </div>
    </>
  );
}
