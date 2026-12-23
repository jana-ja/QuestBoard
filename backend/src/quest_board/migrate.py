"""Bring the database schema to the state this version of the code needs.

Usage: python -m quest_board.migrate (infra/scripts/deploy.sh runs it before the start)
"""

import logging

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import NullPool, create_engine

from quest_board.config import OwnerDatabaseSettings

logger = logging.getLogger(__name__)


def migrate(
    database: OwnerDatabaseSettings, script_location: str = "quest_board:migrations"
) -> None:
    config = Config(attributes={"database": database})
    config.set_main_option("script_location", script_location)

    # After a rollback the database is ahead: it has migrations this older version has
    # never heard of. They are written to fit the previous version, too (expand and
    # contract, see infra/DEPLOYMENT.md), so there is nothing to do.
    if unknown := applied_revisions(database) - known_revisions(config):
        logger.warning(
            "database is newer than this version (%s), schema stays as it is",
            ", ".join(sorted(unknown)),
        )
        return

    command.upgrade(config, "head")
    logger.info("database schema is up to date")


def known_revisions(config: Config) -> set[str]:
    scripts = ScriptDirectory.from_config(config)
    return {script.revision for script in scripts.walk_revisions()}


def applied_revisions(database: OwnerDatabaseSettings) -> set[str]:
    with create_engine(database.url, poolclass=NullPool).connect() as connection:
        return set(MigrationContext.configure(connection).get_current_heads())


if __name__ == "__main__":
    # INFO also shows every migration that Alembic runs.
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    migrate(OwnerDatabaseSettings())  # pyright: ignore[reportCallIssue]
