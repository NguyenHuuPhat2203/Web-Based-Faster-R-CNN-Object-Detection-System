"""Persist scan uploads and detection results."""

from __future__ import annotations

import hashlib
import io

from PIL import Image as PILImage
from PIL import ImageOps

from ml.core.entities import Detection as InferredDetection

from ..domain.entities import Detection, Scan, User
from ..domain.inference import ScanResult
from .ports import FileStore, ScanWriter


def _stored_detection(detection: InferredDetection) -> Detection:
    """Map a model detection onto the stored finding."""
    x1, y1, x2, y2 = detection.box
    return Detection(
        label=detection.label,
        label_name=detection.label_name,
        score=detection.score,
        x1=x1,
        y1=y1,
        x2=x2,
        y2=y2,
    )


class ScanPersistenceService:
    """Save uploaded scans and detection rows for a user."""

    def __init__(self, scans: ScanWriter, files: FileStore) -> None:
        """Wire the scan writer and the scan file storage."""
        self._scans = scans
        self._files = files

    def save_scan_result(self, *, user: User, result: ScanResult) -> Scan:
        """Persist an uploaded scan (raw bytes) and its detections.

        MIME type and file extension come from the decoded image format, never
        from the client-supplied name or ``Content-Type``, because the stored
        file is later served back with that MIME type.

        Args:
            user: Authenticated user instance.
            result: The upload and its detections to persist (bytes already
                validated).

        Returns:
            The persisted scan.
        """
        with PILImage.open(io.BytesIO(result.contents)) as decoded:
            image_format = decoded.format or "PNG"
            # Same frame the detector used (see InferenceEngine decode).
            width, height = ImageOps.exif_transpose(decoded).size
        path = self._files.save(user.id, result.contents, f".{image_format.lower()}")

        return self._scans.add(
            Scan(
                user_id=user.id,
                original_name=result.original_name or "unknown",
                stored_name=path.name,
                filepath=str(path),
                mime_type=PILImage.MIME.get(image_format, "application/octet-stream"),
                width=width,
                height=height,
                file_size=len(result.contents),
                content_hash=hashlib.sha256(result.contents).hexdigest(),
                model_type=result.model_type,
                model_version=result.model_version,
                threshold=result.threshold,
                detections=[_stored_detection(d) for d in result.detections],
            )
        )
