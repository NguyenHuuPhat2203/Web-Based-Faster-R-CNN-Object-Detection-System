"""Integration tests for the case-viewer API."""

from __future__ import annotations

import base64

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


@pytest.mark.parametrize("url", ["/v2/case-viewer/cases", "/case-viewer/cases"])
def test_requires_auth(client: TestClient, case_dir: str, url: str) -> None:
    """Case-viewer endpoints require authentication like everything else."""
    response = client.get(url)
    assert response.status_code == 401


def test_lists_cases_with_region_volumes(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """v2 keys volumes by region code and reports their total next to them."""
    response = client.get("/v2/case-viewer/cases", headers=auth_headers)
    assert response.status_code == 200
    (case,) = response.json()["cases"]
    assert case["case_id"] == "BraTS2021_00001"
    assert case["slices"] == 4
    assert case["volumes_cm3"] == {"NCR": 0.009, "ED": 0.025, "ET": 0.009}
    assert case["total_cm3"] == pytest.approx(0.043)


def test_v1_lists_cases_with_lowercase_volumes(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """The deprecated v1 list keeps lowercase keys with the total inside."""
    response = client.get("/case-viewer/cases", headers=auth_headers)
    assert response.status_code == 200
    (case,) = response.json()["cases"]
    assert case["volumes_cm3"] == {
        "ncr": 0.009,
        "ed": 0.025,
        "et": 0.009,
        "total": 0.043,
    }


def test_slice_returns_base64_pngs(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """A slice request returns base64 PNGs for base image and mask."""
    response = client.get(
        "/case-viewer/cases/BraTS2021_00001/slices/1", headers=auth_headers
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["slice_index"] == 1
    assert base64.b64decode(payload["base"]).startswith(b"\x89PNG")
    assert base64.b64decode(payload["mask"]).startswith(b"\x89PNG")


def test_slice_clamps_out_of_range(
    client: TestClient, auth_headers: dict[str, str], case_dir: str
) -> None:
    """Out-of-range z values are clamped to the volume."""
    response = client.get(
        "/case-viewer/cases/BraTS2021_00001/slices/999", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["slice_index"] == 3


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
