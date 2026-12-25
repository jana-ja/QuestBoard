"""Section 8 of the concept: every step of the rollover, catching up, and safety.

The rollover has no endpoint. It runs with the first request of a day, so these tests
travel to another day and look at the result.
"""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user
from quest_board.db.models import QuestInstanceRow, SideType, UserRow
from quest_board.domain.instances import Origin, Status
from quest_board.domain.quests import Size
from quest_board.services import rollover

from .conftest import NOW
from .test_editing_api import all_of, complete, days, delete, edit, four_o_clock
from .test_logbook_api import THREE_DAYS, accept, logbook, open_id, overview, refusal
from .test_quest_rules import MAIN, WEEKLY
from .test_quests_api import create

Travel = Callable[[datetime], None]

DAILY = {"type": "fixed", "every": days(1), "anchor": "2027-01-04"}


def history(session: Session, quest: dict[str, Any]) -> list[tuple[int, Status]]:
    """Day in January and status of every instance."""
    return [(i.logical_day.day, i.status) for i in all_of(session, quest)]


def user_of(app: FastAPI) -> UserRow:
    return app.dependency_overrides[get_current_user]()


def last_rollover(session: Session, app: FastAPI) -> date | None:
    session.rollback()
    return session.scalar(
        select(UserRow.last_rollover_day).where(UserRow.id == user_of(app).id)
    )


# --- Step 1: expiring -----------------------------------------------------------------


@pytest.mark.parametrize("accepted", [False, True], ids=["on_the_board", "accepted"])
def test_occurrence_expires_at_the_end_of_its_lifespan(
    api: TestClient, session: Session, travel: Travel, accepted: bool
) -> None:
    quest = create(api, recurrence=WEEKLY | {"lifespan": days(3)})
    if accepted:
        accept(api, quest)
    still_open = Status.ACCEPTED if accepted else Status.OFFERED

    travel(four_o_clock(7) - timedelta(minutes=1))
    api.get("/api/logbook")
    assert history(session, quest) == [(4, still_open)]

    travel(four_o_clock(7))
    assert logbook(api) == {"open": [], "done_today": []}
    assert overview(api) == {"Quest": False}
    assert history(session, quest) == [(4, Status.EXPIRED)]


def test_quests_without_a_schedule_never_expire(
    api: TestClient, travel: Travel
) -> None:
    create(api, name="overdue", binding=MAIN, due_date="2027-01-06")
    accept(api, create(api, name="accepted", recurrence=THREE_DAYS))

    travel(NOW + timedelta(days=100))

    assert logbook(api)["open"] == ["overdue", "accepted"]


# --- Step 2: fixed schedule -----------------------------------------------------------


def test_next_occurrence_appears(
    api: TestClient, session: Session, travel: Travel
) -> None:
    side = create(api, recurrence=WEEKLY)
    main = create(api, name="Main", recurrence=WEEKLY, binding=MAIN)

    travel(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))  # a day late

    assert logbook(api)["open"] == ["Main"]
    assert overview(api) == {"Quest": True, "Main": False}
    [_, offered] = all_of(session, side)
    assert (offered.status, offered.origin) == (Status.OFFERED, None)
    [_, accepted] = all_of(session, main)
    assert (accepted.status, accepted.origin) == (Status.ACCEPTED, Origin.AUTO_LOGBOOK)
    for instance in (offered, accepted):
        assert instance.logical_day == date(2027, 1, 11)
        assert instance.shown_from == four_o_clock(11)
        assert instance.expires_at == four_o_clock(18)


def test_completed_occurrence_does_not_come_back(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=WEEKLY)
    complete(api, accept(api, quest))

    travel(NOW + timedelta(days=1))
    assert overview(api) == {"Quest": False}

    travel(NOW + timedelta(days=6))
    assert overview(api) == {"Quest": True}
    assert history(session, quest) == [(4, Status.DONE), (11, Status.OFFERED)]


