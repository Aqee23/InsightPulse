"""Tests for social-account management, sync, and post collection (Module 6)."""

from app.application.interfaces.social_data_source import SocialDataSource
from app.application.services.competitor_service import CompetitorService
from app.application.services.sync_service import SyncService
from app.core.config import settings
from app.domain.exceptions import ProviderUnavailableError
from app.infrastructure.providers import registry
from app.infrastructure.repositories.competitor_repository import (
    SqlAlchemyCompetitorRepository,
)
from app.infrastructure.repositories.post_repository import (
    SqlAlchemyPostRepository,
)
from app.infrastructure.repositories.social_account_repository import (
    SqlAlchemySocialAccountRepository,
)

ACCOUNTS = "/api/v1/social-accounts"
PW = "Str0ngPass1"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _auth(client, email, full_name="Test User"):
    client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": PW},
    )
    token = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PW}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _competitor(client, headers, website="https://acme.com"):
    return client.post(
        "/api/v1/competitors",
        headers=headers,
        json={"company_name": "Acme", "website": website, "industry": "SaaS"},
    ).json()["id"]


def _create_account(client, headers, competitor_id, **overrides):
    body = {
        "competitor_id": competitor_id,
        "platform": "instagram",
        "username": "nike",
        "profile_url": "https://instagram.com/nike",
        **overrides,
    }
    return client.post(ACCOUNTS, headers=headers, json=body)


def _setup_account(client, email="a@example.com", **overrides):
    """Register a user, make a competitor, connect an account. Returns ids."""
    h = _auth(client, email)
    cid = _competitor(client, h)
    aid = _create_account(client, h, cid, **overrides).json()["id"]
    return h, cid, aid


