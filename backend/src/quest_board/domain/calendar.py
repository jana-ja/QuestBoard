"""Calculating with days. Pure functions: "now" always comes in as a parameter."""

from calendar import monthrange
from datetime import UTC, date, datetime, time, timedelta
from typing import NamedTuple
from zoneinfo import ZoneInfo

from quest_board.domain.quests import Fixed, Timespan, TimeUnit


class UserCalendar(NamedTuple):
    """A user's logical day: it starts at 4:00, for example, not at midnight."""

    time_zone: ZoneInfo
    day_start: time

    def day_of(self, moment: datetime) -> date:
        """The logical day: at 2 in the morning it is still yesterday."""
        local = moment.astimezone(self.time_zone).replace(tzinfo=None)
        start = timedelta(hours=self.day_start.hour, minutes=self.day_start.minute)
        return (local - start).date()

    def start_of(self, day: date) -> datetime:
        return datetime.combine(day, self.day_start, self.time_zone).astimezone(UTC)

    def end_of(self, day: date) -> datetime:
        return self.start_of(day + timedelta(days=1))


def add(day: date, span: Timespan, times: int = 1) -> date:
    amount = span.amount * times
    match span.unit:
        case TimeUnit.DAYS:
            return day + timedelta(days=amount)
        case TimeUnit.WEEKS:
            return day + timedelta(weeks=amount)
        case TimeUnit.MONTHS:
            return _add_months(day, amount)
        case TimeUnit.YEARS:
            return _add_months(day, amount * 12)


def _add_months(day: date, months: int) -> date:
    years, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month + 1
    # January 31 plus one month is the last day of February.
    return date(year, month, min(day.day, monthrange(year, month)[1]))


class Occurrence(NamedTuple):
    first_day: date
    end: date  # the first day on which it is gone


def current_occurrence(fixed: Fixed, today: date) -> Occurrence | None:
    """The occurrence that is alive today, None between two of them."""
    latest = latest_occurrence(fixed, today)
    return latest if latest and today < latest.end else None


def latest_occurrence(fixed: Fixed, today: date) -> Occurrence | None:
    """The last one that has started, alive or not. None before the first one."""
    if today < fixed.anchor:
        return None
    # Always counted from the anchor: a quest on the 31st stays on the 31st after a
    # short month.
    times = _elapsed(fixed.anchor, today, fixed.every)
    first_day = add(fixed.anchor, fixed.every, times)
    end = (
        add(first_day, fixed.lifespan)
        if fixed.lifespan
        else add(fixed.anchor, fixed.every, times + 1)
    )
    return Occurrence(first_day, end)


def next_occurrence_day(fixed: Fixed, today: date) -> date:
    """The first day of the next occurrence, not counting one that is alive today."""
    if today < fixed.anchor:
        return fixed.anchor
    times = _elapsed(fixed.anchor, today, fixed.every)
    return add(fixed.anchor, fixed.every, times + 1)


def _elapsed(start: date, end: date, span: Timespan) -> int:
    """How many whole timespans fit between two days."""
    match span.unit:
        case TimeUnit.DAYS:
            return (end - start).days // span.amount
        case TimeUnit.WEEKS:
            return (end - start).days // (span.amount * 7)
        case TimeUnit.MONTHS | TimeUnit.YEARS:
            months = (end.year - start.year) * 12 + end.month - start.month
            size = span.amount * (12 if span.unit is TimeUnit.YEARS else 1)
            times = months // size
            # In the right month, but the day has not come yet.
            return times - 1 if add(start, span, times) > end else times
