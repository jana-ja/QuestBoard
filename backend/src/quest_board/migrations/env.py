"""Alembic runs this file for every command that needs the database."""

from alembic import context
from sqlalchemy import create_engine

from quest_board.config import DatabaseSettings
from quest_board.db.base import Base

# Tests pass their own settings, on the command line they come from the environment.
settings: DatabaseSettings = (
    context.config.attributes.get("database") or DatabaseSettings()  # pyright: ignore[reportCallIssue]
)

# psycopg works sync and async: migrations need no event loop.
engine = create_engine(settings.url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
