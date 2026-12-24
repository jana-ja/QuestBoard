from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import NullPool, create_engine, select, update
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user, get_now
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.instances import Origin, Status
from quest_board.main import create_app
from quest_board.migrate import migrate

from .conftest import Database
from .test_quest_rules import COOLDOWN, FUN, KINDS, LATER, MAIN, WEEKLY

# A Tuesday, 10:00 in Berlin. The quest WEEKLY appeared the day before.
NOW = datetime(2027, 1, 5, 9, 0, tzinfo=UTC)


@pytest.fixture
def session(database: Database) -> Iterator[Session]:
    engine = create_engine(database.api.url, poolclass=NullPool)
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def new_user(session: Session) -> Callable[[], UserRow]:
    def create() -> UserRow:
        user = UserRow(username=uuid4().hex, time_zone="Europe/Berlin")
        session.add(user)
        session.commit()
        session.refresh(user)
        session.commit()
        return user

    return create


@pytest.fixture
def app(database: Database, new_user: Callable[[], UserRow]) -> FastAPI:
    """The API as a new user sees it, on January 5."""
    user = new_user()
    app = create_app(database.api)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_now] = lambda: NOW
    return app


@pytest.fixture
def api(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


def create(api: TestClient, **details: Any) -> dict[str, Any]:
    response = api.post("/api/quests", json={"name": "Quest"} | details)
    assert response.status_code == 201, response.text
    return response.json()


def instance_of(session: Session, quest: dict[str, Any]) -> QuestInstanceRow | None:
    return session.scalars(
        select(QuestInstanceRow).where(QuestInstanceRow.quest_id == quest["id"])
    ).one_or_none()


# --- Creating -------------------------------------------------------------------------


def test_only_a_name_is_enough(api: TestClient) -> None:
    quest = create(api, name="Call grandma")

    assert quest.pop("id")
    assert quest == {
        "name": "Call grandma",
        "is_main": False,
        "side": {"type": "work"},
        "recurrence": {"type": "once"},
        "binding": {"type": "none"},
        "size": "m",
        "visible_from": None,
        "due_date": None,
    }


@pytest.mark.parametrize("details", KINDS.values(), ids=KINDS.keys())
def test_all_kinds_can_be_created(api: TestClient, details: dict[str, Any]) -> None:
    quest = create(api, **details)

    assert api.get("/api/quests").json() == [quest]


@pytest.mark.parametrize(
    ("details", "code"),
    [
        ({"side": FUN, "binding": LATER}, "quest.from_requires_work"),
        ({"recurrence": COOLDOWN, "binding": LATER}, "quest.from_requires_once"),
        (
            {"side": FUN, "recurrence": COOLDOWN, "binding": MAIN},
            "quest.fun_cooldown_not_binding",
        ),
        ({"due_date": "2027-02-01"}, "quest.due_date_requires_binding"),
        (
            {"recurrence": WEEKLY, "binding": MAIN, "due_date": "2027-02-01"},
            "quest.due_date_requires_once",
        ),
        (
            {"recurrence": COOLDOWN | {"due_within": {"amount": 1, "unit": "days"}}},
            "quest.due_within_requires_always",
        ),
        (
            {"recurrence": WEEKLY | {"lifespan": {"amount": 8, "unit": "days"}}},
            "quest.lifespan_too_long",
        ),
    ],
)
def test_forbidden_combinations_are_refused(
    api: TestClient, details: dict[str, Any], code: str
) -> None:
    response = api.post("/api/quests", json={"name": "Quest"} | details)

    assert response.status_code == 422
    assert [error["type"] for error in response.json()["detail"]] == [code]
    assert api.get("/api/quests").json() == []


def test_other_websites_cannot_create_quests(api: TestClient) -> None:
    # Browsers send a request like this without asking first, and with the password.
    # Only JSON needs a permission (preflight), which the API never gives.
    response = api.post(
        "/api/quests", content='{"name": "x"}', headers={"Content-Type": "text/plain"}
    )

    assert response.status_code == 422


# --- Appearing right away -------------------------------------------------------------


@pytest.mark.parametrize(
    ("details", "due_at"),
    [
        ({"binding": MAIN}, None),
        # Until the end of the logical day: 4:00 in Berlin on the next one.
        (
            {"binding": MAIN, "due_date": "2027-01-07"},
            datetime(2027, 1, 8, 3, 0, tzinfo=UTC),
        ),
        ({"binding": MAIN, "visible_from": "2027-01-05"}, None),
        ({"binding": {"type": "from", "date": "2027-01-05"}}, None),
        ({"binding": MAIN, "recurrence": COOLDOWN}, None),
        (
            {
                "binding": MAIN,
                "recurrence": COOLDOWN | {"due_within": {"amount": 2, "unit": "days"}},
            },
            datetime(2027, 1, 8, 3, 0, tzinfo=UTC),
        ),
    ],
)
def test_main_quest_is_in_the_logbook_right_away(
    api: TestClient, session: Session, details: dict[str, Any], due_at: datetime | None
) -> None:
    quest = create(api, **details)

    instance = instance_of(session, quest)
    assert instance is not None
    assert quest["is_main"] is True
    assert (instance.status, instance.origin) == (Status.ACCEPTED, Origin.AUTO_LOGBOOK)
    assert instance.logical_day == date(2027, 1, 5)
    assert instance.shown_from == instance.accepted_at == NOW
    assert (instance.expires_at, instance.due_at) == (None, due_at)


@pytest.mark.parametrize(
    ("binding", "status"), [(MAIN, Status.ACCEPTED), ({"type": "none"}, Status.OFFERED)]
)
def test_quest_with_fixed_schedule_appears_with_its_current_occurrence(
    api: TestClient, session: Session, binding: dict[str, Any], status: Status
) -> None:
    quest = create(api, recurrence=WEEKLY, binding=binding)

    instance = instance_of(session, quest)
    assert instance is not None
    assert instance.status is status
    # Appeared on Monday, gone next Monday, each at 4:00 in Berlin.
    assert instance.logical_day == date(2027, 1, 4)
    assert instance.shown_from == datetime(2027, 1, 4, 3, 0, tzinfo=UTC)
    assert instance.expires_at == datetime(2027, 1, 11, 3, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    "details",
    [
        {},
        {"recurrence": COOLDOWN},
        {"binding": {"type": "from", "date": "2027-01-06"}},
        {"binding": MAIN, "visible_from": "2027-01-06"},
        {"binding": MAIN, "recurrence": WEEKLY | {"anchor": "2027-01-06"}},
        {"binding": MAIN, "recurrence": WEEKLY, "visible_from": "2027-01-06"},
        {
            "binding": MAIN,
            "recurrence": WEEKLY | {"lifespan": {"amount": 1, "unit": "days"}},
        },
    ],
    ids=[
        "pool",
        "pool_cooldown",
        "main_tomorrow",
        "visible_tomorrow",
        "starts_tomorrow",
        "fixed_visible_tomorrow",
        "over_since_today",
    ],
)
def test_other_quests_wait(
    api: TestClient, session: Session, details: dict[str, Any]
) -> None:
    assert instance_of(session, create(api, **details)) is None


# --- Listing --------------------------------------------------------------------------


def test_newest_quest_comes_first(api: TestClient) -> None:
    names = ["first", "second", "third"]
    for name in names:
        create(api, name=name)

    assert [q["name"] for q in api.get("/api/quests").json()] == names[::-1]


def test_list_shows_only_own_active_quests(
    api: TestClient, app: FastAPI, session: Session, new_user: Callable[[], UserRow]
) -> None:
    create(api, name="mine")
    archived = create(api, name="archived")
    session.execute(
        update(QuestRow).where(QuestRow.id == archived["id"]).values(is_active=False)
    )
    session.commit()

    assert [q["name"] for q in api.get("/api/quests").json()] == ["mine"]

    stranger = new_user()
    app.dependency_overrides[get_current_user] = lambda: stranger
    assert api.get("/api/quests").json() == []


def test_side_quest_turns_into_a_main_quest(api: TestClient, app: FastAPI) -> None:
    create(api, binding={"type": "from", "date": "2027-01-06"})
    assert [q["is_main"] for q in api.get("/api/quests").json()] == [False]

    app.dependency_overrides[get_now] = lambda: datetime(2027, 1, 6, 9, 0, tzinfo=UTC)
    assert [q["is_main"] for q in api.get("/api/quests").json()] == [True]


# --- The one user until the login -----------------------------------------------------


def test_works_with_exactly_one_user(separate_database: Database) -> None:
    migrate(separate_database.owner)
    engine = create_engine(separate_database.api.url, poolclass=NullPool)
    not_set_up = {"detail": "user.not_set_up"}

    with TestClient(create_app(separate_database.api)) as client:
        nobody = client.get("/api/quests")
        assert (nobody.status_code, nobody.json()) == (503, not_set_up)

        with Session(engine) as session:
            session.add(UserRow(username="one", time_zone="Europe/Berlin"))
            session.commit()
        create(client)
        assert len(client.get("/api/quests").json()) == 1

        with Session(engine) as session:
            session.add(UserRow(username="two", time_zone="Europe/Berlin"))
            session.commit()
        several = client.get("/api/quests")
        assert (several.status_code, several.json()) == (503, not_set_up)
