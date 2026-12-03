import { describe, expect, it } from "vitest";
import { confirmedDetections, type ScanInfo } from "./api/images";
import type { ModelInfo } from "./api/models";
import { filterHistory, otherModel, sequenceLabel } from "./historyList";

function scanInfo(over: Partial<ScanInfo> & Pick<ScanInfo, "id" | "original_name">): ScanInfo {
  return {
    mime_type: "image/png",
    uploaded_at: "2026-01-02T00:00:00Z",
    width: 8,
    height: 8,
    file_size: 10,
    model_type: "faster-rcnn",
    model_version: "v1",
    threshold: 0.5,
    detections: [],
    ...over,
  };
}

const rows: ScanInfo[] = [
  scanInfo({
    id: 1,
    original_name: "t1_scan.png",
    uploaded_at: "2026-01-01T00:00:00Z",
    model_type: "faster-rcnn",
    detections: [{ label: 1, label_name: "t", score: 0.9, x1: 0, y1: 0, x2: 1, y2: 1 }],
  }),
  scanInfo({
    id: 2,
    original_name: "flair.png",
    uploaded_at: "2026-01-03T00:00:00Z",
    model_type: "yolov8",
    detections: [],
  }),
];

describe("filterHistory", () => {
  it("filters by filename", () => {
    const out = filterHistory(rows, {
      search: "flair",
      model: "all",
      detections: "all",
      sort: "newest",
    });
    expect(out.map((r) => r.id)).toEqual([2]);
  });

  it("filters by model and detection presence", () => {
    const out = filterHistory(rows, {
      search: "",
      model: "faster-rcnn",
      detections: "with",
      sort: "newest",
    });
    expect(out.map((r) => r.id)).toEqual([1]);
  });

  it("sorts oldest first", () => {
    const out = filterHistory(rows, {
      search: "",
      model: "all",
      detections: "all",
      sort: "oldest",
    });
    expect(out.map((r) => r.id)).toEqual([1, 2]);
  });
});

describe("otherModel", () => {
  const model = (model_type: string): ModelInfo => ({
    model_type,
    model_version: "v1",
    display_name: model_type.toUpperCase(),
    explainable: false,
  });
  const catalog = [model("a"), model("b"), model("c")];

  it("picks the first catalog model that differs from the current one", () => {
    expect(otherModel(catalog, "a")?.model_type).toBe("b");
    expect(otherModel(catalog, "c")?.model_type).toBe("a");
  });

  it("falls back to the default model when the current one is unknown", () => {
    expect(otherModel(catalog, null)?.model_type).toBe("a");
    expect(otherModel(catalog, "retired")?.model_type).toBe("a");
  });

  it("has no alternative with a single-model or empty catalog", () => {
    expect(otherModel([model("a")], "a")).toBeUndefined();
    expect(otherModel([], "a")).toBeUndefined();
  });
});

describe("confirmedDetections", () => {
  const detection = (score: number) => ({
    label: 2, label_name: "positive", score, x1: 0, y1: 0, x2: 1, y2: 1,
  });
  const scanWith = (threshold: number | null) =>
    ({ threshold, detections: [detection(0.9), detection(0.2)] }) as unknown as ScanInfo;

  it("drops detections stored below the scan threshold", () => {
    expect(confirmedDetections(scanWith(0.5))).toHaveLength(1);
  });

  it("keeps everything when the threshold is unknown", () => {
    expect(confirmedDetections(scanWith(null))).toHaveLength(2);
  });
});

describe("sequenceLabel", () => {
  it("names the sequence from the filename, case-insensitively", () => {
    expect(sequenceLabel("Patient_FLAIR.png")).toBe("FLAIR");
    expect(sequenceLabel("scan-t2.jpg")).toBe("T2");
  });

  it("returns null for unrecognised names", () => {
    expect(sequenceLabel("scan.png")).toBeNull();
  });
});
