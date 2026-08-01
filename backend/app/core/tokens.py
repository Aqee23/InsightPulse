"""JWT token creation and verification (HS256), plus refresh-token hashing.

A cross-cutting security utility. The ``jwt`` library is confined to this module:
callers catch ``TokenError`` instead of library-specific exceptions.
"""

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Final

import jwt

from app.core.config import settings

ACCESS_TOKEN_TYPE: Final = "access"
REFRESH_TOKEN_TYPE: Final = "refresh"


class TokenError(Exception):
    """Raised when a token cannot be decoded or verified."""


def _create_token(claims: dict[str, Any], expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {**claims, "iat": now, "exp": now + expires_delta}
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def create_access_token(*, subject: str, role: str) -> str:
    """Short-lived token sent on every request (carries the user's role)."""
    return _create_token(
        {"sub": subject, "role": role, "type": ACCESS_TOKEN_TYPE},
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(*, subject: str) -> str:
    """Long-lived token used only to obtain new access tokens.

    Includes a unique ``jti`` so each refresh token can be individually tracked
    and revoked (rotation).
    """
    return _create_token(
        {"sub": subject, "type": REFRESH_TOKEN_TYPE, "jti": str(uuid.uuid4())},
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str) -> dict[str, Any]:
    """Decode and verify a JWT, returning its claims.

    Raises ``TokenError`` for any failure (expired, bad signature, malformed).
    """
    try:
        return jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc


def hash_token(token: str) -> str:
    """Return a deterministic SHA-256 hash of a token, for storage/lookup.

    SHA-256 (not bcrypt) because we need a stable value to index and look up;
    the token itself is already high-entropy, so no salt/slow hash is required.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
