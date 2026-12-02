"""Domain-level exceptions mapped to HTTP responses in the API layer.

Each class declares the HTTP status it maps to, so the API layer needs one
handler for the whole hierarchy and a new error type needs no handler change.
"""

from __future__ import annotations

from typing import ClassVar


class DomainError(Exception):
    """Base class for domain errors raised by services."""

    status_code: ClassVar[int] = 400

    def __init__(self, message: str) -> None:
        """Store the human-readable error message."""
        self.message = message
        super().__init__(message)

    @property
    def headers(self) -> dict[str, str]:
        """Extra HTTP response headers for this error."""
        return {}


class UnauthorizedError(DomainError):
    """Raised when authentication or authorization fails."""

    status_code = 401


class NotFoundError(DomainError):
    """Raised when a requested resource does not exist."""

    status_code = 404


class ForbiddenError(DomainError):
    """Raised when a user lacks permission for a resource."""

    status_code = 403


class ConflictError(DomainError):
    """Raised when a resource conflicts with existing state."""

    status_code = 409


class ValidationError(DomainError):
    """Raised when input validation fails at the service layer."""


class PayloadTooLargeError(ValidationError):
    """Raised when an uploaded payload exceeds configured limits."""

    status_code = 413


class TokenError(UnauthorizedError):
    """Raised when a JWT is invalid or expired."""


class OAuthError(UnauthorizedError):
    """Raised when Google OAuth exchange fails."""


class RateLimitedError(DomainError):
    """Raised when a client exceeds its request budget."""

    status_code = 429

    def __init__(self, retry_after: int) -> None:
        """Store the seconds until the client may retry."""
        super().__init__("Too many requests")
        self.retry_after = retry_after

    @property
    def headers(self) -> dict[str, str]:
        """Tell the client when to retry."""
        return {"Retry-After": str(self.retry_after)}


class ServiceUnavailableError(DomainError):
    """Raised when a backing model or service cannot be loaded right now."""

    status_code = 503
