import { ArrowUpDown, Search } from "lucide-react";
import type {
  HistoryDetectionFilter,
  HistoryFilters,
  HistoryModelFilter,
} from "../../lib/historyList";

interface HistoryToolbarProps {
  filters: HistoryFilters;
  onChange: (patch: Partial<HistoryFilters>) => void;
}

const SELECT_STYLE = { width: "auto", padding: "0.5rem 0.6rem" };

/** Search box, model and detection filters, and the sort toggle. */
export function HistoryToolbar({ filters, onChange }: HistoryToolbarProps) {
  return (
    <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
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
        className="search-input"
        value={filters.model}
        onChange={(e) => onChange({ model: e.target.value as HistoryModelFilter })}
        title="Filter by model"
        style={SELECT_STYLE}
      >
        <option value="all">All models</option>
        <option value="faster-rcnn">Faster R-CNN</option>
        <option value="yolov8">YOLOv8</option>
      </select>
      <select
        className="search-input"
        value={filters.detections}
        onChange={(e) => onChange({ detections: e.target.value as HistoryDetectionFilter })}
        title="Filter by detections"
        style={SELECT_STYLE}
      >
        <option value="all">All scans</option>
        <option value="with">With detections</option>
        <option value="without">No detections</option>
      </select>
      <button
        className="btn btn-ghost"
        style={{ width: "auto", padding: "0.5rem 0.75rem" }}
        title={filters.sort === "newest" ? "Newest first" : "Oldest first"}
        onClick={() => onChange({ sort: filters.sort === "newest" ? "oldest" : "newest" })}
      >
        <ArrowUpDown size={16} />
        {filters.sort === "newest" ? "Newest" : "Oldest"}
      </button>
    </div>
  );
}
