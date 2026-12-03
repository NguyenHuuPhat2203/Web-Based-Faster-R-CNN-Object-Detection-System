"""Integration tests for live 3D segmentation via the case-viewer API."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api.dependencies import (
    get_case_viewer_service,
    get_segmentation_service,
)
from backend.core.case_store import CaseStore
from backend.main import app
from backend.services.case_viewer_service import CaseViewerService
from backend.services.ports import Segmentor
from backend.services.segmentation_service import SegmentationService

_CASE_ID = "BraTS2021_00001"
_SEGMENT_URL = f"/v2/case-viewer/cases/{_CASE_ID}/segment"
_V1_SEGMENT_URL = f"/case-viewer/cases/{_CASE_ID}/segment"


class _FakeSegmentor:
    """Stand-in for SwinUNETRSegmentor: instant, deterministic mask."""

    calls = 0

    def segment_volume(self, case_dir) -> tuple[np.ndarray, np.ndarray, float]:
        _FakeSegmentor.calls += 1
        mask = np.zeros((8, 8, 4), dtype=np.uint8)
        mask[2:4, 2:4, 1] = 1
        mask[1:6, 1:6, 0] = 2
        mask[4:6, 4:6, 2] = 4
        return mask, np.diag([10.0, 10.0, 10.0, 1.0]), 0.25


def _serve(root, load_segmentor: Callable[[], Segmentor]) -> None:
    """Route the case viewer to a store over ``root`` and the given model."""
    store = CaseStore(root)
    viewer = CaseViewerService(store)
    service = SegmentationService(store, load_segmentor)
    app.dependency_overrides[get_case_viewer_service] = lambda: viewer
    app.dependency_overrides[get_segmentation_service] = lambda: service


@pytest.fixture
def case_root(tmp_path, client: TestClient):
    """Synthetic case dir served with the fake model."""
    root = tmp_path / "cases"
    (root / _CASE_ID).mkdir(parents=True)
    _FakeSegmentor.calls = 0
    _serve(root, _FakeSegmentor)
    return root


def test_segment_requires_auth(client: TestClient, case_root) -> None:
    """Segmenting requires authentication."""
    assert client.post(_SEGMENT_URL).status_code == 401


def test_segment_returns_volumes_once(
    client: TestClient, auth_headers: dict[str, str], case_root
) -> None:
    """Segmentation returns region volumes with their total and reuses the mask."""
    first = client.post(_SEGMENT_URL, headers=auth_headers)
    second = client.post(_SEGMENT_URL, headers=auth_headers)

    assert first.status_code == 200
    body = first.json()
    assert body["case_id"] == _CASE_ID
    # 10 mm voxels -> 1 cm3 each: NCR 4, ED 25, ET 4
    assert body["volumes_cm3"] == {"NCR": 4.0, "ED": 25.0, "ET": 4.0}
    assert body["total_cm3"] == 33.0
    assert second.json() == body
    assert _FakeSegmentor.calls == 1


def test_v1_segment_alias_returns_the_v2_body(
    client: TestClient, auth_headers: dict[str, str], case_root
) -> None:
    """The deprecated v1 route answers with the same body as v2."""
    v1 = client.post(_V1_SEGMENT_URL, headers=auth_headers)
    v2 = client.post(_SEGMENT_URL, headers=auth_headers)

    assert v1.status_code == 200
    assert v1.json() == v2.json()


def test_segment_missing_case_404(
    client: TestClient, auth_headers: dict[str, str], case_root
) -> None:
    """Unknown case returns 404."""
    response = client.post(
        "/v2/case-viewer/cases/BraTS2021_99999/segment", headers=auth_headers
    )
    assert response.status_code == 404


def test_segment_model_unavailable_503(
    client: TestClient, auth_headers: dict[str, str], case_root
) -> None:
    """Missing weights surface as 503, not 404 or 500."""

    def _unavailable() -> Segmentor:
        raise FileNotFoundError("no weights")

    _serve(case_root, _unavailable)
    response = client.post(_SEGMENT_URL, headers=auth_headers)
    assert response.status_code == 503
    assert response.json() == {"detail": "segmentation model unavailable"}


def test_pred_volume_after_segment(
    client: TestClient, auth_headers: dict[str, str], case_root
) -> None:
    """Predicted volume is 404 before segmentation and NIfTI after."""
    url = f"/case-viewer/cases/{_CASE_ID}/volume?type=pred"
    assert client.get(url, headers=auth_headers).status_code == 404

    client.post(_SEGMENT_URL, headers=auth_headers)
    response = client.get(url, headers=auth_headers)

    assert response.status_code == 200
    # NIfTI-1 single-file magic 'n+1' sits at header offset 344
    assert response.content[344:347] == b"n+1"
