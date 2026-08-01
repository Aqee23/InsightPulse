"""Alembic migration environment for InsightPulse.

The database URL is injected from application settings (single source of truth),
and ``target_metadata`` is ``Base.metadata`` so that
``alembic revision --autogenerate`` can diff the ORM models against the live DB.
"""

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Application settings + ORM metadata.
from app.core.config import settings
from app.infrastructure.database import Base

# Import all model modules so their tables register on Base.metadata.
# Currently a no-op; the User model registers here in Module 3, Step 2.
import app.infrastructure.models  # noqa: F401

# Alembic Config object, which provides access to values in alembic.ini.
config = context.config

# Inject the database URL from settings, overriding the (blank) ini placeholder.
config.set_main_option("sqlalchemy.url", settings.sqlalchemy_database_uri)

# Configure Python logging from the ini file, if present.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata used by --autogenerate to detect schema changes.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emit SQL without a DB connection)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (against a live DB connection)."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
