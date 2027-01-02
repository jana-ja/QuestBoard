"""Which quests from the pool are offered today (concept, section 7).

The pool holds all side quests without a fixed schedule. Chance comes in as a parameter,
like "now" does elsewhere, so tests can control it.
"""

from collections.abc import Sequence
from datetime import date, datetime, timedelta
from math import ceil, floor
from random import Random
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import PoolSettings
from quest_board.db.models import QuestInstanceRow, QuestRow, SideType, UserRow
from quest_board.domain.instances import Status
from quest_board.domain.quests import From, Fun, FunKind, Quest, Work


class Candidate(NamedTuple):
    quest: Quest
    times_offered: int


type FunDone = dict[FunKind, int]

MIN_PER_SIDE = 2


def slots_for_fun(missing_fun: float, fixed_work: int, settings: PoolSettings) -> int:
    """The other slots are for work. The more fun is missing, the more there are.

    "missing_fun" is the distance to the target of the balance, below 0 there was too
    much fun. "fixed_work" is the open work on the other side of the board.
    """
    share = (
        0.5
        + missing_fun * settings.balance_effect
        + min(fixed_work / settings.slots, 1) * settings.fixed_work_effect
    )
    free = settings.slots - 2 * MIN_PER_SIDE
    wanted = round(free * min(max(share, 0), 1), 6)
    # A half stays on the side of the balanced board: on the edge of its zone the scales
    # still count as even. Without any shift, an odd slot goes to fun.
    rounded = ceil(wanted - 0.5) if wanted > free / 2 else floor(wanted + 0.5)
    return MIN_PER_SIDE + rounded


def draw(
    candidates: Sequence[Candidate],
    fun_slots: int,
    fun_done: FunDone,
    today: date,
    settings: PoolSettings,
    random: Random,
) -> list[Quest]:
    """What one side cannot fill goes to the other one."""
    guaranteed: list[Quest] = []
    work: list[tuple[Quest, float]] = []
    fun: list[tuple[Quest, float]] = []
    for quest, times_offered in candidates:
        match quest.side:
            case Work():
                days_left = _days_until_main(quest, today)
                if days_left is not None and days_left <= settings.guaranteed_days:
                    guaranteed.append(quest)
                else:
                    work.append((quest, _urge(times_offered, days_left, settings)))
            case Fun(kind=kind):
                fun.append((quest, _variety(kind, fun_done)))

    # If more quests are guaranteed than work has slots, the board grows: fun keeps its
    # place.
    work_slots = max(settings.slots - fun_slots - len(guaranteed), 0)
    spare_work = max(work_slots - len(work), 0)
    spare_fun = max(fun_slots - len(fun), 0)
    return [
        *guaranteed,
        *_pick(work, work_slots + spare_fun, random),
        *_pick(fun, fun_slots + spare_work, random),
    ]


def _days_until_main(quest: Quest, today: date) -> int | None:
    match quest.binding:
        case From(date=start):
            return (start - today).days
        case _:
            return None


def _urge(times_offered: int, days_left: int | None, settings: PoolSettings) -> float:
    """Work that was passed over, or that turns into a main quest soon, comes up more
    often. 1 is normal."""
    weight = min(1 + times_offered * settings.weight_per_offer, settings.max_weight)
    if days_left is not None:
        closeness = max(1 - days_left / settings.escalation_days, 0)
        weight += closeness * settings.escalation_weight
    return weight


def _variety(kind: FunKind | None, done: FunDone) -> float:
    """After a lot of rest rather exploration, and the other way round. From 0 to 2,
    1 is normal."""
    if kind is None:
        return 1
    total = sum(done.values())
    return 2 * (total - done.get(kind, 0) + 1) / (total + 2)


def _pick(
    weighted: Sequence[tuple[Quest, float]], count: int, random: Random
) -> list[Quest]:
    """Draws without putting back."""
    rest = list(weighted)
    picked: list[Quest] = []
    while rest and len(picked) < count:
        [index] = random.choices(range(len(rest)), [weight for _, weight in rest])
        picked.append(rest.pop(index)[0])
    return picked


# --- What the past says ---------------------------------------------------------------


async def slots_used(session: AsyncSession, user: UserRow, today: date) -> int:
    """How many offers from the pool there were today, wherever they are now."""
    return sum((await offers_by_side(session, user, today)).values())


async def offers_by_side(
    session: AsyncSession, user: UserRow, today: date
) -> dict[SideType, int]:
    instance = QuestInstanceRow
    rows = await session.execute(
        select(QuestRow.side, func.count())
        .select_from(instance)
        .join(QuestRow, QuestRow.id == instance.quest_id)
        .where(
            instance.user_id == user.id,
            instance.logical_day == today,
            instance.expires_at.is_(None),
            # Taken in the same moment: it went straight to the logbook, not over the
            # board.
            instance.accepted_at.is_(None)
            | (instance.accepted_at > instance.shown_from),
        )
        .group_by(QuestRow.side)
    )
    return {side: count for side, count in rows}


async def open_fixed_work(session: AsyncSession, user: UserRow) -> int:
    """How much work waits on the fixed side of the board."""
    count = await session.scalar(
        select(func.count())
        .select_from(QuestInstanceRow)
        .join(QuestRow, QuestRow.id == QuestInstanceRow.quest_id)
        .where(
            QuestInstanceRow.user_id == user.id,
            QuestInstanceRow.status == Status.OFFERED,
            QuestInstanceRow.expires_at.is_not(None),
            QuestRow.side == SideType.WORK,
        )
    )
    return count or 0


async def times_offered(session: AsyncSession, user: UserRow) -> dict[UUID, int]:
    """How often a quest was drawn since it was last accepted, without today."""
    instance = QuestInstanceRow
    # Never accepted, so not returned by the user: the day ended.
    passed_over = (instance.status == Status.RETURNED) & instance.accepted_at.is_(None)
    return await _count_since(
        session, user, passed_over, instance.accepted_at.is_not(None)
    )


async def times_skipped(session: AsyncSession, user: UserRow) -> dict[UUID, int]:
    """How many occurrences have expired since the quest was last completed."""
    status = QuestInstanceRow.status
    return await _count_since(
        session, user, status == Status.EXPIRED, status == Status.DONE
    )


async def _count_since(
    session: AsyncSession,
    user: UserRow,
    counted: ColumnElement[bool],
    reset: ColumnElement[bool],
) -> dict[UUID, int]:
    instance = QuestInstanceRow
    last_reset = (
        select(instance.quest_id, func.max(instance.logical_day).label("day"))
        .where(instance.user_id == user.id, reset)
        .group_by(instance.quest_id)
        .subquery()
    )
    rows = await session.execute(
        select(instance.quest_id, func.count())
        .outerjoin(last_reset, last_reset.c.quest_id == instance.quest_id)
        .where(
            instance.user_id == user.id,
            counted,
            last_reset.c.day.is_(None) | (instance.logical_day > last_reset.c.day),
        )
        .group_by(instance.quest_id)
    )
    return {quest_id: count for quest_id, count in rows}


async def fun_done_lately(
    session: AsyncSession, user: UserRow, now: datetime, settings: PoolSettings
) -> FunDone:
    kind = QuestInstanceRow.snapshot_fun_kind
    rows = await session.execute(
        select(kind, func.count())
        .where(
            QuestInstanceRow.user_id == user.id,
            QuestInstanceRow.completed_at > now - timedelta(days=settings.variety_days),
        )
        .group_by(kind)
    )
    return {kind: count for kind, count in rows if kind}
