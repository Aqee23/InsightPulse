"""Tests for the competitor management endpoints."""

from sqlalchemy import text

COMPETITORS = "/api/v1/competitors"
SEARCH = f"{COMPETITORS}/search"
INDUSTRIES = f"{COMPETITORS}/industries"
PW = "Str0ngPass1"


def _register(client, email, full_name="Test User"):
    return client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": PW},
    )


def _token(client, email):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": PW}
    ).json()["access_token"]


def _auth(client, email):
    _register(client, email)
    return {"Authorization": f"Bearer {_token(client, email)}"}


def _create(client, headers, **overrides):
    body = {
        "company_name": "Acme",
        "website": "https://acme.com",
        "industry": "SaaS",
        **overrides,
    }
    return client.post(COMPETITORS, headers=headers, json=body)


def _list(client, headers, **params):
    return client.get(COMPETITORS, headers=headers, params=params).json()


# --------------------------------------------------------------------------- #
# Create + validation
# --------------------------------------------------------------------------- #
def test_create_competitor(client):
    h = _auth(client, "a@example.com")
    r = _create(client, h, notes="watch pricing")
    assert r.status_code == 201
    body = r.json()
    assert body["company_name"] == "Acme"
    assert body["status"] == "active"
    assert body["notes"] == "watch pricing"


def test_create_requires_auth(client):
    r = client.post(
        COMPETITORS,
        json={"company_name": "A", "website": "https://a.com", "industry": "SaaS"},
    )
    assert r.status_code == 401


def test_create_duplicate_rejected(client):
    h = _auth(client, "a@example.com")
    _create(client, h)
    r = _create(client, h, company_name="Dup")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "duplicate_competitor"


def test_create_invalid_website_rejected(client):
    h = _auth(client, "a@example.com")
    assert _create(client, h, website="not-a-url").status_code == 422


def test_create_missing_company_name_rejected(client):
    h = _auth(client, "a@example.com")
    r = client.post(
        COMPETITORS, headers=h, json={"website": "https://a.com", "industry": "SaaS"}
    )
    assert r.status_code == 422


def test_create_missing_industry_rejected(client):
    h = _auth(client, "a@example.com")
    r = client.post(
        COMPETITORS, headers=h, json={"company_name": "A", "website": "https://a.com"}
    )
    assert r.status_code == 422


# --------------------------------------------------------------------------- #
# List (paginated, owner-scoped) + search / filters / sort / industries
# --------------------------------------------------------------------------- #
def test_list_returns_only_own(client):
    ha = _auth(client, "a@example.com")
    hb = _auth(client, "b@example.com")
    _create(client, ha, website="https://a-only.com")
    assert _list(client, ha)["total"] == 1
    assert _list(client, hb)["total"] == 0


def test_list_is_paginated(client):
    h = _auth(client, "a@example.com")
    for i in range(3):
        _create(client, h, company_name=f"Co{i}", website=f"https://co{i}.com")
    page1 = _list(client, h, page=1, page_size=2)
    assert page1["total"] == 3
    assert page1["pages"] == 2
    assert len(page1["items"]) == 2
    assert len(_list(client, h, page=2, page_size=2)["items"]) == 1


def test_search_by_name(client):
    h = _auth(client, "a@example.com")
    _create(client, h, company_name="Acme", website="https://acme.com")
    _create(client, h, company_name="Globex", website="https://globex.com")
    r = client.get(SEARCH, headers=h, params={"q": "acme"}).json()
    assert r["total"] == 1
    assert r["items"][0]["company_name"] == "Acme"


def test_filter_by_industry(client):
    h = _auth(client, "a@example.com")
    _create(client, h, website="https://a.com", industry="SaaS")
    _create(client, h, website="https://b.com", industry="Fintech")
    assert _list(client, h, industry="Fintech")["total"] == 1


def test_filter_by_status(client):
    h = _auth(client, "a@example.com")
    cid = _create(client, h).json()["id"]
    _create(client, h, website="https://b.com")
    client.patch(f"{COMPETITORS}/{cid}/status", headers=h, json={"status": "inactive"})
    assert _list(client, h, status="inactive")["total"] == 1
    assert _list(client, h, status="active")["total"] == 1


