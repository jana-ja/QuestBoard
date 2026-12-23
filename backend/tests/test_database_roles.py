"""The rights that infra/db/roles.sql gives to the two database users."""

from collections.abc import Callable

import pytest
from sqlalchemy import NullPool, create_engine, text
from sqlalchemy.exc import ProgrammingError

from quest_board.config import DatabaseSettings

from .conftest import Database, Server


def run(user: DatabaseSettings, *statements: str) -> None:
    with create_engine(user.url, poolclass=NullPool).begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def test_api_can_work_with_rows_in_new_tables(separate_database: Database) -> None:
    owner, api = separate_database
    # Created after roles.sql ran, like every table from a migration.
    run(owner, "CREATE TABLE item (id int GENERATED ALWAYS AS IDENTITY, name text)")

    run(
        api,
        "INSERT INTO item (name) VALUES ('a')",
        "SELECT * FROM item",
        "UPDATE item SET name = 'b'",
        "DELETE FROM item",
    )


@pytest.mark.parametrize(
    "statement",
    [
        "CREATE TABLE other (id int)",
        "CREATE TEMPORARY TABLE other (id int)",
        "CREATE SCHEMA other",
        "ALTER TABLE item ADD COLUMN name text",
        "DROP TABLE item",
        "TRUNCATE item",
        "CREATE ROLE other",
        "SET ROLE quest_board_owner",
    ],
)
def test_api_cannot_change_the_schema(
    separate_database: Database, statement: str
) -> None:
    owner, api = separate_database
    run(owner, "CREATE TABLE item (id int)")

    with pytest.raises(ProgrammingError, match=r"permission denied|must be owner"):
        run(api, statement)


def test_nobody_is_superuser(server: Server, separate_database: Database) -> None:
    flags = "rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls OR rolreplication"
    powerful = server.superuser(
        separate_database.owner.db,
        "-c",
        "SELECT rolname FROM pg_roles "
        f"WHERE rolname LIKE 'quest_board_%' AND ({flags})",
    )

    assert powerful == ""


def test_existing_tables_are_taken_over(
    server: Server, new_database: Callable[[], str]
) -> None:
    # Like the server before issue #55: everything belongs to the superuser.
    name = new_database()
    server.superuser(name, "-c", "CREATE TABLE item (id int)")

    server.create_roles(name)
    server.create_roles(name)  # runs again on every start

    owner, api = server.connect_to(name)
    run(api, "INSERT INTO item VALUES (1)")
    run(owner, "ALTER TABLE item ADD COLUMN name text")
