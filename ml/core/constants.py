"""Shared domain constants for brain-tumor detection."""

from __future__ import annotations

from enum import StrEnum


class ModelType(StrEnum):
    """Detection models the API serves (the public ``model_type`` values)."""

    FASTER_RCNN = "faster-rcnn"
    YOLO = "yolov8"


# Dataset (ultralytics brain-tumor.yaml) classes: 0=negative, 1=positive.
# Faster R-CNN reserves 0 for background, so dataset class k becomes k + 1.
FASTER_RCNN_NUM_CLASSES = 3
FASTER_RCNN_CLASS_NAMES: dict[int, str] = {1: "negative", 2: "positive"}
FASTER_RCNN_MODEL_VERSION = "resnet50-fpn-v1"
YOLO_MODEL_VERSION = "yolov8n"
DEFAULT_SCORE_THRESHOLD = 0.5

# Weight files are named after the model key; only trainer output adds a role suffix.
FASTER_RCNN_WEIGHTS = "faster_rcnn.safetensors"
FASTER_RCNN_CHECKPOINT = "faster_rcnn.pth"
YOLO_WEIGHTS = "yolo.pt"
