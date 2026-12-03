"""Unit tests for local auth, JWT sessions, and Google sign-in services."""

import base64
import hashlib
from datetime import timedelta

import jwt
import pytest

from backend.api.dependencies import (
    get_auth_service,
    get_session_service,
    get_user_service,
)
from backend.config import get_settings
from backend.core import oauth
from backend.core.oauth import (
    GoogleOAuthClient,
    OAuthTransactionCodec,
    create_pkce_pair,
    profile_from_userinfo,
)
from backend.domain.auth import GoogleProfile, TokenType
from backend.domain.clock import utcnow
from backend.domain.errors import (
    ConflictError,
    OAuthError,
    TokenError,
    UnauthorizedError,
)
from backend.repositories.orm import RevokedToken
from backend.repositories.user_repository import UserRepository
from backend.services.auth_service import AuthService
from backend.services.google_auth_service import GoogleAuthService
from backend.services.session_service import SessionService
from backend.services.user_service import UserService

_SECRET = "test-oauth-transaction-secret-0123456789"


def _google_profile(**overrides) -> dict:
    """Return a verified Google userinfo payload."""
    profile = {
        "id": "g-1",
        "email": "Person@Example.com",
        "name": "Person",
        "verified_email": True,
    }
    return profile | overrides


class _StubGoogle(GoogleOAuthClient):
    """Google client whose code exchange returns a fixed userinfo payload."""

    def __init__(self, info: dict) -> None:
        super().__init__(
            client_id="cid", client_secret="secret", redirect_uri="http://api/cb"
        )
        self.info = info

    def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        return profile_from_userinfo(self.info)


@pytest.fixture
def sessions(db_session) -> SessionService:
    """JWT session service wired like the API does it."""
    return get_session_service(db_session, get_settings())


@pytest.fixture
def auth(db_session, sessions: SessionService) -> AuthService:
    """Local registration and login service."""
    return get_auth_service(db_session, sessions)


@pytest.fixture
def user_service(db_session, sessions: SessionService) -> UserService:
    """Profile and password service."""
    return get_user_service(db_session, sessions)


@pytest.fixture
def google(db_session, sessions: SessionService) -> GoogleAuthService:
    """Google sign-in service backed by a stub Google client."""
    return GoogleAuthService(
        UserRepository(db_session),
        sessions,
        _StubGoogle(_google_profile()),
        OAuthTransactionCodec(_SECRET),
        frontend_url="http://front/",
    )


class TestAuthService:
    """Local registration and login."""

    def test_register_duplicate_email(self, auth: AuthService) -> None:
        """Raise when registering a duplicate email."""
        auth.register("dup@example.com", "UserA", "secret123")
        with pytest.raises(ConflictError):
            auth.register("dup@example.com", "UserB", "secret123")

    def test_login_wrong_password(self, auth: AuthService) -> None:
        """Raise when the password is invalid."""
        auth.register("auth@example.com", "User", "secret123")
        with pytest.raises(UnauthorizedError):
            auth.login("auth@example.com", "wrong")

    def test_email_is_case_insensitive(self, auth: AuthService) -> None:
        """Duplicate detection and login ignore email case and whitespace."""
        auth.register("case@example.com", "User", "secret123")
        with pytest.raises(ConflictError):
            auth.register("CASE@example.com", "Other", "secret123")
        assert auth.login(" Case@Example.com ", "secret123").user.username == "User"

    def test_overlong_password_never_authenticates(self, auth: AuthService) -> None:
        """Passwords above the bcrypt 72-byte limit are rejected, not truncated."""
        auth.register("long@example.com", "User", "x" * 72)
        with pytest.raises(UnauthorizedError):
            auth.login("long@example.com", "x" * 72 + "y")


