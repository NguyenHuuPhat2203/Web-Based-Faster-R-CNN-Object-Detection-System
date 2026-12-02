import { useEffect, useRef } from "react";

/** Ref that is true while the component is mounted; survives StrictMode's effect double-run. */
export function useIsMounted() {
  const mountedRef = useRef(true);
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);
  return mountedRef;
}
