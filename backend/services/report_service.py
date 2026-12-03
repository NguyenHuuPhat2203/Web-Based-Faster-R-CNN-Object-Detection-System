"""Scan reports: what a downloadable report says about a stored scan."""

from __future__ import annotations

from ..domain.clock import utcnow
from ..domain.entities import Detection, Image
from ..domain.reports import ScanReport
from .ports import ReportRenderer

_TITLE = "Brain Tumor Detection Report"
_DISCLAIMER = (
    "This report was automatically generated. "
    "Findings should be reviewed by a qualified medical professional."
)


def meta_rows(image: Image) -> list[list[str]]:
    """Build the report metadata table rows from a stored scan."""
    rows = [
        ["Scan ID", f"IMG-{image.id:06d}"],
        ["Original File", image.original_name],
        ["Uploaded", image.uploaded_at.strftime("%Y-%m-%d %H:%M UTC")],
        ["Report Generated", utcnow().strftime("%Y-%m-%d %H:%M UTC")],
    ]
    if image.model_type:
        rows.append(["Model", str(image.model_type)])
    if image.model_version:
        rows.append(["Version", str(image.model_version)])
    if image.threshold is not None:
        rows.append(["Threshold", f"{float(image.threshold):.2f}"])
    scores = [detection.score for detection in image.confirmed_detections]
    if scores:
        rows.append(["Detections", str(len(scores))])
        rows.append(["Avg Confidence", f"{sum(scores) / len(scores) * 100:.1f}%"])
    return rows


def finding_rows(detections: list[Detection]) -> list[list[str]]:
    """Build the findings table: header plus one row per detection."""
    rows = [["#", "Label", "Confidence", "Location (x1,y1,x2,y2)"]]
    for index, d in enumerate(detections, 1):
        box = f"({d.x1:.0f}, {d.y1:.0f}, {d.x2:.0f}, {d.y2:.0f})"
        rows.append([str(index), d.label_name, f"{d.score * 100:.1f}%", box])
    return rows


class ReportService:
    """Decide a scan report's content and hand it to a document renderer."""

    def __init__(self, renderer: ReportRenderer) -> None:
        """Wire the document renderer."""
        self._renderer = renderer

    def generate(self, image: Image) -> bytes:
        """Render the report of a stored image with its detections loaded."""
        detections = image.confirmed_detections
        return self._renderer.render(
            ScanReport(
                title=_TITLE,
                meta=meta_rows(image),
                findings=finding_rows(detections) if detections else [],
                scan_path=image.filepath,
                boxes=detections,
                disclaimer=_DISCLAIMER,
            )
        )
