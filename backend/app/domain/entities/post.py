"""Post domain entity (pure Python)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.media_type import MediaType


@dataclass
class Post:
    """A single public post collected from a social account."""

    social_account_id: int
    platform_post_id: str
    media_type: MediaType
    caption: str | None = None
    media_url: str | None = None
    thumbnail_url: str | None = None
    post_url: str | None = None
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0
    published_at: datetime | None = None
    scraped_at: datetime | None = None
    id: int | None = None
    created_at: datetime | None = None
