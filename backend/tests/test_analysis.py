"""Tests for the AI content-analysis engine (Module 7).

Runs against the deterministic mock provider (default when no OPENAI_API_KEY).
"""

from app.application.interfaces.ai_provider import AnalysisInput
from app.infrastructure.providers.mock_ai_provider import MockAIProvider

ANALYSIS = "/api/v1/analysis"
ACCOUNTS = "/api/v1/social-accounts"
POSTS = "/api/v1/posts"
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


def _setup(client, email="an@example.com"):
    """User + competitor + synced Instagram account. Returns ids + post ids."""
    h = _auth(client, email)
    cid = client.post(
        "/api/v1/competitors",
        headers=h,
        json={"company_name": "Acme", "website": "https://acme.com", "industry": "X"},
    ).json()["id"]
    aid = client.post(
        ACCOUNTS,
        headers=h,
        json={
            "competitor_id": cid,
            "platform": "instagram",
            "username": "nike",
            "profile_url": "https://instagram.com/nike",
        },
    ).json()["id"]
    client.post(f"{ACCOUNTS}/{aid}/sync", headers=h)
    posts = client.get(POSTS, headers=h, params={"page_size": 100}).json()["items"]
    return h, cid, aid, [p["id"] for p in posts]


# --------------------------------------------------------------------------- #
# Single analysis
# --------------------------------------------------------------------------- #
def test_run_single_analysis(client):
    h, cid, aid, pids = _setup(client)
    r = client.post(f"{ANALYSIS}/run/{pids[0]}", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["post_id"] == pids[0]
    assert body["sentiment"] in {"positive", "negative", "neutral", "mixed"}
    assert body["engagement_prediction"] in {"low", "medium", "high"}
    assert 0.0 <= body["confidence_score"] <= 1.0
    assert body["summary"]
    assert body["competitor_name"] == "Acme"
    assert isinstance(body["keywords"], list)


def test_get_analysis(client):
    h, cid, aid, pids = _setup(client)
    client.post(f"{ANALYSIS}/run/{pids[0]}", headers=h)
    r = client.get(f"{ANALYSIS}/{pids[0]}", headers=h)
    assert r.status_code == 200
    assert r.json()["post_id"] == pids[0]


def test_get_analysis_before_run_404(client):
    h, cid, aid, pids = _setup(client)
    r = client.get(f"{ANALYSIS}/{pids[0]}", headers=h)  # owned but not analyzed
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "analysis_not_found"


# --------------------------------------------------------------------------- #
# Duplicate prevention + refresh
# --------------------------------------------------------------------------- #
def test_duplicate_rejected(client):
    h, cid, aid, pids = _setup(client)
    client.post(f"{ANALYSIS}/run/{pids[0]}", headers=h)
    r = client.post(f"{ANALYSIS}/run/{pids[0]}", headers=h)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "analysis_already_exists"


def test_force_refresh_overwrites(client):
    h, cid, aid, pids = _setup(client)
    first = client.post(f"{ANALYSIS}/run/{pids[0]}", headers=h).json()
    again = client.post(
        f"{ANALYSIS}/run/{pids[0]}", headers=h, params={"force": True}
    )
    assert again.status_code == 200
    assert again.json()["id"] == first["id"]  # same row, not a duplicate


# --------------------------------------------------------------------------- #
# Invalid post
# --------------------------------------------------------------------------- #
def test_run_invalid_post_404(client):
    h = _auth(client, "an@example.com")
    r = client.post(f"{ANALYSIS}/run/999999", headers=h)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "post_not_found"


# --------------------------------------------------------------------------- #
# Batch analysis
# --------------------------------------------------------------------------- #
def test_run_all_batch(client):
    h, cid, aid, pids = _setup(client)
    r = client.post(f"{ANALYSIS}/run-all/{cid}", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == len(pids)
    assert body["analyzed"] == len(pids)
    assert body["skipped"] == 0
    # Running again skips everything already analyzed.
    again = client.post(f"{ANALYSIS}/run-all/{cid}", headers=h).json()
    assert again["analyzed"] == 0
    assert again["skipped"] == len(pids)


def test_run_all_invalid_competitor_404(client):
    h = _auth(client, "an@example.com")
    assert client.post(f"{ANALYSIS}/run-all/999999", headers=h).status_code == 404


# --------------------------------------------------------------------------- #
# History
# --------------------------------------------------------------------------- #
def test_history(client):
    h, cid, aid, pids = _setup(client)
    client.post(f"{ANALYSIS}/run-all/{cid}", headers=h)
    body = client.get(ANALYSIS + "/history", headers=h, params={"page_size": 100}).json()
    assert body["total"] == len(pids)
    assert body["items"][0]["competitor_name"] == "Acme"


# --------------------------------------------------------------------------- #
# Authorization
# --------------------------------------------------------------------------- #
def test_requires_auth(client):
    h, cid, aid, pids = _setup(client)
    assert client.post(f"{ANALYSIS}/run/{pids[0]}").status_code == 401
    assert client.get(f"{ANALYSIS}/{pids[0]}").status_code == 401
    assert client.get(ANALYSIS + "/history").status_code == 401


def test_non_owner_cannot_run_get_or_batch(client):
    _, cid, aid, pids = _setup(client, email="owner@example.com")
    other = _auth(client, "intruder@example.com")
    assert (
        client.post(f"{ANALYSIS}/run/{pids[0]}", headers=other).status_code == 404
    )
    assert client.get(f"{ANALYSIS}/{pids[0]}", headers=other).status_code == 404
    assert client.post(f"{ANALYSIS}/run-all/{cid}", headers=other).status_code == 404
    assert client.get(ANALYSIS + "/history", headers=other).json()["total"] == 0


# --------------------------------------------------------------------------- #
# Mock provider (deterministic + valid shape)
# --------------------------------------------------------------------------- #
def test_mock_provider_deterministic_and_valid():
    provider = MockAIProvider()
    payload = AnalysisInput(
        caption="We love our community! #grateful", platform="instagram",
        media_type="image",
    )
    a = provider.analyze(payload)
    b = provider.analyze(payload)
    assert a == b  # deterministic
    assert a.sentiment.value == "positive"
    assert 0.0 <= a.confidence_score <= 1.0
    assert "#grateful" in a.hashtags
    assert isinstance(a.keywords, list)
