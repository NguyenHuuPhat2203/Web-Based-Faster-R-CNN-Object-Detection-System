"""Data-access layer for revoked JWT records."""

from __future__ import annotations

from datetime import datetime

from ..domain.clock import utcnow
from ..models import TokenBlacklist
from .base import Repository


class TokenRepository(Repository[TokenBlacklist]):
    """Repository for token blacklist persistence operations."""

    model = TokenBlacklist

    def is_blacklisted(self, jti: str) -> bool:
        """Return whether a JWT ID is blacklisted."""
        return (
            self._db.query(TokenBlacklist.id).filter(TokenBlacklist.jti == jti).first()
            is not None
        )

    def add(self, jti: str, expires_at: datetime) -> bool:
        """Blacklist a JWT ID atomically.

        The unique index on ``jti`` makes concurrent revocations of the same
        token race-free: exactly one caller gets ``True``.

        Returns:
            True if this call revoked the token, False if it was already revoked.
        """
        self._db.add(TokenBlacklist(jti=jti, expires_at=expires_at))
        return self._commit()

    def purge_expired(self) -> int:
        """Delete expired blacklist entries and return the removed count."""
        count = (
            self._db.query(TokenBlacklist)
            .filter(TokenBlacklist.expires_at < utcnow())
            .delete(synchronize_session=False)
        )
        self._db.commit()
        return count
