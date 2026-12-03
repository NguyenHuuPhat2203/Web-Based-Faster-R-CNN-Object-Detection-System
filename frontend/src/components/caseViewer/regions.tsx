import type { CaseVolume } from "../../lib/api/caseViewer";
import { REGIONS } from "../../lib/regions";

/** Share of each region in the total volume, as one stacked bar. */
export function CompositionBar({ volumes }: { volumes: CaseVolume }) {
  const total = volumes.total || 1;
  const widths = REGIONS.map((r) => (volumes[r.key] / total) * 100);
  const offsets = widths.map((_, i) => widths.slice(0, i).reduce((sum, w) => sum + w, 0));
  const label = REGIONS.map((r) => `${r.code} ${volumes[r.key].toFixed(1)} cm³`).join(", ");
  return (
    <svg
      className="comp-bar"
      viewBox="0 0 100 8"
      preserveAspectRatio="none"
      role="img"
      aria-label={`Tumor composition: ${label}`}
    >
      {REGIONS.map((r, i) => (
        <rect key={r.key} x={offsets[i]} width={widths[i]} height="8" className={`fill-${r.key}`} />
      ))}
    </svg>
  );
}

/** Colour key for the three regions. */
export function RegionLegend() {
  return (
    <ul className="region-legend">
      {REGIONS.map((r) => (
        <li key={r.key}>
          <span className={`dot dot-${r.key}`} />
          {r.name} <span className="muted">{r.code}</span>
        </li>
      ))}
    </ul>
  );
}
