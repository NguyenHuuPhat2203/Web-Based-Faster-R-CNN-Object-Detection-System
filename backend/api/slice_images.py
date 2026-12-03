"""Presentation of case-viewer slices: base64 PNGs for the browser."""

from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image

from ml.core.labels import REGIONS

from ..domain.cases import CaseSlice
from ..schemas.case_viewer import SliceOut

_MASK_ALPHA = 220
_PERCENTILES = (1, 99)
_MIN_INTENSITY_RANGE = 1e-6
_MAX_GRAY = 255.0


def _encode_png(image: Image.Image) -> str:
    """Encode a PIL image as base64 PNG."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _base_to_gray(base_slice: np.ndarray) -> Image.Image:
    """Scale intensities between their 1st and 99th percentile to 8-bit gray."""
    low, high = np.percentile(base_slice, _PERCENTILES)
    span = max(high - low, _MIN_INTENSITY_RANGE)
    scaled = np.clip((base_slice - low) / span * _MAX_GRAY, 0, _MAX_GRAY)
    return Image.fromarray(scaled.astype(np.uint8), mode="L")


def _mask_to_rgba(mask_slice: np.ndarray) -> Image.Image:
    """Colorize a label slice as RGBA (transparent background)."""
    rgba = np.zeros((*mask_slice.shape, 4), dtype=np.uint8)
    for region in REGIONS:
        rgba[mask_slice == region.label] = (*region.color, _MASK_ALPHA)
    return Image.fromarray(rgba, mode="RGBA")


def render_slice(case_slice: CaseSlice) -> SliceOut:
    """Render a slice's base image and region mask as base64 PNGs."""
    return SliceOut(
        slice_index=case_slice.slice_index,
        slices=case_slice.slices,
        base=_encode_png(_base_to_gray(case_slice.base)),
        mask=_encode_png(_mask_to_rgba(case_slice.labels)),
    )
