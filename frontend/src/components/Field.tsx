import type { InputHTMLAttributes, ReactNode } from "react";

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  /** Line under the input: a rule the value must meet, or what changes. */
  hint?: ReactNode;
}

/** Labelled text input; every form in the app is built from these. */
export function Field({ label, hint, ...input }: FieldProps) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      <input className="input" {...input} />
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}
