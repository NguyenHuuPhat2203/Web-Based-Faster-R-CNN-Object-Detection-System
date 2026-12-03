"""Domain entities: plain classes with the rules that change them.

``repositories/orm.py`` maps them onto tables imperatively; nothing here knows
about a database or the web.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .clock import utcnow

MAX_EMAIL_LENGTH = 255
MAX_USERNAME_LENGTH = 100


@dataclass(eq=False, kw_only=True)
class User:
    """A registered person; every token they hold carries ``token_version``."""

    id: int = field(init=False)
    email: str
    username: str
    hashed_password: str | None = None
    google_id: str | None = None
    token_version: int = 0
    created_at: datetime = field(default_factory=utcnow)

    def revoke_sessions(self) -> None:
        """Invalidate every token minted before now."""
        self.token_version += 1

    def update_profile(
        self, *, username: str | None = None, email: str | None = None
    ) -> None:
        """Apply the fields that were given; ``None`` keeps the current value."""
        if username is not None:
            self.username = username
        if email is not None:
            self.email = email

    def replace_password(self, hashed_password: str) -> None:
        """Store a new local password hash."""
        self.hashed_password = hashed_password

    def link_google(self, google_id: str) -> None:
        """Hand the account to a verified Google identity; the password stops."""
        self.google_id = google_id
        self.hashed_password = None


@dataclass(eq=False, kw_only=True)
class Detection:
    """One stored finding of a scan: box corners, class, and confidence."""

    id: int = field(init=False)
    label: int
    label_name: str
    score: float
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(eq=False, kw_only=True)
class Scan:
    """An uploaded MRI image, where its file lives, and what the model found."""

    id: int = field(init=False)
    user_id: int
    original_name: str
    stored_name: str
    filepath: str
    mime_type: str
    uploaded_at: datetime = field(default_factory=utcnow)
    deleted: bool = False
    width: int | None = None
    height: int | None = None
    file_size: int | None = None
    content_hash: str | None = None
    model_type: str | None = None
    model_version: str | None = None
    threshold: float | None = None
    detections: list[Detection] = field(default_factory=list)

    @property
    def number(self) -> str:
        """The scan's display number, e.g. ``IMG-000001``."""
        return f"IMG-{self.id:06d}"

    @property
    def confirmed_detections(self) -> list[Detection]:
        """Detections at or above the threshold saved with the scan.

        v2 predictions persist everything above a low score floor so the client
        slider can filter; reports must show what the user saw at the saved
        threshold, not the raw floor.
        """
        threshold = self.threshold if self.threshold is not None else 0.0
        return [d for d in self.detections if d.score >= threshold]

    def is_owned_by(self, user: User) -> bool:
        """Whether ``user`` uploaded this scan."""
        return self.user_id == user.id

    def soft_delete(self) -> None:
        """Hide the scan from every listing; its file and rows stay."""
        self.deleted = True
