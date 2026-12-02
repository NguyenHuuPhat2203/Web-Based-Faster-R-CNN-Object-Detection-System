"""Persist scan uploads and detection results."""

from __future__ import annotations

import hashlib
import io

from PIL import Image as PILImage
from PIL import ImageOps

from ml.core.entities import Detection, Scan

from ..core.storage import ScanFileStorage
from ..models import Detection as DetectionRow
from ..models import Image, User
from ..repositories.image_repository import ImageRepository


def _detection_row(detection: Detection) -> DetectionRow:
    """Map a detection entity onto its ORM row."""
    x1, y1, x2, y2 = detection.box
    return DetectionRow(
        label=detection.label,
        label_name=detection.label_name,
        score=detection.score,
        x1=x1,
        y1=y1,
        x2=x2,
        y2=y2,
    )


class ScanPersistenceService:
    """Save uploaded images and detection rows for a user."""

    def __init__(self, images: ImageRepository, files: ScanFileStorage) -> None:
        """Wire the image repository and the scan file storage."""
        self._images = images
        self._files = files

    def save_scan_result(self, *, user: User, scan: Scan) -> Image:
        """Persist an uploaded image (raw bytes) and its detections.

        MIME type and file extension come from the decoded image format, never
        from the client-supplied name or ``Content-Type``, because the stored
        file is later served back with that MIME type.

        Args:
            user: Authenticated user instance.
            scan: The scan artifact to persist (bytes already validated).

        Returns:
            Persisted image ORM instance.
        """
        with PILImage.open(io.BytesIO(scan.contents)) as decoded:
            image_format = decoded.format or "PNG"
            # Same frame the detector used (see InferenceEngine decode).
            width, height = ImageOps.exif_transpose(decoded).size
        path = self._files.save(user.id, scan.contents, f".{image_format.lower()}")

        image = Image(
            user_id=user.id,
            original_name=scan.original_name or "unknown",
            stored_name=path.name,
            filepath=str(path),
            mime_type=PILImage.MIME.get(image_format, "application/octet-stream"),
            width=width,
            height=height,
            file_size=len(scan.contents),
            content_hash=hashlib.sha256(scan.contents).hexdigest(),
            model_type=scan.model_type,
            model_version=scan.model_version,
            threshold=scan.threshold,
        )
        rows = [_detection_row(detection) for detection in scan.detections]
        return self._images.create_with_detections(image, rows)
