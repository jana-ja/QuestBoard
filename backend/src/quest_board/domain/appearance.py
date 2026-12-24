"""When a quest appears and where: on the board or in the logbook."""

from datetime import date, datetime
from typing import NamedTuple, assert_never

from quest_board.domain.calendar import UserCalendar, add, current_occurrence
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
        case Once():
            due_day = quest.due_date
        case Cooldown(due_within=due_within):
            due_day = add(today, due_within) if due_within else None
        case _ as unreachable:
            assert_never(unreachable)

    if not main:
        return None
    # The due day itself still counts.
    due_at = calendar.end_of(due_day) if due_day else None
    return Appearance(True, logical_day=today, shown_from=now, due_at=due_at)
