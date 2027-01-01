"""The board from the outside: what is on it, and that it stays the same all day."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from random import Random
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text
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
MINUTE = timedelta(minutes=1)


@pytest.fixture(autouse=True)
def _chance(app: FastAPI) -> None:  # pyright: ignore[reportUnusedFunction]
    random = Random(1)
    app.dependency_overrides[get_random] = lambda: random


def board(api: TestClient) -> dict[str, list[dict[str, Any]]]:
    response = api.get("/api/board")
    assert response.status_code == 200, response.text
    content = response.json()
    return {part: content[part] for part in ("fixed", "pool")}


def create_for_tomorrow(api: TestClient, **details: Any) -> dict[str, Any]:
    """Not on the board today, so that the first draw is the one of tomorrow."""
    return create(api, visible_from="2027-01-06", **details)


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
    tax = create_for_tomorrow(
        api, name="Tax", binding={"type": "from", "date": "2027-02-01"}
    )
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
        "guilds": [],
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
        "guilds": [],
        "main_from": "2027-02-01",
        "available_until": None,
        "times_passed": None,
    }


def test_the_board_knows_the_logical_day(api: TestClient, travel: Travel) -> None:
    # 3:30 in Berlin, the day starts at 4:00.
    travel(datetime(2027, 1, 6, 2, 30, tzinfo=UTC))
    assert api.get("/api/board").json()["today"] == "2027-01-05"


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
    assert len(first["pool"]) == 6
    # New quests and accepted ones change nothing about the others.
    create(api, name="new")
    taken, *others = first["pool"]
    act(api, f"instances/{taken['instance_id']}/accept")
    assert board(api)["pool"] == others
    assert logbook(api)["open"] == [taken["name"]]

    travel(NOW + 2 * DAY)
    second = board(api)["pool"]
    assert len(second) == 6
    assert {q["name"] for q in second} != {q["name"] for q in first["pool"]}


def test_offers_go_back_to_the_pool(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create_for_tomorrow(api)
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
    quest = create_for_tomorrow(api)

    travel(NOW + 10 * DAY)
    board(api)

    assert [i.logical_day.day for i in all_of(session, quest)] == [15]


def test_offer_becomes_a_main_quest_on_its_date(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create_for_tomorrow(api, binding={"type": "from", "date": "2027-01-07"})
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


# --- New quests -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "details",
    [
        {},
        {"recurrence": THREE_DAYS},
        {"side": FUN},
        {"binding": {"type": "from", "date": "2027-02-01"}},
    ],
    ids=["once", "cooldown", "fun", "escalating"],
)
def test_new_quest_is_on_the_board_at_once(
    api: TestClient, details: dict[str, Any]
) -> None:
    quest = create(api, **details)

    assert quest["can_accept"] is True
    [entry] = board(api)["pool"]
    assert (entry["name"], entry["times_passed"]) == ("Quest", None)
    act(api, f"instances/{entry['instance_id']}/accept")
    assert logbook(api)["open"] == ["Quest"]


def test_new_quests_only_fill_free_slots(api: TestClient, travel: Travel) -> None:
    for number in range(9):
        create(api, name=str(number))
    assert on_board(api)["pool"] == [str(number) for number in range(6)]

    # Slots of accepted quests are not filled again, a returned quest needs its own.
    travel(NOW + timedelta(minutes=1))
    first, second, *_ = board(api)["pool"]
    act(api, f"instances/{first['instance_id']}/accept")
    act(api, f"instances/{second['instance_id']}/accept")
    act(api, f"instances/{second['instance_id']}/return")
    create(api, name="new")
    pool = on_board(api)["pool"]
    assert len(pool) == 5
    assert second["name"] in pool


def test_only_the_pool_uses_slots(api: TestClient) -> None:
    create(api, name="fixed", recurrence=WEEKLY)
    create(api, name="main", binding=MAIN)
    act(api, "log-afterwards", type="new", quest={"name": "done"})
    act(api, "log-afterwards", type="new", quest={"name": "reopened"})
    act(api, f"instances/{done_id(api)}/reopen")

    for number in range(8):
        create(api, name=str(number))

    assert len(board(api)["pool"]) == 6


def test_quest_straight_into_the_logbook_uses_no_slot(
    api: TestClient, travel: Travel
) -> None:
    create(api, name="now", accept=True)
    assert on_board(api)["pool"] == []
    assert logbook(api)["open"] == ["now"]
    for number in range(7):
        create(api, name=str(number))
    assert len(board(api)["pool"]) == 6

    # It was never on the board, so it goes back to the pool.
    travel(NOW + MINUTE)
    answer = act(api, f"instances/{open_id(api)}/return")
    assert answer == {"returned_to": "pool"}
    assert "now" not in on_board(api)["pool"]


def done_id(api: TestClient) -> str:
    return api.get("/api/logbook").json()["done_today"][0]["instance_id"]


def test_postponed_quest_frees_its_slot(api: TestClient) -> None:
    quests = [create(api, name=str(number)) for number in range(6)]

    edit(api, quests[0], visible_from="2027-02-01")
    create(api, name="new")

    assert on_board(api)["pool"] == ["1", "2", "3", "4", "5", "new"]


def test_offer_moves_to_the_fixed_side(api: TestClient) -> None:
    # Created quickly with only a name, the details follow.
    quest = create(api)
    assert on_board(api) == {"fixed": [], "pool": ["Quest"]}

    edit(api, quest, recurrence=WEEKLY)

    assert on_board(api) == {"fixed": ["Quest"], "pool": []}


def test_two_new_quests_never_share_the_last_slot(
    api: TestClient, app: FastAPI, session: Session
) -> None:
    for number in range(5):
        create(api, name=str(number))
    user = app.dependency_overrides[get_current_user]()
    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    with ThreadPoolExecutor() as threads:
        # Hold the user until both requests are really waiting.
        session.execute(
            select(UserRow.id).where(UserRow.id == user.id).with_for_update()
        )
        clicks = [
            threads.submit(api.post, "/api/quests", json={"name": "new"})
            for _ in range(2)
        ]
        deadline = time.monotonic() + 10
        while (session.scalar(waiting) or 0) < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        both_waited = session.scalar(waiting) == 2
        session.rollback()

    assert both_waited
    assert [click.result().status_code for click in clicks] == [201, 201]
    assert len(board(api)["pool"]) == 6


# --- Returning to it ------------------------------------------------------------------


def pool_id(api: TestClient) -> str:
    [entry] = board(api)["pool"]
    return entry["instance_id"]


def test_offer_of_today_goes_back_on_the_board(api: TestClient, travel: Travel) -> None:
    create(api)
    before = board(api)
    instance = pool_id(api)
    travel(NOW + MINUTE)
    act(api, f"instances/{instance}/accept")
    assert on_board(api)["pool"] == []

    answer = act(api, f"instances/{instance}/return")

    assert answer == {"returned_to": "board"}
    assert board(api) == before
    assert logbook(api)["open"] == []
    act(api, f"instances/{instance}/accept")
    assert logbook(api)["open"] == ["Quest"]


def test_offer_accepted_in_the_overview_goes_back_too(
    api: TestClient, travel: Travel
) -> None:
    quest = create(api)
    travel(NOW + MINUTE)
    instance = accept(api, quest)

    act(api, f"instances/{instance}/return")

    assert on_board(api)["pool"] == ["Quest"]


def test_offer_of_today_ends_with_the_logical_day(
    api: TestClient, travel: Travel
) -> None:
    create(api)
    instance = pool_id(api)
    travel(NOW + MINUTE)
    act(api, f"instances/{instance}/accept")
    travel(NOW + DAY)

    answer = act(api, f"instances/{instance}/return")

    # The offers of the new day are already drawn.
    assert answer == {"returned_to": "pool"}
    assert on_board(api)["pool"] == []
    travel(NOW + 2 * DAY)
    assert on_board(api)["pool"] == ["Quest"]


def test_quest_that_was_not_offered_goes_to_the_pool(
    api: TestClient, travel: Travel
) -> None:
    quests = [create(api, name=str(number)) for number in range(7)]
    travel(NOW + MINUTE)
    instance = accept(api, quests[6])  # there was no slot left for it

    answer = act(api, f"instances/{instance}/return")

    assert answer == {"returned_to": "pool"}
    assert on_board(api)["pool"] == ["0", "1", "2", "3", "4", "5"]


def test_offer_with_a_new_fixed_schedule_goes_back_to_the_other_side(
    api: TestClient, travel: Travel
) -> None:
    quest = create(api)
    travel(NOW + MINUTE)
    instance = accept(api, quest)
    edit(api, quest, recurrence=WEEKLY)

    answer = act(api, f"instances/{instance}/return")

    assert answer == {"returned_to": "board"}
    assert on_board(api) == {"fixed": ["Quest"], "pool": []}


# --- Badges ---------------------------------------------------------------------------


def badge(api: TestClient) -> int | None:
    content = board(api)
    [entry] = content["fixed"] + content["pool"]
    return entry["times_passed"]


def test_badge_counts_earlier_offers(api: TestClient, travel: Travel) -> None:
    create_for_tomorrow(api)
    badges: list[int | None] = []
    for day in range(1, 4):
        travel(NOW + day * DAY)
        badges.append(badge(api))
    assert badges == [None, 1, 2]

    # Returned on the same day, it was offered like any other quest nobody wanted.
    travel(NOW + 3 * DAY + MINUTE)
    path = f"instances/{pool_id(api)}"
    act(api, f"{path}/accept")
    act(api, f"{path}/return")
    assert badge(api) == 2
    travel(NOW + 4 * DAY)
    assert badge(api) == 3

    # Kept for longer, accepting starts the count again, also when it is returned.
    travel(NOW + 4 * DAY + MINUTE)
    path = f"instances/{pool_id(api)}"
    act(api, f"{path}/accept")
    travel(NOW + 5 * DAY)
    act(api, f"{path}/return")
    travel(NOW + 6 * DAY)
    assert badge(api) is None
    travel(NOW + 7 * DAY)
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
