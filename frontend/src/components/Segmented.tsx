import type { ReactNode } from "react";

interface SegmentedProps<T extends string> {
  /** Accessible name of the group. */
  label: string;
  options: { value: T; label: ReactNode }[];
  value: T;
  onChange: (value: T) => void;
  disabled?: boolean;
  /** Stretch to the container's width. */
  block?: boolean;
}

/** One choice among a few, each a pressed-state button. */
export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  disabled,
  block,
}: SegmentedProps<T>) {
  return (
    <div className={`segmented${block ? " segmented-block" : ""}`} role="group" aria-label={label}>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          aria-pressed={o.value === value}
          disabled={disabled}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
