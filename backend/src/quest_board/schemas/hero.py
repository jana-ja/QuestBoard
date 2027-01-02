from typing import Self

from pydantic import BaseModel

from quest_board.config import GuildSettings
from quest_board.domain.guilds import Guild
from quest_board.domain.ranks import NextRank, Rank, rank_for


class NextRankResponse(BaseModel):
    rank: Rank
    at: int  # points in total
    missing: int


class GuildStanding(BaseModel):
    guild: Guild
    points: int
    rank: Rank | None  # None: not a member yet
    next: NextRankResponse | None  # None: there is no higher rank

    @classmethod
    def of(cls, guild: Guild, points: int, settings: GuildSettings) -> Self:
        following = NextRank.after(points, settings)
        return cls(
            guild=guild,
            points=points,
            rank=rank_for(points, settings),
            next=NextRankResponse(
                rank=following.rank, at=following.at, missing=following.at - points
            )
            if following
            else None,
        )


class HeroResponse(BaseModel):
    guilds: list[GuildStanding]
