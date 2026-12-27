"""The commands for accounts, as in the container."""

import subprocess
import sys
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, time

import pytest
from sqlalchemy import NullPool, create_engine, select
from sqlalchemy.orm import Session

from quest_board import create_user as create_command
from quest_board import set_password as password_command
from quest_board.db.models import LoginSessionRow, UserRow
from quest_board.migrate import migrate
from quest_board.services.passwords import verify_password

from .conftest import Database

type Command = Callable[..., None]
type Type = Callable[..., None]

PASSWORD = "correct horse battery"


@pytest.fixture
def type_in(monkeypatch: pytest.MonkeyPatch) -> Type:
    """What is typed at the password prompts."""

    def answers(*inputs: str) -> None:
        remaining: Iterator[str] = iter(inputs)

        def getpass(prompt: str) -> str:
            return next(remaining)

        monkeypatch.setattr(password_command, "getpass", getpass)

    return answers


@pytest.fixture
def _environment(  # pyright: ignore[reportUnusedFunction]
    separate_database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The settings come from the environment."""
    migrate(separate_database.owner)
    settings = separate_database.api
    monkeypatch.setenv("POSTGRES_HOST", settings.host)
    monkeypatch.setenv("POSTGRES_PORT", str(settings.port))
    monkeypatch.setenv("POSTGRES_DB", settings.db)
    monkeypatch.setenv("POSTGRES_API_PASSWORD", settings.password.get_secret_value())


@pytest.fixture
def create_user(
    _environment: None, type_in: Type, monkeypatch: pytest.MonkeyPatch
) -> Command:
    type_in(*[PASSWORD] * 4)

    def run(*arguments: str) -> None:
        monkeypatch.setattr("sys.argv", ["create_user", *arguments])
        create_command.main()

    return run


@pytest.fixture
def set_password(_environment: None, monkeypatch: pytest.MonkeyPatch) -> Command:
    def run(*arguments: str) -> None:
        monkeypatch.setattr("sys.argv", ["set_password", *arguments])
        password_command.main()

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


def test_several_users_but_no_name_twice(
    create_user: Command, separate_database: Database
) -> None:
    create_user("hero")
    create_user("other")

    for name in ("hero", "HERO"):
        with pytest.raises(SystemExit, match=f"already a user {name}"):
            create_user(name)

    assert len(users(separate_database)) == 2


@pytest.mark.parametrize(
    "arguments",
    [
        ["  "],
        ["x" * 201],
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


# --- Passwords ------------------------------------------------------------------------


def has_password(database: Database, username: str, password: str) -> bool:
    with Session(create_engine(database.api.url, poolclass=NullPool)) as session:
        user = session.scalars(select(UserRow).filter_by(username=username)).one()
        return bool(user.password_hash) and verify_password(
            user.password_hash, password
        )


def test_new_user_gets_the_typed_password(
    create_user: Command,
    separate_database: Database,
    capsys: pytest.CaptureFixture[str],
) -> None:
    create_user("hero")

    assert has_password(separate_database, "hero", PASSWORD)
    assert PASSWORD not in "".join(capsys.readouterr())


def test_new_password_ends_all_sessions_of_this_user(
    create_user: Command,
    set_password: Command,
    type_in: Type,
    separate_database: Database,
) -> None:
    now = datetime.now(UTC)
    create_user("hero")
    create_user("other")
    engine = create_engine(separate_database.api.url, poolclass=NullPool)
    with Session(engine) as session:
        for user in session.scalars(select(UserRow)).all():
            session.add_all(
                LoginSessionRow(
                    user_id=user.id,
                    token_hash=f"{user.username} {number}".encode(),
                    created_at=now,
                    last_used_at=now,
                    expires_at=now,
                )
                for number in range(2)
            )
        session.commit()

    type_in("a new password", "a new password")
    set_password("hero")

    assert has_password(separate_database, "hero", "a new password")
    assert has_password(separate_database, "other", PASSWORD)
    with Session(engine) as session:
        left = session.scalars(select(LoginSessionRow.token_hash)).all()
    assert sorted(left) == [b"other 0", b"other 1"]


def test_set_password_ignores_the_case_of_the_name(
    create_user: Command,
    set_password: Command,
    type_in: Type,
    separate_database: Database,
) -> None:
    create_user("Hero")

    type_in("a new password", "a new password")
    set_password("hero")

    assert has_password(separate_database, "Hero", "a new password")


def test_user_from_before_the_login_gets_a_password(
    set_password: Command, type_in: Type, separate_database: Database
) -> None:
    engine = create_engine(separate_database.api.url, poolclass=NullPool)
    with Session(engine) as session:
        session.add(UserRow(username="hero", time_zone="Europe/Berlin"))
        session.commit()

    type_in(PASSWORD, PASSWORD)
    set_password("hero")

    assert has_password(separate_database, "hero", PASSWORD)


@pytest.mark.parametrize(
    ("inputs", "message"),
    [
        (["short"], "needs 12"),
        (["x" * 1001], "needs 12"),
        ([PASSWORD, "something else"], "not the same"),
    ],
)
def test_refuses_bad_passwords(
    create_user: Command,
    type_in: Type,
    separate_database: Database,
    inputs: list[str],
    message: str,
) -> None:
    type_in(*inputs)

    with pytest.raises(SystemExit, match=message):
        create_user("hero")

    assert users(separate_database) == []


def test_unknown_user_has_no_password(set_password: Command) -> None:
    with pytest.raises(SystemExit, match="no user nobody"):
        set_password("nobody")


def test_never_shows_what_is_typed() -> None:
    # A new session has no terminal, like "docker compose exec -T".
    code = "from quest_board.set_password import ask_password; ask_password()"
    result = subprocess.run(
        [sys.executable, "-c", code],
        input=f"{PASSWORD}\n{PASSWORD}\n",
        check=False,
        capture_output=True,
        text=True,
        start_new_session=True,
    )

    assert result.returncode == 1
    assert "cannot hide the input" in result.stderr
