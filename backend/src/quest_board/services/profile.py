"""Changing when the day of a user begins (concept, section 8)."""

from datetime import datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.instances import OPEN
from quest_board.services.quests import calendar_of, completed_or_logged_at


async def update_profile(
    session: AsyncSession,
    user: UserRow,
    time_zone: str,
    day_start: time,
    now: datetime,
) -> UserRow:
    # The same order as in the rollover: first the user, then the quests.
    row = await session.get_one(
        UserRow, user.id, with_for_update=True, populate_existing=True
    )
    if (row.time_zone, row.day_start) != (time_zone, day_start):
        old = calendar_of(row)
        new = old.changed(ZoneInfo(time_zone), day_start, now)
        await _move_ends(session, row.id, old, new, now)
        row.time_zone, row.day_start = time_zone, day_start
        if new.anchor:
            row.anchor_day, row.anchor_start = new.anchor
    await session.commit()
    return row


async def _move_ends(
    session: AsyncSession,
    user_id: UUID,
    old: UserCalendar,
    new: UserCalendar,
    now: datetime,
) -> None:
    """Deadlines and ends are saved as moments, but what counts is their day."""
    await session.execute(
        select(QuestRow.id)
        .where(QuestRow.user_id == user_id)
        .order_by(QuestRow.id)
        .with_for_update()
    )
    # What was done today can still be undone, then it is open again.
    instances = await session.scalars(
        select(QuestInstanceRow).where(
            QuestInstanceRow.user_id == user_id,
            or_(
                QuestInstanceRow.status.in_(OPEN),
                completed_or_logged_at() >= old.start_of(old.day_of(now)),
            ),
        )
    )
    for instance in instances:
        if instance.expires_at:
            instance.expires_at = new.start_of(old.day_of(instance.expires_at))
        if instance.due_at:
            instance.due_at = new.start_of(old.day_of(instance.due_at))
