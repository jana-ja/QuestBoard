"""Section 8 of the concept: changing the time zone or the start of the day neither
repeats nor skips a day."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from quest_board.api.dependencies import get_current_user
from quest_board.db.models import UserRow
from quest_board.db.session import SessionDep
from quest_board.domain.instances import Status

from .conftest import NOW
from .test_editing_api import all_of, complete, days
from .test_logbook_api import THREE_DAYS, accept, act, logbook
from .test_quest_rules import MAIN
from .test_quests_api import create
from .test_rollover import DAILY, history, user_of

Travel = Callable[[datetime], None]

BERLIN = {"time_zone": "Europe/Berlin", "day_start": "04:00"}
# At NOW it is the 5th at 1:00 there, which is still the 4th.
LOS_ANGELES = BERLIN | {"time_zone": "America/Los_Angeles"}
AUCKLAND = BERLIN | {"time_zone": "Pacific/Auckland"}
# The 5th in Berlin, but already the 6th at 6:00 in Auckland.
EVENING = datetime(2027, 1, 5, 17, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def user_id(app: FastAPI) -> UUID:
    """The user is read again for every request, like in production."""
    user_id = user_of(app).id

    async def read(session: SessionDep) -> UserRow:
        return await session.get_one(UserRow, user_id)

    app.dependency_overrides[get_current_user] = read
    return user_id


def save(api: TestClient, profile: dict[str, str]) -> None:
    response = api.put("/api/profile", json=profile)
    assert response.status_code == 200, response.text


def today(api: TestClient) -> str:
    return api.get("/api/board").json()["today"]


def pool(api: TestClient) -> list[str]:
    return [entry["instance_id"] for entry in api.get("/api/board").json()["pool"]]


def last_rollover(session: Session, user_id: UUID) -> date | None:
    session.rollback()
    session.expire_all()
    return session.get_one(UserRow, user_id).last_rollover_day


# --- Reading and saving ---------------------------------------------------------------


def test_profile_is_saved(api: TestClient) -> None:
    before = api.get("/api/profile").json()
    assert before == {"time_zone": "Europe/Berlin", "day_start": "04:00:00"}

    save(api, {"time_zone": "Asia/Tokyo", "day_start": "05:30"})

    after = api.get("/api/profile").json()
    assert after == {"time_zone": "Asia/Tokyo", "day_start": "05:30:00"}


@pytest.mark.parametrize("day_start", ["00:00", "12:00"])
def test_earliest_and_latest_start(api: TestClient, day_start: str) -> None:
    save(api, BERLIN | {"day_start": day_start})


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("time_zone", "Europe/Atlantis", "profile.unknown_time_zone"),
        ("time_zone", "../etc/passwd", "profile.unknown_time_zone"),
        ("time_zone", "", "profile.unknown_time_zone"),
        ("day_start", "12:01", "profile.invalid_day_start"),
        ("day_start", "04:00:30", "profile.invalid_day_start"),
        ("day_start", "04:00Z", "profile.invalid_day_start"),
        ("day_start", "", "time_parsing"),
    ],
)
def test_invalid_values_are_refused(
    api: TestClient, field: str, value: str, code: str
) -> None:
    response = api.put("/api/profile", json=BERLIN | {field: value})

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert (error["loc"], error["type"]) == (["body", field], code)
    assert api.get("/api/profile").json()["time_zone"] == "Europe/Berlin"


# --- Today becomes tomorrow -----------------------------------------------------------


def test_day_jumps_forward(
    api: TestClient, session: Session, user_id: UUID, travel: Travel
) -> None:
    travel(EVENING)
    done = create(api, name="done", recurrence=DAILY)
    left = create(api, name="left", recurrence=DAILY)
    complete(api, accept(api, done))

    travel(EVENING + timedelta(minutes=1))
    save(api, AUCKLAND)

    # Done on the 5th, so the one of the 6th is still to be done.
    assert today(api) == "2027-01-06"
    assert history(session, done) == [(5, Status.DONE), (6, Status.OFFERED)]
    assert history(session, left) == [(5, Status.EXPIRED), (6, Status.OFFERED)]
    assert logbook(api) == {"open": [], "done_today": []}

    # The 7th begins at 4:00 in Auckland, that is 15:00 UTC on the 6th.
    travel(datetime(2027, 1, 6, 14, 59, tzinfo=UTC))
    assert today(api) == "2027-01-06"
    travel(datetime(2027, 1, 6, 15, 0, tzinfo=UTC))
    assert today(api) == "2027-01-07"
    assert history(session, left)[-2:] == [(6, Status.EXPIRED), (7, Status.OFFERED)]
    assert last_rollover(session, user_id) == date(2027, 1, 7)


# --- Today becomes yesterday ----------------------------------------------------------


def test_day_jumps_back(
    api: TestClient, session: Session, user_id: UUID, travel: Travel
) -> None:
    done = create(api, name="done", recurrence=DAILY)
    left = create(api, name="left", recurrence=DAILY)
    create(api, name="pool")
    instance = accept(api, done)
    complete(api, instance)
    offers = pool(api)

    save(api, LOS_ANGELES)

    # It stays the 5th: nothing appears or disappears.
    assert today(api) == "2027-01-05"
    assert logbook(api)["done_today"] == ["done"]
    assert pool(api) == offers
    act(api, f"instances/{instance}/reopen")
    complete(api, instance)

    # What is new on this long day belongs to the 5th as well.
    new = create(api, name="new", recurrence=DAILY)

    # Until 4:00 on the 6th in Los Angeles, not in Berlin.
    travel(datetime(2027, 1, 6, 11, 59, tzinfo=UTC))
    assert today(api) == "2027-01-05"
    assert pool(api) == offers
    assert logbook(api)["done_today"] == ["done"]
    travel(datetime(2027, 1, 6, 12, 0, tzinfo=UTC))
    assert today(api) == "2027-01-06"
    assert history(session, done) == [(5, Status.DONE), (6, Status.OFFERED)]
    for quest in (left, new):
        assert history(session, quest) == [(5, Status.EXPIRED), (6, Status.OFFERED)]
    assert last_rollover(session, user_id) == date(2027, 1, 6)


# --- Only the hour changes ------------------------------------------------------------


@pytest.mark.parametrize(("day_start", "utc_hour"), [("02:00", 1), ("09:00", 8)])
def test_occurrence_ends_at_the_new_start(
    api: TestClient, session: Session, travel: Travel, day_start: str, utc_hour: int
) -> None:
    quest = create(api, recurrence=DAILY)
    save(api, BERLIN | {"day_start": day_start})

    change = datetime(2027, 1, 6, utc_hour, tzinfo=UTC)
    travel(change - timedelta(minutes=1))
    api.get("/api/board")
    assert history(session, quest) == [(5, Status.OFFERED)]
    travel(change)
    api.get("/api/board")
    assert history(session, quest) == [(5, Status.EXPIRED), (6, Status.OFFERED)]


def test_deadline_keeps_its_day(api: TestClient) -> None:
    create(api, binding=MAIN, due_date="2027-01-08")
    recurrence = THREE_DAYS | {"due_within": days(1)}
    create(api, recurrence=recurrence, binding=MAIN)

    for profile in (LOS_ANGELES, AUCKLAND, BERLIN | {"day_start": "00:00"}):
        save(api, profile)
        entries = api.get("/api/logbook").json()["open"]
        assert [e["due_date"] for e in entries] == ["2027-01-06", "2027-01-08"]


def test_completed_today_keeps_its_end(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=DAILY)
    instance = accept(api, quest)
    complete(api, instance)
    save(api, BERLIN | {"day_start": "02:00"})
    act(api, f"instances/{instance}/reopen")

    travel(datetime(2027, 1, 6, 1, 0, tzinfo=UTC))
    api.get("/api/board")

    assert history(session, quest) == [(5, Status.EXPIRED), (6, Status.OFFERED)]


# --- Changing it again and again ------------------------------------------------------


def test_every_day_comes_exactly_once(
    api: TestClient, session: Session, travel: Travel
) -> None:
    quest = create(api, recurrence=DAILY)
    seen: list[str] = []
    profiles = [
        LOS_ANGELES,
        BERLIN,
        AUCKLAND,
        BERLIN | {"day_start": "12:00"},
        BERLIN | {"day_start": "00:00"},
        LOS_ANGELES,
        BERLIN,
    ]
    for step in range(48):  # every 5 hours for ten days
        travel(NOW + timedelta(hours=5 * step))
        if step % 3 == 0:
            save(api, profiles[step // 3 % len(profiles)])
        seen.append(today(api))

    expected = [f"2027-01-{day:02}" for day in range(5, int(seen[-1][-2:]) + 1)]
    assert seen == sorted(seen)
    assert list(dict.fromkeys(seen)) == expected
    logical_days = [i.logical_day.isoformat() for i in all_of(session, quest)]
    assert logical_days == expected


def test_saving_the_same_values_changes_nothing(
    api: TestClient, session: Session, user_id: UUID
) -> None:
    save(api, BERLIN)
    assert session.get_one(UserRow, user_id).anchor_day is None

    save(api, LOS_ANGELES)
    session.expire_all()
    session.rollback()
    assert session.get_one(UserRow, user_id).anchor_day == date(2027, 1, 5)
