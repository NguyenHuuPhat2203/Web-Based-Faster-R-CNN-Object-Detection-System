"""Unit tests for scan persistence service."""

import io

from PIL import Image as PILImage

from backend.core.storage import ScanFileStorage
from backend.domain.entities import User
from backend.repositories.image_repository import ImageRepository
from backend.services.scan_persistence_service import ScanPersistenceService
from ml.core.entities import Detection, Scan


class TestScanPersistenceService:
    """Scan persistence unit tests."""

    def test_save_scan_result(self, db_session, tmp_path) -> None:
        """Persist an image and associated detections."""
        user = User(email="scan@example.com", username="Scanner")
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        pil_image = PILImage.new("RGB", (32, 32), color=(128, 128, 128))
        buffer = io.BytesIO()
        pil_image.save(buffer, format="PNG")
        contents = buffer.getvalue()

        service = ScanPersistenceService(
            ImageRepository(db_session), ScanFileStorage(tmp_path)
        )
        scan = Scan(
            contents=contents,
            original_name="scan.jpg",
            threshold=0.5,
            model_type="faster-rcnn",
            model_version="test",
            detections=[
                Detection(
                    box=[1.0, 2.0, 10.0, 12.0],
                    label=1,
                    score=0.9,
                    label_name="positive",
                )
            ],
        )
        image = service.save_scan_result(user=user, scan=scan)

        assert image.id is not None
        assert image.mime_type == "image/png"
        assert image.stored_name.endswith(".png")
        assert (image.width, image.height) == (32, 32)
        assert (tmp_path / str(user.id) / image.stored_name).read_bytes() == contents
        assert len(image.detections) == 1
        assert image.detections[0].label_name == "positive"
