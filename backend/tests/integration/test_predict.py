"""Integration tests for the prediction routes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.services.prediction_service import PredictionService

_PREDICT_URL = "/predict/faster-rcnn"


class TestPredict:
    """``POST /predict/{model_type}``: one item-schema object per upload."""

    def test_requires_auth(self, client: TestClient) -> None:
        """Auth is checked before the upload is read."""
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.png", b"not an image", "image/png")},
        )
        assert response.status_code == 401

    def test_rejects_non_image(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        """Reject non-image uploads."""
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.txt", b"hello", "text/plain")},
            headers=auth_headers,
        )
        assert response.status_code == 400
        assert "image" in response.json()["detail"].lower()

    def test_rejects_large_file(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        """Reject uploads larger than the configured limit."""
        big = b"x" * (11 * 1024 * 1024)
        response = client.post(
            _PREDICT_URL,
            files={"file": ("big.png", big, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 413

    def test_item_schema_ok(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """Successful inference returns ``{status, result}``."""
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "result" in data
        assert "success" not in data
        assert "boxes" in data["result"]
        assert data["result"]["model_type"] == "faster-rcnn"
        listed = client.get("/images", headers=auth_headers).json()["images"]
        assert data["result"]["image_id"] == listed[0]["id"]

    def test_returns_full_box_set_below_default_threshold(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """All post-NMS boxes come back; the client slider owns filtering."""
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 200
        result = response.json()["result"]
        # Mock returns scores [0.9, 0.3]; both must be present even though the
        # default threshold is 0.5: the server must NOT filter.
        assert len(result["boxes"]) == 2
        assert result["scores"] == [0.9, 0.3]

    def test_passes_floor_score(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
        monkeypatch,
    ) -> None:
        """The route passes the score floor (0.1) into the service."""
        captured: dict = {}
        original = PredictionService.run

        def spy(self, user, request):
            captured["request"] = request
            return original(self, user, request)

        monkeypatch.setattr(PredictionService, "run", spy)
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert captured["request"].score_floor == 0.1

    def test_explain_query_accepted(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """``explain=true`` is accepted."""
        response = client.post(
            f"{_PREDICT_URL}?explain=true",
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_sanitizes_inference_exception(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
        monkeypatch,
    ) -> None:
        """Inference exceptions must not leak internals in the response."""

        def boom(self, user, request):
            raise RuntimeError("/secret/checkpoint")

        monkeypatch.setattr(PredictionService, "run", boom)
        response = client.post(
            _PREDICT_URL,
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.json()["error"] == {
            "code": "INFERENCE_FAILED",
            "message": "Inference failed",
        }
        assert "/secret/checkpoint" not in response.text

    def test_runs_any_served_model(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """The model id in the path picks the served model."""
        response = client.post(
            "/predict/yolov8",
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["result"]["model_type"] == "yolov8"

    def test_unknown_model_is_404(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """An unserved model id is a 404, not an inference failure."""
        response = client.post(
            "/predict/nope",
            files={"file": ("test.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "Unknown model: nope"}


class TestModels:
    """``GET /models``: the served-model catalog."""

    def test_lists_served_models_default_first(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        """The catalog names every served model, Faster R-CNN first."""
        response = client.get("/models", headers=auth_headers)
        assert response.status_code == 200
        models = response.json()["models"]
        assert [m["model_type"] for m in models] == ["faster-rcnn", "yolov8"]
        assert [m["explainable"] for m in models] == [True, False]
        assert models[0]["display_name"] == "Faster R-CNN"

    def test_requires_auth(self, client: TestClient) -> None:
        """The catalog is for signed-in users only."""
        assert client.get("/models").status_code == 401
