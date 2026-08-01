"""Tests for the AI hook generator endpoints (Module 11 / "Module 10" prompt).

Hooks reuse stored benchmark (Module 8) + recommendation (Module 9) data via the
deterministic mock provider — one hook per type (10 total), upserted in place per
(competitor, hook_type). No new data collection or AI at hook time.
"""

HOOKS = "/api/v1/hooks"
RECS = "/api/v1/recommendations"
ACCOUNTS = "/api/v1/social-accounts"
PW = "Str0ngPass1"

HOOK_TYPES = {
    "curiosity",
    "problem",
    "question",
    "story",
    "educational",
    "authority",
    "fomo",
    "emotional",
    "benefit",
    "statistic",
}
TONES = {"professional", "friendly", "bold", "luxury", "playful"}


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


def _setup(client, email="hook@example.com"):
    """Two competitors, each with a synced + fully-analyzed account."""
    h = _auth(client, email)
    ca = _competitor(client, h, "Nike", "https://nike-hook.com")
    _account(client, h, ca, "instagram", "nike", "https://instagram.com/nike")
    cb = _competitor(client, h, "Adidas", "https://adidas-hook.com")
    _account(client, h, cb, "tiktok", "adidas", "https://tiktok.com/@adidas")
    for cid in (ca, cb):
        client.post(f"/api/v1/analysis/run-all/{cid}", headers=h)
    return h, ca, cb


def _generated(client, email="hook@example.com"):
    """Seed two analyzed competitors and generate all hooks (20)."""
    h, ca, cb = _setup(client, email=email)
    client.post(f"{HOOKS}/generate-all", headers=h)
    return h, ca, cb


def _first_hook_id(client, h, competitor_id):
    return client.post(f"{HOOKS}/generate/{competitor_id}", headers=h).json()[0][
        "id"
    ]


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #
def test_generate_returns_one_per_type(client):
    h, ca, _cb = _setup(client)

    resp = client.post(f"{HOOKS}/generate/{ca}", headers=h)
    assert resp.status_code == 200
    body = resp.json()

    assert len(body) == 10
    assert {x["hook_type"] for x in body} == HOOK_TYPES
    for x in body:
        assert x["competitor_id"] == ca
        assert x["competitor_name"] == "Nike"
        assert x["status"] == "new"
        assert x["tone"] in TONES
        assert 0.5 <= x["confidence_score"] <= 0.95
        assert x["title"] and x["hook"] and x["reason"]


