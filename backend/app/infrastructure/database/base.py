"""SQLAlchemy declarative base.

Every ORM model inherits from ``Base``. ``Base.metadata`` is the schema catalog
that Alembic inspects to autogenerate migrations, so all model modules must be
imported before Alembic runs (wired up in the migration environment, F6).
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base class for all ORM models (SQLAlchemy 2.0 style)."""
