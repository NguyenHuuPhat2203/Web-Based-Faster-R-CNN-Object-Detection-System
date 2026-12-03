"""Model adapters for Faster R-CNN and YOLO."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

import torch
from PIL import Image as PILImage

from ml.core.constants import (
    FASTER_RCNN_CLASS_NAMES,
    FASTER_RCNN_MODEL_VERSION,
    YOLO_MODEL_VERSION,
    ModelType,
)
from ml.core.device import get_device
from ml.core.postprocess import RawDetections
from ml.models.faster_rcnn import load_faster_rcnn
from ml.models.yolo import load_yolo
from ml.transforms import image_to_tensor

from .gradcam import GradCAM
from .inference import ModelAdapter


class _PrimaryDeviceModel[ModelT]:
    """Load a model once for the primary device; other devices load it fresh.

    The OOM fallback runs on the CPU; keeping that copy would pin a second model
    in memory for the life of the process.
    """

    def __init__(self, load: Callable[[torch.device], ModelT]) -> None:
        """Wrap ``load``, which builds the model on the device it is given."""
        self._load = load
        self._primary: ModelT | None = None
        self._lock = threading.Lock()

    def on(self, device: torch.device) -> ModelT:
        """Return the model for ``device``."""
        if device != get_device():
            return self._load(device)
        with self._lock:
            if self._primary is None:
                self._primary = self._load(device)
            return self._primary


class FasterRCNNAdapter(ModelAdapter):
    """Faster R-CNN: tensor preprocessing plus Grad-CAM explanations."""

    model_type = ModelType.FASTER_RCNN
    model_version = FASTER_RCNN_MODEL_VERSION
    display_name = "Faster R-CNN"
    explainable = True

    def __init__(self, *, safetensors_path: Path, checkpoint_path: Path) -> None:
        """Remember the weight files; the model loads on first use."""
        self._model = _PrimaryDeviceModel(
            lambda device: load_faster_rcnn(
                checkpoint_path=checkpoint_path,
                safetensors_path=safetensors_path,
                device=device,
            )
        )

    def forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        """Preprocess and run Faster R-CNN forward on ``device``."""
        model = self._model.on(device)
        tensor = image_to_tensor(image, device=device)
        with torch.inference_mode():
            prediction = model([tensor])[0]
        return RawDetections(
            boxes=prediction["boxes"].cpu(),
            scores=prediction["scores"].cpu(),
            labels=prediction["labels"].cpu(),
            class_names=FASTER_RCNN_CLASS_NAMES,
        )

    def explain(self, image: PILImage.Image, label: int) -> str | None:
        """Grad-CAM heatmap (base64 PNG) for the best detection of ``label``.

        Runs on the primary device: the engine skips explanations after a CPU
        fallback.
        """
        device = get_device()
        return GradCAM(self._model.on(device)).compute(
            image_to_tensor(image, device=device), label
        )


class YoloAdapter(ModelAdapter):
    """YOLOv8: PIL in, ultralytics preprocessing, no explainability."""

    model_type = ModelType.YOLO
    model_version = YOLO_MODEL_VERSION
    display_name = "YOLOv8"

    def __init__(self, checkpoint_path: Path) -> None:
        """Remember the weight file; the model loads on first use."""
        # Ultralytics picks the device per call, so loading ignores it.
        self._model = _PrimaryDeviceModel(
            lambda _device: load_yolo(checkpoint_path=checkpoint_path)
        )

    def forward(self, image: PILImage.Image, device: torch.device) -> RawDetections:
        """Run YOLOv8 (ultralytics preprocessing) on ``device``."""
        model = self._model.on(device)
        class_names = {int(i): name for i, name in model.names.items()}
        ultralytics_device = (device.index or 0) if device.type == "cuda" else "cpu"
        results = model(image, conf=0.0, device=ultralytics_device, verbose=False)
        boxes = results[0].boxes if results else None
        if boxes is None or len(boxes) == 0:
            return RawDetections.empty(class_names)
        return RawDetections(
            boxes=boxes.xyxy.cpu().clone(),
            scores=boxes.conf.cpu().clone(),
            labels=boxes.cls.long().cpu(),
            class_names=class_names,
        )
