"""Profile updates and password changes for the signed-in user."""

from __future__ import annotations

from ..core.exceptions import ConflictError, UnauthorizedError, ValidationError
from ..core.passwords import PasswordHasher
from ..models import User
from ..repositories.user_repository import UserRepository
from ..schemas.auth import TokenResponse
from .session_service import SessionService


class UserService:
    """Manage profile updates and password changes."""

    def __init__(
        self,
        users: UserRepository,
        sessions: SessionService,
        passwords: PasswordHasher,
    ) -> None:
        """Wire the user store, session issuer, and password hasher."""
        self._users = users
        self._sessions = sessions
        self._passwords = passwords

    def update_profile(
        self,
        current_user: User,
        *,
        username: str | None = None,
        email: str | None = None,
    ) -> User:
        """Update a user's profile fields.

        Args:
            current_user: Authenticated user instance.
            username: Optional new username.
            email: Optional new email address.

        Returns:
            Updated user instance.

        Raises:
            ConflictError: If the email is already in use.
        """
        if email is not None:
            existing = self._users.get_by_email(email)
            if existing and existing.id != current_user.id:
                raise ConflictError("Email already in use")
            current_user.email = email
        if username is not None:
            current_user.username = username
        return self._users.save(current_user)

    def change_password(
        self,
        current_user: User,
        *,
        current_password: str,
        new_password: str,
    ) -> TokenResponse:
        """Change a local user's password and rotate every session.

        Args:
            current_user: Authenticated user instance.
            current_password: Existing password.
            new_password: Replacement password.

        Returns:
            A fresh token pair; every token minted before the change is revoked.

        Raises:
            ValidationError: If the account cannot change passwords.
            UnauthorizedError: If the current password is incorrect.
        """
        if not current_user.hashed_password:
            raise ValidationError(
                "Cannot change password for Google-authenticated accounts"
            )
        if not self._passwords.verify(current_password, current_user.hashed_password):
            raise UnauthorizedError("Current password is incorrect")
        current_user.hashed_password = self._passwords.hash(new_password)
        self._sessions.revoke_all(current_user)
        return self._sessions.issue(current_user)
