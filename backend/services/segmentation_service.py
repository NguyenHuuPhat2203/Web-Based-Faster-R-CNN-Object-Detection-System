"""Live 3D segmentation orchestration (SwinUNETR BRATS21 pretrained).

Runs the model and hands results to the case store; holds no mask cache of its
own.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import numpy as np

from ml.models.swin_unetr import region_volumes_cm3

from ..core.exceptions import NotFoundError, ServiceUnavailableError
from .case_store import CaseStore


class Segmentor(Protocol):
    """The model side of segmentation: a BraTS case directory in, a mask out."""

    def segment_volume(self, case_dir: Path) -> tuple[np.ndarray, np.ndarray, float]:
        """Return ``(mask, affine, seconds)`` for one case directory."""
        ...


class SegmentationService:
    """Segment each case once and hand the mask to the case store.

    ponytail: one segmentation at a time; a 128^3 sliding window saturates a
    4 GB GPU. Swap for a job queue if several users segment concurrently.
    """

    def __init__(
        self, store: CaseStore, load_segmentor: Callable[[], Segmentor]
    ) -> None:
        """Wire the case store and the (lazy) model loader."""
        self._store = store
        self._load_segmentor = load_segmentor
        self._segmentor: Segmentor | None = None
        self._lock = threading.Lock()

    def segment_case(self, case_id: str) -> dict:
        """Segment a case once (repeats reuse the stored mask) and return metrics.

        Raises:
            NotFoundError: If the case or one of its modalities is missing.
            ServiceUnavailableError: If the model cannot be loaded.
        """
        directory = self._store.case_dir(case_id)
        with self._lock:
            entry = self._store.get_mask(case_id)
            if entry is None:
                segmentor = self._model()
                try:
                    mask, affine, seconds = segmentor.segment_volume(directory)
                except FileNotFoundError as exc:
                    raise NotFoundError("case not found") from exc
                entry = self._store.put_mask(case_id, mask, affine, seconds)
        volumes = region_volumes_cm3(entry.mask, entry.affine)
        return {
            "case_id": case_id,
            "seconds": round(entry.seconds, 1),
            "volumes_cm3": {name: round(value, 1) for name, value in volumes.items()},
        }

    def _model(self) -> Segmentor:
        """Load the model on first use; a failed load is retried next time."""
        if self._segmentor is None:
            try:
                self._segmentor = self._load_segmentor()
            except (FileNotFoundError, RuntimeError) as exc:
                raise ServiceUnavailableError("segmentation model unavailable") from exc
        return self._segmentor
