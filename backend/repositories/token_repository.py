"""Data-access layer for revoked JWT records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select

from ..domain.clock import utcnow
from .base import Repository
from .orm import RevokedToken, token_blacklist


class TokenRepository(Repository[RevokedToken]):
    """Repository for revoked JWT ids."""

    model = RevokedToken

    def is_revoked(self, jti: str) -> bool:
        """Return whether a JWT ID was revoked."""
        query = select(token_blacklist.c.id).where(token_blacklist.c.jti == jti)
        return self._db.scalar(query) is not None

    def revoke(self, jti: str, expires_at: datetime) -> bool:
        """Revoke a JWT ID atomically.

        The unique index on ``jti`` makes concurrent revocations of the same
        token race-free: exactly one caller gets ``True``.

        Returns:
            True if this call revoked the token, False if it was already revoked.
        """
        self._db.add(RevokedToken(jti=jti, expires_at=expires_at))
        return self._commit()

    def purge_expired(self) -> int:
        """Delete expired entries and return the removed count."""
        result = self._db.execute(
            delete(token_blacklist).where(token_blacklist.c.expires_at < utcnow())
        )
        self._db.commit()
        return result.rowcount
