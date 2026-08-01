"""Tests for the top-level collected-posts endpoints (GET /posts, /posts/{id})."""

POSTS = "/api/v1/posts"
ACCOUNTS = "/api/v1/social-accounts"
PW = "Str0ngPass1"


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


def _account(client, headers, competitor_id, platform, url):
    return client.post(
        ACCOUNTS,
        headers=headers,
        json={
            "competitor_id": competitor_id,
            "platform": platform,
            "username": "nike",
            "profile_url": url,
        },
    ).json()["id"]


def _setup_synced(client, email="poster@example.com"):
    """Register a user, connect + sync an Instagram and a TikTok account."""
    h = _auth(client, email)
    cid = _competitor(client, h)
    a1 = _account(client, h, cid, "instagram", "https://instagram.com/nike")
    a2 = _account(client, h, cid, "tiktok", "https://tiktok.com/@nike")
    client.post(f"{ACCOUNTS}/{a1}/sync", headers=h)
    client.post(f"{ACCOUNTS}/{a2}/sync", headers=h)
    return h, cid, a1, a2


def test_list_all_posts(client):
    h, cid, a1, a2 = _setup_synced(client)
    body = client.get(POSTS, headers=h, params={"page_size": 100}).json()
    assert body["total"] == 24  # 12 per account
    sample = body["items"][0]
    # Enriched with platform + competitor context.
    assert sample["platform"] in {"instagram", "tiktok"}
    assert sample["competitor_name"] == "Acme"
    assert "caption" in sample


def test_list_posts_filter_by_platform(client):
    h, cid, a1, a2 = _setup_synced(client)
    body = client.get(
        POSTS, headers=h, params={"platform": "tiktok", "page_size": 100}
    ).json()
    assert body["total"] == 12
    assert all(p["platform"] == "tiktok" for p in body["items"])


def test_list_posts_filter_by_account(client):
    h, cid, a1, a2 = _setup_synced(client)
    body = client.get(
        POSTS, headers=h, params={"social_account_id": a1, "page_size": 100}
    ).json()
    assert body["total"] == 12
    assert all(p["social_account_id"] == a1 for p in body["items"])


def test_list_posts_filter_foreign_competitor_404(client):
    _, cid, a1, a2 = _setup_synced(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    r = client.get(POSTS, headers=other, params={"competitor_id": cid})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "competitor_not_found"


def test_list_posts_requires_auth(client):
    assert client.get(POSTS).status_code == 401


def test_get_post(client):
    h, cid, a1, a2 = _setup_synced(client)
    pid = client.get(POSTS, headers=h).json()["items"][0]["id"]
    r = client.get(f"{POSTS}/{pid}", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == pid
    assert body["platform"] in {"instagram", "tiktok"}


def test_get_post_not_found(client):
    h = _auth(client, "p@example.com")
    r = client.get(f"{POSTS}/999999", headers=h)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "post_not_found"


def test_get_post_ownership(client):
    h, cid, a1, a2 = _setup_synced(client, email="owner@example.com")
    pid = client.get(POSTS, headers=h).json()["items"][0]["id"]
    other = _auth(client, "intruder@example.com")
    r = client.get(f"{POSTS}/{pid}", headers=other)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "post_not_found"


def test_list_posts_ownership_isolation(client):
    _setup_synced(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert client.get(POSTS, headers=other).json()["total"] == 0
