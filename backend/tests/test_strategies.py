"""Tests for the Stop/Start/Continue strategy endpoints (Module 11).

Strategies reuse stored benchmark (Module 8) + recommendation (Module 9) + hook
(Module 10) data via the deterministic mock provider — one strategy per category
(9 total), upserted in place per (competitor, category). No new data or AI.
"""

STRAT = "/api/v1/strategies"
RECS = "/api/v1/recommendations"
HOOKS = "/api/v1/hooks"
ACCOUNTS = "/api/v1/social-accounts"
PW = "Str0ngPass1"

CATEGORIES = {
    "content",
    "engagement",
    "hashtags",
    "keywords",
    "posting_frequency",
    "timing",
    "cta",
    "content_mix",
    "audience",
}
TYPES = {"stop", "start", "continue"}


# --------------------------------------------------------------------------- #
# Seeding helpers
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


def _setup(client, email="strat@example.com"):
    """Two competitors, each with a synced + fully-analyzed account."""
    h = _auth(client, email)
    ca = _competitor(client, h, "Nike", "https://nike-strat.com")
    _account(client, h, ca, "instagram", "nike", "https://instagram.com/nike")
    cb = _competitor(client, h, "Adidas", "https://adidas-strat.com")
    _account(client, h, cb, "tiktok", "adidas", "https://tiktok.com/@adidas")
    for cid in (ca, cb):
        client.post(f"/api/v1/analysis/run-all/{cid}", headers=h)
    return h, ca, cb


def _generated(client, email="strat@example.com"):
    """Seed two analyzed competitors and generate all strategies (18)."""
    h, ca, cb = _setup(client, email=email)
    client.post(f"{STRAT}/generate-all", headers=h)
    return h, ca, cb


def _first_strategy_id(client, h, competitor_id):
    return client.post(f"{STRAT}/generate/{competitor_id}", headers=h).json()[
        0
    ]["id"]


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #
def test_generate_returns_one_per_category(client):
    h, ca, _cb = _setup(client)

    resp = client.post(f"{STRAT}/generate/{ca}", headers=h)
    assert resp.status_code == 200
    body = resp.json()

    assert len(body) == 9
    assert {s["category"] for s in body} == CATEGORIES
    for s in body:
        assert s["competitor_id"] == ca
        assert s["competitor_name"] == "Nike"
        assert s["status"] == "new"
        assert s["strategy_type"] in TYPES
        assert 0.5 <= s["confidence_score"] <= 0.95
        assert s["title"] and s["description"] and s["reason"]


