"""Scan ownership and history business logic."""

from __future__ import annotations

from ..domain.entities import Scan, User
from ..domain.errors import ForbiddenError, NotFoundError
from .ports import ScanHistory


class ScanService:
    """Manage user-owned scans."""

    def __init__(self, scans: ScanHistory) -> None:
        """Wire the scan history store."""
        self._scans = scans

    def list_for_user(self, user: User) -> list[Scan]:
        """Return all active scans for a user."""
        return self._scans.list_for_user(user.id)

    def get_owned_scan(self, user: User, scan_id: int) -> Scan:
        """Return a scan owned by the given user.

        Args:
            user: Authenticated user instance.
            scan_id: Target scan primary key.

        Returns:
            Owned scan instance.

        Raises:
            NotFoundError: If the scan does not exist or is deleted.
            ForbiddenError: If the scan belongs to another user.
        """
        scan = self._scans.get(scan_id)
        if scan is None or scan.deleted:
            raise NotFoundError("Scan not found")
        if not scan.is_owned_by(user):
            raise ForbiddenError("Not your scan")
        return scan

    def soft_delete(self, user: User, scan_id: int) -> None:
        """Soft-delete a scan owned by the user."""
        scan = self.get_owned_scan(user, scan_id)
        scan.soft_delete()
        self._scans.save(scan)
