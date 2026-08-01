"""Port for a third-party social-data vendor (Apify, RapidAPI, ...).

A data source knows how to fetch a platform's public profile + recent posts from
ONE vendor and map that vendor's response into the neutral ``ProviderProfile`` /
``ProviderPost`` shapes. ``RealSocialProvider`` depends only on this abstraction,
so switching vendors never touches business logic — the swap point is a single
env var.

Implementations should raise the ``ProviderError`` hierarchy on failure (auth,
rate limit, unavailability, unmappable data) rather than leaking vendor- or
transport-specific exceptions.
"""

from abc import ABC, abstractmethod

from app.application.interfaces.social_provider import (
    ProviderPost,
    ProviderProfile,
)
from app.domain.entities.platform import Platform


class SocialDataSource(ABC):
    """A single third-party vendor backend for live social data."""

    #: Human-readable vendor name (e.g. "apify"), used in logs.
    name: str

    @abstractmethod
    def supports(self, platform: Platform) -> bool:
        """Return True if this vendor can serve the given platform."""
        raise NotImplementedError

    @abstractmethod
    def fetch_profile(self, platform: Platform, username: str) -> ProviderProfile:
        """Fetch and normalize the public profile for a username."""
        raise NotImplementedError

    @abstractmethod
    def fetch_posts(
        self, platform: Platform, username: str, limit: int
    ) -> list[ProviderPost]:
        """Fetch and normalize the most recent public posts for a username."""
        raise NotImplementedError
