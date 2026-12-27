"""When a quest appears and where: on the board or in the logbook."""

from datetime import date, datetime
from enum import StrEnum
from typing import NamedTuple, assert_never

from quest_board.domain.calendar import (
    UserCalendar,
    add,
    current_occurrence,
    next_occurrence_day,
)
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


def appearance(
    quest: QuestDetails,
    now: datetime,
    calendar: UserCalendar,
    *,
    last_shown: date | None = None,
    last_done: date | None = None,
) -> Appearance | None:
    """How a quest without an open instance appears now, None if it has to wait.

    Main quests go to the logbook. Side quests with a fixed schedule go to the board,
    all others wait in the pool until they are drawn. "last_shown" is the day of the
    last occurrence and only matters for a fixed schedule.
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
            if any(d and d >= occurrence.first_day for d in (last_shown, last_done)):
                return None  # this occurrence was already there
            # As if the quest had been there when the occurrence started.
            return Appearance(
                in_logbook=main,
                logical_day=occurrence.first_day,
                shown_from=calendar.start_of(occurrence.first_day),
                expires_at=calendar.start_of(occurrence.end),
            )
        case Once() | Cooldown():
            if not main or not can_accept(quest, None, last_done, today):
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


class BlockReason(StrEnum):
    ACCEPTED = "accepted"  # already in the logbook
    DONE = "done"  # a one-time quest that is completed
    POSTPONED = "postponed"  # "visible_from" is still to come
    COOLDOWN = "cooldown"
    NEXT_OCCURRENCE = "next_occurrence"  # a fixed schedule, not on the board now


class Block(NamedTuple):
    """Why a quest cannot be taken into the logbook now."""

    reason: BlockReason
    until: date | None = None  # the first day on which this is over


def blocked_by(
    quest: QuestDetails, open_status: Status | None, last_done: date | None, today: date
) -> Block | None:
    """What keeps the quest from being accepted now, None if nothing does."""
    if open_status is not None:
        if open_status is Status.OFFERED:
            return None
        return Block(BlockReason.ACCEPTED)

    postponed = (
        Block(BlockReason.POSTPONED, quest.visible_from)
        if quest.visible_from and today < quest.visible_from
        else None
    )
    match quest.recurrence:
        case Once():
            return Block(BlockReason.DONE) if last_done else postponed
        case Cooldown(after=after):
            back = add(last_done, after) if last_done else today
            if back <= today or (quest.visible_from and back <= quest.visible_from):
                return postponed
            return Block(BlockReason.COOLDOWN, back)  # the later of the two
        case Fixed() as fixed:
            # Only while an occurrence is on the board, and then it has an instance.
            return postponed or Block(
                BlockReason.NEXT_OCCURRENCE, next_occurrence_day(fixed, today)
            )
        case _ as unreachable:
            assert_never(unreachable)


def can_accept(
    quest: QuestDetails, open_status: Status | None, last_done: date | None, today: date
) -> bool:
    """Whether the quest can be taken into the logbook now."""
    return blocked_by(quest, open_status, last_done, today) is None
