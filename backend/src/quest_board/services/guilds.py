"""What a user has earned in the guilds (concept, section 10)."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import GuildSettings
from quest_board.db.models import QuestInstanceRow
from quest_board.domain.guilds import Guild, GuildBranch, guilds_of
from quest_board.domain.instances import Status
from quest_board.domain.ranks import Promotion, rank_for


async def points_by_guild(session: AsyncSession, user_id: UUID) -> dict[Guild, int]:
    """Every guild of a completed quest gets all of its points, but only once."""
    done = QuestInstanceRow
    rows = await session.execute(
        select(done.snapshot_branches, func.sum(done.snapshot_points))
        .where(
            done.user_id == user_id,
            done.status == Status.DONE,
            # Completed before there were guilds: belongs to none.
            done.snapshot_branches.is_not(None),
        )
        .group_by(done.snapshot_branches)
    )
    points = dict.fromkeys(Guild, 0)
    for branches, total in rows:
        for guild in guilds_of(GuildBranch(b) for b in branches or ()):
            points[guild] += total or 0
    return points


async def promotions_by(
    session: AsyncSession, completed: QuestInstanceRow, settings: GuildSettings
) -> list[Promotion]:
    """The ranks that were reached by completing this one."""
    guilds = guilds_of(GuildBranch(b) for b in completed.snapshot_branches or ())
    if not guilds:
        return []
    points = await points_by_guild(session, completed.user_id)
    promotions: list[Promotion] = []
    for guild in guilds:
        before = points[guild] - (completed.snapshot_points or 0)
        rank = rank_for(points[guild], settings)
        if rank and rank != rank_for(before, settings):
            promotions.append(Promotion(guild, rank))
    return promotions
