"""Logging something for a day in the past, and undoing it (concept, section 4)."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from quest_board.domain.instances import Origin, Status

from .conftest import NOW
from .test_editing_api import all_of, days, edit
from .test_logbook_api import (
    THREE_DAYS,
    accept,
    act,
    blocked,
    logbook,
    open_id,
    overview,
    refusal,
    saved,
)
from .test_quest_rules import FUN, MAIN, WEEKLY
from .test_quests_api import create

Travel = Callable[[datetime], None]

TODAY = date(2027, 1, 5)
YESTERDAY = "2027-01-04"
FOUR_DAYS_AGO = "2027-01-01"
# Weeks start on Monday, January 4. On the 12th the first one is over.
NEXT_WEEK = NOW + timedelta(days=7)
FIRST_WEEK = "2027-01-08"
SECOND_WEEK = "2027-01-11"


def log(api: TestClient, quest: dict[str, Any], done_on: str | None) -> dict[str, Any]:
    body = {"type": "existing", "quest_id": quest["id"], "done_on": done_on}
    return act(api, "log-afterwards", **body)


def undo(api: TestClient, entry: dict[str, Any]) -> None:
    act(api, f"instances/{entry['instance_id']}/undo-logging")


def everything(api: TestClient) -> list[Any]:
    """All that a user can see."""
    return [api.get(f"/api/{view}").json() for view in ("board", "logbook", "quests")]


def statuses(session: Session, quest: dict[str, Any]) -> list[tuple[int, Status]]:
    """Day in January and status of every instance."""
    return [(i.logical_day.day, i.status) for i in all_of(session, quest)]


# --- Which days -----------------------------------------------------------------------


def test_today_and_seven_days_before_can_be_chosen(
    api: TestClient, travel: Travel
) -> None:
    # 3:30 in Berlin: still January 5.
    travel(datetime(2027, 1, 6, 2, 30, tzinfo=UTC))

    answer = api.get("/api/log-afterwards").json()

    expected = [(TODAY - timedelta(days=n)).isoformat() for n in range(8)]
    assert answer == {"days": expected}


@pytest.mark.parametrize("done_on", ["2026-12-28", "2027-01-06"])
def test_other_days_are_refused(api: TestClient, done_on: str) -> None:
    quest = create(api)
    before = everything(api)
    for body in (
        {"type": "existing", "quest_id": quest["id"]},
        {"type": "new", "quest": {"name": "New"}},
    ):
        response = api.post("/api/log-afterwards", json=body | {"done_on": done_on})

        assert response.status_code == 422
        [detail] = response.json()["detail"]
        assert detail["type"] == "log.day_out_of_range"
        assert detail["loc"] == ["body", "done_on"]
    assert everything(api) == before


def test_the_logical_day_decides_what_is_in_the_future(
    api: TestClient, travel: Travel
) -> None:
    travel(datetime(2027, 1, 6, 2, 30, tzinfo=UTC))
    body = {"type": "new", "quest": {"name": "New"}, "done_on": "2027-01-06"}

    assert api.post("/api/log-afterwards", json=body).status_code == 422
    assert act(api, "log-afterwards", **body | {"done_on": "2027-01-05"})


@pytest.mark.parametrize("done_on", [None, "2027-01-05"])
def test_today_is_the_default(
    api: TestClient, session: Session, done_on: str | None
) -> None:
    entry = log(api, create(api), done_on)

    assert (entry["done_on"], entry["undo"]) == ("2027-01-05", "reopen")
    assert saved(session, entry["instance_id"]).completed_at == NOW


# --- What the day changes -------------------------------------------------------------


@pytest.mark.parametrize(
    ("done_on", "expected"),
    [
        (YESTERDAY, ("cooldown", "2027-01-07")),
        ("2027-01-03", ("cooldown", "2027-01-06")),
        ("2027-01-02", None),
        ("2026-12-29", None),
    ],
)
def test_cooldown_starts_on_the_chosen_day(
    api: TestClient, done_on: str, expected: tuple[str, str] | None
) -> None:
    quest = create(api, recurrence=THREE_DAYS)

    log(api, quest, done_on)

    assert blocked(api) == expected


def test_an_earlier_day_does_not_shorten_a_running_cooldown(api: TestClient) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    log(api, quest, None)
    log(api, quest, FOUR_DAYS_AGO)

    assert blocked(api) == ("cooldown", "2027-01-08")


def test_main_quest_is_due_again_if_its_cooldown_is_over(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=THREE_DAYS | {"due_within": days(1)}, binding=MAIN)
    first = open_id(api)
    travel(NEXT_WEEK)
    before = everything(api)

    entry = log(api, quest, "2027-01-08")

    assert entry["instance_id"] == first
    [again] = api.get("/api/logbook").json()["open"]
    assert (again["accepted_on"], again["is_overdue"]) == ("2027-01-12", False)

    undo(api, entry)
    assert everything(api) == before
    assert statuses(session, quest) == [(5, Status.ACCEPTED)]


def test_what_was_accepted_since_then_stays_open(api: TestClient) -> None:
    # Done four days ago, back after three, and accepted again today.
    quest = create(api, recurrence=THREE_DAYS)
    instance = accept(api, quest)

    entry = log(api, quest, FOUR_DAYS_AGO)

    assert entry["instance_id"] != instance
    assert open_id(api) == instance
    undo(api, entry)
    assert logbook(api) == {"open": ["Quest"], "done_today": []}


def test_snapshot_shows_the_balance_of_that_day(
    api: TestClient, session: Session, travel: Travel
) -> None:
    def balance(done_on: str | None, **details: Any) -> float | None:
        entry = log(api, create(api, **details), done_on)
        return saved(session, entry["instance_id"]).snapshot_balance

    assert balance(None, size="l") == 0.5
    # What was done today does not count yesterday.
    assert balance(YESTERDAY, side=FUN, size="m") == 0.5
    # But everything else from yesterday does: 2 fun.
    assert balance(YESTERDAY, side=FUN, size="m") == pytest.approx(6 / 10)
    # Today 3 work, and 4 fun that are a bit older.
    travel(NOW + timedelta(minutes=1))
    age = NOW + timedelta(minutes=1) - datetime(2027, 1, 5, 3, 0, tzinfo=UTC)
    fun = 4 * 0.5 ** (age / timedelta(days=3))
    assert balance(None) == pytest.approx((fun + 4) / (fun + 3 + 8), abs=1e-3)


def test_snapshot_knows_whether_it_was_a_main_quest_that_day(
    api: TestClient, session: Session
) -> None:
    binding = {"type": "from", "date": "2027-01-05"}

    entry = log(api, create(api, binding=binding), YESTERDAY)

    row = saved(session, entry["instance_id"])
    assert (row.snapshot_was_main, row.snapshot_was_escalated) == (False, False)


# --- Fixed schedule -------------------------------------------------------------------


def test_day_in_the_current_interval_completes_what_is_open(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=WEEKLY)
    travel(NEXT_WEEK)
    accept(api, quest)

    log(api, quest, SECOND_WEEK)

    assert statuses(session, quest) == [(4, Status.EXPIRED), (11, Status.DONE)]


@pytest.mark.parametrize("lifespan", [None, days(2)])
@pytest.mark.parametrize("accepted", [False, True])
def test_day_in_an_expired_interval_counts_for_it(
    api: TestClient,
    session: Session,
    travel: Travel,
    lifespan: dict[str, Any] | None,
    accepted: bool,
) -> None:
    quest = create(api, recurrence=WEEKLY | {"lifespan": lifespan})
    if accepted:
        accept(api, quest)
    travel(NEXT_WEEK)
    before = everything(api)
    [offer] = before[0]["fixed"]
    assert offer["times_passed"] == 1

    entry = log(api, quest, FIRST_WEEK)

    assert statuses(session, quest) == [(4, Status.DONE), (11, Status.OFFERED)]
    [still_there] = api.get("/api/board").json()["fixed"]
    assert still_there == offer | {"times_passed": still_there["times_passed"]}
    assert not still_there["times_passed"]

    undo(api, entry)
    assert everything(api) == before
    [expired, _] = all_of(session, quest)
    assert expired.status is Status.EXPIRED
    assert expired.origin is (Origin.BOARD if accepted else None)
    assert (expired.accepted_at is not None) is accepted


def test_expired_today_and_logged_for_today_is_not_reopened(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=WEEKLY | {"lifespan": days(2)})
    travel(NOW + timedelta(days=2))

    entry = log(api, quest, None)

    assert entry["undo"] == "undo_logging"
    assert statuses(session, quest) == [(4, Status.DONE)]


def test_day_before_the_first_occurrence_is_an_extra_entry(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=WEEKLY)

    log(api, quest, FOUR_DAYS_AGO)

    assert statuses(session, quest) == [(1, Status.DONE), (4, Status.OFFERED)]
    assert overview(api) == {"Quest": True}


# --- Done today, and undoing ----------------------------------------------------------


def test_entry_shows_its_day_until_the_day_is_over(
    api: TestClient, travel: Travel
) -> None:
    travel(NOW - timedelta(minutes=1))
    act(api, f"instances/{accept(api, create(api, name='Today'))}/complete")
    travel(NOW)
    entry = log(api, create(api, name="Friday"), FOUR_DAYS_AGO)

    done = api.get("/api/logbook").json()["done_today"]
    assert [(e["name"], e["done_on"], e["undo"]) for e in done] == [
        ("Friday", FOUR_DAYS_AGO, "undo_logging"),
        ("Today", "2027-01-05", "reopen"),
    ]
    path = f"instances/{entry['instance_id']}"
    assert refusal(api, f"{path}/reopen") == (409, "instance.done_on_another_day")

    travel(NOW + timedelta(days=1))
    assert logbook(api)["done_today"] == []
    assert refusal(api, f"{path}/undo-logging") == (409, "instance.done_on_another_day")


@pytest.mark.parametrize(
    "details",
    [
        {},
        {"binding": MAIN},
        {"recurrence": WEEKLY},
        {"recurrence": WEEKLY, "binding": MAIN},
        {"recurrence": THREE_DAYS},
        {"recurrence": THREE_DAYS, "binding": MAIN},
    ],
)
@pytest.mark.parametrize("done_on", [YESTERDAY, FOUR_DAYS_AGO])
def test_undoing_removes_a_new_quest(
    api: TestClient, session: Session, details: dict[str, Any], done_on: str
) -> None:
    before = everything(api)
    body = {"type": "new", "quest": {"name": "Typo", **details}, "done_on": done_on}
    entry = act(api, "log-afterwards", **body)

    undo(api, entry)

    assert everything(api) == before
    assert all_of(session, {"id": entry["quest_id"]}) == []


@pytest.mark.parametrize("done_on", [YESTERDAY, FOUR_DAYS_AGO])
@pytest.mark.parametrize("recurrence", [{"type": "once"}, THREE_DAYS, WEEKLY])
@pytest.mark.parametrize("place", ["board", "logbook", "main", "pool", "cooldown"])
def test_undoing_brings_an_existing_quest_back_to_its_place(
    api: TestClient,
    travel: Travel,
    place: str,
    recurrence: dict[str, Any],
    done_on: str,
) -> None:
    if place == "cooldown" and recurrence != THREE_DAYS:
        pytest.skip("has no cooldown")
    quest = create(
        api,
        recurrence=recurrence,
        binding=MAIN if place == "main" else {"type": "none"},
    )
    if place in ("logbook", "pool", "cooldown"):
        instance = accept(api, quest)
        if place == "pool":
            act(api, f"instances/{instance}/return")
        elif place == "cooldown":
            act(api, f"instances/{instance}/complete")
    travel(NOW + timedelta(minutes=1))
    before = everything(api)

    entry = log(api, quest, done_on)
    assert everything(api) != before
    undo(api, entry)

    assert everything(api) == before


def test_changes_since_then_apply_after_undoing(api: TestClient) -> None:
    quest = create(api, binding=MAIN, due_date="2027-01-08")
    entry = log(api, quest, YESTERDAY)
    edit(api, quest, due_date="2027-01-20")

    undo(api, entry)

    [open_again] = api.get("/api/logbook").json()["open"]
    assert open_again["due_date"] == "2027-01-20"
