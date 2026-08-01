"""Pytest fixtures: an isolated test database and an API client.

Each test runs against a dedicated `insightpulse_test` database inside a
transaction that is rolled back afterwards, so tests never share state or touch
development data.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import app.infrastructure.models  # noqa: F401 - register all tables on Base.metadata
from app.core.config import settings
from app.infrastructure.database import get_db
from app.infrastructure.database.base import Base
from app.main import app

# The test suite is a local/development context: enable the deterministic mock
# provider explicitly (production would reject this; the registry only honors it
# outside production). Individual tests monkeypatch this to exercise real mode.
settings.USE_MOCK_PROVIDER = True

_BASE_URL = settings.sqlalchemy_database_uri.rsplit("/", 1)[0]
TEST_DATABASE_URL = f"{_BASE_URL}/insightpulse_test"


@pytest.fixture(scope="session")
def engine():
    """Create the test database + schema once per test session."""
    # CREATE DATABASE cannot run in a transaction, so use an AUTOCOMMIT admin
    # connection to the default maintenance database.
    admin = create_engine(f"{_BASE_URL}/postgres", isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = 'insightpulse_test'")
        ).scalar()
        if not exists:
            conn.execute(text("CREATE DATABASE insightpulse_test"))
    admin.dispose()

    test_engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(engine):
    """A session inside a rolled-back transaction (per-test isolation)."""
    connection = engine.connect()
    transaction = connection.begin()
    TestingSession = sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
        autoflush=False,
    )
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    """A TestClient whose get_db dependency uses the isolated test session."""

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
