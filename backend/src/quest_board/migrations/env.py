"""Alembic runs this file for every command that needs the database."""

from alembic import context
from sqlalchemy import NullPool, create_engine

from quest_board.config import OwnerDatabaseSettings
from quest_board.db.models import Base  # not from base.py: this loads the tables

# Tests pass their own settings, on the command line they come from the environment.
settings: OwnerDatabaseSettings = (
    context.config.attributes.get("database") or OwnerDatabaseSettings()  # pyright: ignore[reportCallIssue]
)

# psycopg works sync and async: migrations need no event loop.
# lock_timeout: the running version may be using a table that a migration wants to
# change. Give up after 10 s instead of blocking every request that queues up behind.
# NullPool closes the connection right away, even if a migration fails.
engine = create_engine(
    settings.url,
    connect_args={"options": "-c lock_timeout=10s"},
    poolclass=NullPool,
)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    # One transaction for all pending migrations: if one fails, none is applied.
    with context.begin_transaction():
        context.run_migrations()
