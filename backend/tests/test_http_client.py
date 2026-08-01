"""Tests for ResilientHttpClient: retry/backoff, 429 handling, and error mapping.

Uses httpx.MockTransport so no network is touched, and an injected sleep so the
backoff logic runs instantly and is assertable.
"""

import httpx
import pytest

from app.domain.exceptions import (
    ProviderAuthError,
    ProviderRateLimitedError,
    ProviderUnavailableError,
)
from app.infrastructure.providers.http_client import ResilientHttpClient

URL = "https://vendor.test/profile"


def _make(handler, *, max_retries=2):
    """Build a client backed by a mock transport; return (client, sleeps list)."""
    sleeps: list[float] = []
    httpx_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = ResilientHttpClient(
        client=httpx_client, max_retries=max_retries, sleep=sleeps.append
    )
    return client, sleeps


def _counter():
    calls = {"n": 0}

    def bump():
        calls["n"] += 1
        return calls["n"]

    return calls, bump


def test_success_returns_response_without_retry():
    calls, bump = _counter()

    def handler(request):
        bump()
        return httpx.Response(200, json={"ok": True})

    client, sleeps = _make(handler)
    r = client.get(URL)
    assert r.status_code == 200
    assert calls["n"] == 1
    assert sleeps == []  # no retries


def test_retries_transient_5xx_then_succeeds():
    calls, bump = _counter()

    def handler(request):
        n = bump()
        return httpx.Response(200 if n >= 3 else 503)

    client, sleeps = _make(handler, max_retries=3)
    r = client.get(URL)
    assert r.status_code == 200
    assert calls["n"] == 3
    assert len(sleeps) == 2  # two retries before success


def test_persistent_5xx_raises_unavailable():
    calls, bump = _counter()

    def handler(request):
        bump()
        return httpx.Response(503)

    client, _ = _make(handler, max_retries=2)
    with pytest.raises(ProviderUnavailableError):
        client.get(URL)
    assert calls["n"] == 3  # 1 initial + 2 retries


def test_auth_failure_is_not_retried():
    calls, bump = _counter()

    def handler(request):
        bump()
        return httpx.Response(401)

    client, sleeps = _make(handler, max_retries=3)
    with pytest.raises(ProviderAuthError):
        client.get(URL)
    assert calls["n"] == 1  # no retries on auth error
    assert sleeps == []


def test_persistent_429_raises_rate_limited():
    def handler(request):
        return httpx.Response(429)

    client, _ = _make(handler, max_retries=1)
    with pytest.raises(ProviderRateLimitedError):
        client.get(URL)


def test_429_honors_retry_after_header():
    calls, bump = _counter()

    def handler(request):
        n = bump()
        if n == 1:
            return httpx.Response(429, headers={"Retry-After": "5"})
        return httpx.Response(200)

    client, sleeps = _make(handler, max_retries=3)
    r = client.get(URL)
    assert r.status_code == 200
    assert sleeps == [5.0]  # waited exactly the Retry-After value


def test_timeout_then_success():
    calls, bump = _counter()

    def handler(request):
        n = bump()
        if n == 1:
            raise httpx.ReadTimeout("slow", request=request)
        return httpx.Response(200)

    client, sleeps = _make(handler, max_retries=2)
    assert client.get(URL).status_code == 200
    assert calls["n"] == 2
    assert len(sleeps) == 1


def test_persistent_network_error_raises_unavailable():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    client, _ = _make(handler, max_retries=2)
    with pytest.raises(ProviderUnavailableError):
        client.get(URL)
