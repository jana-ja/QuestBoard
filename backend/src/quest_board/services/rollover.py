"""The change of day (concept, section 8): old instances expire, new ones appear.

It runs with the first request of a day and catches up on missed days one by one. Two
steps of the concept need no code here: completed quests become final because reopening
checks the day, and drawing from the pool comes on top.
"""

from collections.abc import Sequence
from datetime import date, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.db.mapping import read_quest
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import appearance, is_main
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.instances import OPEN, Origin, Status
from quest_board.services.quests import (
    accept,
    build_instance,
    calendar_of,
    last_completions,
)


async def ensure_rollover(session: AsyncSession, user: UserRow, now: datetime) -> None:
    """Check, lock, check again: cheap for most requests, and only one does the work."""
    today = calendar_of(user).day_of(now)
    if user.last_rollover_day and user.last_rollover_day >= today:
        return

    # A second request waits here until the first one has committed.
    last_day = await session.scalar(
        select(UserRow.last_rollover_day).where(UserRow.id == user.id).with_for_update()
    )
    if last_day is None or last_day < today:
        # The very first time there is nothing to catch up on.
        first = last_day + timedelta(days=1) if last_day else today
        days = [first + timedelta(days=n) for n in range((today - first).days + 1)]
        await _rollover(session, user, days)
        await session.execute(
            update(UserRow).where(UserRow.id == user.id).values(last_rollover_day=today)
        )
    # Also without changes: this releases the lock.
    await session.commit()


async def _rollover(session: AsyncSession, user: UserRow, days: Sequence[date]) -> None:
    # Locked like for every other action, so nothing is completed at the same time.
    # Always in the same order, so two transactions never wait for each other.
    rows = await session.scalars(
        select(QuestRow)
        .where(QuestRow.user_id == user.id, QuestRow.is_active)
        .order_by(QuestRow.id)
        .with_for_update()
    )
    quests = rows.all()
    open_instances = {
        instance.quest_id: instance
        for instance in await session.scalars(
            select(QuestInstanceRow).where(
                QuestInstanceRow.user_id == user.id, QuestInstanceRow.status.in_(OPEN)
            )
        )
    }
    last_shown = await _last_occurrences(session, user)
    last_done = await last_completions(session, user)

    calendar = calendar_of(user)
    new: list[QuestInstanceRow] = []
    for row in quests:
        done_at = last_done.get(row.id)
        new += _catch_up(
            row,
            open_instances.get(row.id),
            last_shown.get(row.id),
            calendar.day_of(done_at) if done_at else None,
            days,
            calendar,
        )
    # First close the old ones: a quest never has two open instances.
    await session.flush()
    session.add_all(new)
    await session.flush()


def _catch_up(
    row: QuestRow,
    instance: QuestInstanceRow | None,
    last_shown: date | None,
    last_done: date | None,
    days: Sequence[date],
    calendar: UserCalendar,
) -> list[QuestInstanceRow]:
    """Plays the days for one quest. Changes its open instance, returns the new ones."""
    quest = read_quest(row)
    new: list[QuestInstanceRow] = []
    for day in days:
        start = calendar.start_of(day)
        if instance and instance.expires_at and instance.expires_at <= start:
            instance.status = Status.EXPIRED
            instance = None

        if instance is None:
            appears = appearance(
                quest, start, calendar, last_shown=last_shown, last_done=last_done
            )
            if appears:
                instance = build_instance(row, appears, start)
                new.append(instance)
                if appears.expires_at:
                    last_shown = appears.logical_day
        elif instance.status is Status.OFFERED and is_main(quest, day):
            accept(instance, start, Origin.AUTO_LOGBOOK)
    return new


async def _last_occurrences(session: AsyncSession, user: UserRow) -> dict[UUID, date]:
    """Per quest the day of its last occurrence, only for fixed schedules."""
    rows = await session.execute(
        select(QuestInstanceRow.quest_id, func.max(QuestInstanceRow.logical_day))
        .where(
            QuestInstanceRow.user_id == user.id,
            QuestInstanceRow.expires_at.is_not(None),
        )
        .group_by(QuestInstanceRow.quest_id)
    )
    return {quest_id: day for quest_id, day in rows}
