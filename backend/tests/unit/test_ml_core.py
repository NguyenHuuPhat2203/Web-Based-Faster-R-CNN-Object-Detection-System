"""Unit tests for shared ML core helpers."""

from __future__ import annotations

import pytest
import torch
from PIL import Image

from ml.core.constants import FASTER_RCNN_CLASS_NAMES
from ml.core.postprocess import RawDetections
from ml.transforms import image_to_tensor


def test_above_keeps_scores_at_or_over_the_floor() -> None:
    """Scores below the floor are dropped; at the floor are kept."""
    detections = RawDetections(
        boxes=torch.tensor(
            [[0.0, 0.0, 1.0, 1.0], [1.0, 1.0, 2.0, 2.0], [3.0, 3.0, 4.0, 4.0]]
        ),
        scores=torch.tensor([0.9, 0.5, 0.1]),
        labels=torch.tensor([1, 1, 1]),
    )
    kept = detections.above(0.5)
    assert kept.boxes.shape[0] == 2
    assert float(kept.scores[0]) == pytest.approx(0.9, rel=1e-5)
    assert float(kept.scores[1]) == pytest.approx(0.5, rel=1e-5)  # == floor kept
    assert int(kept.labels[0]) == 1


def test_to_result_maps_dataset_classes() -> None:
    """Faster R-CNN label 1 is the dataset's negative class, 2 the positive."""
    detections = RawDetections(
        boxes=torch.tensor([[0.0, 0.0, 10.0, 10.0], [1.0, 1.0, 5.0, 5.0]]),
        scores=torch.tensor([0.8, 0.6]),
        labels=torch.tensor([2, 1]),
        class_names=FASTER_RCNN_CLASS_NAMES,
    )
    result = detections.to_result(
        model_type="faster-rcnn", model_version="resnet50-fpn-v1"
    )
    assert result.label_names == ["positive", "negative"]
    assert [d.label for d in result.detections] == [2, 1]


def test_image_to_tensor_rgb() -> None:
    """Inference transform yields CHW RGB float tensor."""
    image = Image.new("RGB", (32, 48), color=(128, 128, 128))
    tensor = image_to_tensor(image)
    assert tuple(tensor.shape) == (3, 48, 32)
    assert tensor.dtype == torch.float32