# --- Step 3: cooldown -----------------------------------------------------------------


def test_main_quest_is_back_after_its_cooldown(
    api: TestClient, session: Session, travel: Travel
) -> None:
    recurrence = THREE_DAYS | {"due_within": days(1)}
    quest = create(api, recurrence=recurrence, binding=MAIN)
    complete(api, open_id(api))

    travel(NOW + timedelta(days=2))
    assert logbook(api)["open"] == []

    # Nobody looked on the 8th, but that is when it appeared and the deadline began.
    travel(NOW + timedelta(days=5))
    [entry] = api.get("/api/logbook").json()["open"]
    assert (entry["due_date"], entry["is_overdue"]) == ("2027-01-09", True)
    [_, second] = all_of(session, quest)
    assert second.logical_day == date(2027, 1, 8)
    assert second.accepted_at == second.shown_from == four_o_clock(8)


def test_side_quest_waits_in_the_pool_after_its_cooldown(
    api: TestClient, travel: Travel
) -> None:
    complete(api, accept(api, create(api, recurrence=THREE_DAYS)))

    travel(NOW + timedelta(days=3))

    assert logbook(api)["open"] == []
    assert overview(api) == {"Quest": True}


# --- Step 4: escalation ---------------------------------------------------------------


@pytest.mark.parametrize("accepted", [False, True], ids=["in_the_pool", "accepted"])
def test_side_quest_becomes_a_main_quest_on_its_date(
    api: TestClient, session: Session, travel: Travel, accepted: bool
) -> None:
    quest = create(api, binding={"type": "from", "date": "2027-01-07"})
    if accepted:
        accept(api, quest)

    travel(NOW + timedelta(days=1))
    assert logbook(api)["open"] == (["Quest"] if accepted else [])

    travel(NOW + timedelta(days=2))
    [entry] = api.get("/api/logbook").json()["open"]
    assert (entry["is_main"], entry["can_return"]) == (True, False)
    # Accepted before: it stays the same instance, taken by the user.
    [instance] = all_of(session, quest)
    assert instance.origin is (Origin.BOARD if accepted else Origin.AUTO_LOGBOOK)


def test_offer_on_the_board_becomes_a_main_quest(
    api: TestClient, session: Session, app: FastAPI, travel: Travel
) -> None:
    quest = create(api, binding={"type": "from", "date": "2027-01-06"})
    offer = QuestInstanceRow(
        user_id=user_of(app).id,
        quest_id=quest["id"],
        status=Status.OFFERED,
        logical_day=date(2027, 1, 5),
        shown_from=NOW,
    )
    session.add(offer)
    session.commit()

    travel(NOW + timedelta(days=1))

    assert logbook(api)["open"] == ["Quest"]
    [instance] = all_of(session, quest)
    assert instance.id == offer.id
    assert instance.accepted_at == four_o_clock(6)


# --- Step 5: visible from -------------------------------------------------------------


def test_quest_becomes_visible_on_its_day(api: TestClient, travel: Travel) -> None:
    create(api, name="side", visible_from="2027-01-07")
    create(api, name="fixed", visible_from="2027-01-07", recurrence=WEEKLY)
    create(api, name="main", visible_from="2027-01-07", binding=MAIN)

    travel(NOW + timedelta(days=1))
    assert logbook(api)["open"] == []
    assert overview(api) == {"side": False, "fixed": False, "main": False}

    travel(NOW + timedelta(days=2))
    assert logbook(api)["open"] == ["main"]
    assert overview(api) == {"side": True, "fixed": True, "main": False}


# --- Step 7: completed quests become final --------------------------------------------


def test_completed_quest_is_final_after_the_rollover(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=WEEKLY)
    instance = accept(api, quest)
    complete(api, instance)

    travel(NOW + timedelta(days=30))

    assert logbook(api) == {"open": [], "done_today": []}
    assert refusal(api, f"instances/{instance}/reopen") == (
        409,
        "instance.done_on_another_day",
    )
    first = all_of(session, quest)[0]
    assert (first.status, first.completed_at) == (Status.DONE, NOW)