class TestRefreshRotation:
    """Refresh tokens are single-use and typed."""

    def test_refresh_token_is_single_use(
        self, auth: AuthService, sessions: SessionService
    ) -> None:
        """Replaying a refresh token after rotation is rejected."""
        tokens = auth.register("rot@example.com", "User", "secret123").tokens
        sessions.refresh(tokens.refresh_token)
        with pytest.raises(TokenError, match="revoked"):
            sessions.refresh(tokens.refresh_token)

    def test_refresh_reuse_revokes_the_whole_family(
        self, auth: AuthService, sessions: SessionService
    ) -> None:
        """Replaying a consumed token kills the chain the thief rotated into."""
        stolen = auth.register("fam@example.com", "User", "secret123").tokens
        thief = sessions.refresh(stolen.refresh_token)
        with pytest.raises(TokenError):
            sessions.refresh(stolen.refresh_token)  # victim replays the old token
        with pytest.raises(TokenError):
            sessions.refresh(thief.refresh_token)

    def test_access_token_cannot_refresh(
        self, auth: AuthService, sessions: SessionService
    ) -> None:
        """An access token is rejected by the refresh flow."""
        tokens = auth.register("typ@example.com", "User", "secret123").tokens
        with pytest.raises(TokenError, match="expected refresh"):
            sessions.refresh(tokens.access_token)

    def test_revoked_expiry_round_trips_as_aware_utc(
        self, db_session, auth: AuthService, sessions: SessionService
    ) -> None:
        """Revoked-token expiry reads back timezone-aware, so comparisons never mix."""
        tokens = auth.register("tz@example.com", "U", "secret123").tokens
        sessions.logout(tokens.access_token, tokens.refresh_token)
        rows = db_session.query(RevokedToken).all()
        assert len(rows) == 2
        assert all(row.expires_at.tzinfo is not None for row in rows)
        assert all(row.expires_at > utcnow() for row in rows)


class TestTokenVersion:
    """Password change binds JWTs to User.token_version."""

    def test_refresh_rejects_tokens_minted_before_password_change(
        self,
        db_session,
        auth: AuthService,
        user_service: UserService,
        sessions: SessionService,
    ) -> None:
        """A refresh token from before the version bump is revoked."""
        tokens = auth.register("ver@example.com", "User", "oldpass1").tokens
        user = UserRepository(db_session).get_by_email("ver@example.com")
        assert user is not None
        user_service.change_password(
            user, current_password="oldpass1", new_password="newpass1"
        )
        with pytest.raises(TokenError, match="revoked"):
            sessions.refresh(tokens.refresh_token)

    def test_legacy_token_without_tv_valid_at_version_zero(
        self, auth: AuthService, sessions: SessionService
    ) -> None:
        """JWTs minted before the tv claim still refresh while version is 0."""
        issued = auth.register("legacy@example.com", "User", "secret123").user
        settings = get_settings()
        raw = jwt.encode(
            {
                "sub": str(issued.id),
                "jti": "legacy-refresh-jti",
                "type": TokenType.REFRESH.value,
                "exp": utcnow() + timedelta(days=1),
            },
            settings.secret_key,
            algorithm=settings.algorithm,
        )
        rotated = sessions.refresh(raw)
        payload = jwt.decode(
            rotated.access_token, settings.secret_key, algorithms=[settings.algorithm]
        )
        assert payload["tv"] == 0


