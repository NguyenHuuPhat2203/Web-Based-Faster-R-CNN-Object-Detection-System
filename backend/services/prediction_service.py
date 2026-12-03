"""Prediction use case: run a served model on an upload and store the scan."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ml.core.entities import InferenceResult

from ..domain.entities import User
from ..domain.errors import NotFoundError
from ..domain.inference import ModelInfo, ScanResult
from .ports import Detector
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
        model_type: Key into the served detectors, a ``ModelType`` value.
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


@dataclass(frozen=True)
class Prediction:
    """What a prediction produced: the detections and the stored scan's id."""

    result: InferenceResult
    image_id: int


class PredictionService:
    """Run a served detection model and persist the scan."""

    def __init__(
        self,
        detectors: Mapping[str, Detector],
        persistence: ScanPersistenceService,
    ) -> None:
        """Wire the served detectors (by model type, default first) and storage."""
        self._detectors = detectors
        self._persistence = persistence

    def models(self) -> list[ModelInfo]:
        """Every served model, default first."""
        return [detector.info for detector in self._detectors.values()]

    def run(self, user: User, request: PredictionRequest) -> Prediction:
        """Run the requested model on the upload and persist the scan.

        Raises:
            NotFoundError: If no served model has ``request.model_type``.
        """
        detector = self._detectors.get(request.model_type)
        if detector is None:
            raise NotFoundError(f"Unknown model: {request.model_type}")
        contents = request.upload.contents
        result = detector.run(
            contents, score_floor=request.score_floor, explain=request.explain
        )
        scan = self._persistence.save_scan_result(
            user=user,
            result=ScanResult(
                contents=contents,
                original_name=request.upload.filename,
                threshold=request.threshold,
                model_type=result.model_type,
                model_version=result.model_version,
                detections=result.detections,
            ),
        )
        return Prediction(result=result, image_id=scan.id)
