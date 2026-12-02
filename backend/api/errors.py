"""Translate domain errors into HTTP responses."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..core.exceptions import DomainError


async def _domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Answer with the error's own status, headers, and a ``detail`` body."""
    assert isinstance(exc, DomainError)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
        headers=exc.headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Route every ``DomainError`` subclass through one handler."""
    app.add_exception_handler(DomainError, _domain_error_handler)
