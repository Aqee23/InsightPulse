"""Tests for social-provider selection, config validation, and error mapping.

Selection model (strict, environment-based):
* Mock only outside production AND only when USE_MOCK_PROVIDER=true.
* Otherwise the real vendor-backed provider; missing/unsupported vendor raises
  ProviderNotConfiguredError (never synthetic data).

conftest sets USE_MOCK_PROVIDER=True for the suite; tests monkeypatch it (and
ENVIRONMENT) to exercise real/production behavior.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.errors import register_exception_handlers
from app.application.interfaces.social_data_source import SocialDataSource
from app.core.config import Settings, settings
from app.domain.entities.platform import Platform
from app.domain.exceptions import (
    ProviderAuthError,
    ProviderDataError,
    ProviderError,
    ProviderNotConfiguredError,
    ProviderRateLimitedError,
    ProviderUnavailableError,
)
from app.infrastructure.providers import registry
from app.infrastructure.providers.mock_provider import MockSocialProvider
from app.infrastructure.providers.real_social_provider import RealSocialProvider
from app.infrastructure.providers.registry import get_provider
from app.infrastructure.providers.sources.apify_source import ApifyDataSource

STRONG_SECRET = "9f8c2b1a" * 6  # 48 chars


class _FakeSource(SocialDataSource):
    name = "fake"

    def supports(self, platform):
        return platform == Platform.INSTAGRAM  # only IG is "real" here

    def fetch_profile(self, platform, username):  # pragma: no cover - not called
        raise NotImplementedError

    def fetch_posts(self, platform, username, limit):  # pragma: no cover
        raise NotImplementedError


# --------------------------------------------------------------------------- #
# Selection — mock mode (development, explicitly enabled)
# --------------------------------------------------------------------------- #
def test_mock_used_when_enabled_in_dev():
    # conftest enables USE_MOCK_PROVIDER in the (development) test env.
    assert isinstance(get_provider(Platform.INSTAGRAM), MockSocialProvider)


def test_all_platforms_mockable_in_dev():
    for p in Platform:
        assert isinstance(get_provider(p), MockSocialProvider)


def test_returned_mock_matches_platform():
    assert get_provider(Platform.X).platform == Platform.X


# --------------------------------------------------------------------------- #
# Selection — real mode (mock disabled)
# --------------------------------------------------------------------------- #
def test_real_used_when_mock_disabled_and_source_available(monkeypatch):
    monkeypatch.setattr(settings, "USE_MOCK_PROVIDER", False)
    monkeypatch.setattr(registry, "_build_source", lambda: _FakeSource())
    assert isinstance(get_provider(Platform.INSTAGRAM), RealSocialProvider)


def test_missing_credentials_raise_clear_error(monkeypatch):
    monkeypatch.setattr(settings, "USE_MOCK_PROVIDER", False)
    monkeypatch.setattr(registry, "_build_source", lambda: None)  # no creds
    with pytest.raises(ProviderNotConfiguredError):
        get_provider(Platform.INSTAGRAM)


def test_unsupported_platform_raises_in_real_mode(monkeypatch):
    monkeypatch.setattr(settings, "USE_MOCK_PROVIDER", False)
    monkeypatch.setattr(registry, "_build_source", lambda: _FakeSource())
    # The fake source only supports Instagram -> Facebook has no real source.
    with pytest.raises(ProviderNotConfiguredError):
        get_provider(Platform.FACEBOOK)


def test_production_never_uses_mock(monkeypatch):
    # Even with USE_MOCK_PROVIDER left true, production must not use the mock.
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(registry, "_build_source", lambda: None)  # no creds
    with pytest.raises(ProviderNotConfiguredError):
        get_provider(Platform.INSTAGRAM)


# --------------------------------------------------------------------------- #
# Config validation
# --------------------------------------------------------------------------- #
def test_invalid_social_vendor_rejected():
    with pytest.raises(ValidationError):
        Settings(SOCIAL_DATA_VENDOR="nope")


def test_social_vendor_normalized():
    assert Settings(SOCIAL_DATA_VENDOR="Apify").SOCIAL_DATA_VENDOR == "apify"


def test_production_rejects_mock_provider():
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY=STRONG_SECRET,
            BACKEND_CORS_ORIGINS="https://app.example.com",
            USE_MOCK_PROVIDER=True,
        )


def test_production_accepts_real_provider():
    s = Settings(
        ENVIRONMENT="production",
        JWT_SECRET_KEY=STRONG_SECRET,
        BACKEND_CORS_ORIGINS="https://app.example.com",
        USE_MOCK_PROVIDER=False,
    )
    assert s.is_production and not s.USE_MOCK_PROVIDER


# --------------------------------------------------------------------------- #
# Vendor source construction
# --------------------------------------------------------------------------- #
def test_build_source_returns_apify_when_token_present(monkeypatch):
    monkeypatch.setattr(settings, "SOCIAL_DATA_VENDOR", "apify")
    monkeypatch.setattr(settings, "APIFY_API_TOKEN", "test-token-123")
    assert isinstance(registry._build_source(), ApifyDataSource)


def test_build_source_none_without_token(monkeypatch):
    monkeypatch.setattr(settings, "SOCIAL_DATA_VENDOR", "apify")
    monkeypatch.setattr(settings, "APIFY_API_TOKEN", None)
    assert registry._build_source() is None


# --------------------------------------------------------------------------- #
# Provider error -> HTTP status mapping
# --------------------------------------------------------------------------- #
def _client_raising(exc: Exception) -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/boom")
    def boom():
        raise exc

    return TestClient(app)


@pytest.mark.parametrize(
    ("exc", "expected_status", "expected_code"),
    [
        (ProviderRateLimitedError(), 429, "provider_rate_limited"),
        (ProviderAuthError(), 502, "provider_auth_error"),
        (ProviderDataError(), 502, "provider_data_error"),
        (ProviderNotConfiguredError(), 503, "provider_not_configured"),
        (ProviderUnavailableError(), 503, "provider_unavailable"),
        (ProviderError(), 502, "provider_error"),  # base catch-all
    ],
)
def test_provider_error_maps_to_status(exc, expected_status, expected_code):
    r = _client_raising(exc).get("/boom")
    assert r.status_code == expected_status
    assert r.json()["error"]["code"] == expected_code
