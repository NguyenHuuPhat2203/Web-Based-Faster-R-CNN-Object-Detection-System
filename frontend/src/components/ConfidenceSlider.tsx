import {
  CONFIDENCE_MAX,
  CONFIDENCE_MIN,
  CONFIDENCE_STEP,
} from "../lib/detections";

interface ConfidenceSliderProps {
  value: number;
  onChange: (value: number) => void;
  /** Accessible name when no visible label points at the slider. */
  label?: string;
  id?: string;
}

/** Client-side confidence filter; the range matches what the server returns. */
export function ConfidenceSlider({ value, onChange, label, id }: ConfidenceSliderProps) {
  return (
    <input
      id={id}
      type="range"
      min={CONFIDENCE_MIN}
      max={CONFIDENCE_MAX}
      step={CONFIDENCE_STEP}
      value={value}
      aria-label={label}
      aria-valuetext={`${Math.round(value * 100)}%`}
      onChange={(e) => onChange(parseFloat(e.target.value))}
      className="range"
    />
  );
}
