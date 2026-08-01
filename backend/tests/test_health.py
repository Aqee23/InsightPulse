"""Tests for the operational /health endpoint.

The healthcheck is consumed by infrastructure (Docker, load balancers, k8s
probes), so both branches of its contract are pinned here: 200 when the database
is reachable, 503 when it is not. The database boundary
(`check_database_connection`) is monkeypatched so both branches run
deterministically without depending on whether a particular database is up.
"""

from app.core.config import settings

HEALTH = "/health"


def test_health_ok_when_database_reachable(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.health.check_database_connection", lambda: True
    )
    r = client.get(HEALTH)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["environment"] == settings.ENVIRONMENT


def test_health_degraded_when_database_unreachable(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.health.check_database_connection", lambda: False
    )
    r = client.get(HEALTH)
    assert r.status_code == 503  # Service Unavailable — probes should mark unhealthy
    body = r.json()
    assert body["status"] == "degraded"
    assert body["database"] == "disconnected"


def test_health_is_public(client, monkeypatch):
    # Infra must be able to probe liveness without credentials.
    monkeypatch.setattr(
        "app.api.health.check_database_connection", lambda: True
    )
    r = client.get(HEALTH)  # no Authorization header
    assert r.status_code != 401
