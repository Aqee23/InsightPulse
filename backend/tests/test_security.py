"""Security-hardening tests: production config fail-fast, docs gating, and
auth rate limiting.

These pin the production-only guards added in Module 13 Step 4. They construct
settings/apps explicitly (or monkeypatch the singleton) so the checks can be
exercised without the suite itself running in production mode.
"""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.rate_limit import auth_rate_limiter
from app.main import create_app

STRONG_SECRET = "9f8c2b1a" * 6  # 48 chars, no placeholder markers
LOGIN = "/api/v1/auth/login"


# --------------------------------------------------------------------------- #
# Production config fail-fast (JWT secret + CORS)
# --------------------------------------------------------------------------- #
def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="dev-secret-change-me-please",
            BACKEND_CORS_ORIGINS="https://app.example.com",
        )


def test_production_rejects_short_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="tooshort",
            BACKEND_CORS_ORIGINS="https://app.example.com",
        )


def test_production_rejects_insecure_marker_secret():
    # 40 chars (passes length) but flagged by an insecure marker.
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="dev-only-insecure-" + "a" * 30,
            BACKEND_CORS_ORIGINS="https://app.example.com",
        )


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY=STRONG_SECRET,
            BACKEND_CORS_ORIGINS="*",
        )


def test_production_accepts_strong_config():
    s = Settings(
        ENVIRONMENT="production",
        JWT_SECRET_KEY=STRONG_SECRET,
        BACKEND_CORS_ORIGINS="https://app.example.com",
    )
    assert s.is_production
    assert s.JWT_SECRET_KEY == STRONG_SECRET


def test_development_allows_defaults():
    # The permissive dev defaults must still be accepted (no accidental breakage).
    s = Settings(ENVIRONMENT="development")
    assert not s.is_production


# --------------------------------------------------------------------------- #
# Interactive docs are disabled in production
# --------------------------------------------------------------------------- #
def test_docs_disabled_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    prod_app = create_app()
    prod_client = TestClient(prod_app)
    assert prod_client.get("/openapi.json").status_code == 404
    assert prod_client.get("/docs").status_code == 404
    assert prod_client.get("/redoc").status_code == 404


# --------------------------------------------------------------------------- #
# Auth rate limiting (production only)
# --------------------------------------------------------------------------- #
def test_rate_limit_disabled_in_development(client):
    # Development is unthrottled: many rapid auth calls never hit 429.
    for _ in range(auth_rate_limiter.max_requests + 5):
        r = client.post(LOGIN, json={"email": "x@example.com", "password": "Nope1234"})
        assert r.status_code != 429


def test_rate_limit_enforced_in_production(client, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(auth_rate_limiter, "max_requests", 3)
    auth_rate_limiter.reset()

    body = {"email": "x@example.com", "password": "Nope1234"}
    # First 3 pass the limiter (rejected on credentials, not rate).
    for _ in range(3):
        assert client.post(LOGIN, json=body).status_code != 429
    # The 4th trips the limiter.
    blocked = client.post(LOGIN, json=body)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "too_many_requests"

    auth_rate_limiter.reset()  # don't leak state to other tests
