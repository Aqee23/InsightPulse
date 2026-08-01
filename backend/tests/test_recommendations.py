"""Tests for the AI recommendation endpoints (Module 9).

Recommendations sit at the top of the pipeline: they reuse stored Module 6/7/8
data via the deterministic mock provider, which emits exactly one draft per
category (9 total) and upserts them in place per (competitor, category). No AI
or network happens at recommendation time.

Step 1 covers the generation endpoints (`/run/{id}` and `/run-all`) plus the
shared seeding scaffolding that later steps reuse.
"""

RECS = "/api/v1/recommendations"
ACCOUNTS = "/api/v1/social-accounts"
PW = "Str0ngPass1"

# The 9 categories the mock provider always emits (one recommendation each).
CATEGORIES = {
    "content_strategy",
    "posting_frequency",
    "hashtags",
    "keywords",
    "cta",
    "best_posting_time",
    "engagement",
    "content_mix",
    "sentiment",
}


# --------------------------------------------------------------------------- #
# Seeding helpers (mirror test_benchmark.py conventions)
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


def _setup(client, email="rec@example.com"):
    """Two competitors, each with a synced + fully-analyzed account."""
    h = _auth(client, email)
    ca = _competitor(client, h, "Nike", "https://nike-rec.com")
    _account(client, h, ca, "instagram", "nike", "https://instagram.com/nike")
    cb = _competitor(client, h, "Adidas", "https://adidas-rec.com")
    _account(client, h, cb, "tiktok", "adidas", "https://tiktok.com/@adidas")
    for cid in (ca, cb):
        client.post(f"/api/v1/analysis/run-all/{cid}", headers=h)
    return h, ca, cb


# --------------------------------------------------------------------------- #
# Generation: run for one competitor
# --------------------------------------------------------------------------- #
def test_run_for_competitor_returns_one_per_category(client):
    h, ca, _cb = _setup(client)

    resp = client.post(f"{RECS}/run/{ca}", headers=h)
    assert resp.status_code == 200
    body = resp.json()

    # Exactly one recommendation per category — the provider's contract.
    assert len(body) == 9
    assert {r["category"] for r in body} == CATEGORIES

    for r in body:
        assert r["competitor_id"] == ca
        assert r["competitor_name"] == "Nike"
        assert r["status"] == "new"  # freshly generated
        assert r["priority"] in {"low", "medium", "high"}
        assert 0.6 <= r["confidence_score"] <= 0.95
        assert r["title"] and r["description"] and r["reason"]


def test_run_records_provider(client):
    h, ca, _cb = _setup(client)

    body = client.post(f"{RECS}/run/{ca}", headers=h).json()

    # No OPENAI_API_KEY in tests -> the deterministic mock engine is used,
    # and each stored row records which engine produced it.
    assert all(r["provider"] == "mock" for r in body)


