"""When a quest appears and where: on the board or in the logbook."""

from datetime import date, datetime
from typing import NamedTuple, assert_never

from quest_board.domain.calendar import UserCalendar, add, current_occurrence
from quest_board.domain.instances import Status
from quest_board.domain.quests import (
    Always,
    Cooldown,
    Fixed,
    From,
    NotBinding,
    Once,
    QuestDetails,
)


def is_main(quest: QuestDetails, day: date) -> bool:
    """Main or side is never stored, it follows from the binding on that day."""
    match quest.binding:
        case NotBinding():
            return False
        case Always():
            return True
        case From(date=start):
            return day >= start
        case _ as unreachable:
            assert_never(unreachable)


class Appearance(NamedTuple):
    in_logbook: bool  # otherwise on the board
    logical_day: date
    shown_from: datetime
    expires_at: datetime | None = None
    due_at: datetime | None = None


def first_appearance(
    quest: QuestDetails, now: datetime, calendar: UserCalendar
) -> Appearance | None:
    """How a new quest appears right away, None if it has to wait.

    Main quests go to the logbook. Side quests with a fixed schedule go to the board,
    all others wait in the pool until they are drawn.
    """
    today = calendar.day_of(now)
    if quest.visible_from and today < quest.visible_from:
        return None

    main = is_main(quest, today)
    match quest.recurrence:
        case Fixed() as fixed:
            occurrence = current_occurrence(fixed, today)
            if occurrence is None:
                return None
            # As if the quest had been there when the occurrence started.
            return Appearance(
                in_logbook=main,
                logical_day=occurrence.first_day,
                shown_from=calendar.start_of(occurrence.first_day),
                expires_at=calendar.start_of(occurrence.end),
            )
        case Once() | Cooldown():
            if not main:
                return None
            return Appearance(
                in_logbook=True,
                logical_day=today,
                shown_from=now,
                due_at=due_at(quest, today, calendar),
            )
        case _ as unreachable:
            assert_never(unreachable)


def due_at(
    quest: QuestDetails, appeared: date, calendar: UserCalendar
) -> datetime | None:
    """When a quest that appeared on this day is overdue."""
    match quest.recurrence:
        case Once():
            due_day = quest.due_date
        case Cooldown(due_within=due_within):
            due_day = add(appeared, due_within) if due_within else None
        case Fixed():
            due_day = None  # it expires instead
        case _ as unreachable:
            assert_never(unreachable)
    # The due day itself still counts.
    return calendar.end_of(due_day) if due_day else None


def can_accept(
    quest: QuestDetails, open_status: Status | None, last_done: date | None, today: date
) -> bool:
    """Whether the quest can be taken into the logbook now."""
    if open_status is not None:
        return open_status is Status.OFFERED
    if quest.visible_from and today < quest.visible_from:
        return False
    match quest.recurrence:
        case Once():
            return last_done is None
        case Cooldown(after=after):
            return last_done is None or add(last_done, after) <= today
        case Fixed():
            return False  # only while an occurrence is on the board
        case _ as unreachable:
            assert_never(unreachable)
