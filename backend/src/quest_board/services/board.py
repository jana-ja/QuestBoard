"""The offer of the day (concept, section 7). Drawing it belongs to the rollover."""

from collections.abc import Sequence
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.instances import Status
from quest_board.services.pool import times_offered, times_skipped


class Offer(NamedTuple):
    instance: QuestInstanceRow
    quest: QuestRow
    times_passed: int  # skipped (fixed) or offered before (pool)


class Board(NamedTuple):
    fixed: Sequence[Offer]
    pool: Sequence[Offer]


async def read_board(session: AsyncSession, user: UserRow) -> Board:
    rows = await session.execute(
        select(QuestInstanceRow, QuestRow)
        .join(QuestRow, QuestRow.id == QuestInstanceRow.quest_id)
        .where(
            QuestInstanceRow.user_id == user.id,
            QuestInstanceRow.status == Status.OFFERED,
        )
        # What is gone first comes first. The pool has no such date: there the random id
        # mixes work and fun, and keeps the order the whole day.
        .order_by(QuestInstanceRow.expires_at, QuestInstanceRow.id)
    )
    skipped = await times_skipped(session, user)
    offered = await times_offered(session, user)
    fixed: list[Offer] = []
    pool: list[Offer] = []
    for instance, quest in rows:
        if instance.expires_at:
            fixed.append(Offer(instance, quest, skipped.get(quest.id, 0)))
        else:
            pool.append(Offer(instance, quest, offered.get(quest.id, 0)))
    return Board(fixed, pool)
