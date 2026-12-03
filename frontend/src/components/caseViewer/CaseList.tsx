import type { CaseViewerCase } from "../../lib/api/caseViewer";

interface CaseListProps {
  cases: CaseViewerCase[];
  onSelect: (c: CaseViewerCase) => void;
}

export function CaseList({ cases, onSelect }: CaseListProps) {
  return (
    <div className="stats" style={{ gridTemplateColumns: "1fr 1fr 1fr" }}>
      {cases.map((c) => (
        <button
          key={c.case_id}
          className="card action-card"
          style={{ textAlign: "left", padding: "1rem", background: "#fff" }}
          onClick={() => onSelect(c)}
        >
          <p className="eyebrow" style={{ margin: 0 }}>CASE</p>
          <h3 style={{ margin: "0.25rem 0" }}>{c.case_id}</h3>
          <p className="text-muted" style={{ margin: 0, fontSize: "0.85rem" }}>
            <strong style={{ color: "var(--accent)" }}>{c.volumes_cm3.total.toFixed(1)} cm³</strong>{" "}
            tumor · {c.slices} slices
          </p>
        </button>
      ))}
    </div>
  );
}
