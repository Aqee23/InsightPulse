"""Registry that selects the social provider for a platform.

Selection is strict and environment-based:

* ``MockSocialProvider`` is used ONLY outside production and ONLY when
  ``USE_MOCK_PROVIDER=true`` — an explicit opt-in for local development. It
  returns deterministic synthetic data.
* Otherwise the ``RealSocialProvider`` (production) is used. It requires a vendor
  (``SOCIAL_DATA_VENDOR``) with valid credentials; if none is configured, or the
  vendor cannot serve the platform, a clear ``ProviderNotConfiguredError`` is
  raised. In this mode the app NEVER falls back to synthetic data.

This registry is the single place that knows which provider serves a platform;
``SyncService`` and the rest of the app depend only on the ``SocialProvider``
port.
"""

from functools import lru_cache

from app.application.interfaces.social_data_source import SocialDataSource
from app.application.interfaces.social_provider import SocialProvider
from app.core.config import settings
from app.core.logging import get_logger
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.exceptions import ProviderNotConfiguredError
from app.infrastructure.providers.real_social_provider import RealSocialProvider
from app.infrastructure.providers.mock_provider import MockSocialProvider
from app.infrastructure.providers.sources.apify_source import ApifyDataSource

log = get_logger(__name__)

# One deterministic mock per platform (development only).
_MOCK_PROVIDERS: dict[Platform, SocialProvider] = {
    Platform.INSTAGRAM: MockSocialProvider(
        Platform.INSTAGRAM,
        domain="instagram.com",
        media_types=[MediaType.IMAGE, MediaType.CAROUSEL, MediaType.VIDEO],
        supports_views=True,
    ),
    Platform.TIKTOK: MockSocialProvider(
        Platform.TIKTOK,
        domain="tiktok.com",
        handle_prefix="@",
        media_types=[MediaType.VIDEO],
        supports_views=True,
    ),
    Platform.YOUTUBE: MockSocialProvider(
        Platform.YOUTUBE,
        domain="youtube.com",
        handle_prefix="@",
        media_types=[MediaType.VIDEO],
        supports_views=True,
    ),
    Platform.X: MockSocialProvider(
        Platform.X,
        domain="x.com",
        media_types=[MediaType.TEXT, MediaType.IMAGE, MediaType.VIDEO],
        supports_views=True,
    ),
    Platform.FACEBOOK: MockSocialProvider(
        Platform.FACEBOOK,
        domain="facebook.com",
        media_types=[MediaType.IMAGE, MediaType.VIDEO, MediaType.TEXT],
        supports_views=False,
    ),
    Platform.LINKEDIN: MockSocialProvider(
        Platform.LINKEDIN,
        domain="linkedin.com",
        handle_prefix="company/",
        media_types=[MediaType.TEXT, MediaType.IMAGE],
        supports_views=False,
    ),
}


def _mock_for(platform: Platform) -> SocialProvider:
    provider = _MOCK_PROVIDERS.get(platform)
    if provider is None:  # pragma: no cover - defensive
        raise ValueError(f"No mock provider registered for platform: {platform}")
    return provider


def _vendor_token() -> str | None:
    """Credential for the configured vendor, or None if unset."""
    if settings.SOCIAL_DATA_VENDOR == "apify":
        return settings.APIFY_API_TOKEN
    if settings.SOCIAL_DATA_VENDOR == "rapidapi":
        return settings.RAPIDAPI_KEY
    return None


@lru_cache(maxsize=8)
def _cached_source(vendor: str, token: str) -> SocialDataSource | None:
    """Build (and reuse) a vendor source for a (vendor, token) pair.

    Cached so we don't create a new HTTP client on every sync. Keyed on the
    token too, so rotating credentials transparently builds a fresh source.
    """
    if vendor == "apify":
        return ApifyDataSource(token=token)
    # RapidAPI (and other vendors) are added behind this same seam later.
    return None


def _build_source() -> SocialDataSource | None:
    """Return the configured vendor data source, or None if not configured."""
    token = _vendor_token()
    if not token:
        return None
    return _cached_source(settings.SOCIAL_DATA_VENDOR, token)


def _mock_enabled() -> bool:
    """Mock is allowed only outside production and only when explicitly enabled."""
    return (not settings.is_production) and settings.USE_MOCK_PROVIDER


def _real_for(platform: Platform) -> SocialProvider:
    """Build the real (vendor-backed) provider, or raise a clear config error.

    Never falls back to the mock: a missing or unsupported vendor is a
    configuration error surfaced as ProviderNotConfiguredError, not synthetic
    data.
    """
    source = _build_source()
    if source is None:
        raise ProviderNotConfiguredError(
            f"No live data provider is configured for '{platform.value}'. "
            f"Set the vendor API credentials (e.g. APIFY_API_TOKEN), or enable "
            f"USE_MOCK_PROVIDER=true for local development."
        )
    if not source.supports(platform):
        raise ProviderNotConfiguredError(
            f"The '{source.name}' provider has no data source for "
            f"'{platform.value}'."
        )
    return RealSocialProvider(platform, source)


def get_provider(platform: Platform) -> SocialProvider:
    """Return the provider for a platform.

    Mock only in development with ``USE_MOCK_PROVIDER=true``; otherwise the real
    vendor-backed provider (raising ``ProviderNotConfiguredError`` when it is not
    configured — never returning synthetic data).
    """
    if _mock_enabled():
        return _mock_for(platform)
    return _real_for(platform)