def test_generate_upserts_in_place_on_rerun(client):
    h, ca, _cb = _setup(client)

    first = client.post(f"{HOOKS}/generate/{ca}", headers=h).json()
    second = client.post(f"{HOOKS}/generate/{ca}", headers=h).json()

    assert {x["id"] for x in first} == {x["id"] for x in second}
    assert len(second) == 10
    page = client.get(HOOKS, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 10


def test_generate_unknown_competitor_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.post(f"{HOOKS}/generate/999999", headers=h).status_code == 404


def test_generate_all_covers_every_competitor(client):
    h, _ca, _cb = _setup(client)
    body = client.post(f"{HOOKS}/generate-all", headers=h).json()
    assert body["competitors"] == 2
    assert body["generated"] == 20  # 10 types x 2 competitors


def test_generate_all_is_idempotent(client):
    h, _ca, _cb = _setup(client)
    client.post(f"{HOOKS}/generate-all", headers=h)
    client.post(f"{HOOKS}/generate-all", headers=h)
    page = client.get(HOOKS, headers=h, params={"page_size": 100}).json()
    assert page["total"] == 20


def test_generate_links_recommendations(client):
    h, ca, _cb = _setup(client)
    client.post(f"{RECS}/run-all", headers=h)  # recs must exist first

    hooks = client.post(f"{HOOKS}/generate/{ca}", headers=h).json()

    linked = [x for x in hooks if x["recommendation_id"] is not None]
    assert len(linked) >= 1  # problem/benefit hooks cite a recommendation
    assert all(x["hook_type"] in {"problem", "benefit"} for x in linked)


# --------------------------------------------------------------------------- #
# Listing / filtering / search / sort / pagination
# --------------------------------------------------------------------------- #
def test_list_defaults(client):
    h, _ca, _cb = _generated(client)
    page = client.get(HOOKS, headers=h).json()
    assert page["page"] == 1
    assert page["page_size"] == 20
    assert page["total"] == 20
    assert len(page["items"]) == 20


def test_list_filter_by_competitor(client):
    h, ca, _cb = _generated(client)
    page = client.get(
        HOOKS, headers=h, params={"competitor_id": ca, "page_size": 100}
    ).json()
    assert page["total"] == 10
    assert all(x["competitor_id"] == ca for x in page["items"])


def test_list_filter_by_hook_type(client):
    h, _ca, _cb = _generated(client)
    page = client.get(
        HOOKS, headers=h, params={"hook_type": "statistic", "page_size": 100}
    ).json()
    assert page["total"] == 2  # one per competitor
    assert all(x["hook_type"] == "statistic" for x in page["items"])


def test_list_filter_by_tone(client):
    h, _ca, _cb = _generated(client)
    page = client.get(
        HOOKS, headers=h, params={"tone": "luxury", "page_size": 100}
    ).json()
    assert page["total"] == 2  # authority hook -> luxury, one per competitor
    assert all(x["tone"] == "luxury" for x in page["items"])


def test_list_filter_by_status(client):
    h, _ca, _cb = _generated(client)
    fresh = client.get(
        HOOKS, headers=h, params={"status": "new", "page_size": 100}
    ).json()
    assert fresh["total"] == 20
    done = client.get(HOOKS, headers=h, params={"status": "approved"}).json()
    assert done["total"] == 0


def test_list_search_filters_by_text(client):
    h, _ca, _cb = _generated(client)
    page = client.get(
        HOOKS, headers=h, params={"search": "engagements", "page_size": 100}
    ).json()
    assert 0 < page["total"] < 20
    for x in page["items"]:
        haystack = f"{x['title']} {x['hook']} {x['reason']}".lower()
        assert "engagements" in haystack


def test_list_sort_by_confidence(client):
    h, _ca, _cb = _generated(client)
    desc = client.get(
        HOOKS,
        headers=h,
        params={"sort_by": "confidence_score", "order": "desc", "page_size": 100},
    ).json()["items"]
    scores = [x["confidence_score"] for x in desc]
    assert scores == sorted(scores, reverse=True)


def test_list_pagination(client):
    h, _ca, _cb = _generated(client)
    first = client.get(HOOKS, headers=h, params={"page": 1, "page_size": 5}).json()
    assert first["total"] == 20
    assert first["pages"] == 4
    assert len(first["items"]) == 5


def test_list_sort_makes_pagination_deterministic(client):
    h, _ca, _cb = _generated(client)
    seen = []
    for pg in (1, 2, 3, 4):
        page = client.get(
            HOOKS,
            headers=h,
            params={
                "sort_by": "hook_type",
                "order": "asc",
                "page": pg,
                "page_size": 5,
            },
        ).json()
        seen.extend(x["id"] for x in page["items"])
    assert len(seen) == 20
    assert len(set(seen)) == 20


def test_list_rejects_invalid_sort_by(client):
    h, _ca, _cb = _generated(client)
    assert (
        client.get(HOOKS, headers=h, params={"sort_by": "nope"}).status_code
        == 422
    )


def test_list_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)
    h2 = _auth(client, "hook-intruder@example.com")
    page = client.get(HOOKS, headers=h2).json()
    assert page["total"] == 0
    assert page["items"] == []


# --------------------------------------------------------------------------- #
# Single-get, status updates, delete, auth isolation
# --------------------------------------------------------------------------- #
def test_get_single_hook(client):
    h, ca, _cb = _setup(client)
    created = client.post(f"{HOOKS}/generate/{ca}", headers=h).json()[0]
    got = client.get(f"{HOOKS}/{created['id']}", headers=h).json()
    assert got["id"] == created["id"]
    assert got["hook_type"] == created["hook_type"]
    assert got["status"] == "new"


def test_get_unknown_hook_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.get(f"{HOOKS}/999999", headers=h).status_code == 404


def test_get_other_users_hook_is_404(client):
    h1, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h1, ca)
    h2 = _auth(client, "hook-intruder2@example.com")
    assert client.get(f"{HOOKS}/{hid}", headers=h2).status_code == 404


