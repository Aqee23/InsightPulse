"""Lightweight in-process rate limiting for sensitive endpoints.

A dependency-free sliding-window limiter used to slow credential
brute-forcing on the authentication endpoints. It is keyed per client IP and
enforced **only in production** — development and the test suite keep their
existing unthrottled behavior, so nothing changes locally or in CI.

NOTE: state lives in this process's memory. Behind multiple workers/instances
the effective limit is multiplied by the worker count. For a strict global
limit, back this with a shared store (e.g. Redis). This provides a sane
baseline of protection without adding infrastructure.
"""

from collections import defaultdict, deque
from time import monotonic

from fastapi import HTTPException, Request, status

from app.core.config import settings


class SlidingWindowLimiter:
    """Allow at most ``max_requests`` per key within ``window_seconds``."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        """Record a hit for ``key``; return False if it exceeds the limit."""
        now = monotonic()
        cutoff = now - self.window_seconds
        hits = self._hits[key]
        while hits and hits[0] < cutoff:
            hits.popleft()
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True

    def reset(self) -> None:
        """Clear all recorded hits (used by tests)."""
        self._hits.clear()


# Shared limiter for the auth endpoints, sized from settings.
auth_rate_limiter = SlidingWindowLimiter(
    max_requests=settings.AUTH_RATE_LIMIT_MAX,
    window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
)


def rate_limit_auth(request: Request) -> None:
    """FastAPI dependency: throttle auth requests per client IP in production.

    No-op unless ``ENVIRONMENT=production`` and a positive limit is configured,
    so local development and tests are unaffected. Raises 429 (normalized to the
    standard error envelope by the global HTTPException handler) when exceeded.
    """
    if not settings.is_production or auth_rate_limiter.max_requests <= 0:
        return
    client = request.client.host if request.client else "unknown"
    key = f"{client}:{request.url.path}"
    if not auth_rate_limiter.allow(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please slow down and try again shortly.",
        )
