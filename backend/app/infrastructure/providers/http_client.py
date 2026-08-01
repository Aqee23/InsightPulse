"""Resilient HTTP client for outbound social-vendor calls.

Wraps httpx with: a per-request timeout, bounded retries with exponential
backoff + jitter on transient failures (network errors, timeouts, 5xx, and 429
honoring ``Retry-After``), structured logging, and normalization of failures
into the ``ProviderError`` hierarchy — so vendor adapters never handle raw httpx
exceptions or status codes.

Retry is hand-rolled (no extra dependency) with an injectable ``sleep`` so tests
run instantly and deterministically.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.exceptions import (
    ProviderAuthError,
    ProviderRateLimitedError,
    ProviderUnavailableError,
)

log = get_logger(__name__)

# Transient upstream statuses worth retrying.
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_MAX_BACKOFF_SECONDS = 30.0
_MAX_RETRY_AFTER_SECONDS = 60.0


def _parse_retry_after(response: httpx.Response) -> float | None:
    """Seconds to wait per a 429's Retry-After header, capped; None if absent."""
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    try:
        seconds = float(raw)
    except ValueError:
        return None  # HTTP-date form unsupported; fall back to computed backoff
    return max(0.0, min(seconds, _MAX_RETRY_AFTER_SECONDS))


class ResilientHttpClient:
    """A small httpx wrapper adding timeout, retry/backoff, and error mapping."""

    def __init__(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._timeout = (
            timeout if timeout is not None else settings.SOCIAL_HTTP_TIMEOUT_SECONDS
        )
        self._max_retries = (
            max_retries
            if max_retries is not None
            else settings.SOCIAL_HTTP_MAX_RETRIES
        )
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=self._timeout)
        self._sleep = sleep

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        """Perform a request with retries; return a 2xx / non-retryable response.

        Raises a ``ProviderError`` subtype on auth failure, exhausted rate
        limits, or exhausted transient failures.
        """
        attempts = self._max_retries + 1
        for attempt in range(1, attempts + 1):
            is_last = attempt == attempts
            try:
                response = self._client.request(method, url, **kwargs)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                log.warning(
                    "vendor request error (%s %s) attempt %d/%d: %s",
                    method, url, attempt, attempts, exc,
                )
                if is_last:
                    raise ProviderUnavailableError(
                        f"Request failed after {attempts} attempts: {exc}"
                    ) from exc
                self._sleep(self._backoff(attempt))
                continue

            code = response.status_code
            if code in (401, 403):
                raise ProviderAuthError(f"Vendor rejected credentials ({code})")

            if code in _RETRYABLE_STATUS:
                if is_last:
                    if code == 429:
                        raise ProviderRateLimitedError(
                            f"Rate limited after {attempts} attempts"
                        )
                    raise ProviderUnavailableError(
                        f"Vendor returned {code} after {attempts} attempts"
                    )
                retry_after = (
                    _parse_retry_after(response) if code == 429 else None
                )
                delay = (
                    retry_after if retry_after is not None else self._backoff(attempt)
                )
                log.warning(
                    "vendor %s %s -> %d; retrying (%d/%d) in %.2fs",
                    method, url, code, attempt, attempts, delay,
                )
                self._sleep(delay)
                continue

            return response

        raise ProviderUnavailableError("Exhausted retries")  # pragma: no cover

    def _backoff(self, attempt: int) -> float:
        """Exponential backoff (2^(n-1), capped) plus a small jitter tail."""
        base = min(2.0 ** (attempt - 1), _MAX_BACKOFF_SECONDS)
        return base + random.uniform(0.0, 0.5)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> ResilientHttpClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
