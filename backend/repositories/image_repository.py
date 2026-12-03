"""Data-access layer for image and detection records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select

from ..domain.entities import Image
from .base import Repository
from .orm import detections, images

_ACTIVE = ~images.c.deleted


class ImageRepository(Repository[Image]):
    """Repository for ``Image`` and ``Detection`` persistence operations."""

    model = Image

    def list_for_user(self, user_id: int) -> list[Image]:
        """Return non-deleted images for a user ordered by upload time."""
        query = (
            select(Image)
            .where(images.c.user_id == user_id, _ACTIVE)
            .order_by(images.c.uploaded_at.desc())
        )
        return list(self._db.scalars(query))

    def count_active(self, user_id: int, *, since: datetime | None = None) -> int:
        """Count a user's non-deleted images, optionally uploaded since ``since``."""
        query = (
            select(func.count())
            .select_from(images)
            .where(images.c.user_id == user_id, _ACTIVE)
        )
        if since is not None:
            query = query.where(images.c.uploaded_at >= since)
        return self._db.scalar(query) or 0

    def count_confirmed_detections(self, user_id: int) -> int:
        """Count detections at or above their scan's stored threshold.

        v2 stores detections down to a low score floor; this counts what the
        user saw at the threshold saved with each scan.
        """
        query = (
            select(func.count(detections.c.id))
            .select_from(detections.join(images))
            .where(
                images.c.user_id == user_id,
                _ACTIVE,
                detections.c.score >= func.coalesce(images.c.threshold, 0.0),
            )
        )
        return self._db.scalar(query) or 0
