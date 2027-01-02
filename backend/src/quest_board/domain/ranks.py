"""Ranks in the guilds (concept, section 10).

Never saved: a rank follows from the points, and those from what was completed.
"""

from enum import StrEnum
from typing import NamedTuple, Self

from quest_board.config import GuildSettings
from quest_board.domain.guilds import Guild


class Rank(StrEnum):
    """From the lowest to the highest."""

    NEWCOMER = "newcomer"
    APPRENTICE = "apprentice"
    JOURNEYMAN = "journeyman"
    MASTER = "master"
    COUNCIL = "council"
    LEGEND = "legend"


def first_points(settings: GuildSettings) -> dict[Rank, int]:
    """From how many points on somebody has a rank, the lowest first."""
    return {
        Rank.NEWCOMER: 1,
        Rank.APPRENTICE: settings.apprentice,
        Rank.JOURNEYMAN: settings.journeyman,
        Rank.MASTER: settings.master,
        Rank.COUNCIL: settings.council,
        Rank.LEGEND: settings.legend,
    }


def rank_for(points: int, settings: GuildSettings) -> Rank | None:
    """None without any points: not a member yet."""
    reached = [r for r, first in first_points(settings).items() if points >= first]
    return reached[-1] if reached else None


class NextRank(NamedTuple):
    rank: Rank
    at: int

    @classmethod
    def after(cls, points: int, settings: GuildSettings) -> Self | None:
        """None for a legend."""
        for rank, first in first_points(settings).items():
            if points < first:
                return cls(rank, first)
        return None


class Promotion(NamedTuple):
    guild: Guild
    rank: Rank
