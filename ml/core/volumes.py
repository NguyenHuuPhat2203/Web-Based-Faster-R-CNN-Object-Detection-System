"""Tumor-region volumes from a BraTS label volume and its voxel spacing.

One rule for expert segmentations (header zooms) and model masks (affine
columns), so both report numbers computed the same way.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from ml.core.labels import REGIONS

_MM3_PER_CM3 = 1000.0


def spacing_from_affine(affine: np.ndarray) -> np.ndarray:
    """Voxel spacing in mm: the length of each affine column."""
    return np.asarray(np.linalg.norm(affine[:3, :3], axis=0), dtype=np.float64)


def region_volumes_cm3(
    mask: np.ndarray, spacing_mm: Sequence[float] | np.ndarray
) -> dict[str, float]:
    """Unrounded cm^3 volume per region name (``NCR``/``ED``/``ET``)."""
    voxel_cm3 = float(np.prod(spacing_mm) / _MM3_PER_CM3)
    return {
        region.name: float(np.count_nonzero(mask == region.label)) * voxel_cm3
        for region in REGIONS
    }
