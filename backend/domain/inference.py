"""Served detection models as the domain sees them."""

from __future__ import annotations

from dataclasses import dataclass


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