# --------------------------------------------------------------------------- #
# CRUD
# --------------------------------------------------------------------------- #
def test_create_account_defaults(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    r = _create_account(client, h, cid, username="@nike")
    assert r.status_code == 201
    body = r.json()
    assert body["platform"] == "instagram"
    assert body["username"] == "nike"  # @ stripped
    assert body["followers_count"] == 0
    assert body["verified"] is False
    assert body["last_sync"] is None
    assert body["is_active"] is True


def test_create_requires_auth(client):
    r = client.post(
        ACCOUNTS,
        json={
            "competitor_id": 1,
            "platform": "instagram",
            "username": "nike",
            "profile_url": "https://instagram.com/nike",
        },
    )
    assert r.status_code == 401


def test_list_by_competitor(client):
    h, cid, aid = _setup_account(client)
    _create_account(
        client, h, cid, platform="tiktok", profile_url="https://tiktok.com/@nike"
    )
    r = client.get(ACCOUNTS, headers=h, params={"competitor_id": cid})
    assert r.status_code == 200
    assert {a["platform"] for a in r.json()} == {"instagram", "tiktok"}


def test_list_all_accounts_for_owner(client):
    h = _auth(client, "a@example.com")
    c1 = _competitor(client, h, "https://c1.com")
    c2 = _competitor(client, h, "https://c2.com")
    _create_account(client, h, c1, profile_url="https://instagram.com/one")
    _create_account(
        client, h, c2, platform="tiktok", profile_url="https://tiktok.com/@two"
    )
    body = client.get(ACCOUNTS, headers=h).json()  # no competitor_id -> all mine
    assert len(body) == 2
    assert all(a["competitor_name"] == "Acme" for a in body)


def test_list_scoped_includes_competitor_name(client):
    h, cid, aid = _setup_account(client)
    body = client.get(ACCOUNTS, headers=h, params={"competitor_id": cid}).json()
    assert body[0]["competitor_name"] == "Acme"


def test_get_account(client):
    h, cid, aid = _setup_account(client)
    r = client.get(f"{ACCOUNTS}/{aid}", headers=h)
    assert r.status_code == 200
    assert r.json()["id"] == aid


def test_get_missing_account_404(client):
    h = _auth(client, "a@example.com")
    r = client.get(f"{ACCOUNTS}/999999", headers=h)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "social_account_not_found"


def test_update_account(client):
    h, cid, aid = _setup_account(client)
    r = client.put(
        f"{ACCOUNTS}/{aid}",
        headers=h,
        json={"username": "nike_official", "is_active": False},
    )
    assert r.status_code == 200
    assert r.json()["username"] == "nike_official"
    assert r.json()["is_active"] is False


def test_delete_account(client):
    h, cid, aid = _setup_account(client)
    assert client.delete(f"{ACCOUNTS}/{aid}", headers=h).status_code == 204
    assert client.get(f"{ACCOUNTS}/{aid}", headers=h).status_code == 404


# --------------------------------------------------------------------------- #
# Duplicate prevention
# --------------------------------------------------------------------------- #
def test_duplicate_platform_rejected(client):
    h, cid, aid = _setup_account(client)
    r = _create_account(
        client, h, cid, username="other", profile_url="https://instagram.com/other"
    )
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "duplicate_social_account"


def test_second_platform_allowed(client):
    h, cid, aid = _setup_account(client)
    r = _create_account(
        client, h, cid, platform="tiktok", profile_url="https://tiktok.com/@nike"
    )
    assert r.status_code == 201


# --------------------------------------------------------------------------- #
# Ownership isolation (non-owner should get 404, never a leak)
# --------------------------------------------------------------------------- #
def test_non_owner_cannot_get(client):
    _, cid, aid = _setup_account(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    r = client.get(f"{ACCOUNTS}/{aid}", headers=other)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "social_account_not_found"


def test_non_owner_cannot_update_or_delete(client):
    _, cid, aid = _setup_account(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert (
        client.put(
            f"{ACCOUNTS}/{aid}", headers=other, json={"username": "x"}
        ).status_code
        == 404
    )
    assert client.delete(f"{ACCOUNTS}/{aid}", headers=other).status_code == 404


def test_non_owner_cannot_create_under_foreign_competitor(client):
    owner_h, cid, aid = _setup_account(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    r = _create_account(
        client, other, cid, platform="tiktok", profile_url="https://tiktok.com/@x"
    )
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "competitor_not_found"


def test_non_owner_cannot_sync_or_read_posts(client):
    _, cid, aid = _setup_account(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert client.post(f"{ACCOUNTS}/{aid}/sync", headers=other).status_code == 404
    assert client.get(f"{ACCOUNTS}/{aid}/posts", headers=other).status_code == 404


# --------------------------------------------------------------------------- #
# Validation (Module 6 Step 9)
# --------------------------------------------------------------------------- #
def test_platform_url_mismatch_rejected(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    r = _create_account(
        client, h, cid, platform="instagram", profile_url="https://tiktok.com/@nike"
    )
    assert r.status_code == 422


def test_bad_username_rejected(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    assert _create_account(client, h, cid, username="ni ke").status_code == 422


def test_invalid_platform_rejected(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    assert _create_account(client, h, cid, platform="myspace").status_code == 422


def test_invalid_url_rejected(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    assert _create_account(client, h, cid, profile_url="not-a-url").status_code == 422


def test_url_and_username_normalized(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    r = _create_account(
        client,
        h,
        cid,
        username="@Nike",
        profile_url="https://INSTAGRAM.com/nike/",
    )
    assert r.status_code == 201
    assert r.json()["username"] == "Nike"
    assert r.json()["profile_url"] == "https://instagram.com/nike"


def test_subdomain_allowed(client):
    h = _auth(client, "a@example.com")
    cid = _competitor(client, h)
    r = _create_account(
        client,
        h,
        cid,
        platform="youtube",
        profile_url="https://www.youtube.com/@nike",
    )
    assert r.status_code == 201


def test_update_url_platform_mismatch_rejected(client):
    h, cid, aid = _setup_account(client)
    r = client.put(
        f"{ACCOUNTS}/{aid}",
        headers=h,
        json={"profile_url": "https://facebook.com/nike"},
    )
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_profile_url"


# --------------------------------------------------------------------------- #
# Sync + deduplication
# --------------------------------------------------------------------------- #
def test_sync_collects_posts_and_updates_account(client):
    h, cid, aid = _setup_account(client)
    r = client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["summary"]["fetched"] == 12
    assert body["summary"]["new_posts"] == 12
    assert body["summary"]["duplicates"] == 0
    assert body["account"]["followers_count"] > 0
    assert body["account"]["last_sync"] is not None


def test_second_sync_deduplicates(client):
    h, cid, aid = _setup_account(client)
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    body = client.post(f"{ACCOUNTS}/{aid}/sync", headers=h).json()
    assert body["summary"]["new_posts"] == 0
    assert body["summary"]["duplicates"] == 12


def test_sync_requires_auth(client):
    h, cid, aid = _setup_account(client)
    assert client.post(f"{ACCOUNTS}/{aid}/sync").status_code == 401


# --------------------------------------------------------------------------- #
# Posts listing (paginated / filtered / sorted)
# --------------------------------------------------------------------------- #
def test_posts_empty_before_sync(client):
    h, cid, aid = _setup_account(client)
    body = client.get(f"{ACCOUNTS}/{aid}/posts", headers=h).json()
    assert body["total"] == 0
    assert body["items"] == []


def test_posts_paginated(client):
    h, cid, aid = _setup_account(client)
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    body = client.get(
        f"{ACCOUNTS}/{aid}/posts", headers=h, params={"page": 1, "page_size": 5}
    ).json()
    assert body["total"] == 12
    assert body["pages"] == 3
    assert len(body["items"]) == 5


def test_posts_filter_media_type(client):
    h, cid, aid = _setup_account(client)
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    body = client.get(
        f"{ACCOUNTS}/{aid}/posts",
        headers=h,
        params={"media_type": "video", "page_size": 100},
    ).json()
    assert all(p["media_type"] == "video" for p in body["items"])


def test_posts_sort_by_likes_desc(client):
    h, cid, aid = _setup_account(client)
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    body = client.get(
        f"{ACCOUNTS}/{aid}/posts",
        headers=h,
        params={"sort_by": "likes", "sort_order": "desc", "page_size": 100},
    ).json()
    likes = [p["likes"] for p in body["items"]]
    assert likes == sorted(likes, reverse=True)


# --------------------------------------------------------------------------- #
# Real-provider strict handling through the /sync endpoint (Module: providers)
# --------------------------------------------------------------------------- #
class _FailingSource(SocialDataSource):
    """A real vendor source that always fails (simulates an outage)."""

    name = "failing"

    def supports(self, platform):
        return True

    def fetch_profile(self, platform, username):
        raise ProviderUnavailableError()

    def fetch_posts(self, platform, username, limit):
        raise ProviderUnavailableError()


def test_sync_real_failure_surfaces_503(client, monkeypatch):
    # In real mode a vendor outage surfaces as 503 — never mock/fake data.
    h, cid, aid = _setup_account(client)
    monkeypatch.setattr(settings, "USE_MOCK_PROVIDER", False)
    monkeypatch.setattr(registry, "_build_source", lambda: _FailingSource())

    r = client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "provider_unavailable"


def test_sync_missing_credentials_returns_config_error(client, monkeypatch):
    # Missing credentials -> a clear configuration error, not fake follower counts.
    h, cid, aid = _setup_account(client)
    monkeypatch.setattr(settings, "USE_MOCK_PROVIDER", False)
    monkeypatch.setattr(registry, "_build_source", lambda: None)

    r = client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "provider_not_configured"


# --------------------------------------------------------------------------- #
# Auto-sync seam (stale-account query)
# --------------------------------------------------------------------------- #
def test_list_accounts_needing_sync(client, db_session):
    h, cid, aid = _setup_account(client)
    service = SyncService(
        SqlAlchemySocialAccountRepository(db_session),
        SqlAlchemyPostRepository(db_session),
        CompetitorService(SqlAlchemyCompetitorRepository(db_session)),
    )
    # Never synced -> should be listed regardless of cutoff.
    before = service.list_accounts_needing_sync(older_than_hours=24)
    assert aid in [a.id for a in before]

    # After a sync, it is fresh -> excluded from the 24h-stale list.
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    after = service.list_accounts_needing_sync(older_than_hours=24)
    assert aid not in [a.id for a in after]
