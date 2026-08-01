"""Tests for the competitor benchmarking endpoints (Module 8).

Reuses stored Module 6/7 data (mock providers); performs no AI at benchmark time.
"""

BM = "/api/v1/benchmark"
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


def _competitor(client, h, name, website):
    return client.post(
        "/api/v1/competitors",
        headers=h,
        json={"company_name": name, "website": website, "industry": "Apparel"},
    ).json()["id"]


def _account(client, h, cid, platform, user, url):
    aid = client.post(
        ACCOUNTS,
        headers=h,
        json={
            "competitor_id": cid,
            "platform": platform,
            "username": user,
            "profile_url": url,
        },
    ).json()["id"]
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    return aid


def _setup(client, email="bm@example.com"):
    """Two competitors, each with a synced + fully-analyzed account."""
    h = _auth(client, email)
    ca = _competitor(client, h, "Nike", "https://nike-bm.com")
    _account(client, h, ca, "instagram", "nike", "https://instagram.com/nike")
    cb = _competitor(client, h, "Adidas", "https://adidas-bm.com")
    _account(client, h, cb, "tiktok", "adidas", "https://tiktok.com/@adidas")
    for cid in (ca, cb):
        client.post(f"/api/v1/analysis/run-all/{cid}", headers=h)
    return h, ca, cb


# --------------------------------------------------------------------------- #
# Overview
# --------------------------------------------------------------------------- #
def test_overview(client):
    h, ca, cb = _setup(client)
    body = client.get(f"{BM}/overview", headers=h).json()
    assert body["total_competitors"] == 2
    assert body["total_posts"] == 24
    assert body["top_competitor"] in {"Nike", "Adidas"}
    assert body["most_active_platform"] in {"instagram", "tiktok"}
    assert len(body["platform_distribution"]) == 2
    assert isinstance(body["top_keywords"], list)


# --------------------------------------------------------------------------- #
# Rankings
# --------------------------------------------------------------------------- #
def test_competitors_ranked_by_engagement(client):
    h, ca, cb = _setup(client)
    items = client.get(f"{BM}/competitors", headers=h).json()
    assert len(items) == 2
    assert [b["rank"] for b in items] == [1, 2]
    # Rank order follows avg_engagement (descending).
    assert items[0]["avg_engagement"] >= items[1]["avg_engagement"]
    assert "top_keywords" in items[0]


def test_rankings_by_metric(client):
    h, ca, cb = _setup(client)
    items = client.get(
        f"{BM}/rankings", headers=h, params={"by": "avg_likes"}
    ).json()
    likes = [b["avg_likes"] for b in items]
    assert likes == sorted(likes, reverse=True)
    assert [b["rank"] for b in items] == [1, 2]


# --------------------------------------------------------------------------- #
# Single competitor
# --------------------------------------------------------------------------- #
def test_single_competitor(client):
    h, ca, cb = _setup(client)
    body = client.get(f"{BM}/competitor/{ca}", headers=h).json()
    assert body["competitor_id"] == ca
    assert body["competitor_name"] == "Nike"
    assert body["total_posts"] == 12


def test_single_competitor_not_owned_404(client):
    h, ca, cb = _setup(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert client.get(f"{BM}/competitor/{ca}", headers=other).status_code == 404


# --------------------------------------------------------------------------- #
# Trends
# --------------------------------------------------------------------------- #
def test_trends(client):
    h, ca, cb = _setup(client)
    points = client.get(f"{BM}/trends", headers=h).json()
    assert len(points) >= 1
    assert all("period" in p and "posts" in p for p in points)
    assert sum(p["posts"] for p in points) == 24


# --------------------------------------------------------------------------- #
# Filters
# --------------------------------------------------------------------------- #
def test_filter_platform(client):
    h, ca, cb = _setup(client)
    items = client.get(
        f"{BM}/competitors", headers=h, params={"platform": "tiktok"}
    ).json()
    assert len(items) == 1
    assert items[0]["competitor_name"] == "Adidas"


def test_filter_competitor_ids(client):
    h, ca, cb = _setup(client)
    items = client.get(
        f"{BM}/competitors", headers=h, params={"competitor_ids": [ca]}
    ).json()
    assert len(items) == 1
    assert items[0]["competitor_id"] == ca


def test_filter_sentiment(client):
    h, ca, cb = _setup(client)
    items = client.get(
        f"{BM}/competitors", headers=h, params={"sentiment": "positive"}
    ).json()
    # With a sentiment filter every counted post is analyzed and positive.
    assert all(b["total_posts"] == b["analyzed_posts"] for b in items)


def test_filter_date_range_future_empty(client):
    h, ca, cb = _setup(client)
    items = client.get(
        f"{BM}/competitors", headers=h, params={"date_from": "2100-01-01T00:00:00"}
    ).json()
    assert items == []


# --------------------------------------------------------------------------- #
# Auth / ownership
# --------------------------------------------------------------------------- #
def test_requires_auth(client):
    assert client.get(f"{BM}/overview").status_code == 401
    assert client.get(f"{BM}/competitors").status_code == 401
    assert client.get(f"{BM}/rankings").status_code == 401
    assert client.get(f"{BM}/trends").status_code == 401


def test_ownership_isolation(client):
    _setup(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert client.get(f"{BM}/competitors", headers=other).json() == []
    assert client.get(f"{BM}/overview", headers=other).json()["total_posts"] == 0
