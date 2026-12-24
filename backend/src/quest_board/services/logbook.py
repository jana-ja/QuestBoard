"""What happens to a quest in the logbook (concept, section 4).

Every action locks its quest first. Two clicks at the same time run one after the
other, and the second one sees what the first one did.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import BalanceSettings
from quest_board.db.mapping import read_quest
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import can_accept, due_at, is_main
from quest_board.domain.errors import NotFoundError, RuleError
from quest_board.domain.instances import OPEN, Origin, Status
from quest_board.domain.quests import From, Once, QuestDetails
from quest_board.services.balance import fun_share, points_for
from quest_board.services.quests import add_quest, calendar_of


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
    _accept(entry.instance, now, Origin.BOARD)
    await session.commit()
    return entry


async def accept_quest(
    session: AsyncSession, user: UserRow, quest_id: UUID, now: datetime
) -> Entry:
    """Takes a quest straight from the overview, whether it is on the board or not."""
    row = await _lock_quest(session, user, quest_id)
    instance = await _open_instance(session, quest_id)
    if instance and instance.status is Status.ACCEPTED:
        raise RuleError("quest.already_accepted")

    calendar = calendar_of(user)
    done_at = await _last_completion(session, quest_id)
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
    _accept(instance, now, Origin.BOARD)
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
) -> None:
    instance, row = await _lock_entry(session, user, instance_id)
    if instance.status is not Status.ACCEPTED:
        raise RuleError("instance.not_accepted")
    if is_main(read_quest(row), calendar_of(user).day_of(now)):
        raise RuleError("quest.cannot_return_main")

    if instance.expires_at:
        # Fixed schedule: back on the board until this occurrence is over.
        instance.status = Status.OFFERED
        instance.accepted_at = None
        instance.origin = None
    else:
        # Back in the pool, the next draw or acceptance creates a new instance.
        instance.status = Status.RETURNED
    await session.commit()


async def reopen_instance(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> Entry:
    """Undo. Points, balance and cooldown follow, as they are derived from instances."""
    entry = await _lock_entry(session, user, instance_id)
    instance = entry.instance
    if instance.status is not Status.DONE or instance.completed_at is None:
        raise RuleError("instance.not_done")
    calendar = calendar_of(user)
    if calendar.day_of(instance.completed_at) != calendar.day_of(now):
        raise RuleError("instance.done_on_another_day")
    if await _open_instance(session, instance.quest_id):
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
    await session.commit()
    return entry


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
    row = await _lock_quest(session, user, quest_id)
    instance = await _open_instance(session, quest_id)
    if (
        instance is None
        and isinstance(read_quest(row).recurrence, Once)
        and await _last_completion(session, quest_id)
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
        _accept(instance, now, Origin.LOGGED_AFTERWARDS)
    entry = Entry(instance, row)
    await _complete(session, user, entry, now, settings)
    await session.commit()
    return entry


# --- Building blocks, the caller commits --------------------------------------------


async def _lock_quest(session: AsyncSession, user: UserRow, quest_id: UUID) -> QuestRow:
    row = await session.scalar(
        select(QuestRow)
        .where(QuestRow.id == quest_id, QuestRow.user_id == user.id, QuestRow.is_active)
        .with_for_update()
    )
    if row is None:
        raise NotFoundError("quest.not_found")
    return row


async def _lock_entry(session: AsyncSession, user: UserRow, instance_id: UUID) -> Entry:
    mine = (QuestInstanceRow.id == instance_id, QuestInstanceRow.user_id == user.id)
    quest_id = await session.scalar(select(QuestInstanceRow.quest_id).where(*mine))
    if quest_id is None:
        raise NotFoundError("instance.not_found")
    row = await _lock_quest(session, user, quest_id)
    # Read only now: while waiting for the lock, the status may have changed.
    instance = await session.scalar(select(QuestInstanceRow).where(*mine))
    if instance is None:
        raise NotFoundError("instance.not_found")
    return Entry(instance, row)


async def _open_instance(
    session: AsyncSession, quest_id: UUID
) -> QuestInstanceRow | None:
    return await session.scalar(
        select(QuestInstanceRow).where(
            QuestInstanceRow.quest_id == quest_id, QuestInstanceRow.status.in_(OPEN)
        )
    )


async def _last_completion(session: AsyncSession, quest_id: UUID) -> datetime | None:
    return await session.scalar(
        select(func.max(QuestInstanceRow.completed_at)).where(
            QuestInstanceRow.quest_id == quest_id
        )
    )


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


def _accept(instance: QuestInstanceRow, now: datetime, origin: Origin) -> None:
    instance.status = Status.ACCEPTED
    instance.accepted_at = now
    instance.origin = origin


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
