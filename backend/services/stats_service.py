"""User statistics aggregation."""

from __future__ import annotations

from dataclasses import dataclass

from ..domain.clock import utcnow
from ..domain.entities import User
from .ports import ScanCounter


@dataclass(frozen=True)
class ScanStats:
    """Scan and detection counts for one user."""

    total_scans: int
    total_detections: int
    scans_this_month: int


class StatsService:
    """Compute dashboard statistics for a user."""

    def __init__(self, images: ScanCounter) -> None:
        """Wire the store that answers the counts."""
        self._images = images

    def get_user_stats(self, user: User) -> ScanStats:
        """Return scan and detection counts for a user."""
        month_start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return ScanStats(
            total_scans=self._images.count_active(user.id),
            total_detections=self._images.count_confirmed_detections(user.id),
            scans_this_month=self._images.count_active(user.id, since=month_start),
        )
