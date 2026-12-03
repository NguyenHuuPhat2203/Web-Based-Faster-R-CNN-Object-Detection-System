"""Local email and password registration and login."""

from __future__ import annotations

from ..core.passwords import PasswordHasher
from ..domain.entities import User
from ..domain.errors import ConflictError, UnauthorizedError
from ..schemas.auth import UserWithTokens
from .ports import UserStore
from .session_service import SessionService

_INVALID_CREDENTIALS = "Invalid email or password"


class AuthService:
    """Register and sign in local accounts."""

    def __init__(
        self,
        users: UserStore,
        sessions: SessionService,
        passwords: PasswordHasher,
    ) -> None:
        """Wire the user store, session issuer, and password hasher."""
        self._users = users
        self._sessions = sessions
        self._passwords = passwords

    def register(self, email: str, username: str, password: str) -> UserWithTokens:
        """Create a local account and sign it in.

        Args:
            email: Unique email address (already normalized by the schema).
            username: Display name.
            password: Plaintext password.

        Raises:
            ConflictError: If the email is already registered.
        """
        if self._users.get_by_email(email):
            raise ConflictError("Email already registered")
        user = self._users.add(
            User(
                email=email,
                username=username,
                hashed_password=self._passwords.hash(password),
            )
        )
        return self._sessions.sign_in(user)

    def login(self, email: str, password: str) -> UserWithTokens:
        """Sign in a local account by email and password.

        Raises:
            UnauthorizedError: If the credentials are invalid.
        """
        user = self._users.get_by_email(email)
        hashed = user.hashed_password if user is not None else None
        if user is None or not hashed:
            # Keep response time independent of whether the account exists.
            self._passwords.burn(password)
            raise UnauthorizedError(_INVALID_CREDENTIALS)
        if not self._passwords.verify(password, hashed):
            raise UnauthorizedError(_INVALID_CREDENTIALS)
        return self._sessions.sign_in(user)
