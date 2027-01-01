"""Guilds and their branches (concept, section 3).

A quest only knows its branches. Which guild a branch belongs to is decided here and
nowhere else, so a branch can move to another guild without touching any quest.
"""

from collections.abc import Iterable
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator


class GuildBranch(StrEnum):
    CLEANING = "cleaning"
    HOUSE_AND_YARD = "house_and_yard"
    PAPERWORK = "paperwork"
    DECLUTTERING = "decluttering"
    SPORT = "sport"
    HEALTH = "health"
    SELF_CARE = "self_care"
    CRAFT = "craft"
    ART = "art"
    PSYCHE = "psyche"
    SELF_EXPRESSION = "self_expression"
    LEISURE = "leisure"
    FRIENDS = "friends"
    FAMILY = "family"


class Guild(StrEnum):
    """Never saved: it follows from the branches."""

    HOUSEHOLD = "household"
    ORDER = "order"
    BODY = "body"
    CREATION = "creation"
    MIND = "mind"
    COMMUNITY = "community"


BRANCHES: dict[Guild, tuple[GuildBranch, ...]] = {
    Guild.HOUSEHOLD: (GuildBranch.CLEANING, GuildBranch.HOUSE_AND_YARD),
    Guild.ORDER: (GuildBranch.PAPERWORK, GuildBranch.DECLUTTERING),
    Guild.BODY: (GuildBranch.SPORT, GuildBranch.HEALTH, GuildBranch.SELF_CARE),
    Guild.CREATION: (GuildBranch.CRAFT, GuildBranch.ART),
    Guild.MIND: (
        GuildBranch.PSYCHE,
        GuildBranch.SELF_EXPRESSION,
        GuildBranch.LEISURE,
    ),
    Guild.COMMUNITY: (GuildBranch.FRIENDS, GuildBranch.FAMILY),
}


def guilds_of(branches: Iterable[GuildBranch]) -> list[Guild]:
    """Every guild once, no matter how many of its branches are among them."""
    wanted = set(branches)
    return [guild for guild, own in BRANCHES.items() if wanted.intersection(own)]


def _in_order(branches: tuple[GuildBranch, ...]) -> tuple[GuildBranch, ...]:
    return tuple(branch for branch in GuildBranch if branch in branches)


# A set, but always in the same order: that is what the API and the database get.
Branches = Annotated[tuple[GuildBranch, ...], AfterValidator(_in_order)]
