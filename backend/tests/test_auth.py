"""Tests for the authentication endpoints."""

import jwt

from app.core.config import settings
from app.core.tokens import decode_token

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"

VALID = {
    "full_name": "Test User",
    "email": "test@example.com",
    "password": "Str0ngPass1",
}


def _register(client, **overrides):
    return client.post(REGISTER, json={**VALID, **overrides})


def _login(client, email=VALID["email"], password=VALID["password"]):
    return client.post(LOGIN, json={"email": email, "password": password})


# --------------------------------------------------------------------------- #
# Registration
# --------------------------------------------------------------------------- #
def test_register_success(client):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == VALID["email"]
    assert body["role"] == "user"
    assert "password_hash" not in body


def test_register_duplicate_email(client):
    _register(client)
    r = _register(client)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "email_already_exists"


def test_register_weak_password_rejected(client):
    r = _register(client, password="alllower1")  # missing uppercase
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_register_invalid_email_rejected(client):
    r = _register(client, email="not-an-email")
    assert r.status_code == 422


# --------------------------------------------------------------------------- #
# Login
# --------------------------------------------------------------------------- #
def test_login_success(client):
    _register(client)
    r = _login(client)
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"] and body["refresh_token"]
    assert body["token_type"] == "bearer"


def test_login_wrong_password_rejected(client):
    _register(client)
    r = _login(client, password="WrongPass1")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_credentials"


def test_login_unknown_email_rejected(client):
    r = _login(client, email="nobody@example.com")
    assert r.status_code == 401


# --------------------------------------------------------------------------- #
# JWT verification & protected routes
# --------------------------------------------------------------------------- #
def test_me_requires_authentication(client):
    assert client.get(ME).status_code == 401


def test_me_returns_profile(client):
    _register(client)
    token = _login(client).json()["access_token"]
    r = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == VALID["email"]
    assert "password_hash" not in body


def test_access_token_has_expected_claims(client):
    _register(client)
    token = _login(client).json()["access_token"]
    claims = decode_token(token)
    assert claims["type"] == "access"
    assert claims["role"] == "user"


def test_me_rejects_refresh_token(client):
    _register(client)
    refresh = _login(client).json()["refresh_token"]
    r = client.get(ME, headers={"Authorization": f"Bearer {refresh}"})
    assert r.status_code == 401


def test_me_rejects_forged_signature(client):
    forged = jwt.encode(
        {"sub": "1", "role": "user", "type": "access"},
        "a-different-secret-at-least-32-bytes-long-000000",
        algorithm=settings.JWT_ALGORITHM,
    )
    r = client.get(ME, headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


# --------------------------------------------------------------------------- #
# Refresh & logout
# --------------------------------------------------------------------------- #
def test_refresh_rotation_issues_new_tokens(client):
    _register(client)
    tokens = _login(client).json()
    r = client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    new = r.json()
    assert new["refresh_token"] != tokens["refresh_token"]  # rotated
    assert decode_token(new["access_token"])["type"] == "access"


def test_refresh_reuse_is_detected(client):
    _register(client)
    old_refresh = _login(client).json()["refresh_token"]
    client.post(REFRESH, json={"refresh_token": old_refresh})  # rotate (revokes old)
    r = client.post(REFRESH, json={"refresh_token": old_refresh})  # reuse
    assert r.status_code == 401


def test_refresh_rejects_access_token(client):
    _register(client)
    access = _login(client).json()["access_token"]
    r = client.post(REFRESH, json={"refresh_token": access})
    assert r.status_code == 401


def test_logout_revokes_refresh_token(client):
    _register(client)
    refresh = _login(client).json()["refresh_token"]
    assert client.post(LOGOUT, json={"refresh_token": refresh}).status_code == 200
    # After logout the refresh token can no longer be used.
    r = client.post(REFRESH, json={"refresh_token": refresh})
    assert r.status_code == 401
