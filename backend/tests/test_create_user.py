from collections.abc import Callable
from datetime import time

import pytest
from sqlalchemy import NullPool, create_engine, select
from sqlalchemy.orm import Session

from quest_board.create_user import main
from quest_board.db.models import UserRow
from quest_board.migrate import migrate

from .conftest import Database

type Command = Callable[..., None]


@pytest.fixture
def create_user(
    separate_database: Database, monkeypatch: pytest.MonkeyPatch
) -> Command:
    """The command as in the container: the settings come from the environment."""
    migrate(separate_database.owner)
    settings = separate_database.api
    monkeypatch.setenv("POSTGRES_HOST", settings.host)
    monkeypatch.setenv("POSTGRES_PORT", str(settings.port))
    monkeypatch.setenv("POSTGRES_DB", settings.db)
    monkeypatch.setenv("POSTGRES_API_PASSWORD", settings.password.get_secret_value())

    def run(*arguments: str) -> None:
        monkeypatch.setattr("sys.argv", ["create_user", *arguments])
        main()

    return run


def users(database: Database) -> list[tuple[str, str, time]]:
    with Session(create_engine(database.api.url, poolclass=NullPool)) as session:
        rows = session.scalars(select(UserRow))
        return [(u.username, u.time_zone, u.day_start) for u in rows]


def test_defaults(create_user: Command, separate_database: Database) -> None:
    create_user("hero")

    assert users(separate_database) == [("hero", "Europe/Berlin", time(4, 0))]


def test_own_time_zone_and_day_start(
    create_user: Command, separate_database: Database
) -> None:
    create_user("hero", "--time-zone", "Asia/Tokyo", "--day-start", "05:30")

    assert users(separate_database) == [("hero", "Asia/Tokyo", time(5, 30))]


def test_refuses_a_second_user(
    create_user: Command, separate_database: Database
) -> None:
    create_user("hero")

    with pytest.raises(SystemExit, match="already a user"):
        create_user("other")

    assert len(users(separate_database)) == 1


@pytest.mark.parametrize(
    "arguments",
    [
        ["  "],
        ["hero", "--time-zone", "Berlin"],
        ["hero", "--day-start", "25:00"],
        ["hero", "--day-start", "4"],
    ],
)
def test_refuses_nonsense(
    create_user: Command, separate_database: Database, arguments: list[str]
) -> None:
    with pytest.raises(SystemExit):
        create_user(*arguments)

    assert users(separate_database) == []
