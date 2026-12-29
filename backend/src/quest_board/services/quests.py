"""Creating and listing quests, and what the other services need for it. Knows the
database, but not HTTP."""

from collections.abc import Sequence
from datetime import date, datetime
from typing import NamedTuple
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import PoolSettings
from quest_board.db.mapping import read_quest, write_details
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import (
    Appearance,
    Block,
    appearance,
    blocked_by,
    can_accept,
    due_at,
)
from quest_board.domain.calendar import Anchor, UserCalendar
from quest_board.domain.errors import NotFoundError, RuleError
from quest_board.domain.instances import OPEN, Origin, Status
from quest_board.domain.quests import Fixed, Once, Quest, QuestDetails
from quest_board.services.pool import slots_used


class QuestState(NamedTuple):
    quest: Quest
    blocked: Block | None  # None if it can be accepted


def calendar_of(user: UserRow) -> UserCalendar:
    anchor = (
        Anchor(user.anchor_day, user.anchor_start)
        if user.anchor_day and user.anchor_start
        else None
    )
    return UserCalendar(ZoneInfo(user.time_zone), user.day_start, anchor)


async def create_quest(
    session: AsyncSession,
    user: UserRow,
    details: QuestDetails,
    now: datetime,
    settings: PoolSettings,
    *,
    into_logbook: bool = False,
) -> QuestState:
    """Saves the quest and, if it is due right away, its first instance.

    A quest for the pool goes on the board at once as long as there is room today, or
    straight into the logbook, where it needs no room on the board.
    """
    # One after the other, so two new quests never take the same last slot.
    await session.execute(
        select(UserRow.id).where(UserRow.id == user.id).with_for_update()
    )
    row, instance = await add_quest(session, user, details, now)
    quest = read_quest(row)
    today = calendar_of(user).day_of(now)
    if into_logbook:
        instance = _accept_new(session, row, instance, now, calendar_of(user))
    elif (
        instance is None
        and is_in_pool(quest, None, today)
        and await slots_used(session, user, today) < settings.slots
    ):
        instance = build_offer(row, now, calendar_of(user))
        session.add(instance)
    open_status = instance.status if instance else None
    state = QuestState(quest, blocked_by(quest, open_status, None, today))
    # Both or none: quest and instance are one transaction.
    await session.commit()
    return state


def _accept_new(
    session: AsyncSession,
    row: QuestRow,
    instance: QuestInstanceRow | None,
    now: datetime,
    calendar: UserCalendar,
) -> QuestInstanceRow:
    if instance and instance.status is Status.ACCEPTED:
        return instance  # a main quest is there by itself
    open_status = instance.status if instance else None
    if not can_accept(read_quest(row), open_status, None, calendar.day_of(now)):
        raise RuleError("quest.not_available")
    if instance is None:
        instance = build_offer(row, now, calendar)
        session.add(instance)
    # Shown and accepted in the same moment: that way it uses no slot, see slots_used.
    accept(instance, now, Origin.BOARD)
    return instance


async def add_quest(
    session: AsyncSession, user: UserRow, details: QuestDetails, now: datetime
) -> tuple[QuestRow, QuestInstanceRow | None]:
    """Part of a transaction: the caller commits."""
    row = QuestRow(user_id=user.id)
    write_details(row, details)
    session.add(row)
    # The instance refers to the quest, so the quest has to be there first.
    await session.flush()
    await session.refresh(row)

    first = appearance(details, now, calendar_of(user))
    if first is None:
        return row, None
    instance = build_instance(row, first, now)
    session.add(instance)
    await session.flush()
    return row, instance


def build_instance(
    row: QuestRow, appearance: Appearance, now: datetime
) -> QuestInstanceRow:
    instance = QuestInstanceRow(
        user_id=row.user_id,
        quest_id=row.id,
        status=Status.OFFERED,
        logical_day=appearance.logical_day,
        shown_from=appearance.shown_from,
        expires_at=appearance.expires_at,
        due_at=appearance.due_at,
    )
    if appearance.in_logbook:
        accept(instance, now, Origin.AUTO_LOGBOOK)
    return instance