def test_update_status_changes_and_persists(client):
    h, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h, ca)

    resp = client.patch(
        f"{HOOKS}/{hid}/status", headers=h, json={"status": "approved"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert client.get(f"{HOOKS}/{hid}", headers=h).json()["status"] == "approved"

    client.patch(f"{HOOKS}/{hid}/status", headers=h, json={"status": "copied"})
    assert client.get(f"{HOOKS}/{hid}", headers=h).json()["status"] == "copied"


def test_update_status_preserved_on_rerun(client):
    h, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h, ca)
    client.patch(f"{HOOKS}/{hid}/status", headers=h, json={"status": "approved"})
    client.post(f"{HOOKS}/generate/{ca}", headers=h)  # regenerate
    assert client.get(f"{HOOKS}/{hid}", headers=h).json()["status"] == "approved"


def test_update_unknown_hook_is_404(client):
    h, _ca, _cb = _setup(client)
    resp = client.patch(
        f"{HOOKS}/999999/status", headers=h, json={"status": "approved"}
    )
    assert resp.status_code == 404


def test_update_other_users_hook_is_404(client):
    h1, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h1, ca)
    h2 = _auth(client, "hook-intruder3@example.com")
    resp = client.patch(
        f"{HOOKS}/{hid}/status", headers=h2, json={"status": "rejected"}
    )
    assert resp.status_code == 404
    assert client.get(f"{HOOKS}/{hid}", headers=h1).json()["status"] == "new"


def test_update_status_rejects_invalid_value(client):
    h, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h, ca)
    resp = client.patch(
        f"{HOOKS}/{hid}/status", headers=h, json={"status": "deleted"}
    )
    assert resp.status_code == 422


def test_delete_removes_hook(client):
    h, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h, ca)

    assert client.delete(f"{HOOKS}/{hid}", headers=h).status_code == 204
    assert client.get(f"{HOOKS}/{hid}", headers=h).status_code == 404
    page = client.get(HOOKS, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 9


def test_delete_other_users_hook_is_404(client):
    h1, ca, _cb = _setup(client)
    hid = _first_hook_id(client, h1, ca)
    h2 = _auth(client, "hook-intruder4@example.com")
    assert client.delete(f"{HOOKS}/{hid}", headers=h2).status_code == 404
    assert client.get(f"{HOOKS}/{hid}", headers=h1).status_code == 200


# --------------------------------------------------------------------------- #
# Stats
# --------------------------------------------------------------------------- #
def test_stats_aggregates_all(client):
    h, _ca, _cb = _generated(client)
    s = client.get(f"{HOOKS}/stats", headers=h).json()
    assert s["total"] == 20
    assert s["new"] == 20
    assert s["copied"] == 0
    assert s["generated_today"] == 20
    assert isinstance(s["high_confidence"], int)
    assert 0.5 <= s["avg_confidence"] <= 0.95


def test_stats_reflects_status_changes(client):
    h, ca, _cb = _setup(client)
    ids = [x["id"] for x in client.post(f"{HOOKS}/generate/{ca}", headers=h).json()]
    client.patch(f"{HOOKS}/{ids[0]}/status", headers=h, json={"status": "copied"})
    client.patch(
        f"{HOOKS}/{ids[1]}/status", headers=h, json={"status": "approved"}
    )
    s = client.get(f"{HOOKS}/stats", headers=h).json()
    assert s["total"] == 10
    assert s["copied"] == 1
    assert s["approved"] == 1
    assert s["new"] == 8


def test_stats_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)
    h2 = _auth(client, "hook-stats-intruder@example.com")
    s = client.get(f"{HOOKS}/stats", headers=h2).json()
    assert s["total"] == 0
    assert s["avg_confidence"] == 0.0


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
def test_hook_routes_require_auth(client):
    assert client.post(f"{HOOKS}/generate/1").status_code == 401
    assert client.post(f"{HOOKS}/generate-all").status_code == 401
    assert client.get(HOOKS).status_code == 401
    assert client.get(f"{HOOKS}/stats").status_code == 401
    assert client.get(f"{HOOKS}/1").status_code == 401
    assert (
        client.patch(f"{HOOKS}/1/status", json={"status": "new"}).status_code
        == 401
    )
    assert client.delete(f"{HOOKS}/1").status_code == 401
