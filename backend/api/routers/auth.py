"""Authentication HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse

from ...domain.auth import SignedIn, TokenPair
from ...domain.entities import User
from ...schemas.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserStats,
    UserWithTokens,
)
from ..dependencies import (
    AppSettings,
    AuthRateLimit,
    AuthServiceDep,
    CurrentUser,
    GoogleAuthServiceDep,
    SessionServiceDep,
    StatsServiceDep,
    UserServiceDep,
)


def _user_out(user: User) -> UserOut:
    """Present a user's public profile."""
    return UserOut.model_validate(user)


def _signed_in(session: SignedIn) -> UserWithTokens:
    """Present a new session: the profile plus its token pair."""
    return UserWithTokens(
        **_user_out(session.user).model_dump(),
        access_token=session.tokens.access_token,
        refresh_token=session.tokens.refresh_token,
    )


def _token_pair(tokens: TokenPair) -> TokenResponse:
    """Present a rotated token pair."""
    return TokenResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


router = APIRouter(prefix="/auth", tags=["auth"])

OAUTH_COOKIE_NAME = "oauth_tx"
OAUTH_COOKIE_PATH = "/auth/google"
OAUTH_COOKIE_MAX_AGE_SECONDS = 600


@router.post("/register", response_model=UserWithTokens)
def register(
    body: RegisterRequest, auth: AuthServiceDep, _rate_limit: AuthRateLimit
) -> UserWithTokens:
    """Register a new local user account."""
    return _signed_in(auth.register(body.email, body.username, body.password))


@router.post("/login", response_model=UserWithTokens)
def login(
    body: LoginRequest, auth: AuthServiceDep, _rate_limit: AuthRateLimit
) -> UserWithTokens:
    """Authenticate a local user and issue tokens."""
    return _signed_in(auth.login(body.email, body.password))


@router.post("/logout")
def logout(body: LogoutRequest, sessions: SessionServiceDep) -> dict[str, str]:
    """Revoke the provided access and refresh tokens."""
    sessions.logout(body.access_token, body.refresh_token)
    return {"message": "Logged out successfully"}


@router.post("/logout-all")
def logout_all(
    current_user: CurrentUser, sessions: SessionServiceDep
) -> dict[str, str]:
    """Revoke every outstanding session of the authenticated user."""
    sessions.revoke_all(current_user)
    return {"message": "Logged out of all sessions"}


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, sessions: SessionServiceDep) -> TokenResponse:
    """Rotate a refresh token into a new token pair."""
    return _token_pair(sessions.refresh(body.refresh_token))


@router.get("/me", response_model=UserOut)
def me(current_user: CurrentUser) -> UserOut:
    """Return the authenticated user's profile."""
    return _user_out(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    body: ProfileUpdateRequest, current_user: CurrentUser, users: UserServiceDep
) -> UserOut:
    """Update the authenticated user's profile."""
    user = users.update_profile(current_user, username=body.username, email=body.email)
    return _user_out(user)


@router.put("/password", response_model=TokenResponse)
def change_password(
    body: PasswordChangeRequest, current_user: CurrentUser, users: UserServiceDep
) -> TokenResponse:
    """Change the authenticated user's password and rotate every session."""
    tokens = users.change_password(
        current_user,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return _token_pair(tokens)


@router.get("/stats", response_model=UserStats)
def user_stats(current_user: CurrentUser, stats: StatsServiceDep) -> UserStats:
    """Return aggregated scan statistics for the authenticated user."""
    return UserStats.model_validate(stats.get_user_stats(current_user))


@router.get("/google")
def google_login(
    response: Response,
    google: GoogleAuthServiceDep,
    settings: AppSettings,
    _rate_limit: AuthRateLimit,
) -> dict[str, str]:
    """Start Google OAuth: return the consent URL and set the transaction cookie."""
    start = google.start()
    response.set_cookie(
        key=OAUTH_COOKIE_NAME,
        value=start.transaction_cookie,
        httponly=True,
        samesite="lax",
        max_age=OAUTH_COOKIE_MAX_AGE_SECONDS,
        path=OAUTH_COOKIE_PATH,
        secure=settings.frontend_url.startswith("https"),
    )
    return {"redirect_url": start.redirect_url, "state": start.state}


@router.get("/google/callback")
def google_callback(
    code: str,
    state: str,
    request: Request,
    google: GoogleAuthServiceDep,
    _rate_limit: AuthRateLimit,
) -> RedirectResponse:
    """Finish Google OAuth and redirect to the frontend with application tokens."""
    redirect_url = google.finish(
        code=code,
        state=state,
        transaction_cookie=request.cookies.get(OAUTH_COOKIE_NAME, ""),
    )
    redirect = RedirectResponse(url=redirect_url)
    redirect.delete_cookie(OAUTH_COOKIE_NAME, path=OAUTH_COOKIE_PATH)
    return redirect
