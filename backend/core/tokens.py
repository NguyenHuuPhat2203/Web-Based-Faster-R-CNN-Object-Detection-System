"""JWT access and refresh tokens bound to a user's token version."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import jwt

from ..domain.clock import utcnow
from ..domain.errors import TokenError

_REQUIRED_CLAIMS = ["exp", "sub", "jti", "type"]


class TokenType(StrEnum):
    """Values of the JWT ``type`` claim."""

    ACCESS = "access"
    REFRESH = "refresh"


@dataclass(frozen=True)
class TokenClaims:
    """Validated claims of a decoded JWT."""

    user_id: int
    jti: str
    type: TokenType
    version: int
    expires_at: datetime


class JwtCodec:
    """Sign and verify the API's JWTs."""

    def __init__(
        self,
        *,
        secret_key: str,
        algorithm: str,
        access_lifetime: timedelta,
        refresh_lifetime: timedelta,
    ) -> None:
        """Configure the signing key, algorithm, and per-type lifetimes."""
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._lifetimes = {
            TokenType.ACCESS: access_lifetime,
            TokenType.REFRESH: refresh_lifetime,
        }

    def encode(self, user_id: int, token_type: TokenType, version: int) -> str:
        """Sign a token of ``token_type`` with a fresh unique ``jti``."""
        payload = {
            "sub": str(user_id),
            "jti": uuid.uuid4().hex,
            "type": token_type.value,
            "tv": version,
            "exp": utcnow() + self._lifetimes[token_type],
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode(self, token: str, expected_type: TokenType) -> TokenClaims:
        """Decode and validate a JWT of ``expected_type``.

        Tokens minted before the ``tv`` claim existed decode as version 0.

        Raises:
            TokenError: If the token is expired, malformed, lacks required claims,
                or has the wrong type.
        """
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"require": _REQUIRED_CLAIMS},
            )
        except jwt.ExpiredSignatureError as exc:
            raise TokenError("Token expired") from exc
        except jwt.InvalidTokenError as exc:
            raise TokenError("Invalid token") from exc
        if payload["type"] != expected_type:
            raise TokenError(f"Invalid token type, expected {expected_type} token")
        return TokenClaims(
            user_id=int(payload["sub"]),
            jti=payload["jti"],
            type=expected_type,
            version=payload.get("tv", 0),
            expires_at=datetime.fromtimestamp(payload["exp"], tz=UTC),
        )
