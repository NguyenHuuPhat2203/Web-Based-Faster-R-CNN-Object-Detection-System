"""Unit tests for the registry writer seam."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from training.scripts.registry import (
    YOLO,
    ModelPromotion,
    PromotionRequest,
    RegistryGuardError,
)


def _request(tmp_path: Path, version: str = "v0.0.1", **facts) -> PromotionRequest:
    src = tmp_path / "weights.pt"
    src.write_bytes(b"fake-weights")
    return PromotionRequest(
        checkpoint=src, version=version, registry_root=tmp_path / "registry", **facts
    )


def test_promote_copies_weights_and_metadata(tmp_path) -> None:
    """A plain entry copies weights as-is and records only the model's metrics."""
    out = YOLO.promote(_request(tmp_path, dataset_hash="abc", map50=0.7, map5095=0.4))

    assert out.read_bytes() == b"fake-weights"
    meta_path = tmp_path / "registry" / "yolo" / "v0.0.1" / "metadata.json"
    meta = json.loads(meta_path.read_text())
    assert meta["model_type"] == "yolo"
    assert meta["version"] == "v0.0.1"
    assert meta["dataset_hash"] == "abc"
    assert meta["metrics"] == {"mAP@0.5": 0.7}
    assert meta["weights"] == "yolov8_tumor.pt"
    assert meta["weights_sha256"] == hashlib.sha256(b"fake-weights").hexdigest()


def test_promote_applies_converter(tmp_path) -> None:
    """A converter callback transforms weights before they land in the registry."""
    converted = []

    def convert(s: Path, d: Path) -> None:
        converted.append((s.name, d.name))
        d.write_bytes(b"converted")

    promotion = ModelPromotion(
        model_key="faster_rcnn",
        weights_name="model.safetensors",
        metric_names=("mAP@0.5",),
        convert=convert,
    )
    out = promotion.promote(_request(tmp_path))

    assert out.read_bytes() == b"converted"
    assert converted == [("weights.pt", "model.safetensors")]


def test_production_version_requires_i_know(tmp_path) -> None:
    """v1.0.0 is refused without the explicit confirmation."""
    with pytest.raises(RegistryGuardError):
        YOLO.promote(_request(tmp_path, version="v1.0.0"))


def test_production_version_allowed_with_i_know(tmp_path) -> None:
    """v1.0.0 passes once --i-know is given."""
    assert YOLO.promote(_request(tmp_path, version="v1.0.0", i_know=True)).exists()


@pytest.mark.parametrize("version", ["v1.0.0/../v1.0.0", "../escape"])
def test_promote_rejects_path_escape(tmp_path, version: str) -> None:
    """Version strings must stay inside the registry root."""
    with pytest.raises(RegistryGuardError):
        YOLO.promote(_request(tmp_path, version=version))
