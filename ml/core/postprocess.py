"""Detections as tensors and their post-processing (no nn.Module, no gradients)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace

import torch

from ml.core.entities import InferenceResult


@dataclass(frozen=True)
class RawDetections:
    """Model output in a common shape: CPU tensors in xyxy format plus names."""

    boxes: torch.Tensor  # [N, 4]
    scores: torch.Tensor  # [N]
    labels: torch.Tensor  # [N] int
    class_names: Mapping[int, str] = field(default_factory=dict)

    @classmethod
    def empty(cls, class_names: Mapping[int, str]) -> RawDetections:
        """Return a result with no detections."""
        return cls(
            boxes=torch.empty(0, 4),
            scores=torch.empty(0),
            labels=torch.empty(0, dtype=torch.int64),
            class_names=class_names,
        )

    def above(self, floor: float) -> RawDetections:
        """Keep the detections scoring at or above ``floor``."""
        keep = self.scores >= floor
        return replace(
            self,
            boxes=self.boxes[keep],
            scores=self.scores[keep],
            labels=self.labels[keep],
        )

    def to_result(
        self, *, model_type: str, model_version: str, heatmap: str | None = None
    ) -> InferenceResult:
        """Convert to plain lists, naming each label (``class_<n>`` if unknown)."""
        labels = [int(label) for label in self.labels.tolist()]
        return InferenceResult(
            boxes=[[float(v) for v in box] for box in self.boxes.tolist()],
            labels=labels,
            scores=[float(score) for score in self.scores.tolist()],
            label_names=[self.class_names.get(n, f"class_{n}") for n in labels],
            heatmap=heatmap,
            model_type=model_type,
            model_version=model_version,
        )
