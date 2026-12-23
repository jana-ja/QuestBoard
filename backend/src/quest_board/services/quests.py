"""Everything that can be done with quests. Knows the database, but not HTTP."""

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.db.mapping import read_quest, write_details
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import first_appearance
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.instances import Origin, Status
from quest_board.domain.quests import Quest, QuestDetails


def calendar_of(user: UserRow) -> UserCalendar:
    return UserCalendar(ZoneInfo(user.time_zone), user.day_start)


async def create_quest(
    session: AsyncSession, user: UserRow, details: QuestDetails, now: datetime
) -> Quest:
    """Saves the quest and, if it is due right away, its first instance."""
    row = QuestRow(user_id=user.id)
    write_details(row, details)
    session.add(row)
    # The instance refers to the quest, so the quest has to be there first.
    await session.flush()

    if appearance := first_appearance(details, now, calendar_of(user)):
        instance = QuestInstanceRow(
            user_id=user.id,
            quest_id=row.id,
            status=Status.OFFERED,
            logical_day=appearance.logical_day,
            shown_from=appearance.shown_from,
            expires_at=appearance.expires_at,
            due_at=appearance.due_at,
        )
        if appearance.in_logbook:
            instance.status = Status.ACCEPTED
            instance.accepted_at = now
            instance.origin = Origin.AUTO_LOGBOOK
        session.add(instance)

    await session.refresh(row)
    quest = read_quest(row)
    # Both or none: quest and instance are one transaction.
    await session.commit()
    return quest


async def list_quests(session: AsyncSession, user: UserRow) -> Sequence[Quest]:
    rows = await session.scalars(
        select(QuestRow)
        .where(QuestRow.user_id == user.id, QuestRow.is_active)
        .order_by(QuestRow.created_at.desc(), QuestRow.id)
    )
    return [read_quest(row) for row in rows]
