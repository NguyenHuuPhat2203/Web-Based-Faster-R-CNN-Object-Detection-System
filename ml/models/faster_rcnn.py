"""Faster R-CNN backbone factory and weight loading (no FastAPI / GradCAM)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import structlog
import torch
import torchvision
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_Weights
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from ml.core.constants import FASTER_RCNN_NUM_CLASSES
from ml.core.device import get_device

logger = structlog.get_logger(__name__)

# Training checkpoints may wrap the weights under one of these keys.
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
            any weights (serving, tests): the checkpoint supplies every tensor.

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
    checkpoint_path: Path, device: torch.device | str = "cpu"
) -> dict[str, torch.Tensor]:
    """Read ``.safetensors`` or ``.pth`` weights into a flat state dict.

    Args:
        checkpoint_path: Path to the weight file.
        device: Map location for the tensors.

    Returns:
        Parameter name to tensor mapping, unwrapped from ``state_dict`` /
        ``model`` keys that training checkpoints may add.
    """
    if checkpoint_path.suffix.lower() == ".safetensors":
        from safetensors.torch import load_file

        return load_file(str(checkpoint_path), device=str(device))
    state = torch.load(checkpoint_path, map_location=device, weights_only=True)
    for key in _WRAPPER_KEYS:
        if isinstance(state, dict) and key in state:
            state = state[key]
    return state


def load_state_dict(
    model: torch.nn.Module,
    checkpoint_path: Path,
    device: torch.device | None = None,
) -> torch.nn.Module:
    """Load weights from ``.safetensors`` or ``.pth`` into ``model``.

    Args:
        model: Target module.
        checkpoint_path: Path to weight file.
        device: Map location for tensors.

    Returns:
        Model with loaded weights.

    Raises:
        RuntimeError: If checkpoint keys or shapes do not match the model.
    """
    state = read_state_dict(checkpoint_path, device or get_device())
    model.load_state_dict(state, strict=True)
    logger.info("loaded_faster_rcnn_weights", path=str(checkpoint_path))
    return model


def _build_model(
    weights_path: Path, num_classes: int, device: torch.device
) -> torch.nn.Module:
    """Create an eval-mode Faster R-CNN on ``device`` with ``weights_path`` loaded."""
    model = create_faster_rcnn(num_classes=num_classes, pretrained=False)
    load_state_dict(model, weights_path, device=device)
    model.to(device)
    model.eval()
    return model


# One model per process: callers only cache on the primary device.
_cached_model = lru_cache(maxsize=1)(_build_model)


def load_faster_rcnn(
    *,
    checkpoint_path: Path | None = None,
    safetensors_path: Path | None = None,
    num_classes: int = FASTER_RCNN_NUM_CLASSES,
    device: torch.device | None = None,
    use_cache: bool = True,
) -> torch.nn.Module:
    """Create and load a Faster R-CNN from local safetensors or ``.pth``.

    Args:
        checkpoint_path: Legacy ``.pth`` path.
        safetensors_path: Preferred ``.safetensors`` path (registry/local).
        num_classes: Classes including background.
        device: Target device.
        use_cache: Return / store the process-wide cached module. Callers must
            only cache models on the primary device.

    Returns:
        Eval-mode model on ``device``.

    Raises:
        FileNotFoundError: If neither safetensors nor a local ``.pth`` exists.
    """
    weights_path = next(
        (p for p in (safetensors_path, checkpoint_path) if p and p.is_file()), None
    )
    if weights_path is None:
        raise FileNotFoundError("Faster R-CNN weights not found")
    build = _cached_model if use_cache else _build_model
    return build(weights_path, num_classes, device or get_device())


def reset_model_cache() -> None:
    """Clear the cached Faster R-CNN module (tests)."""
    _cached_model.cache_clear()
