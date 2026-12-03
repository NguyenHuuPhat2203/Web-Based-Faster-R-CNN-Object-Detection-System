import { ArrowDownUp, Search } from "lucide-react";
import type { ModelInfo } from "../../lib/api/models";
import type {
  HistoryDetectionFilter,
  HistoryFilters,
  HistoryModelFilter,
} from "../../lib/historyList";

interface HistoryToolbarProps {
  models: ModelInfo[];
  filters: HistoryFilters;
  onChange: (patch: Partial<HistoryFilters>) => void;
}

/** Search box, model and detection filters, and the sort toggle. */
export function HistoryToolbar({ models, filters, onChange }: HistoryToolbarProps) {
  return (
    <div className="history-toolbar">
      <label className="input-with-icon history-search">
        <Search size={18} />
        <input
          type="search"
          className="input input-sm"
          placeholder="Search by file name"
          aria-label="Search by file name"
          value={filters.search}
          onChange={(e) => onChange({ search: e.target.value })}
        />
      </label>
      <select
        className="input input-sm"
        aria-label="Filter by model"
        value={filters.model}
        onChange={(e) => onChange({ model: e.target.value as HistoryModelFilter })}
      >
        <option value="all">All models</option>
        {models.map((m) => (
          <option key={m.model_type} value={m.model_type}>{m.display_name}</option>
        ))}
      </select>
      <select
        className="input input-sm"
        aria-label="Filter by detections"
        value={filters.detections}
        onChange={(e) => onChange({ detections: e.target.value as HistoryDetectionFilter })}
      >
        <option value="all">All scans</option>
        <option value="with">With detections</option>
        <option value="without">Without detections</option>
      </select>
      <button
        className="btn"
        onClick={() => onChange({ sort: filters.sort === "newest" ? "oldest" : "newest" })}
      >
        <ArrowDownUp size={16} />
        {filters.sort === "newest" ? "Newest first" : "Oldest first"}
      </button>
    </div>
  );
}
