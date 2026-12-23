import shutil
from collections.abc import Callable
from importlib.resources import as_file, files
from pathlib import Path

import pytest
from sqlalchemy import NullPool, create_engine, inspect, text
from sqlalchemy.exc import ProgrammingError

from quest_board.config import DatabaseSettings
from quest_board.migrate import applied_revisions, migrate

from .conftest import Database

type AddMigration = Callable[[str, str | None, str], None]


@pytest.fixture
def scripts(tmp_path: Path) -> Path:
    """The real Alembic environment, but without the real migrations."""
    with as_file(files("quest_board.migrations")) as source:
        shutil.copy(source / "env.py", tmp_path)
    (tmp_path / "versions").mkdir()
    return tmp_path


@pytest.fixture
def add_migration(scripts: Path) -> AddMigration:
    def add(revision: str, previous: str | None, sql: str) -> None:
        (scripts / "versions" / f"{revision}.py").write_text(
            "from alembic import op\n"
            f"revision = {revision!r}\n"
            f"down_revision = {previous!r}\n"
            f"def upgrade(): op.execute({sql!r})\n"
        )

    return add


def table_names(database: DatabaseSettings) -> set[str]:
    engine = create_engine(database.url, poolclass=NullPool)
    return set(inspect(engine).get_table_names())


def test_applies_only_pending_migrations(
    separate_database: Database, scripts: Path, add_migration: AddMigration
) -> None:
    add_migration("one", None, "CREATE TABLE first (id int)")
    migrate(separate_database.owner, str(scripts))
    add_migration("two", "one", "CREATE TABLE second (id int)")
    migrate(separate_database.owner, str(scripts))

    assert {"first", "second"} <= table_names(separate_database.owner)
    assert applied_revisions(separate_database.owner) == {"two"}


def test_failing_migration_changes_nothing(
    separate_database: Database, scripts: Path, add_migration: AddMigration
) -> None:
    add_migration("good", None, "CREATE TABLE first (id int)")
    add_migration("bad", "good", "ALTER TABLE missing ADD COLUMN x int")

    with pytest.raises(ProgrammingError, match="missing"):
        migrate(separate_database.owner, str(scripts))

    # The good migration before it is rolled back, too.
    assert table_names(separate_database.owner) == set()
    assert applied_revisions(separate_database.owner) == set()


def test_leaves_a_newer_database_alone(
    separate_database: Database, scripts: Path, add_migration: AddMigration
) -> None:
    add_migration("old", None, "CREATE TABLE first (id int)")
    add_migration("new", "old", "CREATE TABLE second (id int)")
    migrate(separate_database.owner, str(scripts))
    (scripts / "versions" / "new.py").unlink()  # like the image after a rollback

    migrate(separate_database.owner, str(scripts))

    assert {"first", "second"} <= table_names(separate_database.owner)
    assert applied_revisions(separate_database.owner) == {"new"}


def test_migrations_do_not_wait_long_for_locks(
    separate_database: Database, scripts: Path, add_migration: AddMigration
) -> None:
    add_migration(
        "one", None, "CREATE TABLE seen AS SELECT current_setting('lock_timeout') AS x"
    )

    migrate(separate_database.owner, str(scripts))

    with create_engine(separate_database.owner.url, poolclass=NullPool).connect() as c:
        assert c.scalar(text("SELECT x FROM seen")) == "10s"
