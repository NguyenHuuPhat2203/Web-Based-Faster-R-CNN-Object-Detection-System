"""Case-viewer value objects: what the use cases hand back to their callers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

# Volumes stored with a case on disk, and every kind a client may request
# (``pred`` is the model mask, available only after segmentation).
SourceVolumeKind = Literal["t1ce", "seg"]
VolumeKind = Literal["t1ce", "seg", "pred"]

# One voxel of a 1 mm BraTS grid is 0.001 cm3; reported volumes keep that precision.
_VOLUME_DECIMALS = 3


def rounded_volumes(raw_cm3: Mapping[str, float]) -> tuple[dict[str, float], float]:
    """Return per-region volumes and their total in cm3, rounded to one voxel."""
    return (
        {name: round(value, _VOLUME_DECIMALS) for name, value in raw_cm3.items()},
        round(sum(raw_cm3.values()), _VOLUME_DECIMALS),
    )


@dataclass(frozen=True)
class PredictedMask:
    """A model-produced mask held until served."""

    mask: np.ndarray
    affine: np.ndarray
    seconds: float


@dataclass(frozen=True)
class ExpertSegmentation:
    """A case's expert label volume and its voxel spacing in mm."""

    labels: np.ndarray
    spacing: tuple[float, float, float]

    @property
    def slices(self) -> int:
        """Number of axial slices."""
        return int(self.labels.shape[2])


@dataclass(frozen=True)
class CaseSummary:
    """Expert tumor volumes of one case.

    ``volumes_cm3`` maps region names (``NCR``/``ED``/``ET``) to cm3 and
    ``total_cm3`` is their sum, as in ``SegmentationResult``.
    """

    case_id: str
    slices: int
    volumes_cm3: Mapping[str, float]
    total_cm3: float


@dataclass(frozen=True)
class CaseSlice:
    """One axial slice: raw base intensities and expert labels."""

    slice_index: int
    slices: int
    base: np.ndarray
    labels: np.ndarray


@dataclass(frozen=True)
class VolumeFile:
    """A NIfTI volume to download: a file on disk or in-memory bytes."""

    filename: str
    source: Path | bytes


@dataclass(frozen=True)
class SegmentationResult:
    """Predicted tumor volumes of one case, shaped like ``CaseSummary``."""

    case_id: str
    seconds: float
    volumes_cm3: Mapping[str, float]
    total_cm3: float
