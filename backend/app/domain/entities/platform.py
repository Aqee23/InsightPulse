"""Supported social media platforms."""

from enum import Enum
from urllib.parse import urlparse


class Platform(str, Enum):
    """Social platforms a competitor can have an account on.

    Inheriting from ``str`` keeps the members JSON- and database-friendly.
    """

    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    X = "x"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"


# Host suffixes a valid profile URL may use, per platform.
PLATFORM_DOMAINS: dict[Platform, tuple[str, ...]] = {
    Platform.INSTAGRAM: ("instagram.com",),
    Platform.TIKTOK: ("tiktok.com",),
    Platform.YOUTUBE: ("youtube.com", "youtu.be"),
    Platform.X: ("x.com", "twitter.com"),
    Platform.FACEBOOK: ("facebook.com", "fb.com"),
    Platform.LINKEDIN: ("linkedin.com",),
}


def allowed_domains(platform: Platform) -> str:
    """Human-readable list of the platform's allowed domains."""
    return ", ".join(PLATFORM_DOMAINS[platform])


def platform_host_ok(platform: Platform, url: str) -> bool:
    """True if ``url``'s host belongs to ``platform`` (allowing subdomains)."""
    host = (urlparse(url).hostname or "").lower()
    return any(
        host == domain or host.endswith("." + domain)
        for domain in PLATFORM_DOMAINS[platform]
    )
