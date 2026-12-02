"""Shared base for SQLAlchemy repositories."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.database import Base


class Repository[ModelT: Base]:
    """Data access for one ORM model over one SQLAlchemy session."""

    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        """Bind the repository to a database session."""
        self.db = db

    def get(self, entity_id: int) -> ModelT | None:
        """Return the entity with this primary key, or None."""
        return self.db.get(self.model, entity_id)
