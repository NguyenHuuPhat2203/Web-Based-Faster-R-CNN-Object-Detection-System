"""Deep inference module: decode → fallback → floor filter → result."""

from __future__ import annotations

import io
from abc import ABC, abstractmethod
from typing import ClassVar

import structlog
import torch
from PIL import Image as PILImage
from PIL import ImageOps

from ml.core.device import get_device
from ml.core.entities import InferenceResult
from ml.core.postprocess import RawDetections

from ..domain.inference import ModelInfo
from .memory import free_gpu_memory, is_oom
from .timing import stage_timer

logger = structlog.get_logger(__name__)


class ModelAdapter(ABC):
    """Seam: per-model preprocessing, forward pass, and optional explainability.

    Adapters keep no per-request state, so one instance serves concurrent
    requests; each keeps the model it loaded on the primary device.
    """

    model_type: ClassVar[str] = ""
    model_version: ClassVar[str] = ""
    display_name: ClassVar[str] = ""
    explainable: ClassVar[bool] = False

    @abstractmethod
    def forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        """Preprocess and run forward on ``device``; detections on CPU."""

    def explain(self, image: PILImage.Image, label: int) -> str | None:
        """Grad-CAM heatmap (base64 PNG); called only when ``explainable``."""
        return None


class InferenceEngine:
    """Run a model adapter over bytes with GPU→CPU fallback and floor filtering.

    ``run`` is the fixed algorithm; the adapter supplies the model-specific steps.
    """

    def __init__(self, adapter: ModelAdapter) -> None:
        """Wrap a model adapter with decode, fallback, and floor filtering."""
        self.adapter = adapter

    @property
    def info(self) -> ModelInfo:
        """Describe the wrapped model."""
        adapter = self.adapter
        return ModelInfo(
            model_type=adapter.model_type,
            model_version=adapter.model_version,
            display_name=adapter.display_name,
            explainable=adapter.explainable,
        )

    def run(
        self,
        contents: bytes,
        *,
        score_floor: float = 0.0,
        explain: bool = False,
    ) -> InferenceResult:
        """Run inference over image bytes; returns an InferenceResult."""
        model_version = self.adapter.model_version
        # Browsers render JPEGs EXIF-rotated; boxes must use the same frame.
        with (
            stage_timer("decode", model_version=model_version),
            PILImage.open(io.BytesIO(contents)) as raw,
        ):
            image = ImageOps.exif_transpose(raw).convert("RGB")

        detections, used_cpu = self._forward_with_fallback(image)

        with stage_timer("postprocess", model_version=model_version):
            kept = detections.above(score_floor)

        heatmap: str | None = None
        wants_heatmap = explain and self.adapter.explainable and not used_cpu
        if wants_heatmap and kept.labels.numel():
            try:
                with stage_timer("gradcam", model_version=model_version):
                    heatmap = self.adapter.explain(image, int(kept.labels[0].item()))
            except Exception as exc:
                logger.warning("gradcam_failed", error=str(exc))

        result = kept.to_result(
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
