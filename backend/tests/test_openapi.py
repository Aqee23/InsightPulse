"""Route-registration and OpenAPI schema guards.

These tests are a tripwire for the "route silently missing from the running app"
failure mode: if a feature router stops being mounted (or the schema fails to
generate), the interactive docs and the frontend break with an opaque error.
Asserting the schema builds and every feature prefix is present catches that in
CI instead of in production.
"""

from app.core.config import settings

OPENAPI = "/openapi.json"
V1 = settings.API_V1_PREFIX  # "/api/v1"

# Every feature router that must be mounted, by its path prefix.
EXPECTED_PREFIXES = [
    f"{V1}/auth",
    f"{V1}/competitors",
    f"{V1}/social-accounts",
    f"{V1}/posts",
    f"{V1}/analysis",
    f"{V1}/benchmark",
    f"{V1}/recommendations",
    f"{V1}/dashboard",
    f"{V1}/hooks",
    f"{V1}/strategies",
    "/health",
]


def test_openapi_schema_generates(client):
    r = client.get(OPENAPI)
    assert r.status_code == 200
    schema = r.json()
    assert "openapi" in schema
    assert "paths" in schema and schema["paths"]
    assert schema["info"]["title"] == settings.PROJECT_NAME


def test_all_feature_routers_registered(client):
    paths = client.get(OPENAPI).json()["paths"]
    for prefix in EXPECTED_PREFIXES:
        assert any(p == prefix or p.startswith(prefix) for p in paths), (
            f"No route registered under {prefix!r} — router not mounted?"
        )


def test_docs_available_in_non_production(client):
    # Swagger UI + ReDoc are enabled outside production (the test env is
    # development). Production gating is a separate concern (Step 4).
    assert not settings.is_production
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