# --- Catching up and repeating --------------------------------------------------------


def test_two_weeks_away(api: TestClient, session: Session, travel: Travel) -> None:
    daily = create(api, recurrence=DAILY)
    weekly = create(api, recurrence=WEEKLY, binding=MAIN)
    once = create(api, binding=MAIN)

    travel(NOW + timedelta(days=14))  # the 19th
    api.get("/api/quests")

    assert history(session, daily) == [
        *((day, Status.EXPIRED) for day in range(5, 19)),
        (19, Status.OFFERED),
    ]
    assert history(session, weekly) == [
        (4, Status.EXPIRED),
        (11, Status.EXPIRED),
        (18, Status.ACCEPTED),
    ]
    assert history(session, once) == [(5, Status.ACCEPTED)]


def test_catching_up_is_the_same_as_looking_every_day(
    api: TestClient,
    session: Session,
    app: FastAPI,
    new_user: Callable[[], UserRow],
    travel: Travel,
) -> None:
    def play(offsets: list[int]) -> list[list[tuple[Any, ...]]]:
        user = new_user()
        app.dependency_overrides[get_current_user] = lambda: user
        travel(NOW)
        # Without quests from the pool: that is only drawn on days with a visit.
        quests = [
            create(api, recurrence=DAILY),
            create(api, recurrence=WEEKLY | {"lifespan": days(2)}, binding=MAIN),
            create(api, recurrence=THREE_DAYS, binding=MAIN),
            create(api, recurrence=DAILY, visible_from="2027-01-16"),
        ]
        cooldown = all_of(session, quests[2])[0]
        complete(api, str(cooldown.id))
        for offset in offsets:
            travel(NOW + timedelta(days=offset))
            api.get("/api/quests")
        return [
            [
                (i.logical_day, i.status, i.origin, i.shown_from, i.accepted_at)
                for i in all_of(session, quest)
            ]
            for quest in quests
        ]

    assert play([20]) == play(list(range(1, 21)))


def test_running_twice_changes_nothing(
    api: TestClient, session: Session, app: FastAPI, travel: Travel
) -> None:
    quest = create(api, recurrence=DAILY)
    travel(NOW + timedelta(days=2))
    api.get("/api/quests")
    before = history(session, quest)

    api.get("/api/quests")
    # Even if nobody remembered that it had already run.
    user = session.get_one(UserRow, user_of(app).id)
    user.last_rollover_day = date(2027, 1, 4)
    session.commit()
    api.get("/api/quests")

    assert len(before) == 3
    assert history(session, quest) == before


def test_day_changes_at_four_also_when_the_clocks_change(
    api: TestClient, session: Session, app: FastAPI, travel: Travel
) -> None:
    travel(datetime(2027, 3, 27, 12, 0, tzinfo=UTC))
    quest = create(api, recurrence=DAILY)

    # On March 28 the clocks go forward: 4:00 in Berlin is 2:00 UTC instead of 3:00.
    for moment, day in (
        (datetime(2027, 3, 28, 1, 59, tzinfo=UTC), date(2027, 3, 27)),
        (datetime(2027, 3, 28, 2, 0, tzinfo=UTC), date(2027, 3, 28)),
        (datetime(2027, 3, 29, 1, 59, tzinfo=UTC), date(2027, 3, 28)),
        (datetime(2027, 3, 29, 2, 0, tzinfo=UTC), date(2027, 3, 29)),
    ):
        travel(moment)
        api.get("/api/quests")
        assert last_rollover(session, app) == day
        assert all_of(session, quest)[-1].logical_day == day


