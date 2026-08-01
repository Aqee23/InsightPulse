"""Refresh-token domain entity (a persisted, revocable auth session record)."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class RefreshToken:
    """A stored refresh token — only its hash is persisted, never the raw JWT."""

    user_id: int
    jti: str
    token_hash: str
    expires_at: datetime
    revoked: bool = False
    id: int | None = None
    created_at: datetime | None = None
