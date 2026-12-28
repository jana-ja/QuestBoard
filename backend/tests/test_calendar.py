from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from quest_board.domain.calendar import (
    Occurrence,
    UserCalendar,
    add,
    current_occurrence,
    next_occurrence_day,
)
from quest_board.domain.quests import Fixed, Timespan, TimeUnit

BERLIN = UserCalendar(ZoneInfo("Europe/Berlin"), time(4, 0))


def span(amount: int, unit: str) -> Timespan:
    return Timespan(amount=amount, unit=TimeUnit(unit))


@pytest.mark.parametrize(
    ("utc", "day"),
    [
        # In winter 4:00 in Berlin is 3:00 UTC, in summer 2:00 UTC.
        (datetime(2027, 1, 5, 2, 59, tzinfo=UTC), date(2027, 1, 4)),
        (datetime(2027, 1, 5, 3, 0, tzinfo=UTC), date(2027, 1, 5)),
        (datetime(2027, 7, 5, 1, 59, tzinfo=UTC), date(2027, 7, 4)),
        (datetime(2027, 7, 5, 2, 0, tzinfo=UTC), date(2027, 7, 5)),
    ],
)
def test_day_starts_at_four(utc: datetime, day: date) -> None:
    assert BERLIN.day_of(utc) == day


@pytest.mark.parametrize(
    "day", [date(2027, 1, 4), date(2027, 3, 28), date(2027, 10, 31)]
)
def test_start_and_end_of_a_day(day: date) -> None:
    # The last two are the days on which the clocks change.
    start, end = BERLIN.start_of(day), BERLIN.end_of(day)

    assert start.astimezone(BERLIN.time_zone).time() == time(4, 0)
    assert BERLIN.day_of(start) == day
    assert BERLIN.day_of(end) == add(day, span(1, "days"))


@pytest.mark.parametrize("hour", range(24))
@pytest.mark.parametrize(
    ("time_zone", "day_start"),
    [
        ("Pacific/Kiritimati", time(0, 0)),
        ("Asia/Tokyo", time(4, 0)),
        ("Europe/Berlin", time(12, 0)),
        ("Europe/Berlin", time(0, 0)),
        ("America/Los_Angeles", time(4, 0)),
    ],
)
def test_changed_calendar_has_no_gaps(
    hour: int, time_zone: str, day_start: time
) -> None:
    now = datetime(2027, 1, 5, hour, 30, tzinfo=UTC)
    calendar = BERLIN.changed(ZoneInfo(time_zone), day_start, now)
    today = calendar.day_of(now)

    assert today - BERLIN.day_of(now) in (timedelta(0), timedelta(days=1))
    # What was done just before keeps its day.
    earlier = now - timedelta(seconds=1)
    assert calendar.day_of(earlier) == BERLIN.day_of(earlier)
    for day in (today + timedelta(days=n) for n in range(4)):
        start, end = calendar.start_of(day), calendar.end_of(day)
        assert start < end
        assert calendar.day_of(start) == day
        assert calendar.day_of(end - timedelta(microseconds=1)) == day


@pytest.mark.parametrize(
    ("day", "timespan", "expected"),
    [
        (date(2027, 1, 4), span(3, "days"), date(2027, 1, 7)),
        (date(2027, 1, 4), span(2, "weeks"), date(2027, 1, 18)),
        (date(2027, 1, 31), span(1, "months"), date(2027, 2, 28)),
        (date(2027, 12, 15), span(1, "months"), date(2028, 1, 15)),
        (date(2028, 2, 29), span(1, "years"), date(2029, 2, 28)),
    ],
)
def test_adding_timespans(day: date, timespan: Timespan, expected: date) -> None:
    assert add(day, timespan) == expected


@pytest.mark.parametrize(
    ("every", "lifespan", "anchor", "today", "expected"),
    [
        # Not started yet, first day, last day, next one.
        ("1 weeks", None, "2027-01-04", "2027-01-03", None),
        ("1 weeks", None, "2027-01-04", "2027-01-04", ("2027-01-04", "2027-01-11")),
        ("1 weeks", None, "2027-01-04", "2027-01-10", ("2027-01-04", "2027-01-11")),
        ("1 weeks", None, "2027-01-04", "2027-01-11", ("2027-01-11", "2027-01-18")),
        # With a lifespan there is a gap until the next one.
        ("1 weeks", "2 days", "2027-01-04", "2027-01-05", ("2027-01-04", "2027-01-06")),
        ("1 weeks", "2 days", "2027-01-04", "2027-01-06", None),
        ("3 days", None, "2027-01-04", "2027-01-08", ("2027-01-07", "2027-01-10")),
        # Short months do not move the 31st for good.
        ("1 months", None, "2027-01-31", "2027-02-27", ("2027-01-31", "2027-02-28")),
        ("1 months", None, "2027-01-31", "2027-03-30", ("2027-02-28", "2027-03-31")),
        ("1 months", None, "2027-01-31", "2027-03-31", ("2027-03-31", "2027-04-30")),
        ("1 years", None, "2027-05-10", "2029-05-09", ("2028-05-10", "2029-05-10")),
        ("1 years", None, "2027-05-10", "2029-05-10", ("2029-05-10", "2030-05-10")),
    ],
)
def test_current_occurrence(
    every: str,
    lifespan: str | None,
    anchor: str,
    today: str,
    expected: tuple[str, str] | None,
) -> None:
    def parse(text: str) -> Timespan:
        amount, unit = text.split()
        return span(int(amount), unit)

    fixed = Fixed(
        every=parse(every),
        anchor=date.fromisoformat(anchor),
        lifespan=parse(lifespan) if lifespan else None,
    )

    assert current_occurrence(fixed, date.fromisoformat(today)) == (
        expected and Occurrence(*map(date.fromisoformat, expected))
    )


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2027, 1, 30), date(2027, 1, 31)),  # before the first time
        (date(2027, 1, 31), date(2027, 2, 28)),  # not the one of today
        (date(2027, 2, 27), date(2027, 2, 28)),
        (date(2027, 2, 28), date(2027, 3, 31)),
    ],
)
def test_next_occurrence_is_after_today(today: date, expected: date) -> None:
    fixed = Fixed(every=span(1, "months"), anchor=date(2027, 1, 31))
    assert next_occurrence_day(fixed, today) == expected
