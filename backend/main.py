"""NeuroScan FastAPI application entry point (app factory)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.errors import register_exception_handlers
from .api.routers import auth, case_viewer, health, images, predict
from .config import Settings, get_settings
from .core import database
from .core.logging import configure_structlog
from .core.observability import ObservabilityMiddleware
from .repositories.token_repository import TokenRepository

_ROUTERS = (
    health.router,
    auth.router,
    predict.router,
    images.router,
    case_viewer.router,
    case_viewer.router_v2,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create the upload root and purge expired revoked-token rows."""
    get_settings().upload_dir.mkdir(parents=True, exist_ok=True)
    with database.SessionLocal() as db:
        TokenRepository(db).purge_expired()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API: logging, middleware, error mapping, and routers."""
    settings = settings or get_settings()
    configure_structlog(json_logs=True)

    app = FastAPI(title="NeuroScan", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ObservabilityMiddleware)
    register_exception_handlers(app)
    for router in _ROUTERS:
        app.include_router(router)
    return app


app = create_app()
