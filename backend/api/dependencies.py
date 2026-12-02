"""Composition root: FastAPI providers that wire repositories into services.

Routers declare what they need with the ``*Dep`` aliases below; only this module
knows which concrete classes and settings values build each service.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..core.database import get_db
from ..core.exceptions import UnauthorizedError
from ..core.oauth import GoogleOAuthClient, OAuthTransactionCodec
from ..core.passwords import PasswordHasher
from ..core.tokens import JwtCodec
from ..models import User
from ..repositories.token_repository import TokenRepository
from ..repositories.user_repository import UserRepository
from ..services.auth_service import AuthService
from ..services.google_auth_service import GoogleAuthService
from ..services.session_service import SessionService
from ..services.user_service import UserService

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]

bearer_scheme = HTTPBearer(auto_error=False)


def get_session_service(db: DbSession, settings: AppSettings) -> SessionService:
    """Build the JWT session service for one request."""
    codec = JwtCodec(
        secret_key=settings.secret_key,
        algorithm=settings.algorithm,
        access_lifetime=timedelta(minutes=settings.access_token_expire_minutes),
        refresh_lifetime=timedelta(days=settings.refresh_token_expire_days),
    )
    return SessionService(UserRepository(db), TokenRepository(db), codec)


SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]


def get_auth_service(db: DbSession, sessions: SessionServiceDep) -> AuthService:
    """Build the local registration and login service."""
    return AuthService(UserRepository(db), sessions, PasswordHasher())


def get_user_service(db: DbSession, sessions: SessionServiceDep) -> UserService:
    """Build the profile and password service."""
    return UserService(UserRepository(db), sessions, PasswordHasher())


def get_google_auth_service(
    db: DbSession, sessions: SessionServiceDep, settings: AppSettings
) -> GoogleAuthService:
    """Build the Google sign-in service."""
    google = GoogleOAuthClient(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        redirect_uri=settings.google_redirect_uri,
    )
    return GoogleAuthService(
        UserRepository(db),
        sessions,
        google,
        OAuthTransactionCodec(settings.secret_key),
        frontend_url=settings.frontend_url,
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
GoogleAuthServiceDep = Annotated[GoogleAuthService, Depends(get_google_auth_service)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    sessions: SessionServiceDep,
) -> User:
    """Return the user behind the request's Bearer access token.

    Raises:
        UnauthorizedError: If the header is missing or the user no longer exists.
        TokenError: If the token is invalid, not an access token, or revoked.
    """
    if credentials is None:
        raise UnauthorizedError("Missing authorization header")
    return sessions.authenticate(credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]
