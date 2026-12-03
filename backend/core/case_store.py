"""BraTS case store: locate, read, and cache case files on disk.

One class owns the on-disk layout of a BraTS case directory plus its caches
(parsed expert segmentations, predicted masks). It satisfies the case-viewer
and segmentation ports; analysis lives in the services and rendering in the API.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import get_args

import nibabel as nib
import numpy as np
from nibabel.filebasedimages import ImageFileError

from ..domain.cases import ExpertSegmentation, PredictedMask, SourceVolumeKind
from ..domain.errors import NotFoundError, UnreadableCaseError

_SEG_SUFFIX = "_seg.nii.gz"
_BASE_SUFFIX = "_t1ce.nii.gz"
_CASE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_CASE_NOT_FOUND = "case not found"
# ponytail: LRU of 8 parsed segmentations (~9 MB each for 240x240x155);
# raise it if the viewer is used with many cases concurrently.
_PARSED_CASE_CACHE_SIZE = 8


def _find_case_file(directory: Path, suffix: str) -> Path:
    """Return the first file in ``directory`` ending with ``suffix``.

    Raises:
        NotFoundError: If the case has no such file.
    """
    matches = sorted(directory.glob(f"*{suffix}"))
    if not matches:
        raise NotFoundError(_CASE_NOT_FOUND)
    return matches[0]


class CaseStore:
    """Read-only access to the BraTS case folders under one root directory."""

    def __init__(self, root: Path) -> None:
        """Serve the cases found under ``root``."""
        self._root = Path(root).resolve()
        self._load_case = lru_cache(maxsize=_PARSED_CASE_CACHE_SIZE)(self._read_case)
        self._predicted: dict[str, PredictedMask] = {}

    def case_dir(self, case_id: str) -> Path:
        """Resolve a case directory contained under the root.

        Raises:
            NotFoundError: If the id is malformed, escapes the root, or is absent.
        """
        if not _CASE_ID_RE.fullmatch(case_id) or ".." in case_id:
            raise NotFoundError(_CASE_NOT_FOUND)
        candidate = (self._root / case_id).resolve()
        if not candidate.is_relative_to(self._root) or not candidate.is_dir():
            raise NotFoundError(_CASE_NOT_FOUND)
        return candidate

    def case_ids(self) -> list[str]:
        """Ids of the case folders that contain an expert segmentation."""
        if not self._root.is_dir():
            return []
        return [
            directory.name
            for directory in self._root.iterdir()
            if directory.is_dir() and any(directory.glob(f"*{_SEG_SUFFIX}"))
        ]

    def expert_segmentation(self, case_id: str) -> ExpertSegmentation:
        """The case's expert label volume and spacing (cached).

        Raises:
            NotFoundError: If the case or its segmentation is missing.
            UnreadableCaseError: If the segmentation file cannot be parsed.
        """
        return self._load_case(case_id)

    def base_slice(self, case_id: str, z: int) -> np.ndarray:
        """Axial slice ``z`` of the T1-CE volume as float32."""
        base_image = nib.Nifti1Image.from_filename(
            _find_case_file(self.case_dir(case_id), _BASE_SUFFIX)
        )
        return np.asarray(base_image.dataobj[..., z], dtype=np.float32)

    def volume_path(self, case_id: str, kind: SourceVolumeKind) -> Path:
        """Path of a source volume (kind: t1ce | seg) for streaming.

        Raises:
            ValueError: If ``kind`` is unknown.
            NotFoundError: If the case or volume is missing.
        """
        if kind not in get_args(SourceVolumeKind):
            raise ValueError(f"unknown volume kind {kind}")
        return _find_case_file(self.case_dir(case_id), f"_{kind}.nii.gz")

    def put_mask(
        self, case_id: str, mask: np.ndarray, affine: np.ndarray, seconds: float
    ) -> PredictedMask:
        """Store a predicted mask and return the stored entry."""
        entry = PredictedMask(mask=mask, affine=affine, seconds=seconds)
        self._predicted[case_id] = entry
        return entry

    def get_mask(self, case_id: str) -> PredictedMask | None:
        """The stored predicted mask, or None before segmentation runs."""
        return self._predicted.get(case_id)

    def mask_bytes(self, case_id: str) -> bytes | None:
        """Uncompressed NIfTI bytes of the predicted mask, or None when absent."""
        entry = self._predicted.get(case_id)
        if entry is None:
            return None
        return nib.Nifti1Image(entry.mask, entry.affine).to_bytes()

    def _read_case(self, case_id: str) -> ExpertSegmentation:
        """Load a case's expert segmentation."""
        path = _find_case_file(self.case_dir(case_id), _SEG_SUFFIX)
        try:
            seg_image = nib.Nifti1Image.from_filename(path)
            zooms = seg_image.header.get_zooms()
            return ExpertSegmentation(
                labels=np.asarray(seg_image.dataobj, dtype=np.uint8),
                spacing=(float(zooms[0]), float(zooms[1]), float(zooms[2])),
            )
        except (OSError, EOFError, ValueError, ImageFileError) as exc:
            raise UnreadableCaseError("case unreadable") from exc
