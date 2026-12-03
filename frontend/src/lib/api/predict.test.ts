import { describe, expect, it } from "vitest";
import { predictEndpoint } from "./predict";

describe("predictEndpoint", () => {
  it("puts the model id in the path and always sends explain", () => {
    expect(predictEndpoint("yolov8", 0.3, false)).toBe(
      "/predict/yolov8?threshold=0.3&explain=false",
    );
    expect(predictEndpoint("faster-rcnn", 0.5, true)).toBe(
      "/predict/faster-rcnn?threshold=0.5&explain=true",
    );
  });

  it("encodes the model id as one path segment", () => {
    expect(predictEndpoint("a/b c", 0.5, false)).toContain("/predict/a%2Fb%20c?");
  });
});
