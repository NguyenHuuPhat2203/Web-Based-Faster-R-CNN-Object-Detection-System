"""Ports: what the services need from the outside world.

Services depend on these protocols, never on SQLAlchemy, the disk, bcrypt,
PyJWT, Google, or a model directly. ``api/dependencies.py`` plugs in the
implementations named in each docstring; they satisfy the protocols
structurally. Each protocol lists only the calls its consumers make.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Protocol

import numpy as np

from ml.core.entities import InferenceResult

from ..domain.auth import (
    AuthorizationRequest,
    GoogleProfile,
    TokenClaims,
    TokenType,
)
from ..domain.cases import ExpertSegmentation, PredictedMask, SourceVolumeKind
from ..domain.entities import Image, User
from ..domain.inference import ModelInfo
from ..domain.reports import ScanReport


class UserStore(Protocol):
    """User accounts; implemented by ``UserRepository``."""

    def get(self, entity_id: int) -> User | None:
        """Return the user with this id, or None."""
        ...

    def get_by_email(self, email: str) -> User | None:
        """Return the user with this email (case-insensitive), or None."""
        ...

    def get_by_google_id(self, google_id: str) -> User | None:
        """Return the user linked to this Google account, or None."""
        ...

    def add(self, user: User, /) -> User:
        """Persist a new user; raise ``ConflictError`` on a taken email."""
        ...

    def save(self, user: User, /) -> User:
        """Persist changes to a user; raise ``ConflictError`` on a clash."""
        ...


class RevokedTokenStore(Protocol):
    """Revoked JWT ids; implemented by ``TokenRepository``."""

    def is_revoked(self, jti: str) -> bool:
        """Return whether this token id was revoked."""
        ...

    def revoke(self, jti: str, expires_at: datetime) -> bool:
        """Revoke a token id; False if it already was (atomic)."""
        ...


class ScanHistory(Protocol):
    """A user's stored scans; implemented by ``ImageRepository``."""

    def get(self, entity_id: int) -> Image | None:
        """Return the scan with this id, or None."""
        ...

    def list_for_user(self, user_id: int) -> list[Image]:
        """Return the user's non-deleted scans, newest first."""
        ...

    def save(self, image: Image, /) -> Image:
        """Persist changes to a scan, e.g. a soft delete."""
        ...


class ScanCounter(Protocol):
    """Dashboard counts; implemented by ``ImageRepository``."""

    def count_active(self, user_id: int, *, since: datetime | None = None) -> int:
        """Count the user's non-deleted scans, optionally since a time."""
        ...

    def count_confirmed_detections(self, user_id: int) -> int:
        """Count detections at or above their scan's stored threshold."""
        ...


class ScanWriter(Protocol):
    """Where new scans are recorded; implemented by ``ImageRepository``."""

    def add(self, image: Image, /) -> Image:
        """Persist a scan and its detections in one transaction."""
        ...


class FileStore(Protocol):
    """Uploaded scan files; implemented by ``ScanFileStorage``."""

    def save(self, user_id: int, contents: bytes, extension: str) -> Path:
        """Store a user's file under a fresh name and return its path."""
        ...


class ReportRenderer(Protocol):
    """Lays report content out as a document; implemented by ``PdfReportRenderer``."""

    def render(self, report: ScanReport) -> bytes:
        """Return the rendered document bytes."""
        ...


class Detector(Protocol):
    """A served detection model; implemented by ``InferenceEngine``."""

    @property
    def info(self) -> ModelInfo:
        """Describe the model: id, version, display name, explainability."""
        ...

    def run(
        self, contents: bytes, *, score_floor: float = 0.0, explain: bool = False
    ) -> InferenceResult:
        """Detect on image bytes, keeping scores at or above ``score_floor``."""
        ...


class PasswordHasher(Protocol):
    """One-way password hashing; implemented by ``BcryptPasswordHasher``."""

    def hash(self, password: str) -> str:
        """Return a salted hash of ``password``."""
        ...

    def verify(self, plain: str, hashed: str) -> bool:
        """Return whether ``plain`` matches ``hashed``."""
        ...

    def burn(self, plain: str) -> None:
        """Spend one verification so unknown accounts cost as much as known."""
        ...


class TokenCodec(Protocol):
    """Signed session tokens; implemented by ``JwtCodec``."""

    def encode(self, user_id: int, token_type: TokenType, version: int) -> str:
        """Mint a token of ``token_type`` bound to the user's token version."""
        ...

    def decode(self, token: str, expected_type: TokenType) -> TokenClaims:
        """Return the claims of a valid token; raise ``TokenError`` otherwise."""
        ...


class TransactionCodec(Protocol):
    """Tamper-proof sign-in transaction; implemented by ``OAuthTransactionCodec``."""

    def dump(self, state: str, code_verifier: str) -> str:
        """Seal the state and PKCE verifier of one sign-in attempt."""
        ...

    def load(self, token: str) -> tuple[str, str]:
        """Return ``(state, code_verifier)``; raise ``OAuthError`` if invalid."""
        ...


class IdentityProvider(Protocol):
    """An OAuth sign-in provider; implemented by ``GoogleOAuthClient``."""

    def authorization_request(self, state: str) -> AuthorizationRequest:
        """Return the consent URL bound to ``state`` and its PKCE verifier."""
        ...

    def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        """Exchange an authorization code for the signed-in profile."""
        ...


class MaskStore(Protocol):
    """BraTS case folders and predicted masks; implemented by ``CaseStore``."""

    def case_dir(self, case_id: str) -> Path:
        """Return the case directory; raise ``NotFoundError`` if absent."""
        ...

    def get_mask(self, case_id: str) -> PredictedMask | None:
        """Return the stored predicted mask, or None."""
        ...

    def put_mask(
        self, case_id: str, mask: np.ndarray, affine: np.ndarray, seconds: float
    ) -> PredictedMask:
        """Store a predicted mask and return the stored entry."""
        ...


class Segmentor(Protocol):
    """A 3D segmentation model; implemented by ``SwinUNETRSegmentor``."""

    def segment_volume(self, case_dir: Path) -> tuple[np.ndarray, np.ndarray, float]:
        """Return ``(mask, affine, seconds)`` for one case directory."""
        ...


# --- Case viewer -----------------------------------------------------------


class CaseSource(Protocol):
    """BraTS case files and predicted masks; implemented by ``CaseStore``."""

    def case_ids(self) -> list[str]:
        """Return the ids of the cases that have an expert segmentation."""
        ...

    def expert_segmentation(self, case_id: str) -> ExpertSegmentation:
        """Return the expert labels and spacing; raise ``NotFoundError``."""
        ...

    def base_slice(self, case_id: str, z: int) -> np.ndarray:
        """Return axial slice ``z`` of the T1-CE volume."""
        ...

    def volume_path(self, case_id: str, kind: SourceVolumeKind) -> Path:
        """Return a source volume's path; raise ``NotFoundError`` if absent."""
        ...

    def mask_bytes(self, case_id: str) -> bytes | None:
        """Return the predicted mask as NIfTI bytes, or None before segmentation."""
        ...
