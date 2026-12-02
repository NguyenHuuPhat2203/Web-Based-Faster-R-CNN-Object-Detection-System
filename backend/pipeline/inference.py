"""Deep inference module: decode → fallback → floor filter → result."""

from __future__ import annotations

import io
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import ClassVar

import structlog
import torch
from PIL import Image as PILImage
from PIL import ImageOps

from ml.core.device import get_device
from ml.core.entities import InferenceResult
from ml.core.postprocess import filter_above_floor, tensors_to_inference_result

from .memory import free_gpu_memory, is_oom
from .timing import stage_timer

logger = structlog.get_logger(__name__)


@dataclass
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


class ModelAdapter(ABC):
    """Seam: per-model preprocessing, forward pass, and optional explainability.

    Adapters keep no per-request state, so one instance serves concurrent
    requests; loaded models are cached by the ``ml.models`` loaders.
    """

    model_type: ClassVar[str] = ""
    model_version: ClassVar[str] = ""

    @abstractmethod
    def forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        """Preprocess and run forward on ``device``; detections on CPU."""

    def explain(self, image: PILImage.Image, label: int) -> str | None:
        """Optional Grad-CAM heatmap (base64 PNG) or ``None``."""
        return None


class InferenceEngine:
    """Run a model adapter over bytes with GPU→CPU fallback and floor filtering.

    ``run`` is the fixed algorithm; the adapter supplies the model-specific steps.
    """

    def __init__(self, adapter: ModelAdapter) -> None:
        """Wrap a model adapter with decode, fallback, and floor filtering."""
        self.adapter = adapter

    def run(
        self,
        contents: bytes,
        *,
        score_floor: float = 0.0,
        explain: bool = False,
    ) -> InferenceResult:
        """Run inference over image bytes; returns an InferenceResult."""
        model_version = self.adapter.model_version
        with stage_timer("decode", model_version=model_version):
            # Browsers render JPEGs EXIF-rotated; boxes must use the same frame.
            with PILImage.open(io.BytesIO(contents)) as raw:
                image = ImageOps.exif_transpose(raw).convert("RGB")

        detections, used_cpu = self._forward_with_fallback(image)

        with stage_timer("postprocess", model_version=model_version):
            boxes, scores, labels = filter_above_floor(
                detections.boxes,
                detections.scores,
                detections.labels,
                floor=score_floor,
            )

        heatmap: str | None = None
        if explain and not used_cpu and labels.numel():
            try:
                with stage_timer("gradcam", model_version=model_version):
                    heatmap = self.adapter.explain(image, int(labels[0].item()))
            except Exception as exc:
                logger.warning("gradcam_failed", error=str(exc))

        result = tensors_to_inference_result(
            boxes,
            scores,
            labels,
            class_names=detections.class_names,
            model_type=self.adapter.model_type,
            model_version=model_version,
            heatmap=heatmap,
        )
        logger.info(
            "inference_stage_timing",
            model_type=self.adapter.model_type,
            model_version=model_version,
        )
        return result

    def _forward_with_fallback(
        self, image: PILImage.Image
    ) -> tuple[RawDetections, bool]:
        """Forward on the primary device; after two OOMs fall back to the CPU.

        Returns:
            The detections and whether the CPU fallback produced them.
        """
        primary = get_device()
        for oom_event in ("cuda_oom", "cpu_fallback"):
            try:
                return self._forward(image, primary), False
            except Exception as exc:
                if not is_oom(exc):
                    raise
                logger.warning(oom_event, model_type=self.adapter.model_type)
                free_gpu_memory()
        return self._forward(image, torch.device("cpu")), True

    def _forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        with stage_timer("forward", model_version=self.adapter.model_version):
            return self.adapter.forward(image, device)
