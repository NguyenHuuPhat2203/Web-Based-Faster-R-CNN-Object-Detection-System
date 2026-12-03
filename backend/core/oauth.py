"""Google OAuth: PKCE, the signed transaction cookie, and the Google HTTP client."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any
from urllib.parse import urlencode

import requests

from ..domain.errors import OAuthError

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

_INVALID_STATE = "Invalid OAuth state"
_EXCHANGE_FAILED = "Failed to exchange Google auth code"


def create_pkce_pair() -> tuple[str, str]:
    """Return a PKCE verifier and its S256 challenge."""
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    return verifier, challenge


class OAuthTransactionCodec:
    """Sign and verify the cookie that carries OAuth state and PKCE verifier."""

    def __init__(self, secret_key: str, ttl_seconds: int = 600) -> None:
        """Configure the HMAC key and the cookie lifetime."""
        self._key = secret_key.encode()
        self._ttl_seconds = ttl_seconds

    def dump(self, state: str, code_verifier: str) -> str:
        """Return the signed cookie value for one sign-in attempt."""
        payload = json.dumps(
            {
                "state": state,
                "v": code_verifier,
                "exp": int(time.time()) + self._ttl_seconds,
            }
        ).encode()
        encoded = base64.urlsafe_b64encode(payload).decode()
        return f"{encoded}.{self._sign(encoded)}"

    def load(self, token: str) -> tuple[str, str]:
        """Return ``(state, code_verifier)`` from a valid, unexpired cookie.

        Raises:
            OAuthError: If the cookie is missing, tampered with, or expired.
        """
        try:
            encoded, digest = token.split(".", 1)
            if not hmac.compare_digest(self._sign(encoded), digest):
                raise OAuthError(_INVALID_STATE)
            data = json.loads(base64.urlsafe_b64decode(encoded))
            state, verifier, expires = data["state"], data["v"], data["exp"]
        except (OAuthError, KeyError, TypeError, ValueError):
            raise OAuthError(_INVALID_STATE) from None
        if expires <= time.time():
            raise OAuthError(_INVALID_STATE)
        return state, verifier

    def _sign(self, encoded: str) -> str:
        return hmac.new(self._key, encoded.encode(), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class GoogleProfile:
    """Identity fields of a Google account."""

    google_id: str
    email: str
    name: str
    email_verified: bool

    @classmethod
    def from_userinfo(cls, info: dict[str, Any]) -> GoogleProfile:
        """Parse Google's userinfo payload; the email is normalized to lowercase.

        Raises:
            OAuthError: If the payload lacks the account id or email.
        """
        google_id = str(info.get("id") or "")
        email = str(info.get("email") or "").strip().lower()
        if not google_id or not email:
            raise OAuthError("Google profile is missing id or email")
        return cls(
            google_id=google_id,
            email=email,
            name=str(info.get("name") or "").strip(),
            email_verified=info.get("verified_email") is True,
        )


class GoogleOAuthClient:
    """Google OAuth 2.0 authorization-code flow with PKCE."""

    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        timeout_seconds: float = 10,
    ) -> None:
        """Configure the OAuth client registered with Google."""
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._timeout_seconds = timeout_seconds

    def authorization_url(self, state: str, code_challenge: str) -> str:
        """Return the consent-screen URL bound to ``state`` and the PKCE challenge."""
        params = {
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        """Exchange the authorization code, then read the account profile.

        Raises:
            OAuthError: If Google rejects the code or returns an incomplete profile.
        """
        token_data = self._request(
            "POST",
            GOOGLE_TOKEN_URL,
            _EXCHANGE_FAILED,
            data={
                "code": code,
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "redirect_uri": self._redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            },
        )
        access_token = token_data.get("access_token")
        if not access_token:
            raise OAuthError(_EXCHANGE_FAILED)
        info = self._request(
            "GET",
            GOOGLE_USERINFO_URL,
            "Failed to fetch Google user info",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return GoogleProfile.from_userinfo(info)

    def _request(self, method: str, url: str, error: str, **kwargs: Any) -> dict:
        """Call a Google endpoint and return its JSON object payload.

        Raises:
            OAuthError: With ``error`` on network failure, non-200, or non-object
                JSON.
        """
        try:
            resp = requests.request(
                method, url, timeout=self._timeout_seconds, **kwargs
            )
            payload = resp.json() if resp.status_code == HTTPStatus.OK else None
        except (requests.RequestException, ValueError):
            raise OAuthError(error) from None
        if not isinstance(payload, dict):
            raise OAuthError(error)
        return payload
