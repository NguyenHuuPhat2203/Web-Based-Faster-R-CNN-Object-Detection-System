"""Integration tests for PDF report generation."""

from fastapi.testclient import TestClient


class TestReport:
    """Tests for detection report downloads."""

    def test_generate_report(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        png_bytes: bytes,
    ) -> None:
        """Generate a PDF report for a stored scan."""
        client.post(
            "/predict/faster-rcnn",
            files={"file": ("scan.png", png_bytes, "image/png")},
            headers=auth_headers,
        )
        list_response = client.get("/images", headers=auth_headers)
        image_id = list_response.json()["images"][0]["id"]

        response = client.get(f"/images/{image_id}/report", headers=auth_headers)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert (
            f"filename=IMG-{image_id:06d}-report.pdf"
            in response.headers["content-disposition"]
        )
        assert response.content.startswith(b"%PDF")
