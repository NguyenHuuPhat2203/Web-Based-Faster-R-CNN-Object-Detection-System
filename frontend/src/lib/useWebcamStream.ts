import { useCallback, useEffect, useRef, useState } from "react";
import { useIsMounted } from "./useIsMounted";

export type WebcamState = "init" | "requesting" | "active" | "denied" | "error";

/** Camera permission and MediaStream lifecycle; the stream is attached to `videoRef` and stopped on unmount. */
export function useWebcamStream() {
  const [state, setState] = useState<WebcamState>("init");
  const [stream, setStream] = useState<MediaStream | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const mountedRef = useIsMounted();

  const start = useCallback(async () => {
    setState("requesting");
    try {
      const s = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      });
      if (!mountedRef.current) {
        s.getTracks().forEach((t) => t.stop()); // unmounted while the permission prompt was open
        return;
      }
      setStream(s);
      setState("active");
    } catch (err) {
      if (!mountedRef.current) return;
      const name = err instanceof DOMException ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setState("denied");
      } else {
        setState("error");
      }
    }
  }, [mountedRef]);

  /** Release the camera, if held, and return to the start screen. */
  const stop = useCallback(() => {
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      setStream(null);
    }
    setState("init");
  }, [stream]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (stream) stream.getTracks().forEach((t) => t.stop());
    };
  }, [stream]);

  useEffect(() => {
    const video = videoRef.current;
    if (video && stream) {
      video.srcObject = stream;
      video.play().catch(() => {});
    }
  }, [stream]);

  return { state, videoRef, start, stop };
}
