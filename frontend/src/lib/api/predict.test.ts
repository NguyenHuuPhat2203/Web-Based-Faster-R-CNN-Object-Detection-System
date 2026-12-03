import { describe, expect, it } from "vitest";
import { predictEndpoint } from "./predict";

describe("predictEndpoint", () => {
  it("v2 uses the generic route for any model id and always sends explain", () => {
    expect(predictEndpoint("v2", "yolov8", 0.3, false)).toBe(
      "/v2/predict/yolov8?threshold=0.3&explain=false",
    );
    expect(predictEndpoint("v2", "faster-rcnn", 0.5, true)).toBe(
      "/v2/predict/faster-rcnn?threshold=0.5&explain=true",
    );
  });

  it("v2 encodes the model id as one path segment", () => {
    expect(predictEndpoint("v2", "a/b c", 0.5, false)).toContain("/v2/predict/a%2Fb%20c?");
  });

  it("v1 rollback maps the two legacy models", () => {
    expect(predictEndpoint("v1", "faster-rcnn", 0.5, true)).toBe("/predict?threshold=0.5");
    expect(predictEndpoint("v1", "yolov8", 0.5, false)).toBe("/predict-yolo?threshold=0.5");
  });

  it("v1 rejects any other model, including Object.prototype names", () => {
    expect(() => predictEndpoint("v1", "rtdetr", 0.5, false)).toThrow(/not available on the v1 API/);
    expect(() => predictEndpoint("v1", "toString", 0.5, false)).toThrow(/not available/);
  });
});
