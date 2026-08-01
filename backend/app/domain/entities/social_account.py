"""SocialAccount domain entity (pure Python)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.platform import Platform


@dataclass
class SocialAccount:
    """A competitor's account on one social platform."""

    competitor_id: int
    platform: Platform
    username: str
    profile_url: str
    profile_image: str | None = None
    followers_count: int = 0
    following_count: int = 0
    posts_count: int = 0
    verified: bool = False
    last_sync: datetime | None = None
    is_active: bool = True
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
