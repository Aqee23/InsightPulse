"""Apify data source — live social data via Apify Actors.

Runs a per-platform Apify Actor synchronously (``run-sync-get-dataset-items``)
through the ResilientHttpClient, then maps the actor's dataset output into the
neutral ``ProviderProfile`` / ``ProviderPost`` shapes.

⚠️  IMPORTANT — verify against your actors:
    Apify Actor *output schemas differ per actor and change over time*. The
    actor IDs and the field mappings below reflect commonly-used public actors
    (apify/instagram-profile-scraper, clockworks/tiktok-scraper,
    streamers/youtube-scraper). They are deliberately isolated in ``_SPECS`` and
    the ``_*_profile`` / ``_*_posts`` mappers so you can adjust them to the
    actors you actually run. Unmappable responses raise ``ProviderDataError``;
    the RealSocialProvider then decides fallback vs. surface per policy.

Latency note: scraping is slow (seconds to minutes). The sync flow runs it in a
FastAPI threadpool; for production throughput, drive syncs from the background
seam (``SyncService.list_accounts_needing_sync``) rather than the request path.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from app.application.interfaces.social_data_source import SocialDataSource
from app.application.interfaces.social_provider import (
    ProviderPost,
    ProviderProfile,
)
from app.core.logging import get_logger
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.exceptions import ProviderDataError
from app.infrastructure.providers.http_client import ResilientHttpClient

log = get_logger(__name__)

_BASE_URL = "https://api.apify.com/v2"


# --------------------------------------------------------------------------- #
# Safe extraction helpers (tolerant to actor-schema variation)
# --------------------------------------------------------------------------- #
def _int(d: dict, *keys: str, default: int = 0) -> int:
    for k in keys:
        v = d.get(k)
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            return int(v)
        if isinstance(v, str) and v.replace(",", "").isdigit():
            return int(v.replace(",", ""))
    return default


def _str(d: dict, *keys: str, default: str | None = None) -> str | None:
    for k in keys:
        v = d.get(k)
        if v:
            return str(v)
    return default


def _parse_dt(value: object) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str) and value:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- #
# Per-platform actor specs (INPUT builders + OUTPUT mappers)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class _ActorSpec:
    actor_id: str  # Apify actor id, API form uses "~" (owner~name)
    build_input: Callable[[str, int], dict]
    map_profile: Callable[[list[dict], str], ProviderProfile]
    map_posts: Callable[[list[dict], str, int], list[ProviderPost]]


# ---- Instagram (apify/instagram-profile-scraper) ----
_IG_TYPE = {
    "Image": MediaType.IMAGE,
    "Sidecar": MediaType.CAROUSEL,
    "Video": MediaType.VIDEO,
}


def _ig_input(username: str, limit: int) -> dict:
    return {"usernames": [username], "resultsLimit": limit}


def _ig_profile(items: list[dict], username: str) -> ProviderProfile:
    if not items:
        raise ProviderDataError("Apify Instagram returned no profile")
    p = items[0]
    followers = _int(p, "followersCount", default=-1)
    if followers < 0:
        raise ProviderDataError("Apify Instagram: missing followersCount")
    return ProviderProfile(
        username=_str(p, "username", default=username) or username,
        profile_url=_str(p, "url", default=f"https://instagram.com/{username}"),
        profile_image=_str(p, "profilePicUrl", "profilePicUrlHD"),
        followers_count=followers,
        following_count=_int(p, "followsCount", "followingCount"),
        posts_count=_int(p, "postsCount"),
        verified=bool(p.get("verified", p.get("isVerified", False))),
    )


def _ig_posts(items: list[dict], username: str, limit: int) -> list[ProviderPost]:
    if not items:
        return []
    raw = items[0].get("latestPosts") or []
    posts: list[ProviderPost] = []
    for r in raw[:limit]:
        posts.append(
            ProviderPost(
                platform_post_id=_str(r, "id", "shortCode") or "",
                caption=_str(r, "caption"),
                media_type=_IG_TYPE.get(
                    _str(r, "type", default="Image") or "Image", MediaType.IMAGE
                ),
                media_url=_str(r, "displayUrl", "url"),
                thumbnail_url=_str(r, "displayUrl"),
                likes=_int(r, "likesCount"),
                comments=_int(r, "commentsCount"),
                shares=0,
                views=_int(r, "videoViewCount", "videoPlayCount"),
                published_at=_parse_dt(r.get("timestamp")),
                post_url=_str(r, "url"),
            )
        )
    return posts


# ---- TikTok (clockworks/tiktok-scraper) ----
def _tt_input(username: str, limit: int) -> dict:
    return {"profiles": [username], "resultsPerPage": limit}


def _tt_profile(items: list[dict], username: str) -> ProviderProfile:
    if not items:
        raise ProviderDataError("Apify TikTok returned no items")
    author = items[0].get("authorMeta") or {}
    followers = _int(author, "fans", "followers", default=-1)
    if followers < 0:
        raise ProviderDataError("Apify TikTok: missing follower count")
    name = _str(author, "name", default=username) or username
    return ProviderProfile(
        username=name,
        profile_url=f"https://tiktok.com/@{name}",
        profile_image=_str(author, "avatar"),
        followers_count=followers,
        following_count=_int(author, "following"),
        posts_count=_int(author, "video", "videoCount"),
        verified=bool(author.get("verified", False)),
    )


def _tt_posts(items: list[dict], username: str, limit: int) -> list[ProviderPost]:
    posts: list[ProviderPost] = []
    for r in items[:limit]:
        meta = r.get("videoMeta") or {}
        posts.append(
            ProviderPost(
                platform_post_id=_str(r, "id") or "",
                caption=_str(r, "text", "desc"),
                media_type=MediaType.VIDEO,
                media_url=_str(r, "webVideoUrl", "videoUrl"),
                thumbnail_url=_str(meta, "coverUrl") or _str(r, "covers"),
                likes=_int(r, "diggCount", "likes"),
                comments=_int(r, "commentCount"),
                shares=_int(r, "shareCount"),
                views=_int(r, "playCount"),
                published_at=_parse_dt(r.get("createTimeISO") or r.get("createTime")),
                post_url=_str(r, "webVideoUrl", "url"),
            )
        )
    return posts


# ---- YouTube (streamers/youtube-scraper) — best-effort, verify ----
def _yt_input(username: str, limit: int) -> dict:
    return {
        "startUrls": [{"url": f"https://www.youtube.com/@{username}/videos"}],
        "maxResults": limit,
    }


def _yt_profile(items: list[dict], username: str) -> ProviderProfile:
    if not items:
        raise ProviderDataError("Apify YouTube returned no items")
    first = items[0]
    subs = _int(
        first,
        "numberOfSubscribers",
        "channelTotalSubscribers",
        "subscriberCount",
        default=-1,
    )
    if subs < 0:
        raise ProviderDataError("Apify YouTube: missing subscriber count")
    name = _str(first, "channelName", "channelUsername", default=username) or username
    return ProviderProfile(
        username=name,
        profile_url=_str(first, "channelUrl", default=f"https://youtube.com/@{username}"),
        profile_image=_str(first, "channelAvatar", "avatar"),
        followers_count=subs,
        following_count=0,
        posts_count=_int(first, "channelTotalVideos", "numberOfVideos"),
        verified=bool(first.get("isChannelVerified", first.get("verified", False))),
    )


def _yt_posts(items: list[dict], username: str, limit: int) -> list[ProviderPost]:
    posts: list[ProviderPost] = []
    for r in items[:limit]:
        posts.append(
            ProviderPost(
                platform_post_id=_str(r, "id", "videoId") or "",
                caption=_str(r, "title"),
                media_type=MediaType.VIDEO,
                media_url=_str(r, "url"),
                thumbnail_url=_str(r, "thumbnailUrl"),
                likes=_int(r, "likes"),
                comments=_int(r, "commentsCount", "numberOfComments"),
                shares=0,
                views=_int(r, "viewCount", "views"),
                published_at=_parse_dt(r.get("date") or r.get("uploadedAt")),
                post_url=_str(r, "url"),
            )
        )
    return posts


# ---- X / Twitter (apidojo/tweet-scraper) — best-effort, verify ----
def _x_input(username: str, limit: int) -> dict:
    return {"twitterHandles": [username], "maxItems": limit}


def _x_profile(items: list[dict], username: str) -> ProviderProfile:
    if not items:
        raise ProviderDataError("Apify X returned no items")
    author = items[0].get("author") or {}
    followers = _int(author, "followers", "followersCount", default=-1)
    if followers < 0:
        raise ProviderDataError("Apify X: missing follower count")
    name = _str(author, "userName", "screenName", default=username) or username
    return ProviderProfile(
        username=name,
        profile_url=f"https://x.com/{name}",
        profile_image=_str(author, "profilePicture", "profileImageUrl"),
        followers_count=followers,
        following_count=_int(author, "following", "followingCount"),
        posts_count=_int(author, "statusesCount", "tweetsCount"),
        verified=bool(author.get("isVerified", author.get("verified", False))),
    )


def _x_posts(items: list[dict], username: str, limit: int) -> list[ProviderPost]:
    posts: list[ProviderPost] = []
    for r in items[:limit]:
        posts.append(
            ProviderPost(
                platform_post_id=_str(r, "id", "id_str") or "",
                caption=_str(r, "text", "fullText"),
                media_type=MediaType.TEXT,
                media_url=None,
                thumbnail_url=None,
                likes=_int(r, "likeCount", "favoriteCount"),
                comments=_int(r, "replyCount"),
                shares=_int(r, "retweetCount"),
                views=_int(r, "viewCount"),
                published_at=_parse_dt(r.get("createdAt") or r.get("created_at")),
                post_url=_str(r, "url", "twitterUrl"),
            )
        )
    return posts


_SPECS: dict[Platform, _ActorSpec] = {
    Platform.INSTAGRAM: _ActorSpec(
        "apify~instagram-profile-scraper", _ig_input, _ig_profile, _ig_posts
    ),
    Platform.TIKTOK: _ActorSpec(
        "clockworks~tiktok-scraper", _tt_input, _tt_profile, _tt_posts
    ),
    Platform.YOUTUBE: _ActorSpec(
        "streamers~youtube-scraper", _yt_input, _yt_profile, _yt_posts
    ),
    Platform.X: _ActorSpec(
        "apidojo~tweet-scraper", _x_input, _x_profile, _x_posts
    ),
}


class ApifyDataSource(SocialDataSource):
    """Live social data via Apify Actors (provider-agnostic behind the port)."""

    name = "apify"

    def __init__(
        self,
        token: str,
        *,
        http: ResilientHttpClient | None = None,
        specs: dict[Platform, _ActorSpec] | None = None,
    ) -> None:
        self._token = token
        self._http = http or ResilientHttpClient()
        self._specs = specs or _SPECS

    def supports(self, platform: Platform) -> bool:
        return platform in self._specs

    def fetch_profile(self, platform: Platform, username: str) -> ProviderProfile:
        spec = self._spec(platform)
        items = self._run(spec.actor_id, spec.build_input(username, 1))
        return spec.map_profile(items, username)

    def fetch_posts(
        self, platform: Platform, username: str, limit: int
    ) -> list[ProviderPost]:
        spec = self._spec(platform)
        items = self._run(spec.actor_id, spec.build_input(username, limit))
        return spec.map_posts(items, username, limit)

    def _spec(self, platform: Platform) -> _ActorSpec:
        spec = self._specs.get(platform)
        if spec is None:  # pragma: no cover - guarded by supports()
            raise ProviderDataError(f"No Apify actor configured for {platform.value}")
        return spec

    def _run(self, actor_id: str, payload: dict) -> list[dict]:
        """Run an actor synchronously and return its dataset items.

        The token goes in the Authorization header (never the URL) so it can't
        leak into request logs.
        """
        url = f"{_BASE_URL}/acts/{actor_id}/run-sync-get-dataset-items"
        response = self._http.post(
            url,
            headers={"Authorization": f"Bearer {self._token}"},
            json=payload,
        )
        try:
            data = response.json()
        except ValueError as exc:  # json.JSONDecodeError is a ValueError
            raise ProviderDataError(
                f"Apify actor {actor_id} returned non-JSON"
            ) from exc
        if not isinstance(data, list):
            raise ProviderDataError(
                f"Apify actor {actor_id} returned an unexpected payload type"
            )
        return data
