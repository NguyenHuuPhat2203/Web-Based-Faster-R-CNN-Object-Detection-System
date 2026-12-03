"""Unit tests for the BraTS case store (locate, read, cache case files)."""

from __future__ import annotations

import nibabel as nib
import numpy as np
import pytest

from backend.core.case_store import CaseStore
from backend.domain.errors import NotFoundError, UnreadableCaseError


def _write_case(root, name: str = "BraTS2021_00001") -> None:
    """Write a tiny synthetic BraTS-style case (t1ce + seg) into ``root``."""
    case_dir = root / name
    case_dir.mkdir(parents=True)

    seg = np.zeros((8, 8, 4), dtype=np.uint8)
    seg[2:5, 2:5, 1] = 1  # NCR: 3*3 = 9 voxels (slice 1)
    seg[1:6, 1:6, 0] = 2  # ED: 5*5 = 25 voxels (slice 0)
    seg[3:6, 3:6, 3] = 4  # ET: 3*3 = 9 voxels (slice 3)

    base = np.zeros((8, 8, 4), dtype=np.uint16)
    base[..., 1] = 200  # visible contrast on slice 1

    nib.save(nib.Nifti1Image(seg, affine=np.eye(4)), case_dir / f"{name}_seg.nii.gz")
    nib.save(nib.Nifti1Image(base, affine=np.eye(4)), case_dir / f"{name}_t1ce.nii.gz")


@pytest.fixture
def store(tmp_path) -> CaseStore:
    """A store over a synthetic case root."""
    return CaseStore(tmp_path)


def test_case_ids_lists_only_cases_with_expert_segmentation(
    tmp_path, store: CaseStore
) -> None:
    """Folders without a ``*_seg.nii.gz`` are not cases."""
    _write_case(tmp_path, "BraTS2021_00001")
    (tmp_path / "no_seg_case").mkdir()
    (tmp_path / "no_seg_case" / "x_t1ce.nii.gz").write_bytes(b"x")

    assert store.case_ids() == ["BraTS2021_00001"]


def test_case_ids_empty_without_root(tmp_path) -> None:
    """A missing case root lists no cases."""
    assert CaseStore(tmp_path / "missing").case_ids() == []


def test_expert_segmentation_reads_labels_and_spacing(
    tmp_path, store: CaseStore
) -> None:
    """The parsed segmentation keeps the labels, slice count, and header zooms."""
    _write_case(tmp_path)

    expert = store.expert_segmentation("BraTS2021_00001")

    assert expert.slices == 4
    assert expert.spacing == (1.0, 1.0, 1.0)
    assert int(np.count_nonzero(expert.labels == 2)) == 25
    assert store.expert_segmentation("BraTS2021_00001") is expert


def test_expert_segmentation_reports_unreadable_files(
    tmp_path, store: CaseStore
) -> None:
    """A corrupt segmentation is an unreadable case, not a raw parser error."""
    case_dir = tmp_path / "BraTS2021_00001"
    case_dir.mkdir()
    (case_dir / "BraTS2021_00001_seg.nii.gz").write_bytes(b"not a nifti")

    with pytest.raises(UnreadableCaseError):
        store.expert_segmentation("BraTS2021_00001")
    with pytest.raises(NotFoundError):
        store.expert_segmentation("BraTS2021_99999")


def test_base_slice_returns_float_slice(tmp_path, store: CaseStore) -> None:
    """The T1-CE slice comes back as float32 with the right contrast."""
    _write_case(tmp_path)

    base = store.base_slice("BraTS2021_00001", 1)

    assert base.dtype == np.float32
    assert base.shape == (8, 8)
    assert base.max() == 200


def test_volume_path_resolves_and_raises(tmp_path, store: CaseStore) -> None:
    """Volume path points at the right file; unknown kind and missing case raise."""
    _write_case(tmp_path)

    seg = store.volume_path("BraTS2021_00001", "seg")
    base = store.volume_path("BraTS2021_00001", "t1ce")
    assert seg.name == "BraTS2021_00001_seg.nii.gz"
    assert base.name == "BraTS2021_00001_t1ce.nii.gz"

    with pytest.raises(ValueError):
        store.volume_path("BraTS2021_00001", "pred")  # type: ignore[arg-type]
    with pytest.raises(NotFoundError):
        store.volume_path("BraTS2021_99999", "t1ce")


def test_put_mask_and_mask_bytes_roundtrip(tmp_path, store: CaseStore) -> None:
    """A stored mask round-trips to NIfTI bytes and back."""
    _write_case(tmp_path)
    assert store.mask_bytes("BraTS2021_00001") is None

    mask = np.zeros((8, 8, 4), dtype=np.uint8)
    mask[2, 2, 1] = 4
    stored = store.put_mask("BraTS2021_00001", mask, np.eye(4), 12.5)

    assert store.get_mask("BraTS2021_00001") is stored
    assert stored.seconds == 12.5
    data = store.mask_bytes("BraTS2021_00001")
    assert data is not None
    img = nib.Nifti1Image.from_bytes(data)
    assert img.get_fdata()[2, 2, 1] == 4
    assert store.mask_bytes("BraTS2021_99999") is None


def test_case_dir_rejects_traversal(tmp_path, store: CaseStore) -> None:
    """Ids that escape the case root are reported as missing cases."""
    secret = tmp_path.parent / "secret_case"
    secret.mkdir()
    (secret / "x_t1ce.nii.gz").write_bytes(b"x")
    with pytest.raises(NotFoundError):
        store.case_dir("../secret_case")
    with pytest.raises(NotFoundError):
        store.case_dir(r"..\\secret_case")
    with pytest.raises(NotFoundError):
        store.volume_path("BraTS2021_00001/../secret_case", "t1ce")