def test_edited_quest_follows_its_new_schedule(
    api: TestClient, session: Session, travel: Travel
) -> None:
    # The lifespan is over already, so it ends with today (concept, section 6).
    travel(NOW + timedelta(days=3))
    quest = create(api, recurrence=WEEKLY)
    edit(api, quest, recurrence=WEEKLY | {"lifespan": days(1)})

    travel(NOW + timedelta(days=4))
    api.get("/api/quests")
    assert history(session, quest) == [(4, Status.EXPIRED)]

    travel(NOW + timedelta(days=6))
    api.get("/api/quests")
    assert history(session, quest) == [(4, Status.EXPIRED), (11, Status.OFFERED)]


def test_deleted_quest_does_not_come_back(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=WEEKLY)
    complete(api, accept(api, quest))
    delete(api, quest)

    travel(NOW + timedelta(days=7))
    api.get("/api/quests")

    assert history(session, quest) == [(4, Status.DONE)]


# --- Safety ---------------------------------------------------------------------------


def test_other_users_are_not_touched(
    api: TestClient,
    app: FastAPI,
    session: Session,
    new_user: Callable[[], UserRow],
    travel: Travel,
) -> None:
    quest = create(api, recurrence=DAILY)
    stranger = new_user()
    app.dependency_overrides[get_current_user] = lambda: stranger

    travel(NOW + timedelta(days=5))
    api.get("/api/quests")

    assert history(session, quest) == [(5, Status.OFFERED)]


def test_two_requests_at_the_same_time_roll_over_once(
    api: TestClient,
    app: FastAPI,
    session: Session,
    travel: Travel,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The result alone proves little: a second run would change nothing.
    runs: list[object] = []
    original = getattr(rollover, "_rollover")  # noqa: B009

    async def counted(*args: Any) -> None:
        runs.append(args)
        await original(*args)

    monkeypatch.setattr(rollover, "_rollover", counted)
    quests = [create(api, recurrence=r) for r in (DAILY, WEEKLY)]
    runs.clear()
    travel(NOW + timedelta(days=7))
    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    with ThreadPoolExecutor() as threads:
        # Hold the user until both requests are really waiting for the lock.
        session.execute(
            select(UserRow.id).where(UserRow.id == user_of(app).id).with_for_update()
        )
        requests = [threads.submit(api.get, "/api/quests") for _ in range(2)]
        deadline = time.monotonic() + 10
        while (session.scalar(waiting) or 0) < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        both_waited = session.scalar(waiting) == 2
        session.rollback()

    assert both_waited
    assert len(runs) == 1
    assert [request.result().status_code for request in requests] == [200, 200]
    assert [len(all_of(session, quest)) for quest in quests] == [8, 2]


def test_completing_during_the_rollover_wins(
    api: TestClient, session: Session, travel: Travel
) -> None:
    """Completed just before four, while another device already starts the new day."""
    quest = create(api, recurrence=DAILY)
    instance = accept(api, quest)
    travel(four_o_clock(6))
    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    with ThreadPoolExecutor() as threads:
        # The completing transaction holds the quest and has not committed yet.
        session.execute(
            text("SELECT id FROM quests WHERE id = :id FOR UPDATE"), {"id": quest["id"]}
        )
        request = threads.submit(api.get, "/api/quests")
        deadline = time.monotonic() + 10
        while not session.scalar(waiting) and time.monotonic() < deadline:
            time.sleep(0.02)
        waited = session.scalar(waiting) == 1
        row = session.get_one(QuestInstanceRow, instance)
        row.status = Status.DONE
        row.snapshot_name = "Quest"
        row.snapshot_size, row.snapshot_side = Size.M, SideType.WORK
        row.snapshot_points, row.snapshot_balance = 2, 0.5
        row.snapshot_was_main = row.snapshot_was_escalated = False
        row.completed_at = four_o_clock(6) - timedelta(seconds=1)
        session.commit()

    assert waited
    assert request.result().status_code == 200
    assert history(session, quest) == [(5, Status.DONE), (6, Status.OFFERED)]