class TestGoogleLogin:
    """Google sign-in account matching."""

    def test_creates_user_with_normalized_email(
        self, google: GoogleAuthService
    ) -> None:
        """New Google identity registers a lowercase-email account."""
        assert google.sign_in("code", "verifier").user.email == "person@example.com"

    def test_returns_same_user_for_same_google_id(
        self, google: GoogleAuthService
    ) -> None:
        """Second login by Google ID reuses the account."""
        first = google.sign_in("code", "verifier")
        second = google.sign_in("code", "verifier")
        assert first.user.id == second.user.id

    def test_unverified_email_rejected(
        self, db_session, sessions: SessionService
    ) -> None:
        """Unverified Google emails never create or match an account."""
        service = GoogleAuthService(
            UserRepository(db_session),
            sessions,
            _StubGoogle(_google_profile(verified_email=False)),
            OAuthTransactionCodec(_SECRET),
            frontend_url="http://front",
        )
        with pytest.raises(OAuthError, match="not verified"):
            service.sign_in("code", "verifier")

    def test_google_claims_squatted_local_account(
        self,
        auth: AuthService,
        sessions: SessionService,
        google: GoogleAuthService,
    ) -> None:
        """Verified Google owner takes the email; the squatter loses all access."""
        squatter = auth.register("person@example.com", "Local", "secret123")

        owner = google.sign_in("code", "verifier")

        assert owner.user.id == squatter.user.id
        with pytest.raises(UnauthorizedError):
            auth.login("person@example.com", "secret123")
        with pytest.raises(TokenError):
            sessions.refresh(squatter.tokens.refresh_token)

    def test_email_held_by_other_google_identity_conflicts(
        self, db_session, sessions: SessionService
    ) -> None:
        """An email already bound to a different Google ID is never reassigned."""
        stub = _StubGoogle(_google_profile())
        service = GoogleAuthService(
            UserRepository(db_session),
            sessions,
            stub,
            OAuthTransactionCodec(_SECRET),
            frontend_url="http://front",
        )
        service.sign_in("code", "verifier")
        stub.info = _google_profile(id="g-2")
        with pytest.raises(ConflictError):
            service.sign_in("code", "verifier")


class TestOAuthTransaction:
    """PKCE, the signed OAuth transaction cookie, and the callback flow."""

    def test_create_pkce_pair_uses_s256(self) -> None:
        """Challenge is the unpadded S256 digest of the verifier."""
        verifier, challenge = create_pkce_pair()
        expected = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        assert challenge == expected
        other, _ = create_pkce_pair()
        assert other != verifier

    def test_oauth_tx_round_trip(self) -> None:
        """Signed cookie restores the original state and verifier."""
        codec = OAuthTransactionCodec(_SECRET)
        assert codec.load(codec.dump("st", "verifier")) == ("st", "verifier")

    def test_oauth_tx_rejects_tampered_signature(self) -> None:
        """Altered HMAC is rejected as invalid OAuth state."""
        codec = OAuthTransactionCodec(_SECRET)
        payload, sig = codec.dump("st", "verifier").rsplit(".", 1)
        flipped = "0" if sig[0] != "0" else "1"
        with pytest.raises(OAuthError, match="Invalid OAuth state"):
            codec.load(f"{payload}.{flipped}{sig[1:]}")

    def test_oauth_tx_rejects_empty_and_expired(self, monkeypatch) -> None:
        """Missing cookie and expired payload fail closed."""
        codec = OAuthTransactionCodec(_SECRET)
        with pytest.raises(OAuthError, match="Invalid OAuth state"):
            codec.load("")
        monkeypatch.setattr(oauth.time, "time", lambda: 1_000_000.0)
        token = codec.dump("st", "v")
        monkeypatch.setattr(oauth.time, "time", lambda: 1_000_601.0)
        with pytest.raises(OAuthError, match="Invalid OAuth state"):
            codec.load(token)

    def test_start_binds_state_and_pkce(self, google: GoogleAuthService) -> None:
        """Consent URL carries state/S256 and the cookie round-trips that state."""
        start = google.start()
        assert "code_challenge_method=S256" in start.redirect_url
        assert "code_challenge=" in start.redirect_url
        assert f"state={start.state}" in start.redirect_url
        state, _ = OAuthTransactionCodec(_SECRET).load(start.transaction_cookie)
        assert state == start.state

    def test_finish_redirects_to_frontend_with_state(
        self, google: GoogleAuthService
    ) -> None:
        """The callback lands on the frontend fragment carrying tokens and state."""
        start = google.start()
        url = google.finish(
            code="code", state=start.state, transaction_cookie=start.transaction_cookie
        )
        assert url.startswith("http://front/oauth-callback#access_token=")
        assert f"state={start.state}" in url

    def test_finish_rejects_mismatched_state(self, google: GoogleAuthService) -> None:
        """A callback state that differs from the cookie never signs anyone in."""
        start = google.start()
        with pytest.raises(OAuthError, match="Invalid OAuth state"):
            google.finish(
                code="code", state="forged", transaction_cookie=start.transaction_cookie
            )
