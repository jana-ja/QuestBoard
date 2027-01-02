"""The table in section 4 of the concept, without the last column: what happens at the
end of the lifespan belongs to the rollover."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user
from quest_board.db.models import QuestInstanceRow, QuestRow, SideType, UserRow
from quest_board.domain.instances import Origin, Status

from .conftest import NOW
from .test_quest_rules import COOLDOWN, FUN, MAIN, WEEKLY
from .test_quests_api import create

EDITABLE = {"name", "side", "recurrence", "binding", "size", "due_date"}
THREE_DAYS = {"type": "cooldown", "after": {"amount": 3, "unit": "days"}}


def act(api: TestClient, path: str, **body: Any) -> dict[str, Any]:
    response = api.post(f"/api/{path}", json=body or None)
    assert response.is_success, response.text
    return response.json() if response.content else {}


def refusal(api: TestClient, path: str, **body: Any) -> tuple[int, str]:
    response = api.post(f"/api/{path}", json=body or None)
    return response.status_code, response.json()["detail"]


def accept(api: TestClient, quest: dict[str, Any]) -> str:
    return act(api, f"quests/{quest['id']}/accept")["instance_id"]


def logbook(api: TestClient) -> dict[str, list[str]]:
    content = api.get("/api/logbook").json()
    return {
        part: [entry["name"] for entry in content[part]]
        for part in ("open", "done_today")
    }


def open_id(api: TestClient) -> str:
    [entry] = api.get("/api/logbook").json()["open"]
    return entry["instance_id"]


def overview(api: TestClient) -> dict[str, bool]:
    return {q["name"]: q["can_accept"] for q in api.get("/api/quests").json()}


def saved(session: Session, instance_id: str) -> QuestInstanceRow:
    session.rollback()  # see what the API has committed since
    session.expire_all()
    return session.scalars(
        select(QuestInstanceRow).where(QuestInstanceRow.id == instance_id)
    ).one()


# --- Completing -----------------------------------------------------------------------


def test_side_once_is_gone_when_completed(api: TestClient) -> None:
    instance = accept(api, create(api))
    assert logbook(api) == {"open": ["Quest"], "done_today": []}
    assert overview(api) == {"Quest": False}

    act(api, f"instances/{instance}/complete")

    assert logbook(api) == {"open": [], "done_today": ["Quest"]}
    assert overview(api) == {}


def test_age_is_counted_in_logical_days(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    accept(api, create(api))
    today = date(2027, 1, 5)

    # 3:30 in Berlin, the day starts at 4:00.
    for now, expected in [
        (datetime(2027, 1, 6, 2, 30, tzinfo=UTC), today),
        (datetime(2027, 1, 6, 3, 30, tzinfo=UTC), today + timedelta(days=1)),
    ]:
        travel(now)
        content = api.get("/api/logbook").json()
        assert content["today"] == expected.isoformat()
        assert content["open"][0]["accepted_on"] == today.isoformat()


def test_side_cooldown_comes_back_after_the_cooldown(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    act(api, f"instances/{accept(api, quest)}/complete")

    travel(NOW + timedelta(days=2))
    assert overview(api) == {"Quest": False}
    assert refusal(api, f"quests/{quest['id']}/accept") == (409, "quest.not_available")

    travel(NOW + timedelta(days=3))
    assert overview(api) == {"Quest": True}
    accept(api, quest)


@pytest.mark.parametrize(
    "recurrence",
    [{"type": "once"}, COOLDOWN, WEEKLY],
    ids=["once", "cooldown", "fixed"],
)
def test_main_quest_is_completed(api: TestClient, recurrence: dict[str, Any]) -> None:
    quest = create(api, recurrence=recurrence, binding=MAIN)

    act(api, f"instances/{open_id(api)}/complete")

    assert logbook(api) == {"open": [], "done_today": ["Quest"]}
    # Until the next occurrence or the end of the cooldown.
    assert refusal(api, f"quests/{quest['id']}/accept") == (409, "quest.not_available")


def test_side_fixed_is_done_until_the_next_occurrence(api: TestClient) -> None:
    quest = create(api, recurrence=WEEKLY)
    assert overview(api) == {"Quest": True}

    act(api, f"instances/{accept(api, quest)}/complete")

    assert overview(api) == {"Quest": False}


def test_only_the_logbook_can_be_completed(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=WEEKLY)
    offered = session.scalars(
        select(QuestInstanceRow.id).where(QuestInstanceRow.quest_id == quest["id"])
    ).one()

    assert refusal(api, f"instances/{offered}/complete") == (
        409,
        "instance.not_accepted",
    )


def test_snapshot_keeps_the_past(api: TestClient, session: Session) -> None:
    quest = create(api, name="Hike", side=FUN | {"kind": "exploration"}, size="l")
    instance = accept(api, quest)
    act(api, f"instances/{instance}/complete")

    session.execute(
        update(QuestRow)
        .where(QuestRow.id == quest["id"])
        .values(name="Other", side="work", fun_kind=None, size="s")
    )
    session.commit()

    [entry] = api.get("/api/logbook").json()["done_today"]
    assert (entry["name"], entry["size"]) == ("Hike", "l")
    assert entry["side"] == {"type": "fun", "kind": "exploration"}
    row = saved(session, instance)
    assert (row.snapshot_side, row.snapshot_points) == (SideType.FUN, 3)
    assert (row.snapshot_was_main, row.snapshot_was_escalated) == (False, False)
    assert (row.completed_at, row.origin) == (NOW, Origin.BOARD)


@pytest.mark.parametrize(
    ("binding", "was_main", "was_escalated"),
    [
        ({"type": "always"}, True, False),
        ({"type": "from", "date": "2027-01-05"}, True, True),
        ({"type": "from", "date": "2027-01-06"}, False, False),
    ],
)
def test_snapshot_knows_whether_it_was_a_main_quest(
    api: TestClient,
    session: Session,
    binding: dict[str, Any],
    was_main: bool,
    was_escalated: bool,
) -> None:
    quest = create(api, binding=binding)
    instance = open_id(api) if was_main else accept(api, quest)

    act(api, f"instances/{instance}/complete")

    row = saved(session, instance)
    assert row.snapshot_was_main is was_main
    assert row.snapshot_was_escalated is was_escalated


def test_snapshot_holds_the_balance_before_the_quest(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    def complete(**details: Any) -> float | None:
        instance = accept(api, create(api, **details))
        act(api, f"instances/{instance}/complete")
        return saved(session, instance).snapshot_balance

    assert complete(size="l") == 0.5  # nothing done yet
    assert complete(side=FUN, size="m") == pytest.approx(4 / 11)  # 3 work
    assert complete() == pytest.approx(6 / 13)  # 3 work, 2 fun
    # Three days later everything counts half: 2.5 work, 1 fun.
    travel(NOW + timedelta(days=3))
    assert complete() == pytest.approx(5 / 11.5)
    # Years later nothing is left.
    travel(NOW + timedelta(days=5000))
    assert complete() == 0.5


# --- Returning ------------------------------------------------------------------------


@pytest.mark.parametrize("recurrence", [{"type": "once"}, COOLDOWN])
def test_side_quest_goes_back_to_the_pool(
    api: TestClient, session: Session, recurrence: dict[str, Any]
) -> None:
    quest = create(api, recurrence=recurrence)
    instance = accept(api, quest)

    # Accepted in the moment it was created: it has never been on the board.
    answer = act(api, f"instances/{instance}/return")

    assert answer == {"returned_to": "pool"}
    assert logbook(api) == {"open": [], "done_today": []}
    assert overview(api) == {"Quest": True}
    assert saved(session, instance).status is Status.RETURNED
    assert accept(api, quest) != instance


def test_side_fixed_goes_back_to_the_board(api: TestClient, session: Session) -> None:
    quest = create(api, recurrence=WEEKLY)
    instance = accept(api, quest)

    answer = act(api, f"instances/{instance}/return")

    assert answer == {"returned_to": "board"}
    # The same instance: it expires, and counts as skipped, only once.
    assert saved(session, instance).status is Status.OFFERED
    assert act(api, f"instances/{instance}/accept")["instance_id"] == instance


@pytest.mark.parametrize("recurrence", [{"type": "once"}, COOLDOWN, WEEKLY])
def test_main_quest_cannot_be_returned(
    api: TestClient, recurrence: dict[str, Any]
) -> None:
    create(api, recurrence=recurrence, binding=MAIN)

    assert refusal(api, f"instances/{open_id(api)}/return") == (
        409,
        "quest.cannot_return_main",
    )
    assert logbook(api)["open"] == ["Quest"]


def test_escalated_quest_cannot_be_returned(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    accept(api, create(api, binding={"type": "from", "date": "2027-01-06"}))
    [entry] = api.get("/api/logbook").json()["open"]
    assert (entry["is_main"], entry["can_return"]) == (False, True)

    travel(NOW + timedelta(days=1))

    [entry] = api.get("/api/logbook").json()["open"]
    assert (entry["is_main"], entry["can_return"]) == (True, False)
    assert refusal(api, f"instances/{entry['instance_id']}/return") == (
        409,
        "quest.cannot_return_main",
    )


# --- Reopening ------------------------------------------------------------------------


@pytest.mark.parametrize("recurrence", [{"type": "once"}, COOLDOWN, WEEKLY])
def test_reopening_undoes_completing(
    api: TestClient, session: Session, recurrence: dict[str, Any]
) -> None:
    instance = accept(api, create(api, recurrence=recurrence))
    act(api, f"instances/{instance}/complete")

    act(api, f"instances/{instance}/reopen")

    assert logbook(api) == {"open": ["Quest"], "done_today": []}
    assert overview(api) == {"Quest": False}
    assert saved(session, instance).snapshot_points is None
    act(api, f"instances/{instance}/return")
    assert overview(api) == {"Quest": True}  # no cooldown left behind


def test_reopening_ends_with_the_logical_day(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    instance = accept(api, create(api))
    act(api, f"instances/{instance}/complete")
    path = f"instances/{instance}/reopen"

    # The day changes at 4:00 in Berlin.
    travel(datetime(2027, 1, 6, 3, 0, tzinfo=UTC))
    assert logbook(api) == {"open": [], "done_today": []}
    assert refusal(api, path) == (409, "instance.done_on_another_day")

    travel(datetime(2027, 1, 6, 2, 59, tzinfo=UTC))
    assert logbook(api) == {"open": [], "done_today": ["Quest"]}
    act(api, path)


def test_only_completed_quests_can_be_reopened(api: TestClient) -> None:
    instance = accept(api, create(api))

    assert refusal(api, f"instances/{instance}/reopen") == (409, "instance.not_done")


def test_reopening_never_leads_to_two_open_instances(api: TestClient) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    first = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    second = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    act(api, f"instances/{first['instance_id']}/reopen")

    assert refusal(api, f"instances/{second['instance_id']}/reopen") == (
        409,
        "quest.already_open",
    )


# --- Accepting ------------------------------------------------------------------------


def test_accepting_twice_is_refused(api: TestClient) -> None:
    quest = create(api)
    instance = accept(api, quest)

    assert refusal(api, f"quests/{quest['id']}/accept") == (
        409,
        "quest.already_accepted",
    )
    assert refusal(api, f"instances/{instance}/accept") == (
        409,
        "instance.not_offered",
    )


def test_quest_that_is_not_visible_yet_cannot_be_accepted(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, visible_from="2027-01-06")
    assert overview(api) == {"Quest": False}
    assert refusal(api, f"quests/{quest['id']}/accept") == (409, "quest.not_available")

    travel(NOW + timedelta(days=1))
    accept(api, quest)


# --- Logging afterwards ---------------------------------------------------------------


def test_logging_something_new(api: TestClient, session: Session) -> None:
    entry = act(api, "log-afterwards", type="new", quest={"name": "Ice cream"})

    assert logbook(api) == {"open": [], "done_today": ["Ice cream"]}
    assert overview(api) == {}
    row = saved(session, entry["instance_id"])
    assert (row.status, row.origin) == (Status.DONE, Origin.LOGGED_AFTERWARDS)


@pytest.mark.parametrize(
    "details",
    [
        {},
        {"recurrence": COOLDOWN},
        {"recurrence": WEEKLY},
        {"visible_from": "2027-02-01"},
    ],
    ids=["pool", "cooldown", "on_the_board", "not_visible_yet"],
)
def test_logging_an_existing_quest(
    api: TestClient, session: Session, details: dict[str, Any]
) -> None:
    quest = create(api, **details)

    entry = act(api, "log-afterwards", type="existing", quest_id=quest["id"])

    assert logbook(api) == {"open": [], "done_today": ["Quest"]}
    assert saved(session, entry["instance_id"]).origin is Origin.LOGGED_AFTERWARDS


def test_logging_what_is_in_the_logbook_completes_it(
    api: TestClient, session: Session
) -> None:
    quest = create(api)
    instance = accept(api, quest)

    entry = act(api, "log-afterwards", type="existing", quest_id=quest["id"])

    assert entry["instance_id"] == instance
    assert saved(session, instance).origin is Origin.BOARD


def test_one_time_quest_is_logged_only_once(api: TestClient) -> None:
    body = {"type": "existing", "quest_id": create(api)["id"]}
    act(api, "log-afterwards", **body)

    assert refusal(api, "log-afterwards", **body) == (409, "quest.already_done")


# A minute later than the quest was created, as in real life.
LATER = NOW + timedelta(minutes=1)


def instances(session: Session, quest_id: str) -> list[QuestInstanceRow]:
    session.rollback()
    session.expire_all()
    mine = select(QuestInstanceRow).where(QuestInstanceRow.quest_id == quest_id)
    return list(session.scalars(mine))


@pytest.mark.parametrize(
    "details", [{}, {"binding": MAIN}, {"recurrence": WEEKLY}, {"recurrence": COOLDOWN}]
)
def test_undoing_removes_what_was_new(
    api: TestClient, session: Session, details: dict[str, Any]
) -> None:
    entry = act(api, "log-afterwards", type="new", quest={"name": "Typo", **details})

    act(api, f"instances/{entry['instance_id']}/undo-logging")

    assert logbook(api) == {"open": [], "done_today": []}
    assert overview(api) == {}
    assert instances(session, entry["quest_id"]) == []


@pytest.mark.parametrize("recurrence", [{"type": "once"}, WEEKLY])
def test_undoing_puts_an_offer_back_on_the_board(
    api: TestClient, travel: Callable[[datetime], None], recurrence: dict[str, Any]
) -> None:
    quest = create(api, recurrence=recurrence)
    before = api.get("/api/board").json()
    travel(LATER)
    entry = act(api, "log-afterwards", type="existing", quest_id=quest["id"])
    assert api.get("/api/board").json() != before

    act(api, f"instances/{entry['instance_id']}/undo-logging")

    assert api.get("/api/board").json() == before
    assert logbook(api) == {"open": [], "done_today": []}


def test_undoing_goes_back_to_the_cooldown(
    api: TestClient, session: Session, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    act(api, f"instances/{accept(api, quest)}/complete")
    travel(NOW + timedelta(days=1))
    entry = act(api, "log-afterwards", type="existing", quest_id=quest["id"])

    act(api, f"instances/{entry['instance_id']}/undo-logging")

    assert logbook(api) == {"open": [], "done_today": []}
    assert overview(api) == {"Quest": False}
    [first] = instances(session, quest["id"])
    assert first.completed_at == NOW
    travel(NOW + timedelta(days=3))
    assert overview(api) == {"Quest": True}


def test_undoing_leaves_in_the_logbook_what_was_there(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api)
    accept(api, quest)
    travel(LATER)
    log = {"type": "existing", "quest_id": quest["id"]}
    for minutes in (1, 2):  # the second time after it was logged and reopened
        travel(NOW + timedelta(minutes=minutes))
        entry = act(api, "log-afterwards", **log)
        act(api, f"instances/{entry['instance_id']}/undo-logging")
        assert logbook(api) == {"open": ["Quest"], "done_today": []}


def test_undoing_after_reopening_leaves_it_in_the_logbook(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api)
    travel(LATER)
    log = {"type": "existing", "quest_id": quest["id"]}
    entry = act(api, "log-afterwards", **log)
    act(api, f"instances/{entry['instance_id']}/reopen")
    travel(LATER + timedelta(minutes=1))
    act(api, "log-afterwards", **log)

    act(api, f"instances/{entry['instance_id']}/undo-logging")

    assert logbook(api) == {"open": ["Quest"], "done_today": []}


def test_undoing_keeps_a_new_quest_that_was_done_again(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    new = {"name": "Quest", "recurrence": THREE_DAYS}
    first = act(api, "log-afterwards", type="new", quest=new)
    travel(LATER)
    act(api, "log-afterwards", type="existing", quest_id=first["quest_id"])

    act(api, f"instances/{first['instance_id']}/undo-logging")

    assert logbook(api) == {"open": [], "done_today": ["Quest"]}


def test_undoing_ends_with_the_logical_day(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    entry = act(api, "log-afterwards", type="new", quest={"name": "Ice cream"})
    travel(NOW + timedelta(days=1))
    assert refusal(api, f"instances/{entry['instance_id']}/undo-logging") == (
        409,
        "instance.done_on_another_day",
    )


# --- Reading --------------------------------------------------------------------------


def test_most_urgent_quest_comes_first(api: TestClient) -> None:
    create(api, name="no date", binding=MAIN)
    create(api, name="later", binding=MAIN, due_date="2027-01-09")
    create(api, name="soon", binding=MAIN, due_date="2027-01-05")

    assert logbook(api)["open"] == ["soon", "later", "no date"]


def test_quest_is_overdue_after_its_last_day(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    create(api, binding=MAIN, due_date="2027-01-05")

    def entry() -> tuple[str, bool]:
        [entry] = api.get("/api/logbook").json()["open"]
        return entry["due_date"], entry["is_overdue"]

    assert entry() == ("2027-01-05", False)
    travel(datetime(2027, 1, 6, 3, 0, tzinfo=UTC))
    assert entry() == ("2027-01-05", True)


def test_fixed_schedule_shows_its_last_day(api: TestClient) -> None:
    create(api, recurrence=WEEKLY, binding=MAIN)

    [entry] = api.get("/api/logbook").json()["open"]
    assert entry["available_until"] == date(2027, 1, 10).isoformat()


# --- Safety ---------------------------------------------------------------------------


def test_strangers_see_and_change_nothing(
    api: TestClient, app: FastAPI, new_user: Callable[[], UserRow]
) -> None:
    quest = create(api)
    instance = accept(api, quest)
    stranger = new_user()
    app.dependency_overrides[get_current_user] = lambda: stranger

    assert logbook(api) == {"open": [], "done_today": []}
    for action in ("accept", "complete", "return", "reopen"):
        path = f"instances/{instance}/{action}"
        assert refusal(api, path) == (404, "instance.not_found")
    for path, body in (
        (f"quests/{quest['id']}/accept", {}),
        ("log-afterwards", {"type": "existing", "quest_id": quest["id"]}),
    ):
        assert refusal(api, path, **body) == (404, "quest.not_found")


def test_unknown_ids_are_not_found(api: TestClient) -> None:
    assert refusal(api, f"instances/{uuid4()}/complete") == (404, "instance.not_found")
    assert refusal(api, f"quests/{uuid4()}/accept") == (404, "quest.not_found")


@pytest.mark.parametrize("action", ["accept", "complete"])
def test_two_clicks_at_the_same_time_count_once(
    api: TestClient, session: Session, action: str
) -> None:
    quest = create(api)
    path = f"/api/quests/{quest['id']}/accept"
    if action == "complete":
        path = f"/api/instances/{accept(api, quest)}/complete"

    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    with ThreadPoolExecutor() as threads:
        # Hold the quest until both requests are really waiting for it.
        session.execute(
            select(QuestRow.id).where(QuestRow.id == quest["id"]).with_for_update()
        )
        clicks = [threads.submit(api.post, path) for _ in range(2)]
        deadline = time.monotonic() + 10
        while (session.scalar(waiting) or 0) < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        both_waited = session.scalar(waiting) == 2
        session.rollback()

    assert both_waited
    assert sorted(click.result().status_code for click in clicks) == [200, 409]


# --- Why a quest cannot be accepted ---------------------------------------------------


def blocked(api: TestClient) -> tuple[str, str | None] | None:
    """What the overview says about the only quest."""
    [quest] = api.get("/api/quests").json()
    assert quest["can_accept"] is (quest["blocked"] is None)
    return quest["blocked"] and (quest["blocked"]["reason"], quest["blocked"]["until"])


def test_accepted_quest_is_in_the_logbook(api: TestClient) -> None:
    quest = create(api)
    assert blocked(api) is None

    instance = accept(api, quest)
    assert blocked(api) == ("accepted", None)

    act(api, f"instances/{instance}/return")
    assert blocked(api) is None


def test_quest_in_its_cooldown_says_when_it_is_back(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    act(api, f"instances/{accept(api, quest)}/complete")
    assert blocked(api) == ("cooldown", "2027-01-08")

    travel(NOW + timedelta(days=3))
    assert blocked(api) is None


@pytest.mark.parametrize(
    ("visible_from", "expected"),
    [
        ("2027-01-07", ("cooldown", "2027-01-08")),
        ("2027-01-08", ("postponed", "2027-01-08")),
        ("2027-01-20", ("postponed", "2027-01-20")),
    ],
)
def test_the_later_of_cooldown_and_postponing_counts(
    api: TestClient, visible_from: str, expected: tuple[str, str]
) -> None:
    quest = create(api, recurrence=THREE_DAYS)
    act(api, f"instances/{accept(api, quest)}/complete")

    changes = {"recurrence": THREE_DAYS, "visible_from": visible_from}
    body = {k: v for k, v in quest.items() if k in EDITABLE} | changes
    response = api.patch(f"/api/quests/{quest['id']}", json=body)

    assert response.is_success, response.text
    assert blocked(api) == expected


@pytest.mark.parametrize("recurrence", [{"type": "once"}, WEEKLY])
def test_postponed_quest_says_when_it_appears(
    api: TestClient, recurrence: dict[str, Any]
) -> None:
    create(api, recurrence=recurrence, visible_from="2027-01-20")
    assert blocked(api) == ("postponed", "2027-01-20")


def test_fixed_quest_says_when_it_comes_again(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    recurrence = WEEKLY | {
        "anchor": "2027-01-06",
        "lifespan": {"amount": 2, "unit": "days"},
    }
    quest = create(api, recurrence=recurrence)
    assert blocked(api) == ("next_occurrence", "2027-01-06")  # tomorrow

    travel(NOW + timedelta(days=1))
    assert blocked(api) is None  # on the board
    act(api, f"instances/{accept(api, quest)}/complete")
    assert blocked(api) == ("next_occurrence", "2027-01-13")

    travel(NOW + timedelta(days=8))
    assert blocked(api) is None
    travel(NOW + timedelta(days=10))  # not accepted and gone from the board
    assert blocked(api) == ("next_occurrence", "2027-01-20")
