"""Composition root: FastAPI providers that wire repositories into services.

Routers declare what they need with the ``*Dep`` aliases below; only this module
knows which concrete classes and settings values build each service.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ml.models.swin_unetr import SwinUNETRSegmentor

from ..config import Settings, get_settings
from ..core.case_store import CaseStore
from ..core.database import get_db
from ..core.oauth import GoogleOAuthClient, OAuthTransactionCodec
from ..core.passwords import BcryptPasswordHasher
from ..core.pdf_report import PdfReportRenderer
from ..core.rate_limit import SlidingWindowRateLimiter
from ..core.storage import ScanFileStorage
from ..core.tokens import JwtCodec
from ..domain.entities import User
from ..domain.errors import UnauthorizedError
from ..pipeline.adapters import FasterRCNNAdapter, YoloAdapter
from ..pipeline.inference import InferenceEngine, ModelAdapter
from ..repositories.image_repository import ImageRepository
from ..repositories.token_repository import TokenRepository
from ..repositories.user_repository import UserRepository
from ..services.auth_service import AuthService
from ..services.case_viewer_service import CaseViewerService
from ..services.google_auth_service import GoogleAuthService
from ..services.image_service import ImageService
from ..services.ports import Detector
from ..services.prediction_service import PredictionService
from ..services.report_service import ReportService
from ..services.scan_persistence_service import ScanPersistenceService
from ..services.segmentation_service import SegmentationService
from ..services.session_service import SessionService
from ..services.stats_service import StatsService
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
    return AuthService(UserRepository(db), sessions, BcryptPasswordHasher())


def get_user_service(db: DbSession, sessions: SessionServiceDep) -> UserService:
    """Build the profile and password service."""
    return UserService(UserRepository(db), sessions, BcryptPasswordHasher())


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


@lru_cache(maxsize=1)
def get_auth_rate_limiter() -> SlidingWindowRateLimiter:
    """Return the process-wide limiter shared by the auth endpoints."""
    return SlidingWindowRateLimiter(max_hits=10, window_seconds=60.0)


def enforce_auth_rate_limit(
    request: Request,
    limiter: Annotated[SlidingWindowRateLimiter, Depends(get_auth_rate_limiter)],
) -> None:
    """Reject the request with 429 once its client exceeds the auth budget.

    The client key is ``request.client.host``. Behind a reverse proxy, run uvicorn
    with ``--proxy-headers`` and ``--forwarded-allow-ips`` so this is the real
    client address; ``X-Forwarded-For`` is never read here because clients can
    spoof it.
    """
    limiter.hit(request.client.host if request.client is not None else "unknown")


AuthRateLimit = Annotated[None, Depends(enforce_auth_rate_limit)]


def get_image_service(db: DbSession) -> ImageService:
    """Build the scan history service."""
    return ImageService(ImageRepository(db))


def get_stats_service(db: DbSession) -> StatsService:
    """Build the dashboard statistics service."""
    return StatsService(ImageRepository(db))


def get_report_service() -> ReportService:
    """Build the report service with the PDF renderer."""
    return ReportService(PdfReportRenderer())


@lru_cache(maxsize=1)
def get_detectors() -> Mapping[str, Detector]:
    """Return the served models by ``model_type``, default first (registry).

    Serving another model means adding its adapter here; routes and services
    stay unchanged. Each adapter loads its model on first use and keeps it.
    """
    settings = get_settings()
    adapters: tuple[ModelAdapter, ...] = (
        FasterRCNNAdapter(
            safetensors_path=settings.faster_rcnn_safetensors,
            checkpoint_path=settings.faster_rcnn_checkpoint,
        ),
        YoloAdapter(settings.yolo_checkpoint),
    )
    return {adapter.model_type: InferenceEngine(adapter) for adapter in adapters}


DetectorsDep = Annotated[Mapping[str, Detector], Depends(get_detectors)]


def get_prediction_service(
    db: DbSession, settings: AppSettings, detectors: DetectorsDep
) -> PredictionService:
    """Build the inference + persistence service."""
    persistence = ScanPersistenceService(
        ImageRepository(db), ScanFileStorage(settings.upload_dir)
    )
    return PredictionService(detectors, persistence)


ImageServiceDep = Annotated[ImageService, Depends(get_image_service)]
StatsServiceDep = Annotated[StatsService, Depends(get_stats_service)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
PredictionServiceDep = Annotated[PredictionService, Depends(get_prediction_service)]


@lru_cache(maxsize=1)
def get_case_store() -> CaseStore:
    """Return the process-wide case store; it owns the parse and mask caches."""
    return CaseStore(get_settings().case_viewer_dir)


@lru_cache(maxsize=1)
def get_case_viewer_service() -> CaseViewerService:
    """Return the process-wide case-viewer service; it caches case summaries."""
    return CaseViewerService(get_case_store())


@lru_cache(maxsize=1)
def get_segmentation_service() -> SegmentationService:
    """Return the process-wide segmentation service (one job at a time)."""
    weights = get_settings().swin_unetr_weights
    return SegmentationService(get_case_store(), lambda: SwinUNETRSegmentor(weights))


CaseViewerServiceDep = Annotated[CaseViewerService, Depends(get_case_viewer_service)]
SegmentationServiceDep = Annotated[
    SegmentationService, Depends(get_segmentation_service)
]
