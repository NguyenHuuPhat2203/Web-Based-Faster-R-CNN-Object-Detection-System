"""Errors the domain and its use cases raise.

They carry meaning only; ``api/errors.py`` decides how each kind is presented
over HTTP.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for every error a use case reports to its caller."""

    def __init__(self, message: str) -> None:
        """Store the human-readable error message."""
        self.message = message
        super().__init__(message)


class UnauthorizedError(DomainError):
    """Raised when authentication fails or is missing."""


class ForbiddenError(DomainError):
    """Raised when a user lacks permission for a resource."""


class NotFoundError(DomainError):
    """Raised when a requested resource does not exist."""


class ConflictError(DomainError):
    """Raised when a change conflicts with existing state."""


class ValidationError(DomainError):
    """Raised when input breaks a business rule."""


class PayloadTooLargeError(ValidationError):
    """Raised when an upload exceeds configured limits."""


class TokenError(UnauthorizedError):
    """Raised when a JWT is invalid, expired, or revoked."""


class OAuthError(UnauthorizedError):
    """Raised when the Google sign-in exchange fails."""


class RateLimitedError(DomainError):
    """Raised when a client exceeds its request budget."""

    def __init__(self, retry_after: int) -> None:
        """Store the seconds until the client may retry."""
        super().__init__("Too many requests")
        self.retry_after = retry_after


class ServiceUnavailableError(DomainError):
    """Raised when a backing model or service cannot be used right now."""


class UnreadableCaseError(NotFoundError):
    """Raised when a case's files exist but cannot be parsed."""
