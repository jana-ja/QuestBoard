"""What happens to a quest in the logbook (concept, section 4).

Every action locks its quest first. Two clicks at the same time run one after the
other, and the second one sees what the first one did.
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import BalanceSettings
from quest_board.db.mapping import read_quest
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import can_accept, due_at, is_main
from quest_board.domain.errors import NotFoundError, RuleError
from quest_board.domain.instances import Origin, ReturnedTo, Status
from quest_board.domain.quests import Fixed, From, Once, QuestDetails
from quest_board.services.balance import fun_share, points_for
from quest_board.services.quests import (
    accept,
    add_quest,
    calendar_of,
    last_completion,
    lock_quest,
    lock_row,
    open_instance,
)


class Entry(NamedTuple):
    instance: QuestInstanceRow
    quest: QuestRow


class Logbook(NamedTuple):
    open: Sequence[Entry]
    done_today: Sequence[Entry]


async def read_logbook(session: AsyncSession, user: UserRow, now: datetime) -> Logbook:
    calendar = calendar_of(user)
    entries = (
        select(QuestInstanceRow, QuestRow)
        .join(QuestRow, QuestRow.id == QuestInstanceRow.quest_id)
        .where(QuestInstanceRow.user_id == user.id)
    )
    accepted = await session.execute(
        entries.where(QuestInstanceRow.status == Status.ACCEPTED).order_by(
            QuestInstanceRow.due_at.asc().nulls_last(),
            QuestInstanceRow.accepted_at,
            QuestInstanceRow.id,
        )
    )
    done = await session.execute(
        entries.where(
            QuestInstanceRow.status == Status.DONE,
            QuestInstanceRow.completed_at >= calendar.start_of(calendar.day_of(now)),
        ).order_by(QuestInstanceRow.completed_at.desc(), QuestInstanceRow.id)
    )
    return Logbook(
        open=[Entry(*row) for row in accepted],
        done_today=[Entry(*row) for row in done],
    )


async def accept_instance(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> Entry:
    """Takes an offer from the board into the logbook."""
    entry = await _lock_entry(session, user, instance_id)
    if entry.instance.status is not Status.OFFERED:
        raise RuleError("instance.not_offered")
    accept(entry.instance, now, Origin.BOARD)
    await session.commit()
    return entry


async def accept_quest(
    session: AsyncSession, user: UserRow, quest_id: UUID, now: datetime
) -> Entry:
    """Takes a quest straight from the overview, whether it is on the board or not."""
    row = await lock_quest(session, user, quest_id)
    instance = await open_instance(session, quest_id)
    if instance and instance.status is Status.ACCEPTED:
        raise RuleError("quest.already_accepted")

    calendar = calendar_of(user)
    done_at = await last_completion(session, quest_id)
    if not can_accept(
        read_quest(row),
        instance.status if instance else None,
        calendar.day_of(done_at) if done_at else None,
        calendar.day_of(now),
    ):
        raise RuleError("quest.not_available")

    if instance is None:
        instance = _new_instance(user, row, now)
        session.add(instance)
    accept(instance, now, Origin.BOARD)
    await session.commit()
    return Entry(instance, row)


async def complete_instance(
    session: AsyncSession,
    user: UserRow,
    instance_id: UUID,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    entry = await _lock_entry(session, user, instance_id)
    if entry.instance.status is not Status.ACCEPTED:
        raise RuleError("instance.not_accepted")
    await _complete(session, user, entry, now, settings)
    await session.commit()
    return entry


async def return_instance(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> ReturnedTo:
    instance, row = await _lock_entry(session, user, instance_id)
    if instance.status is not Status.ACCEPTED:
        raise RuleError("instance.not_accepted")
    quest = read_quest(row)
    today = calendar_of(user).day_of(now)
    if is_main(quest, today):
        raise RuleError("quest.cannot_return_main")

    if instance.expires_at or _is_offer_of(instance, quest, today):
        # Until this occurrence, or the day of the offer, is over.
        _put_back_on_board(instance)
        returned_to = ReturnedTo.BOARD
    else:
        # The next draw or acceptance creates a new instance.
        instance.status = Status.RETURNED
        returned_to = ReturnedTo.POOL
    await session.commit()
    return returned_to


async def reopen_instance(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> Entry:
    """Undo. Points, balance and cooldown follow, as they are derived from instances."""
    entry = await _lock_entry(session, user, instance_id)
    _check_done_today(entry, user, now)
    await _reopen(session, entry.instance)
    await session.commit()
    return entry


async def undo_logging(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> None:
    """As if it had never been logged: a new quest is gone, an existing one is back
    where it was.

    Nothing extra is stored for this. Logging does everything at one moment, so equal
    timestamps tell what it has created or changed.
    """
    entry = await _lock_entry(session, user, instance_id)
    _check_done_today(entry, user, now)
    instance, row = entry
    logged_at = instance.completed_at

    if row.created_at == logged_at or (
        instance.origin is Origin.LOGGED_AFTERWARDS and instance.shown_from == logged_at
    ):
        # Logging has created the instance, maybe even the quest.
        await session.delete(instance)
        await session.flush()
        if row.created_at == logged_at and not await _has_instances(session, row.id):
            await session.delete(row)
    else:
        was_offered = (
            instance.origin is Origin.LOGGED_AFTERWARDS
            and instance.accepted_at == logged_at
        )
        await _reopen(session, instance)
        if was_offered:
            _put_back_on_board(instance)
    await session.commit()


async def log_quest_afterwards(
    session: AsyncSession,
    user: UserRow,
    quest_id: UUID,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    """Completes an existing quest that was done without accepting it first.

    A running cooldown does not matter: what was done was done.
    """
    row = await lock_quest(session, user, quest_id)
    instance = await open_instance(session, quest_id)
    if (
        instance is None
        and isinstance(read_quest(row).recurrence, Once)
        and await last_completion(session, quest_id)
    ):
        raise RuleError("quest.already_done")
    return await _log(session, user, row, instance, now, settings)


async def log_new_quest_afterwards(
    session: AsyncSession,
    user: UserRow,
    details: QuestDetails,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    row, instance = await add_quest(session, user, details, now)
    row.created_at = now  # the same moment as its completion, see undo_logging
    return await _log(session, user, row, instance, now, settings)


async def _log(
    session: AsyncSession,
    user: UserRow,
    row: QuestRow,
    instance: QuestInstanceRow | None,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    if instance is None:
        instance = _new_instance(user, row, now)
        session.add(instance)
    # Already in the logbook? Then this is the same as completing it there.
    if instance.status is Status.OFFERED:
        accept(instance, now, Origin.LOGGED_AFTERWARDS)
    entry = Entry(instance, row)
    await _complete(session, user, entry, now, settings)
    await session.commit()
    return entry


# --- Building blocks, the caller commits --------------------------------------------


async def _lock_entry(session: AsyncSession, user: UserRow, instance_id: UUID) -> Entry:
    mine = (QuestInstanceRow.id == instance_id, QuestInstanceRow.user_id == user.id)
    quest_id = await session.scalar(select(QuestInstanceRow.quest_id).where(*mine))
    if quest_id is None:
        raise NotFoundError("instance.not_found")
    row = await lock_row(session, user, quest_id)
    if row is None:  # deleted while waiting for the lock
        raise NotFoundError("instance.not_found")
    # Read only now: while waiting for the lock, the status may have changed.
    instance = await session.scalar(select(QuestInstanceRow).where(*mine))
    if instance is None:
        raise NotFoundError("instance.not_found")
    return Entry(instance, row)


def _new_instance(user: UserRow, row: QuestRow, now: datetime) -> QuestInstanceRow:
    calendar = calendar_of(user)
    today = calendar.day_of(now)
    return QuestInstanceRow(
        user_id=user.id,
        quest_id=row.id,
        status=Status.OFFERED,
        logical_day=today,
        shown_from=now,
        due_at=due_at(read_quest(row), today, calendar),
    )


def _is_offer_of(instance: QuestInstanceRow, quest: QuestDetails, day: date) -> bool:
    """Whether an accepted quest was among the offers from the pool on this day."""
    return (
        instance.logical_day == day
        and instance.accepted_at is not None
        # Otherwise it went straight to the logbook, see slots_used.
        and instance.accepted_at > instance.shown_from
        # Edited in the meantime: its place is now on the other side of the board.
        and not isinstance(quest.recurrence, Fixed)
    )


def _put_back_on_board(instance: QuestInstanceRow) -> None:
    instance.status = Status.OFFERED
    instance.accepted_at = None
    instance.origin = None


def _check_done_today(entry: Entry, user: UserRow, now: datetime) -> None:
    """After the logical day, what was completed is final."""
    instance, row = entry
    if instance.status is not Status.DONE or instance.completed_at is None:
        raise RuleError("instance.not_done")
    calendar = calendar_of(user)
    if calendar.day_of(instance.completed_at) != calendar.day_of(now):
        raise RuleError("instance.done_on_another_day")
    if not row.is_active:
        raise RuleError("quest.deleted")


async def _has_instances(session: AsyncSession, quest_id: UUID) -> bool:
    instance_id = await session.scalar(
        select(QuestInstanceRow.id)
        .where(QuestInstanceRow.quest_id == quest_id)
        .limit(1)
    )
    return instance_id is not None


async def _reopen(session: AsyncSession, instance: QuestInstanceRow) -> None:
    if await open_instance(session, instance.quest_id):
        raise RuleError("quest.already_open")
    instance.status = Status.ACCEPTED
    instance.completed_at = None
    instance.snapshot_name = None
    instance.snapshot_side = None
    instance.snapshot_fun_kind = None
    instance.snapshot_size = None
    instance.snapshot_points = None
    instance.snapshot_was_main = None
    instance.snapshot_was_escalated = None
    instance.snapshot_balance = None


async def _complete(
    session: AsyncSession,
    user: UserRow,
    entry: Entry,
    now: datetime,
    settings: BalanceSettings,
) -> None:
    """Writes the snapshot: later changes to the quest do not change the past."""
    instance, row = entry
    # Before this quest counts itself: the state of the scale it was done in.
    balance = await fun_share(session, user.id, now, settings)
    quest = read_quest(row)
    was_main = is_main(quest, calendar_of(user).day_of(now))

    instance.status = Status.DONE
    instance.completed_at = now
    instance.snapshot_name = row.name
    instance.snapshot_side = row.side
    instance.snapshot_fun_kind = row.fun_kind
    instance.snapshot_size = row.size
    instance.snapshot_points = points_for(row.size, settings)
    instance.snapshot_was_main = was_main
    instance.snapshot_was_escalated = was_main and isinstance(quest.binding, From)
    instance.snapshot_balance = balance
