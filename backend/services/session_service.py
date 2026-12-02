"""JWT session lifecycle: issue, verify, rotate, and revoke."""

from __future__ import annotations

from ..core.exceptions import TokenError, UnauthorizedError
from ..core.tokens import JwtCodec, TokenClaims, TokenType
from ..models import User
from ..repositories.token_repository import TokenRepository
from ..repositories.user_repository import UserRepository
from ..schemas.auth import TokenResponse, UserWithTokens

_REVOKED = "Token has been revoked"


class SessionService:
    """Own every JWT a user holds.

    Tokens carry the user's ``token_version``: bumping it revokes every
    outstanding token at once, while single tokens are revoked by ``jti``.
    """

    def __init__(
        self, users: UserRepository, revoked: TokenRepository, codec: JwtCodec
    ) -> None:
        """Wire the user store, the revocation list, and the JWT codec."""
        self._users = users
        self._revoked = revoked
        self._codec = codec

    def issue(self, user: User) -> TokenResponse:
        """Mint an access and refresh pair bound to the user's token version."""
        version = int(user.token_version)
        return TokenResponse(
            access_token=self._codec.encode(user.id, TokenType.ACCESS, version),
            refresh_token=self._codec.encode(user.id, TokenType.REFRESH, version),
        )

    def sign_in(self, user: User) -> UserWithTokens:
        """Start a session: the user's profile plus a fresh token pair."""
        tokens = self.issue(user)
        return UserWithTokens(
            id=user.id,
            email=user.email,
            username=user.username,
            created_at=user.created_at,
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
        )

    def authenticate(self, access_token: str) -> User:
        """Return the user an access token belongs to.

        Raises:
            TokenError: If the token is invalid, revoked, or predates the last
                session rotation.
            UnauthorizedError: If the user no longer exists.
        """
        claims = self._codec.decode(access_token, TokenType.ACCESS)
        if self._revoked.is_blacklisted(claims.jti):
            raise TokenError(_REVOKED)
        return self._current_user(claims)

    def refresh(self, refresh_token: str) -> TokenResponse:
        """Rotate a refresh token into a new pair; each refresh token works once.

        Replaying a consumed token means a copy leaked, so every session of the
        user is revoked.

        Raises:
            TokenError: If the token is invalid, wrong type, or revoked.
            UnauthorizedError: If the user no longer exists.
        """
        claims = self._codec.decode(refresh_token, TokenType.REFRESH)
        user = self._current_user(claims)
        # Atomic consume: a concurrent replay of the same token loses the race.
        # ponytail: two tabs refreshing the same token in the same instant also
        # trip this and sign out; add a short reuse grace window if that bites.
        if not self._revoke(claims):
            self.revoke_all(user)
            raise TokenError(_REVOKED)
        return self.issue(user)

    def logout(self, access_token: str, refresh_token: str) -> None:
        """Revoke both tokens; ones that are already unusable are skipped."""
        for token, token_type in (
            (access_token, TokenType.ACCESS),
            (refresh_token, TokenType.REFRESH),
        ):
            try:
                claims = self._codec.decode(token, token_type)
            except TokenError:
                continue
            self._revoke(claims)

    def revoke_all(self, user: User) -> User:
        """Invalidate every outstanding token of ``user`` and persist the user."""
        user.token_version = int(user.token_version) + 1
        return self._users.save(user)

    def _current_user(self, claims: TokenClaims) -> User:
        """Load the token's user and reject tokens from before a rotation."""
        user = self._users.get_by_id(claims.user_id)
        if user is None:
            raise UnauthorizedError("User not found")
        if claims.version != int(user.token_version):
            raise TokenError(_REVOKED)
        return user

    def _revoke(self, claims: TokenClaims) -> bool:
        """Blacklist one token until expiry; False if it was already revoked."""
        return self._revoked.add(claims.jti, claims.expires_at)
