"""In-process sliding-window rate limiter."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable

from ..domain.errors import RateLimitedError


class SlidingWindowRateLimiter:
    """Allow at most ``max_hits`` requests per key inside a sliding window.

    ponytail: per-process state behind one lock; use a shared store (Redis) if
    the API runs with multiple workers.
    """

    def __init__(
        self,
        *,
        max_hits: int = 10,
        window_seconds: float = 60.0,
        sweep_threshold: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Configure the budget; above ``sweep_threshold`` keys, idle ones go."""
        self._max_hits = max_hits
        self._window_seconds = window_seconds
        self._sweep_threshold = sweep_threshold
        self._clock = clock
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def hit(self, key: str) -> None:
        """Record one request for ``key``.

        Raises:
            RateLimitedError: If ``key`` already spent its budget in the window.
        """
        now = self._clock()
        cutoff = now - self._window_seconds
        with self._lock:
            if len(self._hits) > self._sweep_threshold:
                self._sweep(cutoff)
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self._max_hits:
                retry_after = math.ceil(bucket[0] + self._window_seconds - now)
                raise RateLimitedError(retry_after=max(retry_after, 1))
            bucket.append(now)

    def _sweep(self, cutoff: float) -> None:
        """Drop buckets whose newest hit left the window. Caller holds the lock."""
        for key in [k for k, bucket in self._hits.items() if bucket[-1] <= cutoff]:
            del self._hits[key]
