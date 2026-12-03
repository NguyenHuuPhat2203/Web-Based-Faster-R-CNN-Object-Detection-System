import { REGIONS } from "../../lib/regions";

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
