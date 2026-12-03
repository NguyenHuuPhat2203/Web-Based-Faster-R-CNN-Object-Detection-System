"""Unit tests for scan service ownership checks."""

from backend.domain.entities import Scan, User
from backend.domain.errors import ForbiddenError, NotFoundError
from backend.repositories.scan_repository import ScanRepository
from backend.services.scan_service import ScanService


class TestScanService:
    """Scan service unit tests."""

    def test_get_owned_scan_forbidden(self, db_session) -> None:
        """Raise when a user requests another user's scan."""
        owner = User(email="owner@example.com", username="Owner")
        other = User(email="other@example.com", username="Other")
        db_session.add(owner)
        db_session.add(other)
        db_session.commit()
        db_session.refresh(owner)
        db_session.refresh(other)

        scan = Scan(
            user_id=owner.id,
            original_name="scan.png",
            stored_name="scan.png",
            filepath="scan.png",
            mime_type="image/png",
        )
        db_session.add(scan)
        db_session.commit()
        db_session.refresh(scan)

        service = ScanService(ScanRepository(db_session))
        try:
            service.get_owned_scan(other, scan.id)
            raise AssertionError("Expected ForbiddenError")
        except ForbiddenError:
            pass

    def test_get_owned_scan_not_found(self, db_session) -> None:
        """Raise when the scan does not exist."""
        user = User(email="solo@example.com", username="Solo")
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        service = ScanService(ScanRepository(db_session))
        try:
            service.get_owned_scan(user, 9999)
            raise AssertionError("Expected NotFoundError")
        except NotFoundError:
            pass
