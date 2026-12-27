"""Logging afterwards: for which day, and what it means for an open instance."""

from datetime import date, datetime, timedelta
from typing import assert_never

from quest_board.domain.calendar import UserCalendar, add
from quest_board.domain.errors import InvalidInputError
from quest_board.domain.quests import Cooldown, Fixed, Once, QuestDetails

DAYS_BACK = 7


def loggable_days(today: date) -> list[date]:
    """Today comes first."""
    return [today - timedelta(days=n) for n in range(DAYS_BACK + 1)]


def moment_of(done_on: date | None, now: datetime, calendar: UserCalendar) -> datetime:
    """The moment that counts as the completion.

    Nobody is asked for the time of a day in the past. Its last moment is used: the
    balance then includes everything that was done on that day.
    """
    today = calendar.day_of(now)
    if done_on is None or done_on == today:
        return now
    if done_on not in loggable_days(today):
        raise InvalidInputError(
            "log.day_out_of_range", "Only today and the days before", "done_on"
        )
    return calendar.end_of(done_on) - timedelta(microseconds=1)


def completes_open(
    quest: QuestDetails, appeared: date, done_on: date, today: date
) -> bool:
    """Whether something done on this day settles the instance that is open now.

    Otherwise the quest would have come back in the meantime anyway, and the open
    instance is already the next one.
    """
    match quest.recurrence:
        case Once():
            return True
        case Cooldown(after=after):
            return appeared <= done_on or add(done_on, after) > today
        case Fixed():
            return appeared <= done_on
        case _ as unreachable:
            assert_never(unreachable)
