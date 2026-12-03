"""Shared ML core: entities, constants, and detection post-processing."""

from ml.core.constants import (
    DEFAULT_SCORE_THRESHOLD,
    FASTER_RCNN_CLASS_NAMES,
    FASTER_RCNN_MODEL_VERSION,
    FASTER_RCNN_NUM_CLASSES,
    YOLO_MODEL_VERSION,
)
from ml.core.entities import Detection, InferenceResult, Scan
from ml.core.postprocess import RawDetections

__all__ = [
    "DEFAULT_SCORE_THRESHOLD",
    "FASTER_RCNN_CLASS_NAMES",
    "FASTER_RCNN_MODEL_VERSION",
    "FASTER_RCNN_NUM_CLASSES",
    "YOLO_MODEL_VERSION",
    "Detection",
    "InferenceResult",
    "RawDetections",
    "Scan",
]