def test_sort_by_name(client):
    h = _auth(client, "a@example.com")
    _create(client, h, company_name="Zebra", website="https://z.com")
    _create(client, h, company_name="Alpha", website="https://a.com")
    items = _list(client, h, sort_by="company_name", sort_order="asc")["items"]
    assert [c["company_name"] for c in items] == ["Alpha", "Zebra"]


def test_industries_endpoint(client):
    h = _auth(client, "a@example.com")
    _create(client, h, website="https://a.com", industry="SaaS")
    _create(client, h, website="https://b.com", industry="Fintech")
    assert client.get(INDUSTRIES, headers=h).json() == ["Fintech", "SaaS"]


# --------------------------------------------------------------------------- #
# Get / Update / Delete / Status + cross-user isolation (404)
# --------------------------------------------------------------------------- #
def test_get_competitor(client):
    h = _auth(client, "a@example.com")
    cid = _create(client, h).json()["id"]
    r = client.get(f"{COMPETITORS}/{cid}", headers=h)
    assert r.status_code == 200 and r.json()["id"] == cid


def test_get_other_users_competitor_is_404(client):
    ha = _auth(client, "a@example.com")
    hb = _auth(client, "b@example.com")
    cid = _create(client, ha).json()["id"]
    assert client.get(f"{COMPETITORS}/{cid}", headers=hb).status_code == 404


def test_update_competitor(client):
    h = _auth(client, "a@example.com")
    cid = _create(client, h).json()["id"]
    r = client.put(
        f"{COMPETITORS}/{cid}",
        headers=h,
        json={"company_name": "Acme Corp", "industry": "Fintech", "notes": "n"},
    )
    assert r.status_code == 200
    assert r.json()["company_name"] == "Acme Corp"
    assert r.json()["notes"] == "n"


def test_update_other_users_competitor_is_404(client):
    ha = _auth(client, "a@example.com")
    hb = _auth(client, "b@example.com")
    cid = _create(client, ha).json()["id"]
    r = client.put(f"{COMPETITORS}/{cid}", headers=hb, json={"company_name": "X"})
    assert r.status_code == 404


def test_delete_competitor(client):
    h = _auth(client, "a@example.com")
    cid = _create(client, h).json()["id"]
    assert client.delete(f"{COMPETITORS}/{cid}", headers=h).status_code == 204
    assert _list(client, h)["total"] == 0


def test_delete_other_users_competitor_is_404(client):
    ha = _auth(client, "a@example.com")
    hb = _auth(client, "b@example.com")
    cid = _create(client, ha).json()["id"]
    assert client.delete(f"{COMPETITORS}/{cid}", headers=hb).status_code == 404


def test_patch_status(client):
    h = _auth(client, "a@example.com")
    cid = _create(client, h).json()["id"]
    r = client.patch(
        f"{COMPETITORS}/{cid}/status", headers=h, json={"status": "inactive"}
    )
    assert r.status_code == 200
    assert r.json()["status"] == "inactive"
    assert r.json()["is_active"] is False


def test_patch_status_other_user_is_404(client):
    ha = _auth(client, "a@example.com")
    hb = _auth(client, "b@example.com")
    cid = _create(client, ha).json()["id"]
    r = client.patch(
        f"{COMPETITORS}/{cid}/status", headers=hb, json={"status": "inactive"}
    )
    assert r.status_code == 404


# --------------------------------------------------------------------------- #
# Admin
# --------------------------------------------------------------------------- #
def test_admin_sees_all_competitors(client, db_session):
    ha = _auth(client, "a@example.com")
    _create(client, ha)
    admin_id = _register(client, "admin@example.com").json()["id"]
    db_session.execute(
        text("UPDATE users SET role = 'admin' WHERE id = :id"), {"id": admin_id}
    )
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {_token(client, 'admin@example.com')}"}
    assert client.get(COMPETITORS, headers=admin_h).json()["total"] >= 1
