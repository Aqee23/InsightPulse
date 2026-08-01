"""Tests for RealSocialProvider — pure delegation, no synthetic fallback.

The real provider must never fabricate data: on success it returns the source's
result; on a ProviderError it lets the error propagate (the API maps it to a
5xx). There is no mock fallback inside the real provider — mock is a separate,
explicit, development-only choice made by the registry.
"""

from datetime import datetime, timezone

import pytest

from app.application.interfaces.social_data_source import SocialDataSource
from app.application.interfaces.social_provider import (
    ProviderPost,
    ProviderProfile,
)
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.exceptions import ProviderUnavailableError
from app.infrastructure.providers.real_social_provider import RealSocialProvider


def _profile(username: str) -> ProviderProfile:
    return ProviderProfile(
        username=username,
        profile_url=f"https://x.test/{username}",
        profile_image=None,
        followers_count=999,
        following_count=1,
        posts_count=1,
        verified=False,
    )


def _post(pid: str) -> ProviderPost:
    return ProviderPost(
        platform_post_id=pid,
        caption=None,
        media_type=MediaType.IMAGE,
        media_url=None,
        thumbnail_url=None,
        likes=1,
        comments=0,
        shares=0,
        views=0,
        published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )


class _FakeSource(SocialDataSource):
    name = "fake"

    def __init__(self, *, error: Exception | None = None) -> None:
        self._error = error

    def supports(self, platform: Platform) -> bool:
        return True

    def fetch_profile(self, platform, username):
        if self._error:
            raise self._error
        return _profile(username)

    def fetch_posts(self, platform, username, limit):
        if self._error:
            raise self._error
        return [_post("live-1")]


def _real(source):
    return RealSocialProvider(Platform.INSTAGRAM, source)


def test_profile_delegates_to_source():
    assert _real(_FakeSource()).fetch_profile("nike").followers_count == 999


def test_posts_delegate_to_source():
    posts = _real(_FakeSource()).fetch_posts("nike")
    assert [p.platform_post_id for p in posts] == ["live-1"]


def test_profile_error_propagates_no_fallback():
    src = _FakeSource(error=ProviderUnavailableError())
    with pytest.raises(ProviderUnavailableError):
        _real(src).fetch_profile("nike")


def test_posts_error_propagates_no_fallback():
    src = _FakeSource(error=ProviderUnavailableError())
    with pytest.raises(ProviderUnavailableError):
        _real(src).fetch_posts("nike")


def test_platform_attribute_is_set():
    assert _real(_FakeSource()).platform == Platform.INSTAGRAM
