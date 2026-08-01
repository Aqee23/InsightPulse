"""Tests for the executive dashboard endpoint (Module 10).

The dashboard only aggregates existing Module 5-9 data (mock providers); it
performs no collection or AI of its own.
"""

DASH = "/api/v1/dashboard"
RECS = "/api/v1/recommendations"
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


def _setup(client, email="dash@example.com"):
    """Two competitors, each with a synced + fully-analyzed account."""
    h = _auth(client, email)
    ca = _competitor(client, h, "Nike", "https://nike-dash.com")
    _account(client, h, ca, "instagram", "nike", "https://instagram.com/nike")
    cb = _competitor(client, h, "Adidas", "https://adidas-dash.com")
    _account(client, h, cb, "tiktok", "adidas", "https://tiktok.com/@adidas")
    for cid in (ca, cb):
        client.post(f"/api/v1/analysis/run-all/{cid}", headers=h)
    return h, ca, cb


def test_dashboard_aggregates_existing_data(client):
    h, _ca, _cb = _setup(client)

    body = client.get(DASH, headers=h).json()

    assert body["total_competitors"] == 2
    assert body["active_accounts"] == 2
    assert body["total_posts"] == 24
    assert body["analyzed_posts"] == 24
    assert body["recommendations"] == 0  # none generated yet
    assert body["high_priority_recommendations"] == 0
    assert body["average_engagement"] > 0
    assert 0.0 <= body["average_sentiment"] <= 100.0
    assert body["last_sync"] is not None  # accounts were synced
    assert body["system_health"] == "Healthy"


def test_dashboard_recommendation_counts_match_stats(client):
    h, _ca, _cb = _setup(client)
    client.post(f"{RECS}/run-all", headers=h)

    stats = client.get(f"{RECS}/stats", headers=h).json()
    body = client.get(DASH, headers=h).json()

    # The dashboard reuses the same recommendation stats — numbers must agree.
    assert body["recommendations"] == stats["total"] == 18
    assert body["high_priority_recommendations"] == stats["high"]


def test_dashboard_empty_for_new_user(client):
    h = _auth(client, "empty-dash@example.com")

    body = client.get(DASH, headers=h).json()

    assert body["total_competitors"] == 0
    assert body["active_accounts"] == 0
    assert body["total_posts"] == 0
    assert body["analyzed_posts"] == 0
    assert body["recommendations"] == 0
    assert body["average_sentiment"] == 0.0
    assert body["average_engagement"] == 0.0
    assert body["high_priority_recommendations"] == 0
    assert body["hooks_generated"] == 0
    assert body["stop_actions"] == 0
    assert body["start_actions"] == 0
    assert body["continue_actions"] == 0
    assert body["average_ai_confidence"] == 0.0
    assert body["last_sync"] is None
    assert body["system_health"] == "Setup"


def test_dashboard_includes_hook_and_strategy_kpis(client):
    h, _ca, _cb = _setup(client)
    client.post("/api/v1/hooks/generate-all", headers=h)
    client.post("/api/v1/strategies/generate-all", headers=h)

    body = client.get(DASH, headers=h).json()

    # 2 competitors: 10 hooks each = 20; 9 strategies each = 18.
    assert body["hooks_generated"] == 20
    assert (
        body["stop_actions"] + body["start_actions"] + body["continue_actions"]
        == 18
    )
    assert 0.0 <= body["average_ai_confidence"] <= 1.0
    # Analyses ran during setup, so confidence should be a real (non-zero) value.
    assert body["average_ai_confidence"] > 0.0


def test_dashboard_respects_competitor_filter(client):
    h, ca, _cb = _setup(client)

    body = client.get(DASH, headers=h, params={"competitor_ids": ca}).json()

    # Post metrics narrow to the one competitor (12 of 24 posts).
    assert body["total_posts"] == 12
    assert body["analyzed_posts"] == 12


def test_dashboard_requires_auth(client):
    assert client.get(DASH).status_code == 401
