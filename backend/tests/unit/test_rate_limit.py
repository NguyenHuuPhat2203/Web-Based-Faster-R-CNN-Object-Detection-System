"""Auth endpoint rate-limit behavior."""

import pytest
from fastapi.testclient import TestClient

from backend.api.dependencies import get_auth_rate_limiter
from backend.core.exceptions import RateLimitedError
from backend.core.rate_limit import SlidingWindowRateLimiter
from backend.main import app


def _limit_auth_to(max_hits: int) -> None:
    """Serve the auth endpoints from a fresh limiter with ``max_hits``."""
    limiter = SlidingWindowRateLimiter(max_hits=max_hits)
    app.dependency_overrides[get_auth_rate_limiter] = lambda: limiter


def test_login_rate_limited_on_third_hit(client: TestClient) -> None:
    """Third /auth/login inside the window is 429 when max_hits is 2."""
    _limit_auth_to(2)
    body = {"email": "rate@example.com", "password": "pass123456"}
    first = client.post("/auth/login", json=body)
    second = client.post("/auth/login", json=body)
    third = client.post("/auth/login", json=body)
    assert first.status_code != 429
    assert second.status_code != 429
    assert third.status_code == 429


def test_429_carries_retry_after(client: TestClient) -> None:
    """Rejected requests tell the client when to retry."""
    _limit_auth_to(1)
    body = {"email": "rate@example.com", "password": "pass123456"}
    client.post("/auth/login", json=body)
    response = client.post("/auth/login", json=body)
    assert response.status_code == 429
    assert response.json() == {"detail": "Too many requests"}
    assert 1 <= int(response.headers["retry-after"]) <= 60


def test_window_slides_open_again() -> None:
    """A key regains budget once its oldest hit leaves the window."""
    now = [0.0]
    limiter = SlidingWindowRateLimiter(
        max_hits=1, window_seconds=60.0, clock=lambda: now[0]
    )
    limiter.hit("10.0.0.1")
    now[0] = 30.0
    with pytest.raises(RateLimitedError) as rejected:
        limiter.hit("10.0.0.1")
    assert rejected.value.retry_after == 30
    now[0] = 60.0
    limiter.hit("10.0.0.1")


def test_idle_buckets_are_swept() -> None:
    """Expired per-client buckets are dropped once the table grows large."""
    ticks = iter([0.0, 1.0, 2.0, 1000.0])
    limiter = SlidingWindowRateLimiter(sweep_threshold=2, clock=lambda: next(ticks))
    for host in ("10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.4"):
        limiter.hit(host)
    assert list(limiter._hits) == ["10.0.0.4"]
