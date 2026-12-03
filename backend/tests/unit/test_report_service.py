"""Unit tests for PDF report content and the confirmed-detection rule."""

from __future__ import annotations

import io
from datetime import UTC, datetime
from typing import Any

from PIL import Image as PILImage

from backend.core.pdf_report import annotated_preview_bytes
from backend.domain.entities import Detection, Image
from backend.services.report_service import finding_rows, meta_rows


def _black_png(path, size: int = 32) -> None:
    PILImage.new("RGB", (size, size), color=(0, 0, 0)).save(path)


def _detection(score: float, **box: float) -> Detection:
    corners = {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0} | box
    return Detection(label=2, label_name="positive", score=score, **corners)


def _image(**fields: Any) -> Image:
    stored: dict[str, Any] = {
        "user_id": 1,
        "original_name": "scan.png",
        "stored_name": "scan.png",
        "filepath": "scan.png",
        "mime_type": "image/png",
    }
    return Image(**(stored | fields))


def test_annotated_preview_draws_box_outline(tmp_path) -> None:
    """Box outline pixels differ from the original black background."""
    path = tmp_path / "scan.png"
    _black_png(path)
    image = _image(
        filepath=str(path),
        threshold=0.5,
        detections=[_detection(0.9, x1=5.0, y1=5.0, x2=20.0, y2=20.0)],
    )

    preview = annotated_preview_bytes(image.filepath, image.confirmed_detections)
    painted = PILImage.open(io.BytesIO(preview)).convert("RGB")
    assert painted.getpixel((5, 5)) != (0, 0, 0)


def test_meta_rows_report_only_detections_above_threshold() -> None:
    """Metadata counts and averages the detections the user saw."""
    image = _image(
        uploaded_at=datetime(2026, 1, 2, 3, 4, tzinfo=UTC),
        model_type="faster-rcnn",
        model_version="v1.0.0",
        threshold=0.5,
        detections=[
            _detection(0.8),
            _detection(0.6),
            _detection(0.2),  # stored by v2 floor, not reported
        ],
    )
    image.id = 7
    rows = dict(meta_rows(image))
    assert rows["Scan ID"] == "IMG-000007"
    assert rows["Model"] == "faster-rcnn"
    assert rows["Version"] == "v1.0.0"
    assert rows["Threshold"] == "0.50"
    assert rows["Detections"] == "2"
    assert rows["Avg Confidence"] == "70.0%"


def test_confirmed_detections_without_threshold_keeps_all() -> None:
    """Legacy rows without a stored threshold report every detection."""
    image = _image(threshold=None, detections=[_detection(0.9), _detection(0.3)])
    assert len(image.confirmed_detections) == 2


def test_finding_rows_number_and_format_detections() -> None:
    """Findings rows are 1-based with a percent score and rounded box."""
    detection = _detection(0.876, x1=1.4, y1=2.6, x2=10.0, y2=20.5)
    assert finding_rows([detection]) == [
        ["#", "Label", "Confidence", "Location (x1,y1,x2,y2)"],
        ["1", "positive", "87.6%", "(1, 3, 10, 20)"],
    ]
