"""Changing and deleting quests (concept, section 6).

Changes apply at once to everything that is open or still to come. The past stays: this
module never touches a snapshot.
"""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.db.mapping import read_quest, write_details
from quest_board.db.models import QuestInstanceRow, UserRow
from quest_board.domain.appearance import appearance, blocked_by, due_at, is_main
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.editing import (
    apply_changes,
    has_new_start,
    is_postponed,
    move_anchor,
    new_end,
    occurrence_after_new_start,
)
from quest_board.domain.instances import OPEN, Origin, Status
from quest_board.domain.quests import Fixed, QuestChanges, QuestDetails
from quest_board.services.quests import (
    QuestState,
    accept,
    build_instance,
    calendar_of,
    completed_or_logged_at,
    last_completion,
    lock_quest,
    open_instance,
)


async def update_quest(
    session: AsyncSession,
    user: UserRow,
    quest_id: UUID,
    changes: QuestChanges,
    now: datetime,
) -> QuestState:
    calendar = calendar_of(user)
    today = calendar.day_of(now)
    row = await lock_quest(session, user, quest_id)

    # Only occurrences of a fixed schedule expire.
    last_shown = await session.scalar(
        select(func.max(QuestInstanceRow.logical_day)).where(
            QuestInstanceRow.quest_id == quest_id,
            QuestInstanceRow.expires_at.is_not(None),
        )
    )
    old = read_quest(row)
    wanted = apply_changes(old, changes)
    new = move_anchor(old, wanted, last_shown)
    write_details(row, new)

    # What was completed or logged today can still be undone, so its dates have to
    # follow too.
    current = await session.scalars(
        select(QuestInstanceRow).where(
            QuestInstanceRow.quest_id == quest_id,
            or_(
                QuestInstanceRow.status.in_(OPEN),
                and_(
                    completed_or_logged_at() >= calendar.start_of(today),
                    # That occurrence was over, undoing does not open it again.
                    QuestInstanceRow.status_before_logging.is_distinct_from(
                        Status.EXPIRED
                    ),
                ),
            ),
        )
    )
    for instance in current:
        instance.due_at = due_at(new, instance.logical_day, calendar)
        end = new_end(old, new, instance.logical_day, today)
        if instance.expires_at and end:
            instance.expires_at = calendar.start_of(end)
        if has_new_start(old, wanted) and not _is_outdated_offer(instance, new):
            _follow_new_start(instance, new, calendar, today)

    done_at = await last_completion(session, quest_id)
    last_done = calendar.day_of(done_at) if done_at else None
    instance = await open_instance(session, quest_id)
    if instance and (
        is_postponed(old, new, today) or _is_outdated_offer(instance, new)
    ):
        # Deleted, not returned or expired: this counts neither as skipped nor offered.
        await session.delete(instance)
        await session.flush()
        instance = None
    if instance is None:
        # The change may be the reason why the quest is due now.
        appears = appearance(
            new, now, calendar, last_shown=last_shown, last_done=last_done
        )
        if appears:
            instance = build_instance(row, appears, now)
            session.add(instance)
    elif instance.status is Status.OFFERED and is_main(new, today):
        accept(instance, now, Origin.AUTO_LOGBOOK)

    open_status = instance.status if instance else None
    state = QuestState(read_quest(row), blocked_by(new, open_status, last_done, today))
    await session.commit()
    return state


def _follow_new_start(
    instance: QuestInstanceRow, quest: QuestDetails, calendar: UserCalendar, today: date
) -> None:
    if not isinstance(quest.recurrence, Fixed):
        return
    if instance.logged_at and instance.status_before_logging is None:
        return  # an extra entry, it never was an occurrence
    end = calendar.day_of(instance.expires_at) if instance.expires_at else None
    occurrence = occurrence_after_new_start(
        quest.recurrence, instance.logical_day, end, today
    )
    done_at = instance.completed_at
    if done_at and calendar.day_of(done_at) < occurrence.first_day:
        return  # done before this occurrence, which is still to be done
    if instance.logical_day != occurrence.first_day:
        instance.logical_day = occurrence.first_day
        instance.shown_from = calendar.start_of(occurrence.first_day)
    instance.expires_at = calendar.start_of(occurrence.end)


def _is_outdated_offer(instance: QuestInstanceRow, quest: QuestDetails) -> bool:
    """Offered from the pool, but now the quest has a fixed schedule: its place is on
    the other side of the board."""
    return (
        instance.status is Status.OFFERED
        and instance.expires_at is None
        and isinstance(quest.recurrence, Fixed)
    )


async def delete_quest(session: AsyncSession, user: UserRow, quest_id: UUID) -> None:
    """Archives a quest that was completed before, the history refers to it."""
    row = await lock_quest(session, user, quest_id)
    instances = delete(QuestInstanceRow).where(QuestInstanceRow.quest_id == quest_id)
    if await last_completion(session, quest_id):
        await session.execute(instances.where(QuestInstanceRow.status.in_(OPEN)))
        row.is_active = False
    else:
        await session.execute(instances)
        await session.delete(row)
    await session.commit()
