"""Google sign-in: start the OAuth flow and finish it into an app session."""

from __future__ import annotations

import hmac
import secrets
from dataclasses import dataclass
from urllib.parse import urlencode

from ..core.exceptions import ConflictError, OAuthError
from ..core.oauth import (
    GoogleOAuthClient,
    GoogleProfile,
    OAuthTransactionCodec,
    create_pkce_pair,
)
from ..models import User
from ..repositories.user_repository import UserRepository
from ..schemas.auth import MAX_USERNAME_LENGTH, UserWithTokens
from .session_service import SessionService


@dataclass(frozen=True)
class OAuthStart:
    """What the browser needs to begin Google sign-in."""

    redirect_url: str
    state: str
    transaction_cookie: str


class GoogleAuthService:
    """Sign users in with a verified Google identity."""

    def __init__(
        self,
        users: UserRepository,
        sessions: SessionService,
        google: GoogleOAuthClient,
        transactions: OAuthTransactionCodec,
        *,
        frontend_url: str,
    ) -> None:
        """Wire the user store, sessions, Google client, and cookie codec."""
        self._users = users
        self._sessions = sessions
        self._google = google
        self._transactions = transactions
        self._frontend_url = frontend_url.rstrip("/")

    def start(self) -> OAuthStart:
        """Create a state + PKCE pair and the consent URL bound to them."""
        state = secrets.token_urlsafe(32)
        verifier, challenge = create_pkce_pair()
        return OAuthStart(
            redirect_url=self._google.authorization_url(state, challenge),
            state=state,
            transaction_cookie=self._transactions.dump(state, verifier),
        )

    def finish(self, *, code: str, state: str, transaction_cookie: str) -> str:
        """Complete the callback; return the frontend URL that carries the tokens.

        Raises:
            OAuthError: If the state does not match the transaction cookie or
                Google rejects the sign-in.
            ConflictError: If another Google identity already uses the email.
        """
        expected_state, verifier = self._transactions.load(transaction_cookie)
        # Compare bytes: str comparison raises TypeError on non-ASCII input.
        if not hmac.compare_digest(expected_state.encode(), state.encode()):
            raise OAuthError("Invalid OAuth state")
        session = self.sign_in(code, verifier)
        fragment = urlencode(
            {
                "access_token": session.access_token,
                "refresh_token": session.refresh_token,
                "state": state,
            }
        )
        return f"{self._frontend_url}/oauth-callback#{fragment}"

    def sign_in(self, code: str, code_verifier: str) -> UserWithTokens:
        """Exchange the code and sign in the matching, claimed, or new account.

        Accounts are matched by Google ID first. A local account holding the same
        email is claimed by the verified Google identity: local registration never
        proves email ownership, so its password and every session are revoked and
        a squatter who pre-registered the address loses access.

        Raises:
            OAuthError: If Google returns an incomplete or unverified profile.
            ConflictError: If another Google identity already uses the email.
        """
        profile = self._google.fetch_profile(code, code_verifier)
        if not profile.email_verified:
            raise OAuthError("Google email is not verified")
        user = self._users.get_by_google_id(profile.google_id)
        if user is None:
            user = self._claim_or_create(profile)
        return self._sessions.sign_in(user)

    def _claim_or_create(self, profile: GoogleProfile) -> User:
        """Claim the local account holding the email, or create a Google account."""
        user = self._users.get_by_email(profile.email)
        if user is None:
            username = profile.name or profile.email.split("@")[0]
            return self._users.create(
                email=profile.email,
                username=username[:MAX_USERNAME_LENGTH],
                google_id=profile.google_id,
            )
        if user.google_id:
            raise ConflictError("An account with this email already exists")
        user.google_id = profile.google_id
        user.hashed_password = None
        return self._sessions.revoke_all(user)