def test_run_upserts_in_place_on_rerun(client):
    h, ca, _cb = _setup(client)

    first = client.post(f"{RECS}/run/{ca}", headers=h).json()
    second = client.post(f"{RECS}/run/{ca}", headers=h).json()

    # Re-running updates the same 9 rows in place — same ids, no duplicates.
    assert {r["id"] for r in first} == {r["id"] for r in second}
    assert len(second) == 9

    # The stored total for this competitor is still exactly 9.
    page = client.get(RECS, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 9


def test_run_unknown_competitor_is_404(client):
    h, _ca, _cb = _setup(client)
    resp = client.post(f"{RECS}/run/999999", headers=h)
    assert resp.status_code == 404


# --------------------------------------------------------------------------- #
# Generation: run for all competitors
# --------------------------------------------------------------------------- #
def test_run_all_generates_for_every_competitor(client):
    h, _ca, _cb = _setup(client)

    body = client.post(f"{RECS}/run-all", headers=h).json()

    assert body["competitors"] == 2
    assert body["generated"] == 18  # 9 categories x 2 competitors


def test_run_all_is_idempotent(client):
    h, _ca, _cb = _setup(client)

    client.post(f"{RECS}/run-all", headers=h)
    client.post(f"{RECS}/run-all", headers=h)

    page = client.get(RECS, headers=h, params={"page_size": 100}).json()
    assert page["total"] == 18  # still 18, not 36


# --------------------------------------------------------------------------- #
# Listing / filtering / pagination (Step 2)
# --------------------------------------------------------------------------- #
def _generated(client, email="rec@example.com"):
    """Seed two analyzed competitors and generate all recommendations (18)."""
    h, ca, cb = _setup(client, email=email)
    client.post(f"{RECS}/run-all", headers=h)
    return h, ca, cb


def test_list_defaults(client):
    h, _ca, _cb = _generated(client)

    page = client.get(RECS, headers=h).json()

    assert page["page"] == 1
    assert page["page_size"] == 20  # endpoint default
    assert page["total"] == 18
    assert len(page["items"]) == 18  # all fit under the default page size


def test_list_filter_by_competitor(client):
    h, ca, _cb = _generated(client)

    page = client.get(
        RECS, headers=h, params={"competitor_id": ca, "page_size": 100}
    ).json()

    assert page["total"] == 9  # one competitor's full category set
    assert all(r["competitor_id"] == ca for r in page["items"])
    assert {r["category"] for r in page["items"]} == CATEGORIES


def test_list_filter_by_category(client):
    h, _ca, _cb = _generated(client)

    page = client.get(
        RECS,
        headers=h,
        params={"category": "content_strategy", "page_size": 100},
    ).json()

    assert page["total"] == 2  # one per competitor
    assert all(r["category"] == "content_strategy" for r in page["items"])


def test_list_filter_by_status(client):
    h, _ca, _cb = _generated(client)

    fresh = client.get(
        RECS, headers=h, params={"status": "new", "page_size": 100}
    ).json()
    assert fresh["total"] == 18  # everything is 'new' right after generation

    done = client.get(RECS, headers=h, params={"status": "implemented"}).json()
    assert done["total"] == 0
    assert done["items"] == []


def test_list_filter_by_priority_is_consistent(client):
    h, _ca, _cb = _generated(client)

    counts = {}
    for prio in ("low", "medium", "high"):
        page = client.get(
            RECS, headers=h, params={"priority": prio, "page_size": 100}
        ).json()
        assert all(r["priority"] == prio for r in page["items"])
        counts[prio] = page["total"]

    # Every recommendation has exactly one priority — the buckets partition 18.
    assert sum(counts.values()) == 18


def test_list_combined_filters(client):
    h, ca, _cb = _generated(client)

    page = client.get(
        RECS, headers=h, params={"competitor_id": ca, "category": "engagement"}
    ).json()

    assert page["total"] == 1  # exactly one (competitor, category) row
    assert page["items"][0]["competitor_id"] == ca
    assert page["items"][0]["category"] == "engagement"


def test_list_orders_high_priority_first(client):
    h, _ca, _cb = _generated(client)

    items = client.get(RECS, headers=h, params={"page_size": 100}).json()["items"]

    # Ordering is high -> medium -> low; within a single query the buckets are
    # deterministic even though updated_at ties inside the bucket.
    rank = {"high": 0, "medium": 1, "low": 2}
    seq = [rank[r["priority"]] for r in items]
    assert seq == sorted(seq)


def test_list_pagination(client):
    h, _ca, _cb = _generated(client)

    first = client.get(RECS, headers=h, params={"page": 1, "page_size": 5}).json()
    assert first["total"] == 18
    assert first["page"] == 1
    assert first["page_size"] == 5
    assert first["pages"] == 4  # ceil(18 / 5)
    assert len(first["items"]) == 5

    last = client.get(RECS, headers=h, params={"page": 4, "page_size": 5}).json()
    assert len(last["items"]) == 3  # remainder on the final page
    # We assert page-size math, not cross-page id-disjointness: all rows share
    # one updated_at inside the test's single transaction, so ties in the
    # (priority, updated_at) sort make offset ordering unstable across queries.


def test_list_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)  # user 1's 18 recommendations

    h2 = _auth(client, "other-rec@example.com")
    page = client.get(RECS, headers=h2).json()

    assert page["total"] == 0  # user 2 sees none of user 1's data
    assert page["items"] == []


# --------------------------------------------------------------------------- #
# Single-get, status updates, and auth isolation (Step 3)
# --------------------------------------------------------------------------- #
def _first_rec_id(client, h, competitor_id):
    """Generate recommendations and return the id of the first one."""
    return client.post(f"{RECS}/run/{competitor_id}", headers=h).json()[0]["id"]


def test_get_single_recommendation(client):
    h, ca, _cb = _setup(client)
    created = client.post(f"{RECS}/run/{ca}", headers=h).json()[0]

    got = client.get(f"{RECS}/{created['id']}", headers=h).json()

    assert got["id"] == created["id"]
    assert got["competitor_id"] == ca
    assert got["competitor_name"] == "Nike"
    assert got["category"] == created["category"]
    assert got["status"] == "new"


