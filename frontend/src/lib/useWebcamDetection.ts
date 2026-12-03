import { useCallback, useState } from "react";
import { messageOf } from "./api/http";
import { predict, type ModelType, type PredictionResult } from "./api/predict";
import { useIsMounted } from "./useIsMounted";

/** Last analysed webcam frame; boxes are in that frame's pixel space. */
export interface WebcamShot {
  result: PredictionResult;
  width: number;
  height: number;
}

interface WebcamDetectionOptions {
  model: ModelType | null;
  threshold: number;
  onResult: (result: PredictionResult) => void;
  onError: (error: string) => void;
}

/** Grabs the current video frame, sends it to the detector and keeps the last analysed shot. */
export function useWebcamDetection({ model, threshold, onResult, onError }: WebcamDetectionOptions) {
  const [capturing, setCapturing] = useState(false);
  const [shot, setShot] = useState<WebcamShot | null>(null);
  const mountedRef = useIsMounted();

  const capture = useCallback(
    async (video: HTMLVideoElement) => {
      if (!model || !video.videoWidth || capturing) return;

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
    },
    [capturing, threshold, model, onResult, onError, mountedRef],
  );

  const clearShot = useCallback(() => setShot(null), []);

  return { capturing, shot, capture, clearShot };
}
