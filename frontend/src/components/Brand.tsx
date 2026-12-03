/** NeuroScan mark: the detection bracket around an axial brain outline with one finding. */
export function Mark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <path
        d="M4 11V4h7M21 4h7v7M28 21v7h-7M11 28H4v-7"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
      />
      <ellipse cx="16" cy="16" rx="6.2" ry="7.4" fill="none" stroke="currentColor" strokeWidth="1.8" />
      <path d="M16 8.8v14.4" stroke="currentColor" strokeWidth="1.4" />
      <circle cx="19" cy="13.8" r="2.5" fill="var(--marker)" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

/** Mark and name, as the header and the sign-in pages show them. */
export function Brand() {
  return (
    <span className="brand">
      <Mark className="brand-mark" />
      <span className="brand-name">NeuroScan</span>
    </span>
  );
}
