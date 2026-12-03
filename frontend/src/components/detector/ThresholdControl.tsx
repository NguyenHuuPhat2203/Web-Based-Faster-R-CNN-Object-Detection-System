import { ConfidenceSlider } from "../ConfidenceSlider";

interface ThresholdControlProps {
  value: number;
  onChange: (value: number) => void;
}

export function ThresholdControl({ value, onChange }: ThresholdControlProps) {
  return (
    <section className="control">
      <div className="control-head">
        <label className="control-title" htmlFor="threshold">
          Confidence threshold
        </label>
        <output className="control-value num" htmlFor="threshold">
          {Math.round(value * 100)}%
        </output>
      </div>
      <ConfidenceSlider id="threshold" value={value} onChange={onChange} />
      <p className="control-note">
        Boxes scored below this are hidden. The value you detect with is saved with the scan.
      </p>
    </section>
  );
}
