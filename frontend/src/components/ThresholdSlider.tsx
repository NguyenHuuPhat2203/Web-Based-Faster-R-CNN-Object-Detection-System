import {
  THRESHOLD_MAX,
  SCORE_FLOOR,
  THRESHOLD_STEP,
} from "../lib/detections";

interface ThresholdSliderProps {
  value: number;
  onChange: (value: number) => void;
  /** Accessible name when no visible label points at the slider. */
  label?: string;
  id?: string;
}

/** Client-side threshold filter; the range matches what the server returns. */
export function ThresholdSlider({ value, onChange, label, id }: ThresholdSliderProps) {
  return (
    <input
      id={id}
      type="range"
      min={SCORE_FLOOR}
      max={THRESHOLD_MAX}
      step={THRESHOLD_STEP}
      value={value}
      aria-label={label}
      aria-valuetext={`${Math.round(value * 100)}%`}
      onChange={(e) => onChange(parseFloat(e.target.value))}
      className="range"
    />
  );
}
