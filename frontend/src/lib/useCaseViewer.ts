import { useEffect, useRef, useState } from "react";
import type { Niivue } from "@niivue/niivue";
import { listCaseViewerCases, segmentCaseViewerCase, type CaseViewerCase, type SegmentationResult } from "./api/caseViewer";
import { messageOf } from "./api/http";
import { applyView, loadCaseVolumes, type MaskSource } from "./niivueCase";

export type LoadState = "idle" | "loading" | "done" | "error";
export type SegState = "idle" | "running" | "done" | "error";

/** Case list plus the NiiVue canvas lifecycle for the selected case. */
export function useCaseViewer() {
  const [cases, setCases] = useState<CaseViewerCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<CaseViewerCase | null>(null);
  const [loadState, setLoadState] = useState<LoadState>("idle");
  const [view3d, setView3d] = useState(true);
  const [segState, setSegState] = useState<SegState>("idle");
  const [maskSource, setMaskSource] = useState<MaskSource>("expert");
  const [maskBusy, setMaskBusy] = useState(false);
  const [predictedMetrics, setPredictedMetrics] = useState<SegmentationResult | null>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nvRef = useRef<Niivue | null>(null);

  useEffect(() => {
    listCaseViewerCases()
      .then(setCases)
      .catch((err) => setError(messageOf(err, "Failed to load cases")))
      .finally(() => setLoading(false));
  }, []);

  // Runs after the canvas is mounted: create a NiiVue instance per selected case
  // (the canvas is a new element each time) and release its WebGL context on leave.
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!selected || !canvas) return;
    let cancelled = false;
    let nv: Niivue | null = null;

    setLoadState("loading");
    setView3d(true);
    setMaskSource("expert");
    setPredictedMetrics(null);
    setSegState("idle");

    (async () => {
      try {
        const { Niivue: NiivueCtor } = await import("@niivue/niivue");
        // Dynamic on purpose: keeps the ~2 MB WebGL library out of the main bundle until a case is opened.
        if (cancelled) return;
        // Black like the other scan viewports; marker-yellow crosshair.
        nv = new NiivueCtor({
          dragAndDropEnabled: false,
          backColor: [0, 0, 0, 1],
          crosshairColor: [0.965, 0.878, 0.086, 1],
        });
        await nv.attachToCanvas(canvas);
        if (cancelled) return;
        await loadCaseVolumes(nv, selected.case_id, "expert");
        if (cancelled) return;
        nvRef.current = nv;
        applyView(nv, true);
        setLoadState("done");
      } catch (err) {
        if (cancelled) return;
        setError(messageOf(err, "Failed to load volume"));
        setLoadState("error");
      }
    })();

    return () => {
      cancelled = true;
      nv?.cleanup();
      nvRef.current = null;
    };
  }, [selected]);

  const selectCase = (c: CaseViewerCase) => {
    setError("");
    setSelected(c);
  };

  const closeCase = () => {
    setSelected(null);
    setLoadState("idle");
  };

  const setView = (to3d: boolean) => {
    const nv = nvRef.current;
    if (!nv) return;
    setView3d(to3d);
    applyView(nv, to3d);
  };

  /** Swap the mask volume; ignores the result if the case was closed meanwhile. */
  const showMask = async (nv: Niivue, caseId: string, source: MaskSource) => {
    await loadCaseVolumes(nv, caseId, source);
    if (nvRef.current !== nv) return false;
    setMaskSource(source);
    applyView(nv, view3d);
    return true;
  };

  const runSegmentation = async () => {
    const nv = nvRef.current;
    if (!nv || !selected || segState === "running" || maskBusy) return;
    setSegState("running");
    setError("");
    try {
      const metrics = await segmentCaseViewerCase(selected.case_id);
      if (nvRef.current !== nv) return;
      setPredictedMetrics(metrics);
      if (await showMask(nv, selected.case_id, "predicted")) setSegState("done");
    } catch (err) {
      if (nvRef.current !== nv) return;
      setError(messageOf(err, "Segmentation failed"));
      setSegState("error");
    }
  };

  const switchMask = async (source: MaskSource) => {
    const nv = nvRef.current;
    if (!nv || !selected || source === maskSource || maskBusy || segState === "running") return;
    if (source === "predicted" && !predictedMetrics) {
      await runSegmentation();
      return;
    }
    setMaskBusy(true);
    setError("");
    try {
      await showMask(nv, selected.case_id, source);
    } catch (err) {
      if (nvRef.current === nv) setError(messageOf(err, "Failed to switch mask"));
    } finally {
      setMaskBusy(false);
    }
  };

  const volumes =
    selected && maskSource === "predicted" && predictedMetrics
      ? predictedMetrics.volumes_cm3
      : selected?.volumes_cm3;

  return {
    cases,
    loading,
    error,
    selected,
    loadState,
    view3d,
    segState,
    maskSource,
    maskBusy,
    predictedMetrics,
    volumes,
    canvasRef,
    selectCase,
    closeCase,
    setView,
    runSegmentation,
    switchMask,
  };
}
