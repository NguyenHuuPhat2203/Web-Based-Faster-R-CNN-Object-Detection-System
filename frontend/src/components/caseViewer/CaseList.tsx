import type { CaseViewerCase } from "../../lib/api/caseViewer";

interface CaseListProps {
  cases: CaseViewerCase[];
  onSelect: (c: CaseViewerCase) => void;
}

export function CaseList({ cases, onSelect }: CaseListProps) {
  return (
    <div className="stats case-grid">
      {cases.map((c) => (
        <button key={c.case_id} className="action-card case-card" onClick={() => onSelect(c)}>
          <p className="eyebrow">CASE</p>
          <h3>{c.case_id}</h3>
          <p className="text-muted case-card-meta">
            <strong className="text-accent">{c.volumes_cm3.total.toFixed(1)} cm³</strong>{" "}
            tumor · {c.slices} slices
          </p>
        </button>
      ))}
    </div>
  );
}
