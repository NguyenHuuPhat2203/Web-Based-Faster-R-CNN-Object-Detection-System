import type { CaseViewerCase } from "../../lib/api/caseViewer";
import { REGIONS } from "../../lib/regions";
import { CompositionBar } from "./CompositionBar";

interface CaseListProps {
  cases: CaseViewerCase[];
  onSelect: (c: CaseViewerCase) => void;
}

export function CaseList({ cases, onSelect }: CaseListProps) {
  return (
    <ul className="case-grid">
      {cases.map((c) => (
        <li key={c.case_id}>
          <button className="case-tile" onClick={() => onSelect(c)}>
            <span className="case-tile-id mono">{c.case_id}</span>
            <span className="case-tile-total">
              <span className="num">{c.volumes_cm3.total.toFixed(1)}</span> cm³
            </span>
            <CompositionBar volumes={c.volumes_cm3} />
            <span className="case-tile-regions">
              {REGIONS.map((r) => (
                <span key={r.key} title={`${r.name}, cm³`}>
                  <span className={`dot dot-${r.key}`} />
                  <span className="num">{c.volumes_cm3[r.key].toFixed(1)}</span>
                </span>
              ))}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
