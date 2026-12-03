"""Present domain errors as HTTP responses.

Each error kind maps to one status; a subclass inherits its parent's status
through the MRO, so a new subclass needs no change here.
"""

from __future__ import annotations

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..domain.errors import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitedError,
    ServiceUnavailableError,
    UnauthorizedError,
)

_STATUS_BY_KIND: dict[type[DomainError], HTTPStatus] = {
    UnauthorizedError: HTTPStatus.UNAUTHORIZED,
    ForbiddenError: HTTPStatus.FORBIDDEN,
    NotFoundError: HTTPStatus.NOT_FOUND,
    ConflictError: HTTPStatus.CONFLICT,
    PayloadTooLargeError: HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
    RateLimitedError: HTTPStatus.TOO_MANY_REQUESTS,
    ServiceUnavailableError: HTTPStatus.SERVICE_UNAVAILABLE,
}


def status_for(error: DomainError) -> HTTPStatus:
    """Return the status of the nearest mapped kind; 400 for plain domain errors."""
    for kind in type(error).__mro__:
        if kind in _STATUS_BY_KIND:
            return _STATUS_BY_KIND[kind]
    return HTTPStatus.BAD_REQUEST


def _headers_for(error: DomainError) -> dict[str, str]:
    """Return extra response headers, e.g. when a client may retry."""
    if isinstance(error, RateLimitedError):
        return {"Retry-After": str(error.retry_after)}
    return {}


async def _domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Answer with the error's status, headers, and a ``detail`` body."""
    assert isinstance(exc, DomainError)
    return JSONResponse(
        status_code=status_for(exc),
        content={"detail": exc.message},
        headers=_headers_for(exc),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Route every ``DomainError`` subclass through one handler."""
    app.add_exception_handler(DomainError, _domain_error_handler)
