"""Unit tests for the case-viewer use cases over a real case store."""

from __future__ import annotations

import nibabel as nib
import numpy as np
import pytest

from backend.core.case_store import CaseStore
from backend.domain.errors import NotFoundError
from backend.services.case_viewer_service import CaseViewerService

_CASE = "BraTS2021_00001"


def _write_case(root, name: str = _CASE, affine: np.ndarray | None = None) -> None:
    """Write a tiny synthetic BraTS-style case (t1ce + seg) into ``root``."""
    affine = np.eye(4) if affine is None else affine
    case_dir = root / name
    case_dir.mkdir(parents=True)

    seg = np.zeros((8, 8, 4), dtype=np.uint8)
    seg[2:5, 2:5, 1] = 1  # NCR: 3*3 = 9 voxels (slice 1)
    seg[1:6, 1:6, 0] = 2  # ED: 5*5 = 25 voxels (slice 0)
    seg[3:6, 3:6, 3] = 4  # ET: 3*3 = 9 voxels (slice 3)

    base = np.zeros((8, 8, 4), dtype=np.uint16)
    base[..., 1] = 200  # visible contrast on slice 1

    nib.save(nib.Nifti1Image(seg, affine), case_dir / f"{name}_seg.nii.gz")
    nib.save(nib.Nifti1Image(base, affine), case_dir / f"{name}_t1ce.nii.gz")


@pytest.fixture
def viewer(tmp_path) -> CaseViewerService:
    """A service over a synthetic case root."""
    return CaseViewerService(CaseStore(tmp_path))


def test_list_cases_computes_region_volumes(tmp_path, viewer) -> None:
    """Voxel counts * spacing yield per-region cm3 volumes and their total."""
    _write_case(tmp_path)

    (summary,) = viewer.list_cases()

    assert summary.case_id == _CASE
    assert summary.slices == 4
    # spacing 1mm -> voxel volume 1 mm3 = 0.001 cm3
    assert summary.volumes_cm3["NCR"] == pytest.approx(9 * 0.001)
    assert summary.volumes_cm3["ED"] == pytest.approx(25 * 0.001)
    assert summary.volumes_cm3["ET"] == pytest.approx(9 * 0.001)
    assert summary.total_cm3 == pytest.approx(43 * 0.001)


def test_list_cases_uses_header_spacing(tmp_path, viewer) -> None:
    """Anisotropic voxels scale the volumes (2 x 1 x 1 mm = 0.002 cm3)."""
    _write_case(tmp_path, affine=np.diag([2.0, 1.0, 1.0, 1.0]))

    (summary,) = viewer.list_cases()

    assert summary.total_cm3 == pytest.approx(43 * 0.002)


def test_list_cases_sorts_by_tumor_volume_desc(tmp_path, viewer) -> None:
    """Largest-tumor cases come first; cases without seg are filtered."""
    _write_case(tmp_path, "BraTS2021_00001")
    _write_case(tmp_path, "BraTS2021_00002")
    seg_path = tmp_path / "BraTS2021_00002" / "BraTS2021_00002_seg.nii.gz"
    seg = nib.Nifti1Image.from_filename(seg_path).get_fdata().astype(np.uint8)
    seg[5:8, 5:8, 0:4] = 4
    nib.save(nib.Nifti1Image(seg, affine=np.eye(4)), seg_path)
    (tmp_path / "no_seg_case").mkdir()
    (tmp_path / "no_seg_case" / "x_t1ce.nii.gz").write_bytes(b"x")

    cases = viewer.list_cases()

    assert [c.case_id for c in cases] == ["BraTS2021_00002", "BraTS2021_00001"]
    assert cases[0].total_cm3 > cases[1].total_cm3


def test_list_cases_skips_unreadable_cases(tmp_path, viewer) -> None:
    """A corrupt segmentation drops out of the list instead of failing it."""
    _write_case(tmp_path)
    bad = tmp_path / "BraTS2021_00002"
    bad.mkdir()
    (bad / "BraTS2021_00002_seg.nii.gz").write_bytes(b"not a nifti")

    assert [c.case_id for c in viewer.list_cases()] == [_CASE]


def test_get_slice_returns_arrays_and_clamps(tmp_path, viewer) -> None:
    """A slice carries base and label arrays; z is clamped into the volume."""
    _write_case(tmp_path)

    middle = viewer.get_slice(_CASE, 1)
    clamped = viewer.get_slice(_CASE, 999)
    floor = viewer.get_slice(_CASE, -5)

    assert (middle.slice_index, middle.slices) == (1, 4)
    assert middle.base.shape == middle.labels.shape == (8, 8)
    assert middle.base.max() == 200
    assert int(np.count_nonzero(middle.labels == 1)) == 9
    assert clamped.slice_index == 3
    assert floor.slice_index == 0


def test_get_volume_describes_source_files(tmp_path, viewer) -> None:
    """Source volumes resolve to the file and a download name."""
    _write_case(tmp_path)

    seg = viewer.get_volume(_CASE, "seg")
    base = viewer.get_volume(_CASE, "t1ce")

    assert seg.filename == f"{_CASE}_seg.nii.gz"
    assert seg.source == tmp_path / _CASE / f"{_CASE}_seg.nii.gz"
    assert base.source == tmp_path / _CASE / f"{_CASE}_t1ce.nii.gz"
    with pytest.raises(NotFoundError):
        viewer.get_volume("BraTS2021_99999", "t1ce")


def test_get_volume_pred_needs_a_stored_mask(tmp_path) -> None:
    """The predicted volume is missing until a mask is stored, then NIfTI bytes."""
    _write_case(tmp_path)
    store = CaseStore(tmp_path)
    viewer = CaseViewerService(store)
    with pytest.raises(NotFoundError, match="case not segmented"):
        viewer.get_volume(_CASE, "pred")

    store.put_mask(_CASE, np.zeros((8, 8, 4), dtype=np.uint8), np.eye(4), 1.0)
    pred = viewer.get_volume(_CASE, "pred")

    assert pred.filename == f"{_CASE}_pred.nii"
    assert isinstance(pred.source, bytes)
    assert pred.source[344:347] == b"n+1"
