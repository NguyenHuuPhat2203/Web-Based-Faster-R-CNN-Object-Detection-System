"""Data-access layer for image and detection records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func

from ..models import Detection, Image
from .base import Repository


class ImageRepository(Repository[Image]):
    """Repository for ``Image`` and ``Detection`` persistence operations."""

    model = Image

    def list_for_user(self, user_id: int) -> list[Image]:
        """Return non-deleted images for a user ordered by upload time."""
        return (
            self._db.query(Image)
            .filter(Image.user_id == user_id, ~Image.deleted)
            .order_by(Image.uploaded_at.desc())
            .all()
        )

    def count_active(self, user_id: int, *, since: datetime | None = None) -> int:
        """Count a user's non-deleted images, optionally uploaded since ``since``."""
        query = self._db.query(Image).filter(Image.user_id == user_id, ~Image.deleted)
        if since is not None:
            query = query.filter(Image.uploaded_at >= since)
        return query.count()

    def count_confirmed_detections(self, user_id: int) -> int:
        """Count detections at or above their scan's stored threshold.

        v2 stores detections down to a low score floor; this counts what the
        user saw at the threshold saved with each scan.
        """
        return (
            self._db.query(Detection)
            .join(Image)
            .filter(
                Image.user_id == user_id,
                ~Image.deleted,
                Detection.score >= func.coalesce(Image.threshold, 0.0),
            )
            .count()
        )

    def soft_delete(self, image: Image) -> None:
        """Mark an image as deleted."""
        image.deleted = True
        self._db.commit()

    def create_with_detections(
        self,
        image: Image,
        detections: list[Detection],
    ) -> Image:
        """Persist an image and its detections."""
        self._db.add(image)
        self._db.flush()
        for detection in detections:
            detection.image_id = image.id
            self._db.add(detection)
        self._db.commit()
        self._db.refresh(image)
        return image