def test_get_unknown_recommendation_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.get(f"{RECS}/999999", headers=h).status_code == 404


def test_get_other_users_recommendation_is_404(client):
    h1, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h1, ca)

    h2 = _auth(client, "intruder-rec@example.com")
    # 404 (not 403): existence is never leaked across tenants.
    assert client.get(f"{RECS}/{rid}", headers=h2).status_code == 404


def test_update_status_changes_and_persists(client):
    h, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h, ca)

    resp = client.patch(
        f"{RECS}/{rid}/status", headers=h, json={"status": "in_progress"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"

    # Persisted, and can transition again.
    assert client.get(f"{RECS}/{rid}", headers=h).json()["status"] == "in_progress"
    client.patch(f"{RECS}/{rid}/status", headers=h, json={"status": "implemented"})
    assert client.get(f"{RECS}/{rid}", headers=h).json()["status"] == "implemented"


def test_update_status_is_preserved_on_rerun(client):
    h, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h, ca)

    # User curates the recommendation...
    client.patch(f"{RECS}/{rid}/status", headers=h, json={"status": "in_progress"})
    # ...and a later regeneration refreshes content but must keep that status.
    client.post(f"{RECS}/run/{ca}", headers=h)

    assert client.get(f"{RECS}/{rid}", headers=h).json()["status"] == "in_progress"


def test_update_unknown_recommendation_is_404(client):
    h, _ca, _cb = _setup(client)
    resp = client.patch(
        f"{RECS}/999999/status", headers=h, json={"status": "in_progress"}
    )
    assert resp.status_code == 404


def test_update_other_users_recommendation_is_404(client):
    h1, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h1, ca)

    h2 = _auth(client, "intruder2-rec@example.com")
    resp = client.patch(
        f"{RECS}/{rid}/status", headers=h2, json={"status": "implemented"}
    )
    assert resp.status_code == 404
    # The owner's recommendation is untouched.
    assert client.get(f"{RECS}/{rid}", headers=h1).json()["status"] == "new"


def test_update_status_rejects_invalid_value(client):
    h, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h, ca)

    resp = client.patch(
        f"{RECS}/{rid}/status", headers=h, json={"status": "done"}
    )
    assert resp.status_code == 422  # not a RecommendationStatus member


def test_recommendation_routes_require_auth(client):
    assert client.post(f"{RECS}/run/1").status_code == 401
    assert client.post(f"{RECS}/run-all").status_code == 401
    assert client.get(RECS).status_code == 401
    assert client.get(f"{RECS}/1").status_code == 401
    assert (
        client.patch(f"{RECS}/1/status", json={"status": "new"}).status_code
        == 401
    )
    assert client.delete(f"{RECS}/1").status_code == 401


# --------------------------------------------------------------------------- #
# Delete (extension)
# --------------------------------------------------------------------------- #
def test_delete_removes_recommendation(client):
    h, ca, _cb = _setup(client)
    rid = client.post(f"{RECS}/run/{ca}", headers=h).json()[0]["id"]

    resp = client.delete(f"{RECS}/{rid}", headers=h)
    assert resp.status_code == 204

    # Gone: single-get 404s and the stored total drops from 9 to 8.
    assert client.get(f"{RECS}/{rid}", headers=h).status_code == 404
    page = client.get(RECS, headers=h, params={"competitor_id": ca}).json()
    assert page["total"] == 8


def test_delete_unknown_is_404(client):
    h, _ca, _cb = _setup(client)
    assert client.delete(f"{RECS}/999999", headers=h).status_code == 404


def test_delete_other_users_recommendation_is_404(client):
    h1, ca, _cb = _setup(client)
    rid = _first_rec_id(client, h1, ca)

    h2 = _auth(client, "intruder3-rec@example.com")
    assert client.delete(f"{RECS}/{rid}", headers=h2).status_code == 404
    # The owner's recommendation is untouched.
    assert client.get(f"{RECS}/{rid}", headers=h1).status_code == 200


# --------------------------------------------------------------------------- #
# Search + sort (extension)
# --------------------------------------------------------------------------- #
def test_list_search_filters_by_text(client):
    h, _ca, _cb = _generated(client)

    page = client.get(
        RECS, headers=h, params={"search": "engagement", "page_size": 100}
    ).json()

    # Some rows mention engagement (content/engagement categories), others
    # (e.g. posting frequency) do not — so it's a strict, non-empty subset.
    assert 0 < page["total"] < 18
    for r in page["items"]:
        haystack = f"{r['title']} {r['description']} {r['reason']}".lower()
        assert "engagement" in haystack


