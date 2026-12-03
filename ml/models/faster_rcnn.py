"""Faster R-CNN backbone factory and weight loading (no FastAPI / GradCAM)."""

from __future__ import annotations

from pathlib import Path

import structlog
import torch
import torchvision
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_Weights
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from ml.core.constants import FASTER_RCNN_NUM_CLASSES
from ml.core.device import get_device

logger = structlog.get_logger(__name__)

# Training checkpoints (``.pth``) may wrap the weights under one of these keys.
_WRAPPER_KEYS = ("state_dict", "model")


def create_faster_rcnn(
    num_classes: int = FASTER_RCNN_NUM_CLASSES,
    *,
    pretrained: bool = True,
) -> torch.nn.Module:
    """Create a Faster R-CNN ResNet-50 FPN with a custom box predictor head.

    Args:
        num_classes: Number of classes including background.
        pretrained: When True, start from COCO detection weights (training).
            When False, build an uninitialised network without downloading
            any weights (serving, tests): the weights file supplies every tensor.

    Returns:
        Model with replaced predictor head.
    """
    if pretrained:
        model = torchvision.models.detection.fasterrcnn_resnet50_fpn(
            weights=FasterRCNN_ResNet50_FPN_Weights.DEFAULT
        )
    else:
        model = torchvision.models.detection.fasterrcnn_resnet50_fpn(
            weights=None, weights_backbone=None
        )
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model


def read_state_dict(
    weights_path: Path, device: torch.device | str = "cpu"
) -> dict[str, torch.Tensor]:
    """Read ``.safetensors`` or ``.pth`` weights into a flat state dict.

    Args:
        weights_path: Path to the weights file.
        device: Map location for the tensors.

    Returns:
        Parameter name to tensor mapping, unwrapped from ``state_dict`` /
        ``model`` keys that training checkpoints may add.
    """
    if weights_path.suffix.lower() == ".safetensors":
        from safetensors.torch import load_file

        return load_file(str(weights_path), device=str(device))
    state = torch.load(weights_path, map_location=device, weights_only=True)
    for key in _WRAPPER_KEYS:
        if isinstance(state, dict) and key in state:
            state = state[key]
    return state


def load_state_dict(
    model: torch.nn.Module,
    weights_path: Path,
    device: torch.device | None = None,
) -> torch.nn.Module:
    """Load weights from ``.safetensors`` or ``.pth`` into ``model``.

    Args:
        model: Target module.
        weights_path: Path to the weights file.
        device: Map location for tensors.

    Returns:
        Model with loaded weights.

    Raises:
        RuntimeError: If weight keys or shapes do not match the model.
    """
    state = read_state_dict(weights_path, device or get_device())
    model.load_state_dict(state, strict=True)
    logger.info("loaded_faster_rcnn_weights", path=str(weights_path))
    return model


def load_faster_rcnn(
    *,
    weights_path: Path,
    num_classes: int = FASTER_RCNN_NUM_CLASSES,
    device: torch.device | None = None,
) -> torch.nn.Module:
    """Create and load a Faster R-CNN from a ``.safetensors`` or ``.pth`` file.

    Every call builds a new module; long-lived callers keep the one they load.

    Args:
        weights_path: Weights file to load.
        num_classes: Classes including background.
        device: Target device.

    Returns:
        Eval-mode model on ``device``.

    Raises:
        FileNotFoundError: If ``weights_path`` is not a file.
    """
    if not weights_path.is_file():
        raise FileNotFoundError(f"Faster R-CNN weights not found: {weights_path}")
    device = device or get_device()
    model = create_faster_rcnn(num_classes=num_classes, pretrained=False)
    load_state_dict(model, weights_path, device=device)
    model.to(device)
    model.eval()
    return model
