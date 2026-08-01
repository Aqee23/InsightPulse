"""Database engine, session factory, and the FastAPI session dependency."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

# The Engine manages a pool of connections to PostgreSQL. Creating it does NOT
# open a connection (that happens lazily on first use), so importing this module
# is safe even when the database is down.
#
# pool_pre_ping tests a pooled connection with a lightweight ping before handing
# it out, transparently replacing stale ones (e.g. after the DB restarts).
#
# connect_timeout (a libpq parameter passed through by psycopg) caps how long a
# new connection attempt waits. Without it, an unreachable database makes calls
# like the /health check HANG indefinitely instead of failing fast.
engine = create_engine(
    settings.sqlalchemy_database_uri,
    pool_pre_ping=True,
    pool_timeout=5,  # max seconds to wait for a connection from the pool
    connect_args={"connect_timeout": 5},  # max seconds to establish a new connection
    echo=False,  # set True to log every SQL statement (debugging only; noisy)
)

# SessionLocal is a factory: calling SessionLocal() creates a new Session,
# which represents a single "unit of work" (a set of operations committed
# together). expire_on_commit=False keeps loaded objects usable after commit.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session and always closes it.

    Usage::

        @router.get("/items")
        def list_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Return True if a trivial query against the database succeeds.

    Used by the /health endpoint (F7) to report database connectivity.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - report any connectivity failure
        log.warning("Database connection check failed: %s", exc)
        return False
