"""The board from the outside: what is on it, and that it stays the same all day."""

from collections.abc import Callable
from datetime import datetime, timedelta
from random import Random
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user, get_random
from quest_board.db.models import UserRow
from quest_board.domain.instances import Status

from .conftest import NOW
from .test_editing_api import all_of, complete, days, delete, edit
from .test_logbook_api import THREE_DAYS, accept, act, logbook, open_id
from .test_quest_rules import FUN, MAIN, WEEKLY
from .test_quests_api import create

Travel = Callable[[datetime], None]

DAY = timedelta(days=1)


@pytest.fixture(autouse=True)
def _chance(app: FastAPI) -> None:  # pyright: ignore[reportUnusedFunction]
    random = Random(1)
    app.dependency_overrides[get_random] = lambda: random


def board(api: TestClient) -> dict[str, list[dict[str, Any]]]:
    response = api.get("/api/board")
    assert response.status_code == 200, response.text
    return response.json()


def on_board(api: TestClient) -> dict[str, list[str]]:
    return {
        part: sorted(entry["name"] for entry in entries)
        for part, entries in board(api).items()
    }


# --- What is on it --------------------------------------------------------------------


def test_fixed_quests_are_on_one_side_and_the_pool_on_the_other(
    api: TestClient, travel: Travel
) -> None:
    fixed = create(api, name="Bathroom", recurrence=WEEKLY)
    tax = create(api, name="Tax", binding={"type": "from", "date": "2027-02-01"})
    create(api, name="Rent", recurrence=WEEKLY, binding=MAIN)

    travel(NOW + DAY)

    content = board(api)
    [bathroom], [pool] = content["fixed"], content["pool"]
    assert bathroom.pop("instance_id")
    assert pool.pop("instance_id")
    assert bathroom == {
        "quest_id": fixed["id"],
        "name": "Bathroom",
        "side": {"type": "work"},
        "size": "m",
        "recurrence": fixed["recurrence"],
        "main_from": None,
        "available_until": "2027-01-10",
        "times_passed": None,
    }
    assert pool == {
        "quest_id": tax["id"],
        "name": "Tax",
        "side": {"type": "work"},
        "size": "m",
        "recurrence": {"type": "once"},
        "main_from": "2027-02-01",
        "available_until": None,
        "times_passed": None,
    }


def test_all_fixed_quests_are_shown(api: TestClient) -> None:
    for number in range(12):
        create(api, name=str(number), recurrence=WEEKLY)

    assert len(board(api)["fixed"]) == 12


def test_only_available_side_quests_are_drawn(api: TestClient, travel: Travel) -> None:
    create(api, name="pool")
    create(api, name="later", visible_from="2027-02-01")
    create(api, name="main", binding=MAIN)
    create(
        api, name="between two occurrences", recurrence=WEEKLY | {"lifespan": days(1)}
    )
    accept(api, create(api, name="accepted"))
    complete(api, accept(api, create(api, name="done")))
    complete(api, accept(api, create(api, name="cooldown", recurrence=THREE_DAYS)))
    delete(api, create(api, name="deleted"))

    travel(NOW + DAY)
    assert on_board(api) == {"fixed": [], "pool": ["pool"]}

    travel(NOW + 3 * DAY)
    assert on_board(api)["pool"] == ["cooldown", "pool"]


# --- Once a day -----------------------------------------------------------------------


def test_board_stays_the_same_all_day(api: TestClient, travel: Travel) -> None:
    for number in range(30):
        create(api, name=f"{number}", side=FUN if number % 2 else {"type": "work"})
    travel(NOW + DAY)
    first = board(api)

    travel(NOW + DAY + timedelta(hours=15))
    assert board(api) == first
    assert len(first["pool"]) == 7
    # New quests and accepted ones change nothing about the others.
    create(api, name="new")
    taken, *others = first["pool"]
    act(api, f"instances/{taken['instance_id']}/accept")
    assert board(api)["pool"] == others
    assert logbook(api)["open"] == [taken["name"]]

    travel(NOW + 2 * DAY)
    second = board(api)["pool"]
    assert len(second) == 7
    assert {q["name"] for q in second} != {q["name"] for q in first["pool"]}


def test_offers_go_back_to_the_pool(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api)
    travel(NOW + DAY)
    board(api)
    travel(NOW + 2 * DAY)
    board(api)

    assert [(i.logical_day.day, i.status) for i in all_of(session, quest)] == [
        (6, Status.RETURNED),
        (7, Status.OFFERED),
    ]


def test_nothing_is_drawn_for_missed_days(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api)

    travel(NOW + 10 * DAY)
    board(api)

    assert [i.logical_day.day for i in all_of(session, quest)] == [15]


def test_offer_becomes_a_main_quest_on_its_date(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, binding={"type": "from", "date": "2027-01-07"})
    travel(NOW + DAY)
    assert on_board(api)["pool"] == ["Quest"]

    travel(NOW + 2 * DAY)

    assert on_board(api)["pool"] == []
    assert logbook(api)["open"] == ["Quest"]
    assert len(all_of(session, quest)) == 1


def test_offer_follows_changes(api: TestClient, travel: Travel) -> None:
    quest = create(api)
    travel(NOW + DAY)

    edit(api, quest, name="Other", side=FUN)
    [entry] = board(api)["pool"]
    assert (entry["name"], entry["side"]) == ("Other", FUN | {"kind": None})

    edit(api, quest, visible_from="2027-02-01")
    assert board(api)["pool"] == []


# --- Badges ---------------------------------------------------------------------------


def badge(api: TestClient) -> int | None:
    content = board(api)
    [entry] = content["fixed"] + content["pool"]
    return entry["times_passed"]


def test_badge_counts_earlier_offers(api: TestClient, travel: Travel) -> None:
    create(api)
    badges: list[int | None] = []
    for day in range(1, 4):
        travel(NOW + day * DAY)
        badges.append(badge(api))
    assert badges == [None, 1, 2]

    # Accepting starts the count again, also when it is returned later.
    [entry] = board(api)["pool"]
    act(api, f"instances/{entry['instance_id']}/accept")
    act(api, f"instances/{entry['instance_id']}/return")
    travel(NOW + 4 * DAY)
    assert badge(api) is None
    travel(NOW + 5 * DAY)
    assert badge(api) == 1


def test_badge_counts_skipped_occurrences(api: TestClient, travel: Travel) -> None:
    quest = create(api, recurrence=WEEKLY)
    travel(NOW + timedelta(weeks=1))
    accept(api, quest)  # accepted, but not completed: skipped as well
    travel(NOW + timedelta(weeks=2))
    assert badge(api) == 2

    accept(api, quest)
    complete(api, open_id(api))
    travel(NOW + timedelta(weeks=3))
    assert badge(api) is None


@pytest.mark.parametrize("details", [{}, {"recurrence": WEEKLY}])
def test_fun_never_has_a_badge(
    api: TestClient, travel: Travel, details: dict[str, Any]
) -> None:
    create(api, side=FUN, **details)
    for week in range(3):
        travel(NOW + timedelta(weeks=week, days=1))
        assert badge(api) is None


# --- Safety ---------------------------------------------------------------------------


def test_strangers_see_an_empty_board(
    api: TestClient, app: FastAPI, new_user: Callable[[], UserRow], travel: Travel
) -> None:
    create(api)
    create(api, recurrence=WEEKLY)
    travel(NOW + DAY)
    stranger = new_user()
    app.dependency_overrides[get_current_user] = lambda: stranger

    assert board(api) == {"fixed": [], "pool": []}
