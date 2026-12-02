"""Service status, liveness, readiness, and metrics routes."""

from __future__ import annotations

from typing import Annotated

import torch
from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from ml.core.constants import FASTER_RCNN_MODEL_VERSION

from ...core.database import get_db
from ...core.metrics import metrics_payload

router = APIRouter(tags=["health"])


@router.get("/")
def read_root() -> dict[str, str]:
    """Return service status and runtime device information."""
    return {
        "status": "Backend is running",
        "device": "cuda" if torch.cuda.is_available() else "cpu",
    }


@router.get("/healthz")
def healthz() -> dict[str, str | bool | int]:
    """Return liveness probe with model version metadata."""
    return {
        "status": "ok",
        "model_version": FASTER_RCNN_MODEL_VERSION,
        "gpu_available": torch.cuda.is_available(),
        "gpu_count": torch.cuda.device_count(),
    }


@router.get("/readyz", response_model=None)
def readyz(db: Annotated[Session, Depends(get_db)]) -> dict[str, str] | JSONResponse:
    """Return readiness probe: database must accept a trivial query."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ok"}


@router.get("/metrics")
def metrics() -> Response:
    """Expose Prometheus metrics."""
    return Response(content=metrics_payload(), media_type="text/plain; version=0.0.4")
