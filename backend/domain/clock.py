"""Timezone-aware wall clock shared by entities, tokens, and repositories."""

from __future__ import annotations

from datetime import UTC, datetime


def utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(UTC)
