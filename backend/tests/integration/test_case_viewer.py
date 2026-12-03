"""Integration tests for the case-viewer API."""

from __future__ import annotations

import nibabel as nib
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api.dependencies import get_case_viewer_service
from backend.core.case_store import CaseStore
from backend.main import app
from backend.services.case_viewer_service import CaseViewerService


def _make_case(root, name: str = "BraTS2021_00001") -> str:
    case_dir = root / name
    case_dir.mkdir(parents=True)
    seg = np.zeros((8, 8, 4), dtype=np.uint8)
    seg[2:5, 2:5, 1] = 1
    seg[1:6, 1:6, 0] = 2
    seg[3:6, 3:6, 3] = 4
    base = np.zeros((8, 8, 4), dtype=np.uint16)
    base[..., 1] = 200
    nib.save(nib.Nifti1Image(seg, affine=np.eye(4)), case_dir / f"{name}_seg.nii.gz")
    nib.save(nib.Nifti1Image(base, affine=np.eye(4)), case_dir / f"{name}_t1ce.nii.gz")
    return str(case_dir)


@pytest.fixture
def case_dir(tmp_path, client: TestClient) -> str:
    """Serve one synthetic case through a fresh case-viewer service."""
    root = tmp_path / "cases"
    root.mkdir()
    case_dir = _make_case(root)
    service = CaseViewerService(CaseStore(root))
    app.dependency_overrides[get_case_viewer_service] = lambda: service
    return case_dir


def test_requires_auth(client: TestClient, case_dir: str) -> None:
    """Case-viewer endpoints require authentication like everything else."""
    response = client.get("/case-viewer/cases")
    assert response.status_code == 401


def test_lists_cases_with_region_volumes(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """Volumes are keyed by region code, with their total next to them."""
    response = client.get("/case-viewer/cases", headers=auth_headers)
    assert response.status_code == 200
    (case,) = response.json()["cases"]
    assert case["case_id"] == "BraTS2021_00001"
    assert case["slices"] == 4
    assert case["volumes_cm3"] == {"NCR": 0.009, "ED": 0.025, "ET": 0.009}
    assert case["total_cm3"] == pytest.approx(0.043)


def test_volume_stream_requires_auth(client: TestClient, case_dir: str) -> None:
    """Volume download requires authentication."""
    response = client.get("/case-viewer/cases/BraTS2021_00001/volume?type=t1ce")
    assert response.status_code == 401


def test_volume_streams_nifti(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """Volume endpoint streams the NIfTI file for NiiVue 3D rendering."""
    response = client.get(
        "/case-viewer/cases/BraTS2021_00001/volume?type=t1ce", headers=auth_headers
    )
    assert response.status_code == 200
    # synthetic files are .nii.gz -> gzip magic 1f 8b
    assert response.content[:2] == b"\x1f\x8b"
    content_type = response.headers.get("content-type", "").lower()
    disposition = response.headers.get("content-disposition", "").lower()
    assert "nii" in content_type or "nii" in disposition
