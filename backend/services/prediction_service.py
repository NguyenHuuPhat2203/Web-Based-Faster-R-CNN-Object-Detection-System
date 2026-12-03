"""Prediction orchestration for Faster R-CNN and YOLOv8."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ml.core.entities import Scan

from ..models import User
from ..pipeline.inference import InferenceEngine, ModelAdapter
from ..schemas.prediction import PredictionResult
from .scan_persistence_service import ScanPersistenceService


@dataclass(frozen=True)
class ImageUpload:
    """A validated image upload: raw bytes plus the client's file name."""

    contents: bytes
    filename: str | None


@dataclass(frozen=True)
class PredictionRequest:
    """One upload to run through one model.

    Attributes:
        model_type: Key into the adapter map, a ``ModelType`` value.
        upload: The validated image.
        threshold: The user's confidence threshold, stored with the scan.
        score_floor: Lowest confidence the server returns and stores.
        explain: Compute Grad-CAM when True (Faster R-CNN only).
    """

    model_type: str
    upload: ImageUpload
    threshold: float
    score_floor: float
    explain: bool = False


class PredictionService:
    """Run inference and persist scan results."""

    def __init__(
        self,
        adapters: Mapping[str, ModelAdapter],
        persistence: ScanPersistenceService,
    ) -> None:
        """Wire the model adapters (by model type) and scan persistence."""
        self._adapters = adapters
        self._persistence = persistence

    def run(self, user: User, request: PredictionRequest) -> PredictionResult:
        """Run the requested model, persist the scan, and map to the HTTP schema."""
        contents = request.upload.contents
        result = InferenceEngine(self._adapters[request.model_type]).run(
            contents, score_floor=request.score_floor, explain=request.explain
        )
        image = self._persistence.save_scan_result(
            user=user,
            scan=Scan(
                contents=contents,
                original_name=request.upload.filename,
                threshold=request.threshold,
                model_type=result.model_type,
                model_version=result.model_version,
                detections=result.detections,
            ),
        )
        return PredictionResult(
            boxes=result.boxes,
            labels=result.labels,
            scores=result.scores,
            label_names=result.label_names,
            heatmap=result.heatmap,
            model_type=result.model_type,
            model_version=result.model_version,
            image_id=image.id,
        )
