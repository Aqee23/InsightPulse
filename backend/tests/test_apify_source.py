"""Tests for ApifyDataSource: the run-actor flow and output mapping.

Uses httpx.MockTransport with canned Apify-style dataset responses so the
mapping logic and the API-call flow are verified without touching the network.
(The real actor field names must still be validated against your actors — these
fixtures encode the shapes the mappers expect.)
"""

import httpx
import pytest

from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.exceptions import ProviderDataError
from app.infrastructure.providers.http_client import ResilientHttpClient
from app.infrastructure.providers.sources.apify_source import ApifyDataSource

IG_DATASET = [
    {
        "username": "nike",
        "url": "https://instagram.com/nike",
        "profilePicUrl": "https://img/nike.jpg",
        "followersCount": 300_000_000,
        "followsCount": 150,
        "postsCount": 1200,
        "verified": True,
        "latestPosts": [
            {
                "id": "abc",
                "type": "Image",
                "caption": "Just do it",
                "displayUrl": "https://img/1.jpg",
                "likesCount": 1000,
                "commentsCount": 50,
                "timestamp": "2026-01-02T10:00:00.000Z",
            },
            {
                "id": "def",
                "type": "Video",
                "caption": "Move",
                "displayUrl": "https://img/2.jpg",
                "likesCount": 2000,
                "commentsCount": 80,
                "videoViewCount": 50000,
                "timestamp": "2026-01-01T10:00:00.000Z",
            },
        ],
    }
]

TT_DATASET = [
    {
        "id": "v1",
        "text": "dance",
        "diggCount": 5000,
        "commentCount": 100,
        "shareCount": 20,
        "playCount": 900000,
        "webVideoUrl": "https://tiktok.com/@x/video/v1",
        "createTimeISO": "2026-01-01T00:00:00.000Z",
        "authorMeta": {
            "name": "charli",
            "fans": 150_000_000,
            "following": 1000,
            "video": 300,
            "verified": True,
            "avatar": "https://img/charli.jpg",
        },
    }
]


def _source(dataset, *, capture=None):
    def handler(request: httpx.Request) -> httpx.Response:
        if capture is not None:
            capture["headers"] = request.headers
            capture["url"] = str(request.url)
        return httpx.Response(200, json=dataset)

    http = ResilientHttpClient(
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    return ApifyDataSource(token="secret-token", http=http)


# --------------------------------------------------------------------------- #
# Instagram
# --------------------------------------------------------------------------- #
def test_instagram_profile_mapping():
    profile = _source(IG_DATASET).fetch_profile(Platform.INSTAGRAM, "nike")
    assert profile.username == "nike"
    assert profile.followers_count == 300_000_000
    assert profile.posts_count == 1200
    assert profile.verified is True


def test_instagram_posts_mapping():
    posts = _source(IG_DATASET).fetch_posts(Platform.INSTAGRAM, "nike", 12)
    assert [p.platform_post_id for p in posts] == ["abc", "def"]
    assert posts[0].media_type == MediaType.IMAGE
    assert posts[0].likes == 1000
    assert posts[1].media_type == MediaType.VIDEO
    assert posts[1].views == 50000


def test_posts_respect_limit():
    posts = _source(IG_DATASET).fetch_posts(Platform.INSTAGRAM, "nike", 1)
    assert len(posts) == 1


# --------------------------------------------------------------------------- #
# TikTok
# --------------------------------------------------------------------------- #
def test_tiktok_profile_and_posts():
    src = _source(TT_DATASET)
    profile = src.fetch_profile(Platform.TIKTOK, "charli")
    assert profile.followers_count == 150_000_000
    assert profile.verified is True
    posts = src.fetch_posts(Platform.TIKTOK, "charli", 12)
    assert posts[0].media_type == MediaType.VIDEO
    assert posts[0].views == 900000
    assert posts[0].shares == 20


# --------------------------------------------------------------------------- #
# Security + error handling
# --------------------------------------------------------------------------- #
def test_token_sent_in_header_not_url():
    capture: dict = {}
    _source(IG_DATASET, capture=capture).fetch_profile(Platform.INSTAGRAM, "nike")
    assert capture["headers"]["authorization"] == "Bearer secret-token"
    assert "secret-token" not in capture["url"]


def test_empty_dataset_raises_data_error():
    with pytest.raises(ProviderDataError):
        _source([]).fetch_profile(Platform.INSTAGRAM, "nike")


def test_missing_required_field_raises_data_error():
    with pytest.raises(ProviderDataError):
        _source([{"username": "nike"}]).fetch_profile(Platform.INSTAGRAM, "nike")


def test_non_list_payload_raises_data_error():
    with pytest.raises(ProviderDataError):
        _source({"unexpected": "object"}).fetch_profile(Platform.INSTAGRAM, "nike")


def test_supports_only_configured_platforms():
    src = _source(IG_DATASET)
    assert src.supports(Platform.INSTAGRAM)
    assert src.supports(Platform.TIKTOK)
    assert src.supports(Platform.YOUTUBE)
    assert src.supports(Platform.X)
    assert not src.supports(Platform.FACEBOOK)
