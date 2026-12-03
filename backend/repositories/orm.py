"""How the domain entities are stored: tables plus imperative mappings.

The entities in ``backend.domain`` stay plain dataclasses; importing this
module maps them. ``metadata`` is what Alembic compares migrations against.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
)
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import registry, relationship
from sqlalchemy.types import TypeDecorator

from ..domain.clock import utcnow
from ..domain.entities import (
    MAX_EMAIL_LENGTH,
    MAX_USERNAME_LENGTH,
    Detection,
    Image,
    User,
)

mapper_registry = registry()
metadata = mapper_registry.metadata


class UTCDateTime(TypeDecorator[datetime]):
    """Store naive UTC in the database and always return timezone-aware UTC.

    SQLite drops tzinfo, so a plain ``DateTime`` returns naive values that
    serialize without an offset and cannot be compared with aware datetimes.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        """Convert to naive UTC; naive inputs are assumed to already be UTC."""
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        """Attach UTC to the naive value read from the database."""
        return None if value is None else value.replace(tzinfo=UTC)


users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column("email", String(MAX_EMAIL_LENGTH), unique=True, index=True, nullable=False),
    Column("username", String(MAX_USERNAME_LENGTH), nullable=False),
    Column("hashed_password", String(255), nullable=True),
    Column("google_id", String(255), unique=True, nullable=True),
    Column("token_version", Integer, nullable=False, default=0, server_default="0"),
    Column("created_at", UTCDateTime, default=utcnow),
)

token_blacklist = Table(
    "token_blacklist",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column("jti", String(255), unique=True, index=True, nullable=False),
    Column("expires_at", UTCDateTime, nullable=False),
    Column("created_at", UTCDateTime, default=utcnow),
)

images = Table(
    "images",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column(
        "user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    ),
    Column("original_name", String(500), nullable=False),
    Column("stored_name", String(255), nullable=False),
    Column("filepath", String(1000), nullable=False),
    Column("mime_type", String(50), nullable=False),
    Column("uploaded_at", UTCDateTime, default=utcnow),
    Column("deleted", Boolean, default=False),
    Column("width", Integer, nullable=True),
    Column("height", Integer, nullable=True),
    Column("file_size", Integer, nullable=True),
    Column("content_hash", String(64), nullable=True),
    Column("model_type", String(50), nullable=True),
    Column("model_version", String(100), nullable=True),
    Column("threshold", Float, nullable=True),
)

detections = Table(
    "detections",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column(
        "image_id",
        Integer,
        ForeignKey("images.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("label", Integer, nullable=False),
    Column("label_name", String(100), nullable=False),
    Column("score", Float, nullable=False),
    Column("x1", Float, nullable=False),
    Column("y1", Float, nullable=False),
    Column("x2", Float, nullable=False),
    Column("y2", Float, nullable=False),
)

# Composite indexes mirrored from migration 003 so autogenerate sees no drift.
Index(
    "ix_images_user_id_deleted_uploaded_at",
    images.c.user_id,
    images.c.deleted,
    images.c.uploaded_at.desc(),
)
Index("ix_images_user_id_deleted", images.c.user_id, images.c.deleted)
Index("ix_detections_image_id_score", detections.c.image_id, detections.c.score.desc())


@dataclass(eq=False, kw_only=True)
class RevokedToken:
    """A revoked JWT id, kept until the token would have expired anyway."""

    id: int = field(init=False)
    jti: str
    expires_at: datetime
    created_at: datetime = field(default_factory=utcnow)


mapper_registry.map_imperatively(User, users)
mapper_registry.map_imperatively(Detection, detections)
mapper_registry.map_imperatively(
    Image,
    images,
    properties={
        "detections": relationship(
            Detection,
            cascade="all, delete-orphan",
            passive_deletes=True,
            order_by=detections.c.id,
        )
    },
)
mapper_registry.map_imperatively(RevokedToken, token_blacklist)
