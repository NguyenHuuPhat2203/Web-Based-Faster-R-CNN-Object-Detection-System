import { ArrowUpDown, Search } from "lucide-react";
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
      <div className="search-bar">
        <Search size={16} />
        <input
          type="text"
          placeholder="Search by filename..."
          value={filters.search}
          onChange={(e) => onChange({ search: e.target.value })}
          className="search-input"
        />
      </div>
      <select
        className="search-input history-select"
        value={filters.model}
        onChange={(e) => onChange({ model: e.target.value as HistoryModelFilter })}
        title="Filter by model"
      >
        <option value="all">All models</option>
        {models.map((m) => (
          <option key={m.model_type} value={m.model_type}>{m.display_name}</option>
        ))}
      </select>
      <select
        className="search-input history-select"
        value={filters.detections}
        onChange={(e) => onChange({ detections: e.target.value as HistoryDetectionFilter })}
        title="Filter by detections"
      >
        <option value="all">All scans</option>
        <option value="with">With detections</option>
        <option value="without">No detections</option>
      </select>
      <button
        className="btn btn-ghost"
        title={filters.sort === "newest" ? "Newest first" : "Oldest first"}
        onClick={() => onChange({ sort: filters.sort === "newest" ? "oldest" : "newest" })}
      >
        <ArrowUpDown size={16} />
        {filters.sort === "newest" ? "Newest" : "Oldest"}
      </button>
    </div>
  );
}
