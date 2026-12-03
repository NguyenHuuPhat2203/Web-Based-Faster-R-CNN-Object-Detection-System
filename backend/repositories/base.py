"""Shared base for SQLAlchemy repositories of mapped domain entities."""

from __future__ import annotations

from typing import ClassVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..domain.errors import ConflictError
from . import orm  # noqa: F401  (maps the domain entities before first use)


class Repository[EntityT]:
    """Data access for one mapped entity over one SQLAlchemy session."""

    model: type[EntityT]
    conflict_message: ClassVar[str] = "Conflicts with existing data"

    def __init__(self, db: Session) -> None:
        """Bind the repository to a database session."""
        self._db = db

    def get(self, entity_id: int) -> EntityT | None:
        """Return the entity with this primary key, or None."""
        return self._db.get(self.model, entity_id)

    def add(self, entity: EntityT, /) -> EntityT:
        """Persist a new entity.

        Raises:
            ConflictError: If it clashes with a unique constraint.
        """
        self._db.add(entity)
        return self.save(entity)

    def save(self, entity: EntityT, /) -> EntityT:
        """Commit the entity's changes and reload it.

        Raises:
            ConflictError: If a change clashes with a unique constraint.
        """
        if not self._commit():
            raise ConflictError(self.conflict_message)
        self._db.refresh(entity)
        return entity

    def _commit(self) -> bool:
        """Commit; on a unique-constraint clash roll back and return False."""
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            return False
        return True