def is_in_pool(quest: Quest, last_done: date | None, today: date) -> bool:
    """Whether a quest without an open instance can be offered from the pool."""
    return not isinstance(quest.recurrence, Fixed) and can_accept(
        quest, None, last_done, today
    )


def build_offer(
    row: QuestRow, shown_from: datetime, calendar: UserCalendar
) -> QuestInstanceRow:
    """An offer from the pool, for one day."""
    today = calendar.day_of(shown_from)
    offer = Appearance(
        in_logbook=False,
        logical_day=today,
        shown_from=shown_from,
        due_at=due_at(read_quest(row), today, calendar),
    )
    return build_instance(row, offer, shown_from)


def accept(instance: QuestInstanceRow, now: datetime, origin: Origin) -> None:
    instance.status = Status.ACCEPTED
    instance.accepted_at = now
    instance.origin = origin


async def list_quests(
    session: AsyncSession, user: UserRow, now: datetime
) -> Sequence[QuestState]:
    """All active quests, newest first. Completed one-time quests are gone."""
    rows = await session.scalars(
        select(QuestRow)
        .where(QuestRow.user_id == user.id, QuestRow.is_active)
        .order_by(QuestRow.created_at.desc(), QuestRow.id)
    )
    open_status = await open_statuses(session, user)
    last_done = await last_completions(session, user)

    calendar = calendar_of(user)
    today = calendar.day_of(now)
    states: list[QuestState] = []
    for quest in map(read_quest, rows):
        status = open_status.get(quest.id)
        done_at = last_done.get(quest.id)
        if isinstance(quest.recurrence, Once) and done_at and status is None:
            continue
        done_day = calendar.day_of(done_at) if done_at else None
        states.append(QuestState(quest, blocked_by(quest, status, done_day, today)))
    return states


async def open_statuses(session: AsyncSession, user: UserRow) -> dict[UUID, Status]:
    rows = await session.execute(
        select(QuestInstanceRow.quest_id, QuestInstanceRow.status).where(
            QuestInstanceRow.user_id == user.id, QuestInstanceRow.status.in_(OPEN)
        )
    )
    return {quest_id: status for quest_id, status in rows}


async def last_completions(
    session: AsyncSession, user: UserRow
) -> dict[UUID, datetime]:
    rows = await session.execute(
        select(QuestInstanceRow.quest_id, func.max(QuestInstanceRow.completed_at))
        .where(
            QuestInstanceRow.user_id == user.id, QuestInstanceRow.status == Status.DONE
        )
        .group_by(QuestInstanceRow.quest_id)
    )
    return {quest_id: done_at for quest_id, done_at in rows if done_at}


async def lock_row(
    session: AsyncSession, user: UserRow, quest_id: UUID
) -> QuestRow | None:
    """Whoever changes a quest or its instances waits here for the one before."""
    return await session.scalar(
        select(QuestRow)
        .where(QuestRow.id == quest_id, QuestRow.user_id == user.id)
        .with_for_update()
    )


async def lock_quest(session: AsyncSession, user: UserRow, quest_id: UUID) -> QuestRow:
    row = await lock_row(session, user, quest_id)
    if row is None or not row.is_active:
        raise NotFoundError("quest.not_found")
    return row


async def open_instance(
    session: AsyncSession, quest_id: UUID
) -> QuestInstanceRow | None:
    return await session.scalar(
        select(QuestInstanceRow).where(
            QuestInstanceRow.quest_id == quest_id, QuestInstanceRow.status.in_(OPEN)
        )
    )


def completed_or_logged_at() -> ColumnElement[datetime | None]:
    """When the user said that it is done. This decides how long it can be undone."""
    return func.coalesce(QuestInstanceRow.logged_at, QuestInstanceRow.completed_at)


async def last_completion(session: AsyncSession, quest_id: UUID) -> datetime | None:
    return await session.scalar(
        select(func.max(QuestInstanceRow.completed_at)).where(
            QuestInstanceRow.quest_id == quest_id
        )
    )