def test_generate_upserts_in_place_on_rerun(client):
    h, ca, _cb = _setup(client)
    first = client.post(f"{STRAT}/generate/{ca}", headers=h).json()
    second = client.post(f"{STRAT}/generate/{ca}", headers=h).json()
    assert {s["id"] for s in first} == {s["id"] for s in second}
    assert len(second) == 9
    page = client.get(STRAT, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 9


def test_generate_unknown_competitor_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.post(f"{STRAT}/generate/999999", headers=h).status_code == 404


def test_generate_all_covers_every_competitor(client):
    h, _ca, _cb = _setup(client)
    body = client.post(f"{STRAT}/generate-all", headers=h).json()
    assert body["competitors"] == 2
    assert body["generated"] == 18  # 9 categories x 2 competitors


def test_generate_all_is_idempotent(client):
    h, _ca, _cb = _setup(client)
    client.post(f"{STRAT}/generate-all", headers=h)
    client.post(f"{STRAT}/generate-all", headers=h)
    page = client.get(STRAT, headers=h, params={"page_size": 100}).json()
    assert page["total"] == 18


def test_generate_links_recommendation_and_hook_sources(client):
    h, ca, _cb = _setup(client)
    client.post(f"{RECS}/run-all", headers=h)  # sources must exist first
    client.post(f"{HOOKS}/generate-all", headers=h)

    strategies = client.post(f"{STRAT}/generate/{ca}", headers=h).json()

    assert any(s["recommendation_id"] is not None for s in strategies)
    assert any(s["hook_id"] is not None for s in strategies)


# --------------------------------------------------------------------------- #
# Listing / filtering / search / sort / pagination
# --------------------------------------------------------------------------- #
def test_list_defaults(client):
    h, _ca, _cb = _generated(client)
    page = client.get(STRAT, headers=h).json()
    assert page["page"] == 1
    assert page["page_size"] == 20
    assert page["total"] == 18
    assert len(page["items"]) == 18


def test_list_filter_by_competitor(client):
    h, ca, _cb = _generated(client)
    page = client.get(
        STRAT, headers=h, params={"competitor_id": ca, "page_size": 100}
    ).json()
    assert page["total"] == 9
    assert all(s["competitor_id"] == ca for s in page["items"])


def test_list_filter_by_category(client):
    h, _ca, _cb = _generated(client)
    page = client.get(
        STRAT, headers=h, params={"category": "engagement", "page_size": 100}
    ).json()
    assert page["total"] == 2  # one per competitor
    assert all(s["category"] == "engagement" for s in page["items"])


def test_list_filter_by_type_is_consistent(client):
    h, _ca, _cb = _generated(client)
    counts = {}
    for t in ("stop", "start", "continue"):
        page = client.get(
            STRAT, headers=h, params={"strategy_type": t, "page_size": 100}
        ).json()
        assert all(s["strategy_type"] == t for s in page["items"])
        counts[t] = page["total"]
    assert sum(counts.values()) == 18  # every strategy has exactly one type


def test_list_filter_by_status(client):
    h, _ca, _cb = _generated(client)
    fresh = client.get(
        STRAT, headers=h, params={"status": "new", "page_size": 100}
    ).json()
    assert fresh["total"] == 18
    done = client.get(STRAT, headers=h, params={"status": "approved"}).json()
    assert done["total"] == 0


def test_list_search_filters_by_text(client):
    h, _ca, _cb = _generated(client)
    page = client.get(
        STRAT, headers=h, params={"search": "peers", "page_size": 100}
    ).json()
    assert 0 < page["total"] < 18
    for s in page["items"]:
        haystack = f"{s['title']} {s['description']} {s['reason']}".lower()
        assert "peers" in haystack


def test_list_sort_by_confidence(client):
    h, _ca, _cb = _generated(client)
    desc = client.get(
        STRAT,
        headers=h,
        params={"sort_by": "confidence_score", "order": "desc", "page_size": 100},
    ).json()["items"]
    scores = [s["confidence_score"] for s in desc]
    assert scores == sorted(scores, reverse=True)


def test_list_pagination(client):
    h, _ca, _cb = _generated(client)
    first = client.get(STRAT, headers=h, params={"page": 1, "page_size": 5}).json()
    assert first["total"] == 18
    assert first["pages"] == 4
    assert len(first["items"]) == 5


def test_list_sort_makes_pagination_deterministic(client):
    h, _ca, _cb = _generated(client)
    seen = []
    for pg in (1, 2, 3, 4):
        page = client.get(
            STRAT,
            headers=h,
            params={
                "sort_by": "category",
                "order": "asc",
                "page": pg,
                "page_size": 5,
            },
        ).json()
        seen.extend(s["id"] for s in page["items"])
    assert len(seen) == 18
    assert len(set(seen)) == 18


def test_list_rejects_invalid_sort_by(client):
    h, _ca, _cb = _generated(client)
    assert (
        client.get(STRAT, headers=h, params={"sort_by": "nope"}).status_code
        == 422
    )


def test_list_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)
    h2 = _auth(client, "strat-intruder@example.com")
    page = client.get(STRAT, headers=h2).json()
    assert page["total"] == 0
    assert page["items"] == []


# --------------------------------------------------------------------------- #
# Single-get, status updates, delete, auth isolation
# --------------------------------------------------------------------------- #
def test_get_single_strategy(client):
    h, ca, _cb = _setup(client)
    created = client.post(f"{STRAT}/generate/{ca}", headers=h).json()[0]
    got = client.get(f"{STRAT}/{created['id']}", headers=h).json()
    assert got["id"] == created["id"]
    assert got["category"] == created["category"]
    assert got["status"] == "new"


def test_get_unknown_strategy_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.get(f"{STRAT}/999999", headers=h).status_code == 404


def test_get_other_users_strategy_is_404(client):
    h1, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h1, ca)
    h2 = _auth(client, "strat-intruder2@example.com")
    assert client.get(f"{STRAT}/{sid}", headers=h2).status_code == 404


