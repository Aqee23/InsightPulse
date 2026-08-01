"""Real social provider — the production implementation of the SocialProvider port.

Fetches real profile + post data through a ``SocialDataSource`` vendor (Apify,
RapidAPI, ...). It never fabricates data: on a vendor failure the underlying
``ProviderError`` propagates (mapped by the API to a 4xx/5xx), rather than
falling back to synthetic mock data. Mock data is a separate, explicit,
development-only choice made by the registry — the real provider structurally
cannot return it.

The business layer (``SyncService``) is unaware of any of this — it still sees
only the ``SocialProvider`` port.
"""

from app.application.interfaces.social_data_source import SocialDataSource
from app.application.interfaces.social_provider import (
    ProviderPost,
    ProviderProfile,
    SocialProvider,
)
from app.core.logging import get_logger
from app.domain.entities.platform import Platform

log = get_logger(__name__)


class RealSocialProvider(SocialProvider):
    """A SocialProvider backed by a third-party vendor (production provider)."""

    def __init__(self, platform: Platform, source: SocialDataSource) -> None:
        self.platform = platform
        self._source = source

    def fetch_profile(self, username: str) -> ProviderProfile:
        return self._source.fetch_profile(self.platform, username)

    def fetch_posts(self, username: str, limit: int = 12) -> list[ProviderPost]:
        return self._source.fetch_posts(self.platform, username, limit)
