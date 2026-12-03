"""User statistics aggregation."""

from __future__ import annotations

from ..domain.clock import utcnow
from ..domain.entities import User
from ..schemas.auth import UserStats
from .ports import ScanCounter


class StatsService:
    """Compute dashboard statistics for a user."""

    def __init__(self, images: ScanCounter) -> None:
        """Wire the image repository that answers the counts."""
        self._images = images

    def get_user_stats(self, user: User) -> UserStats:
        """Return scan and detection counts for a user."""
        month_start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return UserStats(
            total_scans=self._images.count_active(user.id),
            total_detections=self._images.count_confirmed_detections(user.id),
            scans_this_month=self._images.count_active(user.id, since=month_start),
        )
