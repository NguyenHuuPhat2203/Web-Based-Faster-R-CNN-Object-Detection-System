"""Data-access layer for user records."""

from __future__ import annotations

from sqlalchemy import func, select

from ..domain.entities import User
from .base import Repository
from .orm import users


class UserRepository(Repository[User]):
    """Repository for ``User`` persistence operations."""

    model = User
    conflict_message = "Email or Google account already in use"

    def get_by_email(self, email: str) -> User | None:
        """Return a user by email address, ignoring case."""
        query = select(User).where(func.lower(users.c.email) == email.strip().lower())
        return self._db.scalars(query).first()

    def get_by_google_id(self, google_id: str) -> User | None:
        """Return a user linked to a Google account ID."""
        query = select(User).where(users.c.google_id == google_id)
        return self._db.scalars(query).first()