def test_update_status_changes_and_persists(client):
    h, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h, ca)

    resp = client.patch(
        f"{STRAT}/{sid}/status", headers=h, json={"status": "approved"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert client.get(f"{STRAT}/{sid}", headers=h).json()["status"] == "approved"

    client.patch(
        f"{STRAT}/{sid}/status", headers=h, json={"status": "implemented"}
    )
    assert (
        client.get(f"{STRAT}/{sid}", headers=h).json()["status"]
        == "implemented"
    )


def test_update_status_preserved_on_rerun(client):
    h, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h, ca)
    client.patch(f"{STRAT}/{sid}/status", headers=h, json={"status": "approved"})
    client.post(f"{STRAT}/generate/{ca}", headers=h)  # regenerate
    assert client.get(f"{STRAT}/{sid}", headers=h).json()["status"] == "approved"


def test_update_unknown_strategy_is_404(client):
    h, _ca, _cb = _setup(client)
    resp = client.patch(
        f"{STRAT}/999999/status", headers=h, json={"status": "approved"}
    )
    assert resp.status_code == 404


def test_update_other_users_strategy_is_404(client):
    h1, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h1, ca)
    h2 = _auth(client, "strat-intruder3@example.com")
    resp = client.patch(
        f"{STRAT}/{sid}/status", headers=h2, json={"status": "ignored"}
    )
    assert resp.status_code == 404
    assert client.get(f"{STRAT}/{sid}", headers=h1).json()["status"] == "new"


def test_update_status_rejects_invalid_value(client):
    h, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h, ca)
    resp = client.patch(
        f"{STRAT}/{sid}/status", headers=h, json={"status": "rejected"}
    )
    assert resp.status_code == 422  # not a StrategyStatus member


def test_delete_removes_strategy(client):
    h, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h, ca)
    assert client.delete(f"{STRAT}/{sid}", headers=h).status_code == 204
    assert client.get(f"{STRAT}/{sid}", headers=h).status_code == 404
    page = client.get(STRAT, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 8


def test_delete_other_users_strategy_is_404(client):
    h1, ca, _cb = _setup(client)
    sid = _first_strategy_id(client, h1, ca)
    h2 = _auth(client, "strat-intruder4@example.com")
    assert client.delete(f"{STRAT}/{sid}", headers=h2).status_code == 404
    assert client.get(f"{STRAT}/{sid}", headers=h1).status_code == 200


# --------------------------------------------------------------------------- #
# Stats
# --------------------------------------------------------------------------- #
def test_stats_aggregates_all(client):
    h, _ca, _cb = _generated(client)
    s = client.get(f"{STRAT}/stats", headers=h).json()
    assert s["total"] == 18
    assert s["stop"] + s["start"] + s["continue_"] == 18
    assert s["new"] == 18
    assert 0.5 <= s["avg_confidence"] <= 0.95


def test_stats_reflects_status_changes(client):
    h, ca, _cb = _setup(client)
    ids = [
        s["id"] for s in client.post(f"{STRAT}/generate/{ca}", headers=h).json()
    ]
    client.patch(f"{STRAT}/{ids[0]}/status", headers=h, json={"status": "approved"})
    client.patch(
        f"{STRAT}/{ids[1]}/status", headers=h, json={"status": "implemented"}
    )
    s = client.get(f"{STRAT}/stats", headers=h).json()
    assert s["total"] == 9
    assert s["approved"] == 1
    assert s["implemented"] == 1
    assert s["new"] == 7


def test_stats_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)
    h2 = _auth(client, "strat-stats-intruder@example.com")
    s = client.get(f"{STRAT}/stats", headers=h2).json()
    assert s["total"] == 0
    assert s["avg_confidence"] == 0.0


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
def test_strategy_routes_require_auth(client):
    assert client.post(f"{STRAT}/generate/1").status_code == 401
    assert client.post(f"{STRAT}/generate-all").status_code == 401
    assert client.get(STRAT).status_code == 401
    assert client.get(f"{STRAT}/stats").status_code == 401
    assert client.get(f"{STRAT}/1").status_code == 401
    assert (
        client.patch(f"{STRAT}/1/status", json={"status": "new"}).status_code
        == 401
    )
    assert client.delete(f"{STRAT}/1").status_code == 401
