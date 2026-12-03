"""Unit tests for the prediction seam: injected detectors + Scan persistence."""

from __future__ import annotations

import io

import numpy as np
import pytest
import torch
from PIL import Image as PILImage

from backend.core.storage import ScanFileStorage
from backend.domain.entities import Image, User
from backend.domain.errors import NotFoundError
from backend.pipeline.inference import InferenceEngine, ModelAdapter
from backend.repositories.image_repository import ImageRepository
from backend.repositories.user_repository import UserRepository
from backend.services.prediction_service import (
    ImageUpload,
    PredictionRequest,
    PredictionService,
)
from backend.services.scan_persistence_service import ScanPersistenceService
from ml.core.entities import Scan
from ml.core.postprocess import RawDetections


class _FakeAdapter(ModelAdapter):
    """ModelAdapter double: one fixed detection, no real model."""

    model_type = "fake"
    model_version = "0.0.1"

    def forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        return RawDetections(
            boxes=torch.tensor([[10.0, 20.0, 60.0, 80.0]]),
            scores=torch.tensor([0.95]),
            labels=torch.tensor([1]),
            class_names={1: "tumor"},
        )


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    PILImage.fromarray(np.zeros((8, 8), dtype=np.uint8)).save(buf, format="PNG")
    return buf.getvalue()


def _make_user(db) -> User:
    return UserRepository(db).add(User(email="seam@test.dev", username="seam"))


def _service(db, upload_root) -> PredictionService:
    persistence = ScanPersistenceService(
        ImageRepository(db), ScanFileStorage(upload_root)
    )
    return PredictionService({"fake": InferenceEngine(_FakeAdapter())}, persistence)


def _request(model_type: str, threshold: float) -> PredictionRequest:
    return PredictionRequest(
        model_type=model_type,
        upload=ImageUpload(contents=_png_bytes(), filename="mri.png"),
        threshold=threshold,
        score_floor=0.1,
    )


def test_scan_entity_carries_the_artifact() -> None:
    """Scan bundles the upload, model meta, and detections."""
    scan = Scan(
        contents=b"img",
        original_name="mri.png",
        threshold=0.5,
        model_type="faster-rcnn",
        model_version="v1",
        detections=[],
    )
    assert scan.threshold == 0.5
    assert scan.original_name == "mri.png"


def test_run_persists_scan_with_injected_detector(db_session, tmp_path) -> None:
    """A fake adapter flows through run() and the scan is persisted."""
    user = _make_user(db_session)
    service = _service(db_session, tmp_path)

    prediction = service.run(user, _request("fake", threshold=0.4))

    assert prediction.result.boxes == [[10.0, 20.0, 60.0, 80.0]]
    assert prediction.result.scores == pytest.approx([0.95])
    saved = db_session.query(Image).filter(Image.user_id == user.id).one()
    assert prediction.image_id == saved.id
    assert saved.original_name == "mri.png"
    assert saved.model_type == "fake"
    assert saved.threshold == 0.4
    assert len(saved.detections) == 1


def test_run_rejects_unknown_model(db_session, tmp_path) -> None:
    """An unserved model_type is a NotFoundError (HTTP 404), not a crash."""
    user = _make_user(db_session)
    service = _service(db_session, tmp_path)

    with pytest.raises(NotFoundError, match="Unknown model: nope"):
        service.run(user, _request("nope", threshold=0.5))
