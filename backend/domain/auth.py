"""Authentication value objects: token claims, token pairs, external identities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from .entities import User


class TokenType(StrEnum):
    """Kinds of session token."""

    ACCESS = "access"
    REFRESH = "refresh"


@dataclass(frozen=True)
class TokenClaims:
    """Validated claims of a decoded session token."""

    user_id: int
    jti: str
    type: TokenType
    version: int
    expires_at: datetime


@dataclass(frozen=True)
class TokenPair:
    """An access token and the refresh token that renews it."""

    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class SignedIn:
    """A started session: who signed in and the tokens they now hold."""

    user: User
    tokens: TokenPair


@dataclass(frozen=True)
class GoogleProfile:
    """Identity fields of a verified-or-not Google account."""

    google_id: str
    email: str
    name: str
    email_verified: bool


@dataclass(frozen=True)
class AuthorizationRequest:
    """Where to send the user for consent, and the PKCE verifier to keep."""

    url: str
    code_verifier: str
