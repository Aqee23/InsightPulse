"""Deterministic mock social provider.

Given a username, it generates a stable, realistic-looking profile and set of
posts using a seeded RNG. Two calls with the same username always produce the
same ``platform_post_id`` values — which is exactly what makes deduplication
observable and testable. No network calls, no AI, no external state.
"""

import hashlib
import random
from datetime import datetime, timedelta, timezone

from app.application.interfaces.social_provider import (
    ProviderPost,
    ProviderProfile,
    SocialProvider,
)
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform

_CAPTION_TEMPLATES = [
    "Big news coming soon. Stay tuned!",
    "Behind the scenes of our latest launch.",
    "Thank you for being part of our community.",
    "New drop available now - link in bio.",
    "Throwback to an unforgettable moment.",
    "Meet the team making it all happen.",
    "Your feedback shapes what we build next.",
    "Limited edition - while supplies last.",
    "Celebrating a milestone together.",
    "What should we make next? Tell us below.",
    "A little sneak peek of what's coming.",
    "Grateful for this journey. Onwards!",
]


def _seed(platform: Platform, username: str, salt: str = "") -> int:
    """Stable 64-bit seed from platform+username (not process-salted like hash())."""
    raw = f"{platform.value}:{username.lower()}:{salt}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


class MockSocialProvider(SocialProvider):
    def __init__(
        self,
        platform: Platform,
        *,
        domain: str,
        media_types: list[MediaType],
        supports_views: bool,
        handle_prefix: str = "",
    ) -> None:
        self.platform = platform
        self._domain = domain
        self._media_types = media_types
        self._supports_views = supports_views
        self._handle_prefix = handle_prefix

    def _profile_url(self, username: str) -> str:
        return f"https://{self._domain}/{self._handle_prefix}{username}"

    def fetch_profile(self, username: str) -> ProviderProfile:
        rng = random.Random(_seed(self.platform, username, "profile"))
        followers = rng.randint(5_000, 5_000_000)
        return ProviderProfile(
            username=username,
            profile_url=self._profile_url(username),
            profile_image=(
                f"https://picsum.photos/seed/"
                f"{self.platform.value}-{username}/200/200"
            ),
            followers_count=followers,
            following_count=rng.randint(50, 2_000),
            posts_count=rng.randint(50, 3_000),
            verified=followers > 100_000 and rng.random() > 0.3,
        )

    def fetch_posts(self, username: str, limit: int = 12) -> list[ProviderPost]:
        now = datetime.now(timezone.utc)
        posts: list[ProviderPost] = []
        for i in range(limit):
            rng = random.Random(_seed(self.platform, username, f"post-{i}"))
            media_type = rng.choice(self._media_types)
            likes = rng.randint(100, 500_000)
            is_video = media_type == MediaType.VIDEO
            views = (
                rng.randint(likes, likes * 20)
                if (self._supports_views and is_video)
                else 0
            )
            has_media = media_type != MediaType.TEXT
            asset = f"{self.platform.value}-{username}-{i}"
            posts.append(
                ProviderPost(
                    # Stable across runs -> deduplication key.
                    platform_post_id=(
                        f"{self.platform.value}_"
                        f"{_seed(self.platform, username, f'post-{i}') % 10_000_000_000}"
                    ),
                    caption=_CAPTION_TEMPLATES[i % len(_CAPTION_TEMPLATES)],
                    media_type=media_type,
                    media_url=(
                        f"https://picsum.photos/seed/{asset}/600/600"
                        if has_media
                        else None
                    ),
                    thumbnail_url=(
                        f"https://picsum.photos/seed/{asset}/300/300"
                        if has_media
                        else None
                    ),
                    likes=likes,
                    comments=rng.randint(0, likes // 10),
                    shares=rng.randint(0, likes // 20),
                    views=views,
                    published_at=now - timedelta(days=i, hours=rng.randint(0, 23)),
                )
            )
        return posts
