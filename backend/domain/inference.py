"""Served detection models and the result of running one on an upload."""

from __future__ import annotations

from dataclasses import dataclass

from ml.core.entities import Detection


@dataclass(frozen=True)
class ModelInfo:
    """A detection model the server can run.

    Attributes:
        model_type: Stable id used in URLs and stored with each scan.
        model_version: Weights version recorded with each scan.
        display_name: Human-readable name for model pickers.
        explainable: Whether the model can return a Grad-CAM heatmap.
    """

    model_type: str
    model_version: str
    display_name: str
    explainable: bool


@dataclass(frozen=True)
class ScanResult:
    """An uploaded MRI image plus its detections, before it is saved.

    Ownership lives at the persistence seam (``save_scan_result(user=, result=)``),
    not in the result itself.
    """

    contents: bytes
    original_name: str | None
    threshold: float
    model_type: str
    model_version: str
    detections: list[Detection]
