"""Section 6 of the concept: every row of the table, the edge cases, and deleting."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.instances import Origin, Status

from .conftest import NOW
from .test_logbook_api import THREE_DAYS, accept, act, logbook, open_id, refusal, saved
from .test_quest_rules import COOLDOWN, FUN, MAIN, SIDE, WEEKLY
from .test_quests_api import create, instance_of

TWO_WEEKS = WEEKLY | {"every": {"amount": 2, "unit": "weeks"}}


def days(amount: int) -> dict[str, Any]:
    return {"amount": amount, "unit": "days"}


def four_o_clock(day: int) -> datetime:
    """In Berlin, on this day in January: the start of the logical day."""
    return datetime(2027, 1, day, 3, 0, tzinfo=UTC)


def edit(api: TestClient, quest: dict[str, Any], **changes: Any) -> dict[str, Any]:
    response = api.patch(f"/api/quests/{quest['id']}", json=changes)
    assert response.status_code == 200, response.text
    return response.json()


def delete(api: TestClient, quest: dict[str, Any]) -> None:
    response = api.delete(f"/api/quests/{quest['id']}")
    assert response.status_code == 204, response.text


def complete(api: TestClient, instance: str) -> None:
    act(api, f"instances/{instance}/complete")


def shown(session: Session, quest: dict[str, Any]) -> QuestInstanceRow:
    """The only instance of the quest."""
    session.rollback()
    session.expire_all()
    instance = instance_of(session, quest)
    assert instance is not None
    return instance


def all_of(session: Session, quest: dict[str, Any]) -> list[QuestInstanceRow]:
    session.rollback()
    session.expire_all()
    return list(
        session.scalars(
            select(QuestInstanceRow)
            .where(QuestInstanceRow.quest_id == quest["id"])
            .order_by(QuestInstanceRow.shown_from)
        )
    )


# --- The request ----------------------------------------------------------------------


def test_only_what_is_sent_changes(api: TestClient) -> None:
    quest = create(api, name="Old", binding=MAIN, due_date="2027-02-01", size="l")

    assert edit(api, quest, name="New") == quest | {"name": "New"}
    assert edit(api, quest, due_date=None) == quest | {"name": "New", "due_date": None}
    assert edit(api, quest) == quest | {"name": "New", "due_date": None}
    assert api.get("/api/quests").json() == [quest | {"name": "New", "due_date": None}]


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        # Allowed alone, but not together with what the quest already is.
        ({"side": FUN}, "quest.from_requires_work"),
        ({"binding": SIDE}, "quest.due_date_requires_binding"),
        ({"visible_from": "2027-02-09"}, "quest.due_date_before_visible"),
        ({"due_date": "2027-01-31"}, "quest.due_date_before_binding"),
        ({"name": None}, "string_type"),
        ({"name": " "}, "string_too_short"),
        ({"is_active": False}, "extra_forbidden"),
    ],
)
def test_forbidden_changes_are_refused(
    api: TestClient, changes: dict[str, Any], code: str
) -> None:
    create(api, binding={"type": "from", "date": "2027-02-01"}, due_date="2027-02-08")
    [quest] = api.get("/api/quests").json()

    response = api.patch(f"/api/quests/{quest['id']}", json=changes)

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert (error["type"], error["loc"][0]) == (code, "body")
    assert api.get("/api/quests").json() == [quest]


def test_due_date_can_move_together_with_the_quest(api: TestClient) -> None:
    quest = create(api, binding=MAIN, due_date="2027-01-08")

    changed = edit(api, quest, visible_from="2027-01-10", due_date="2027-01-10")

    assert (changed["visible_from"], changed["due_date"]) == (("2027-01-10",) * 2)


def test_quest_from_before_the_rule_is_still_usable(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, binding=MAIN, visible_from="2027-01-08")
    session.execute(
        text("UPDATE quests SET due_date = '2027-01-06' WHERE id = :id"),
        {"id": quest["id"]},
    )
    session.commit()

    assert api.get("/api/quests").json() == [quest | {"due_date": "2027-01-06"}]
    travel(datetime(2027, 1, 8, 9, 0, tzinfo=UTC))
    complete(api, open_id(api))
    assert logbook(api)["done_today"] == ["Quest"]


# --- Name, size, side, kind of fun ----------------------------------------------------


def test_open_quest_shows_the_new_state(api: TestClient, session: Session) -> None:
    quest = create(api)
    instance = accept(api, quest)
    exploration = FUN | {"kind": "exploration"}

    edit(api, quest, name="Hike", side=exploration, size="l")

    [entry] = api.get("/api/logbook").json()["open"]
    assert (entry["instance_id"], entry["name"]) == (instance, "Hike")
    assert (entry["side"], entry["size"]) == (exploration, "l")
    # Points and side are fixed only when it is completed.
    complete(api, instance)
    assert saved(session, instance).snapshot_points == 3


# --- Cooldown -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("after", "can_accept"), [(days(2), True), (days(3), False), (days(4), False)]
)
def test_cooldown_counts_from_the_last_completion(
    api: TestClient,
    travel: Callable[[datetime], None],
    after: dict[str, Any],
    can_accept: bool,
) -> None:
    quest = create(api, recurrence=COOLDOWN)
    complete(api, accept(api, quest))
    travel(NOW + timedelta(days=2))

    changed = edit(api, quest, recurrence=COOLDOWN | {"after": after})

    assert changed["can_accept"] is can_accept


def test_main_quest_is_back_when_the_shorter_cooldown_is_over(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, recurrence=THREE_DAYS, binding=MAIN)
    complete(api, open_id(api))
    travel(NOW + timedelta(days=2))
    edit(api, quest, name="Still waiting")
    assert logbook(api)["open"] == []

    edit(api, quest, recurrence=THREE_DAYS | {"after": days(2)})

    assert logbook(api)["open"] == ["Still waiting"]


# --- Lifespan -------------------------------------------------------------------------


def test_lifespan_moves_the_end(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=WEEKLY)  # appeared on Monday the 4th
    assert shown(session, quest).expires_at == four_o_clock(11)

    edit(api, quest, recurrence=WEEKLY | {"lifespan": days(3)})
    assert shown(session, quest).expires_at == four_o_clock(7)

    edit(api, quest, recurrence=WEEKLY | {"lifespan": days(5)})
    assert shown(session, quest).expires_at == four_o_clock(9)

    edit(api, quest, recurrence=WEEKLY)
    assert shown(session, quest).expires_at == four_o_clock(11)


def test_lifespan_that_is_already_over_ends_with_today(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, recurrence=WEEKLY)
    travel(NOW + timedelta(days=3))  # Friday the 8th

    edit(api, quest, recurrence=WEEKLY | {"lifespan": days(1)})

    instance = shown(session, quest)
    assert instance.expires_at == four_o_clock(9)
    complete(api, accept(api, quest))


def test_other_changes_do_not_move_the_end(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    # Appeared on February 28, but counted from the 31st the next one is March 31.
    travel(datetime(2027, 3, 1, 9, 0, tzinfo=UTC))
    monthly = {
        "type": "fixed",
        "every": {"amount": 1, "unit": "months"},
        "anchor": "2027-01-31",
    }
    quest = create(api, recurrence=monthly)
    end = shown(session, quest).expires_at

    edit(api, quest, name="Other", recurrence=monthly)

    assert shown(session, quest).expires_at == end
    assert api.get("/api/quests").json()[0]["recurrence"]["anchor"] == "2027-01-31"


# --- Interval -------------------------------------------------------------------------


def test_example_from_the_concept(api: TestClient, session: Session) -> None:
    # The anchor is one interval earlier: only the current appearance counts.
    every_two_weeks = TWO_WEEKS | {"anchor": "2026-12-21"}
    quest = create(api, recurrence=every_two_weeks)
    assert shown(session, quest).expires_at == four_o_clock(18)

    changed = edit(api, quest, recurrence=every_two_weeks | {"every": WEEKLY["every"]})

    assert changed["recurrence"]["anchor"] == "2027-01-04"
    # Next Monday the next one appears.
    assert shown(session, quest).expires_at == four_o_clock(11)


def test_without_an_open_instance_the_last_one_counts(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    every_two_weeks = TWO_WEEKS | {"anchor": "2026-12-21"}
    quest = create(api, recurrence=every_two_weeks)
    complete(api, accept(api, quest))
    weekly = every_two_weeks | {"every": WEEKLY["every"]}

    changed = edit(api, quest, recurrence=weekly)

    assert changed["recurrence"]["anchor"] == "2027-01-04"
    assert len(all_of(session, quest)) == 1  # done for this week

    # Changed a week later, the next occurrence is already due.
    edit(api, quest, recurrence=changed["recurrence"] | {"every": TWO_WEEKS["every"]})
    travel(NOW + timedelta(days=7))
    edit(api, quest, recurrence=changed["recurrence"])
    [_, second] = all_of(session, quest)
    assert (second.status, second.logical_day) == (Status.OFFERED, date(2027, 1, 11))


def test_new_anchor_from_the_user_wins(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=TWO_WEEKS)
    thursdays = WEEKLY | {"anchor": "2027-01-07"}

    assert edit(api, quest, recurrence=thursdays)["recurrence"]["anchor"] == (
        "2027-01-07"
    )
    # Changing the interval again does not bring it forward either.
    changed = edit(api, quest, recurrence=thursdays | {"every": days(3)})
    assert changed["recurrence"]["anchor"] == "2027-01-07"


# --- Binding --------------------------------------------------------------------------


@pytest.mark.parametrize("binding", [MAIN, {"type": "from", "date": "2027-01-05"}])
def test_quest_from_the_pool_moves_to_the_logbook(
    api: TestClient, session: Session, binding: dict[str, Any]
) -> None:
    quest = create(api)
    assert logbook(api)["open"] == []

    changed = edit(api, quest, binding=binding, due_date="2027-01-07")

    assert (changed["is_main"], changed["can_accept"]) == (True, False)
    assert logbook(api)["open"] == ["Quest"]
    instance = shown(session, quest)
    assert instance.origin is Origin.AUTO_LOGBOOK
    assert instance.due_at == four_o_clock(8)


def test_quest_from_the_board_moves_to_the_logbook(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=WEEKLY)
    offered = shown(session, quest).id

    edit(api, quest, binding=MAIN)

    instance = shown(session, quest)
    assert (instance.id, instance.status) == (offered, Status.ACCEPTED)
    assert instance.origin is Origin.AUTO_LOGBOOK


def test_voluntary_quest_can_be_returned(api: TestClient) -> None:
    quest = create(api, binding=MAIN)
    path = f"instances/{open_id(api)}/return"
    assert refusal(api, path) == (409, "quest.cannot_return_main")

    edit(api, quest, binding=SIDE)

    assert logbook(api)["open"] == ["Quest"]
    act(api, path)
    assert logbook(api)["open"] == []


@pytest.mark.parametrize(
    "details",
    [{}, {"recurrence": COOLDOWN}, {"recurrence": WEEKLY}],
    ids=["once", "cooldown", "fixed"],
)
def test_completed_quest_does_not_come_back_as_a_main_quest(
    api: TestClient, details: dict[str, Any]
) -> None:
    quest = create(api, **details)
    complete(api, accept(api, quest))

    edit(api, quest, binding=MAIN)

    assert logbook(api) == {"open": [], "done_today": ["Quest"]}


def test_main_quest_that_is_not_visible_yet_waits(api: TestClient) -> None:
    quest = create(api, visible_from="2027-01-06")

    edit(api, quest, binding=MAIN)
    assert logbook(api)["open"] == []

    edit(api, quest, visible_from=None)
    assert logbook(api)["open"] == ["Quest"]


# --- Visible from ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "details",
    [
        {},
        {"binding": MAIN},
        {"binding": MAIN, "recurrence": COOLDOWN},
        {"recurrence": WEEKLY},
        {"binding": MAIN, "recurrence": WEEKLY},
    ],
    ids=["side", "main", "main_cooldown", "fixed", "main_fixed"],
)
def test_postponed_quest_disappears_until_its_new_day(
    api: TestClient,
    session: Session,
    travel: Callable[[datetime], None],
    details: dict[str, Any],
) -> None:
    quest = create(api, **details)
    if "binding" not in details:
        accept(api, quest)
    assert logbook(api)["open"] == ["Quest"]

    changed = edit(api, quest, visible_from="2027-01-07")

    assert changed["can_accept"] is False
    assert logbook(api)["open"] == []
    assert all_of(session, quest) == []  # does not count as skipped

    travel(NOW + timedelta(days=2))
    [changed] = api.get("/api/quests").json()
    is_main = "binding" in details
    assert logbook(api)["open"] == (["Quest"] if is_main else [])
    assert changed["can_accept"] is not is_main


@pytest.mark.parametrize("day", ["2027-01-01", "2027-01-05", None])
def test_quest_that_is_visible_today_stays(api: TestClient, day: str | None) -> None:
    quest = create(api)
    instance = accept(api, quest)

    edit(api, quest, visible_from=day)

    assert open_id(api) == instance


def test_only_a_new_day_postpones(api: TestClient) -> None:
    # Done early and reopened: open, although it was planned for later.
    quest = create(api, visible_from="2027-01-07")
    entry = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    act(api, f"instances/{entry['instance_id']}/reopen")

    edit(api, quest, name="Other", visible_from="2027-01-07")

    assert logbook(api)["open"] == ["Other"]


# --- Deadline -------------------------------------------------------------------------


def test_deadline_follows(api: TestClient, session: Session) -> None:
    quest = create(api, binding=MAIN, due_date="2027-01-07")

    edit(api, quest, due_date="2027-01-09")
    assert shown(session, quest).due_at == four_o_clock(10)

    edit(api, quest, due_date=None, binding=SIDE)
    assert shown(session, quest).due_at is None


def test_deadline_also_follows_until_a_completion_is_final(
    api: TestClient, session: Session
) -> None:
    quest = create(api, binding=MAIN, due_date="2027-01-07")
    instance = open_id(api)
    complete(api, instance)
    edit(api, quest, due_date="2027-01-09")

    act(api, f"instances/{instance}/reopen")

    assert shown(session, quest).due_at == four_o_clock(10)


# --- Kind of recurrence ---------------------------------------------------------------


def test_new_recurrence_counts_from_the_next_instance(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=WEEKLY)
    instance = accept(api, quest)

    edit(api, quest, recurrence=THREE_DAYS)

    row = shown(session, quest)
    assert (str(row.id), row.status) == (instance, Status.ACCEPTED)
    assert row.expires_at == four_o_clock(11)
    complete(api, instance)
    assert refusal(api, f"quests/{quest['id']}/accept") == (409, "quest.not_available")


def test_there_are_never_two_open_instances(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=COOLDOWN)
    instance = accept(api, quest)

    edit(api, quest, recurrence=WEEKLY, binding=MAIN)

    row = shown(session, quest)
    assert (str(row.id), row.expires_at) == (instance, four_o_clock(11))


def test_waiting_quest_appears_with_its_new_schedule(
    api: TestClient, session: Session
) -> None:
    quest = create(api)

    edit(api, quest, recurrence=WEEKLY)

    instance = shown(session, quest)
    assert (instance.status, instance.logical_day) == (
        Status.OFFERED,
        date(2027, 1, 4),
    )


# --- The past -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "Other", "size": "s", "side": {"type": "work"}},
        {"recurrence": TWO_WEEKS},
        {"recurrence": WEEKLY | {"lifespan": days(1)}},
        {"recurrence": COOLDOWN},
        {"binding": MAIN},
        {"visible_from": "2027-03-01"},
        None,  # deleted
    ],
    ids=["texts", "interval", "lifespan", "kind", "binding", "visible", "deleted"],
)
def test_snapshot_never_changes(
    api: TestClient, session: Session, changes: dict[str, Any] | None
) -> None:
    quest = create(api, side=FUN | {"kind": "rest"}, recurrence=WEEKLY, size="l")
    instance = accept(api, quest)
    complete(api, instance)

    def past() -> dict[str, Any]:
        row = saved(session, instance)
        columns = [c.key for c in inspect(QuestInstanceRow).columns]
        kept = ("snapshot_", "completed_at", "status", "origin", "logical_day")
        return {c: getattr(row, c) for c in columns if c.startswith(kept)}

    before = past()
    if changes is None:
        delete(api, quest)
    else:
        edit(api, quest, **changes)

    assert before["snapshot_name"] == "Quest"
    assert past() == before


# --- Deleting -------------------------------------------------------------------------


@pytest.mark.parametrize("action", [None, "return"], ids=["open", "returned"])
def test_quest_that_was_never_completed_is_deleted(
    api: TestClient, session: Session, action: str | None
) -> None:
    quest = create(api)
    instance = accept(api, quest)
    if action:
        act(api, f"instances/{instance}/{action}")

    delete(api, quest)

    assert api.get("/api/quests").json() == []
    assert logbook(api) == {"open": [], "done_today": []}
    assert all_of(session, quest) == []
    assert session.get(QuestRow, quest["id"]) is None


def test_completed_quest_is_archived(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=COOLDOWN)
    done = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    act(api, f"instances/{done['instance_id']}/reopen")
    complete(api, done["instance_id"])
    edit(api, quest, recurrence=WEEKLY | {"anchor": "2027-01-05"})
    other = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    act(api, f"instances/{other['instance_id']}/reopen")
    assert logbook(api) == {"open": ["Quest"], "done_today": ["Quest"]}

    delete(api, quest)

    assert api.get("/api/quests").json() == []
    # The open instance is gone, what was done today stays visible.
    assert logbook(api) == {"open": [], "done_today": ["Quest"]}
    assert shown(session, quest).status is Status.DONE
    row = session.get(QuestRow, quest["id"])
    assert row is not None
    assert row.is_active is False


def test_deleted_quest_is_gone_for_every_action(api: TestClient) -> None:
    quest = create(api)
    instance = accept(api, quest)
    complete(api, instance)
    delete(api, quest)

    not_found = {"detail": "quest.not_found"}
    path = f"/api/quests/{quest['id']}"
    for response in (api.patch(path, json={"name": "x"}), api.delete(path)):
        assert (response.status_code, response.json()) == (404, not_found)
    assert refusal(api, f"quests/{quest['id']}/accept") == (404, "quest.not_found")
    assert refusal(api, f"instances/{instance}/reopen") == (409, "quest.deleted")


# --- Safety ---------------------------------------------------------------------------


def test_strangers_cannot_change_or_delete(
    api: TestClient, app: FastAPI, session: Session, new_user: Callable[[], UserRow]
) -> None:
    quest = create(api)
    stranger = new_user()
    app.dependency_overrides[get_current_user] = lambda: stranger

    for quest_id in (quest["id"], uuid4()):
        path = f"/api/quests/{quest_id}"
        for response in (api.patch(path, json={"name": "x"}), api.delete(path)):
            assert response.status_code == 404
            assert response.json() == {"detail": "quest.not_found"}
    row = session.get(QuestRow, quest["id"])
    assert row is not None
    assert row.name == "Quest"


def test_completing_while_it_is_being_deleted(
    api: TestClient, session: Session
) -> None:
    quest = create(api)
    instance = accept(api, quest)
    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    with ThreadPoolExecutor() as threads:
        # This transaction deletes the quest, the request has to wait for it.
        session.delete(saved(session, instance))
        session.flush()
        session.delete(session.get_one(QuestRow, quest["id"]))
        session.flush()
        click = threads.submit(api.post, f"/api/instances/{instance}/complete")
        deadline = time.monotonic() + 10
        while not session.scalar(waiting) and time.monotonic() < deadline:
            time.sleep(0.02)
        waited = session.scalar(waiting) == 1
        session.commit()

    assert waited
    assert click.result().json() == {"detail": "instance.not_found"}


# --- First day ------------------------------------------------------------------------

# Today is Tuesday. That occurrence ends on the 12th, the one from Friday on the 8th.
TUESDAYS = WEEKLY | {"anchor": "2027-01-05"}
FRIDAYS = WEEKLY | {"anchor": "2027-01-01"}
FRIDAY = date(2027, 1, 1)


@pytest.mark.parametrize("accepted", [False, True])
@pytest.mark.parametrize(
    "before",
    [TUESDAYS, {"type": "once"}, THREE_DAYS],
    ids=["fixed", "once", "cooldown"],
)
def test_open_instance_follows_a_new_first_day(
    api: TestClient,
    session: Session,
    travel: Callable[[datetime], None],
    before: dict[str, Any],
    accepted: bool,
) -> None:
    quest = create(api, recurrence=before)
    if accepted:
        accept(api, quest)

    edit(api, quest, recurrence=FRIDAYS)

    instance = shown(session, quest)
    assert (instance.logical_day, instance.expires_at) == (FRIDAY, four_o_clock(8))
    assert instance.status is (Status.ACCEPTED if accepted else Status.OFFERED)

    # Done on Friday: that is this occurrence, not an extra entry.
    act(
        api,
        "log-afterwards",
        type="existing",
        quest_id=quest["id"],
        done_on="2027-01-01",
    )
    assert shown(session, quest).status is Status.DONE
    assert logbook(api) == {"open": [], "done_today": ["Quest"]}

    travel(NOW + timedelta(days=2))
    api.get("/api/board")
    assert len(all_of(session, quest)) == 1
    travel(NOW + timedelta(days=3))
    assert [offer["name"] for offer in api.get("/api/board").json()["fixed"]] == [
        "Quest"
    ]


def test_main_quest_follows_a_new_first_day(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=THREE_DAYS | {"due_within": days(1)}, binding=MAIN)

    edit(api, quest, recurrence=FRIDAYS)

    instance = shown(session, quest)
    assert (instance.logical_day, instance.expires_at) == (FRIDAY, four_o_clock(8))
    assert instance.due_at is None
    assert logbook(api)["open"] == ["Quest"]


def test_occurrence_that_would_be_over_ends_with_today(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=TUESDAYS)

    edit(api, quest, recurrence=FRIDAYS | {"lifespan": days(2)})

    instance = shown(session, quest)
    assert (instance.logical_day, instance.expires_at) == (FRIDAY, four_o_clock(6))


@pytest.mark.parametrize(
    ("before", "first_day", "end"),
    [
        (TUESDAYS, 8, 8),
        (TUESDAYS, 20, 12),  # it is over before
        ({"type": "once"}, 20, 20),
    ],
)
def test_first_day_in_the_future_replaces_what_is_open(
    api: TestClient,
    session: Session,
    travel: Callable[[datetime], None],
    before: dict[str, Any],
    first_day: int,
    end: int,
) -> None:
    quest = create(api, recurrence=before)
    accept(api, quest)
    start = date(2027, 1, first_day)

    edit(api, quest, recurrence=WEEKLY | {"anchor": start.isoformat()})

    instance = shown(session, quest)
    assert (instance.logical_day, instance.expires_at) == (
        date(2027, 1, 5),
        four_o_clock(end),
    )

    travel(NOW + timedelta(days=first_day - 5))
    [offer] = api.get("/api/board").json()["fixed"]
    assert offer["times_passed"] == 1
    [old, new] = all_of(session, quest)
    assert (old.status, new.status) == (Status.EXPIRED, Status.OFFERED)
    assert new.logical_day == start


def test_what_was_completed_today_follows_a_new_first_day(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=TUESDAYS)
    instance = accept(api, quest)
    complete(api, instance)

    edit(api, quest, recurrence=FRIDAYS)
    act(api, f"instances/{instance}/reopen")

    reopened = shown(session, quest)
    assert (reopened.logical_day, reopened.expires_at) == (FRIDAY, four_o_clock(8))


def test_what_was_done_before_the_new_occurrence_stays_as_it_was(
    api: TestClient, session: Session
) -> None:
    # Logged for Monday, but the occurrence now starts on Tuesday.
    quest = create(api, recurrence=WEEKLY)
    act(
        api,
        "log-afterwards",
        type="existing",
        quest_id=quest["id"],
        done_on="2027-01-04",
    )

    edit(api, quest, recurrence=TUESDAYS)

    [done, new] = all_of(session, quest)
    assert (done.status, done.logical_day) == (Status.DONE, date(2027, 1, 4))
    assert (new.status, new.logical_day) == (Status.OFFERED, date(2027, 1, 5))


def test_extra_entry_does_not_become_an_occurrence(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=TUESDAYS)
    act(
        api,
        "log-afterwards",
        type="existing",
        quest_id=quest["id"],
        done_on="2027-01-02",
    )

    edit(api, quest, recurrence=FRIDAYS)

    [open_one, extra] = all_of(session, quest)
    assert (open_one.status, open_one.logical_day) == (Status.OFFERED, FRIDAY)
    assert (extra.status, extra.expires_at) == (Status.DONE, None)
