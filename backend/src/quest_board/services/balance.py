"""How work and fun are balanced (concept, section 9)."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import BalanceSettings
from quest_board.db.models import QuestInstanceRow, SideType
from quest_board.domain.instances import Status
from quest_board.domain.quests import Size


def points_for(size: Size, settings: BalanceSettings) -> int:
    match size:
        case Size.S:
            return settings.points_s
        case Size.M:
            return settings.points_m
        case Size.L:
            return settings.points_l


async def fun_share(
    session: AsyncSession, user_id: UUID, now: datetime, settings: BalanceSettings
) -> float:
    """From 0 (only work) to 1 (only fun). Older quests count less and less.

    "now" can be a moment in the past: what was done later does not count then.
    """
    done = QuestInstanceRow
    half_lives = func.extract("epoch", now - done.completed_at) / (
        settings.half_life_days * 24 * 60 * 60
    )
    points = func.sum(done.snapshot_points * func.power(0.5, half_lives))
    rows = await session.execute(
        select(done.snapshot_side, points)
        .where(
            done.user_id == user_id,
            done.status == Status.DONE,
            done.completed_at <= now,
            # After 30 half-lives nothing measurable is left.
            done.completed_at > now - timedelta(days=30 * settings.half_life_days),
        )
        .group_by(done.snapshot_side)
    )
    by_side = {side: float(total) for side, total in rows}
    work = by_side.get(SideType.WORK, 0.0)
    fun = by_side.get(SideType.FUN, 0.0)
    return (fun + settings.prior) / (work + fun + 2 * settings.prior)