def test_list_search_no_match_is_empty(client):
    h, _ca, _cb = _generated(client)

    page = client.get(
        RECS, headers=h, params={"search": "zznomatchzz"}
    ).json()

    assert page["total"] == 0
    assert page["items"] == []


def test_list_sort_by_priority(client):
    h, _ca, _cb = _generated(client)
    rank = {"high": 0, "medium": 1, "low": 2}

    desc = client.get(
        RECS,
        headers=h,
        params={"sort_by": "priority", "order": "desc", "page_size": 100},
    ).json()["items"]
    assert [rank[r["priority"]] for r in desc] == sorted(
        rank[r["priority"]] for r in desc
    )  # high first

    asc = client.get(
        RECS,
        headers=h,
        params={"sort_by": "priority", "order": "asc", "page_size": 100},
    ).json()["items"]
    assert [rank[r["priority"]] for r in asc] == sorted(
        (rank[r["priority"]] for r in asc), reverse=True
    )  # low first


def test_list_sort_by_category(client):
    h, _ca, _cb = _generated(client)

    asc = client.get(
        RECS,
        headers=h,
        params={"sort_by": "category", "order": "asc", "page_size": 100},
    ).json()["items"]
    cats = [r["category"] for r in asc]
    assert cats == sorted(cats)

    desc = client.get(
        RECS,
        headers=h,
        params={"sort_by": "category", "order": "desc", "page_size": 100},
    ).json()["items"]
    cats_desc = [r["category"] for r in desc]
    assert cats_desc == sorted(cats_desc, reverse=True)


def test_list_sort_makes_pagination_deterministic(client):
    h, _ca, _cb = _generated(client)

    seen = []
    for pg in (1, 2, 3, 4):
        page = client.get(
            RECS,
            headers=h,
            params={
                "sort_by": "category",
                "order": "asc",
                "page": pg,
                "page_size": 5,
            },
        ).json()
        seen.extend(r["id"] for r in page["items"])

    # The id tiebreaker guarantees every row appears exactly once across pages.
    assert len(seen) == 18
    assert len(set(seen)) == 18


def test_list_rejects_invalid_sort_by(client):
    h, _ca, _cb = _generated(client)
    assert (
        client.get(RECS, headers=h, params={"sort_by": "nope"}).status_code
        == 422
    )


# --------------------------------------------------------------------------- #
# Stats / KPIs (extension)
# --------------------------------------------------------------------------- #
def test_stats_aggregates_all(client):
    h, _ca, _cb = _generated(client)

    s = client.get(f"{RECS}/stats", headers=h).json()

    assert s["total"] == 18
    assert s["high"] + s["medium"] + s["low"] == 18
    assert s["new"] == 18  # everything is fresh
    assert s["in_progress"] == 0
    assert s["implemented"] == 0
    assert s["ignored"] == 0
    assert 0.6 <= s["avg_confidence"] <= 0.95


def test_stats_reflects_status_changes(client):
    h, ca, _cb = _setup(client)
    ids = [r["id"] for r in client.post(f"{RECS}/run/{ca}", headers=h).json()]

    client.patch(
        f"{RECS}/{ids[0]}/status", headers=h, json={"status": "in_progress"}
    )
    client.patch(
        f"{RECS}/{ids[1]}/status", headers=h, json={"status": "implemented"}
    )

    s = client.get(f"{RECS}/stats", headers=h).json()
    assert s["total"] == 9
    assert s["in_progress"] == 1
    assert s["implemented"] == 1
    assert s["new"] == 7


def test_stats_respects_filters(client):
    h, ca, _cb = _generated(client)  # 18 across two competitors

    s = client.get(f"{RECS}/stats", headers=h, params={"competitor_id": ca}).json()

    assert s["total"] == 9  # only the one competitor's set


def test_stats_is_owner_scoped(client):
    _h1, _ca, _cb = _generated(client)

    h2 = _auth(client, "stats-intruder@example.com")
    s = client.get(f"{RECS}/stats", headers=h2).json()

    assert s["total"] == 0
    assert s["avg_confidence"] == 0.0


def test_stats_requires_auth(client):
    assert client.get(f"{RECS}/stats").status_code == 401
