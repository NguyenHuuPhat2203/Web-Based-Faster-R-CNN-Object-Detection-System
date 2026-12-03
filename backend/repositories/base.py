"""Shared base for SQLAlchemy repositories."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.database import Base


class Repository[ModelT: Base]:
    """Data access for one ORM model over one SQLAlchemy session."""

    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        """Bind the repository to a database session."""
        self._db = db

    def get(self, entity_id: int) -> ModelT | None:
        """Return the entity with this primary key, or None."""
        return self._db.get(self.model, entity_id)

    def _commit(self) -> bool:
        """Commit; on a unique-constraint clash roll back and return False."""
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            return False
        return True
