import { Sliders } from "lucide-react";
import { ConfidenceSlider } from "../ConfidenceSlider";

interface ThresholdRowProps {
  value: number;
  onChange: (value: number) => void;
}

export function ThresholdRow({ value, onChange }: ThresholdRowProps) {
  return (
    <div className="threshold-row">
      <Sliders size={16} />
      <span className="threshold-label">
        Confidence: <strong>{(value * 100).toFixed(0)}%</strong>
      </span>
      <ConfidenceSlider value={value} onChange={onChange} />
    </div>
  );
}
