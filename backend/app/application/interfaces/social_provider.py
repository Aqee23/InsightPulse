"""Port for fetching public data from a social platform.

The sync service depends only on this abstraction. Concrete providers (mock
today, real API-backed later) live in the infrastructure layer. Providers
return plain data objects — they never touch the database or the domain models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform


@dataclass
class ProviderProfile:
    """Public profile snapshot returned by a provider."""

    username: str
    profile_url: str
    profile_image: str | None
    followers_count: int
    following_count: int
    posts_count: int
    verified: bool


@dataclass
class ProviderPost:
    """A single public post returned by a provider."""

    platform_post_id: str
    caption: str | None
    media_type: MediaType
    media_url: str | None
    thumbnail_url: str | None
    likes: int
    comments: int
    shares: int
    views: int
    published_at: datetime
    post_url: str | None = None


class SocialProvider(ABC):
    """Fetches public profile + posts for one platform."""

    platform: Platform

    @abstractmethod
    def fetch_profile(self, username: str) -> ProviderProfile:
        """Return the current public profile for a username."""
        raise NotImplementedError

    @abstractmethod
    def fetch_posts(self, username: str, limit: int = 12) -> list[ProviderPost]:
        """Return the most recent public posts for a username."""
        raise NotImplementedError
