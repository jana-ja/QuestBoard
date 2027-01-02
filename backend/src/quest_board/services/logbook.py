"""What happens to a quest in the logbook (concept, section 4).

Every action locks its quest first. Two clicks at the same time run one after the
other, and the second one sees what the first one did.
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import Delete, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import BalanceSettings
from quest_board.db.mapping import read_quest
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import appearance, can_accept, due_at, is_main
from quest_board.domain.calendar import UserCalendar, add
from quest_board.domain.errors import NotFoundError, RuleError
from quest_board.domain.instances import OPEN, Origin, ReturnedTo, Status, Undo
from quest_board.domain.logging import completes_open, moment_of
from quest_board.domain.quests import Cooldown, Fixed, From, Once, QuestDetails
from quest_board.services.balance import points_for, weights
from quest_board.services.quests import (
    accept,
    add_quest,
    build_instance,
    calendar_of,
    completed_or_logged_at,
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
            completed_or_logged_at() >= calendar.start_of(calendar.day_of(now)),
        ).order_by(completed_or_logged_at().desc(), QuestInstanceRow.id)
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
    _check_can_undo(entry, entry.instance.completed_at, user, now)
    await _reopen(session, entry.instance)
    await session.commit()
    return entry


def undo_for(
    instance: QuestInstanceRow, now: datetime, calendar: UserCalendar
) -> Undo | None:
    """What fits to an entry that is done: it can only be open in the logbook again if
    it could have been open there today."""
    if instance.completed_at is None:
        return None
    done_today = calendar.day_of(instance.completed_at) == calendar.day_of(now)
    if done_today and instance.status_before_logging is not Status.EXPIRED:
        return Undo.REOPEN
    return Undo.UNDO_LOGGING


async def undo_logging(
    session: AsyncSession, user: UserRow, instance_id: UUID, now: datetime
) -> None:
    """As if it had never been logged: a new quest is gone, an existing one is back
    where it was."""
    entry = await _lock_entry(session, user, instance_id)
    instance, row = entry
    logged_at = instance.logged_at
    _check_can_undo(entry, logged_at or instance.completed_at, user, now)

    if logged_at is None:
        # Completed in the logbook: that is where it was.
        await _reopen(session, instance)
    elif row.created_at == logged_at:
        await _delete_new_quest(session, row, instance, logged_at)
    else:
        match instance.status_before_logging:
            case None:
                await session.delete(instance)
            case Status.EXPIRED:
                _clear_completion(instance)
                instance.status = Status.EXPIRED
                if instance.origin is Origin.LOGGED_AFTERWARDS:
                    instance.accepted_at = None  # it was never in the logbook
                    instance.origin = None
            case before:
                await session.execute(_appeared_by_logging(row.id, logged_at))
                await _reopen(session, instance)
                if before is Status.OFFERED:
                    _put_back_on_board(instance)
    await session.commit()


async def log_quest_afterwards(
    session: AsyncSession,
    user: UserRow,
    quest_id: UUID,
    done_on: date | None,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    """Completes an existing quest that was done without accepting it first.

    A running cooldown does not matter: what was done was done.
    """
    done_at = moment_of(done_on, now, calendar_of(user))
    row = await lock_quest(session, user, quest_id)
    if (
        isinstance(read_quest(row).recurrence, Once)
        and await open_instance(session, quest_id) is None
        and await last_completion(session, quest_id)
    ):
        raise RuleError("quest.already_done")
    return await _log(session, user, row, done_at, now, settings)


async def log_new_quest_afterwards(
    session: AsyncSession,
    user: UserRow,
    details: QuestDetails,
    done_on: date | None,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    done_at = moment_of(done_on, now, calendar_of(user))
    row, _ = await add_quest(session, user, details, now)
    row.created_at = now  # the same moment as logged_at, see undo_logging
    return await _log(session, user, row, done_at, now, settings)


async def _log(
    session: AsyncSession,
    user: UserRow,
    row: QuestRow,
    done_at: datetime,
    now: datetime,
    settings: BalanceSettings,
) -> Entry:
    calendar = calendar_of(user)
    done_on = calendar.day_of(done_at)
    instance = await _instance_for(session, row, done_on, calendar.day_of(now))
    before = instance.status if instance else None
    # On its way to "done" the instance is in states that must not be saved.
    with session.no_autoflush:
        if instance is None:
            instance = _new_instance(user, row, done_at)
            accept(instance, done_at, Origin.LOGGED_AFTERWARDS)
        elif instance.origin is None:
            accept(instance, now, Origin.LOGGED_AFTERWARDS)
        # Otherwise it was in the logbook: the same as completing it there.
        entry = Entry(instance, row)
        await _complete(session, user, entry, done_at, settings)
    instance.logged_at = now
    instance.status_before_logging = before
    session.add(instance)
    await session.flush()

    if before in OPEN and isinstance(read_quest(row).recurrence, Cooldown):
        # A cooldown that started in the past can be over: a main quest is due again.
        appears = appearance(read_quest(row), now, calendar, last_done=done_on)
        if appears:
            session.add(build_instance(row, appears, now))
    await session.commit()
    return entry


async def _instance_for(
    session: AsyncSession, row: QuestRow, done_on: date, today: date
) -> QuestInstanceRow | None:
    """The instance that is done when the quest was done on this day, None if there
    was none."""
    quest = read_quest(row)
    instance = await open_instance(session, row.id)
    if instance and completes_open(quest, instance.logical_day, done_on, today):
        return instance
    if not isinstance(quest.recurrence, Fixed):
        return None
    # The day belongs to the occurrence before it, even if that was not available for
    # the whole interval.
    occurrence = await session.scalar(
        select(QuestInstanceRow)
        .where(
            QuestInstanceRow.quest_id == row.id,
            QuestInstanceRow.expires_at.is_not(None),
            QuestInstanceRow.logical_day <= done_on,
        )
        .order_by(QuestInstanceRow.logical_day.desc())
        .limit(1)
    )
    if (
        occurrence
        and occurrence.status is Status.EXPIRED
        and done_on < add(occurrence.logical_day, quest.recurrence.every)
    ):
        return occurrence
    return None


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


def _check_can_undo(
    entry: Entry, since: datetime | None, user: UserRow, now: datetime
) -> None:
    """After the logical day, what was completed or logged is final."""
    instance, row = entry
    if instance.status is not Status.DONE or since is None:
        raise RuleError("instance.not_done")
    calendar = calendar_of(user)
    if calendar.day_of(since) != calendar.day_of(now):
        raise RuleError("instance.done_on_another_day")
    if not row.is_active:
        raise RuleError("quest.deleted")


def _appeared_by_logging(quest_id: UUID, logged_at: datetime) -> Delete:
    """The main quest that was due again at once, unless it is already done."""
    return delete(QuestInstanceRow).where(
        QuestInstanceRow.quest_id == quest_id,
        QuestInstanceRow.status == Status.ACCEPTED,
        QuestInstanceRow.origin == Origin.AUTO_LOGBOOK,
        QuestInstanceRow.accepted_at == logged_at,
    )


async def _delete_new_quest(
    session: AsyncSession, row: QuestRow, logged: QuestInstanceRow, logged_at: datetime
) -> None:
    """Deletes what logging has created. The quest stays if it was used since then."""
    await session.delete(logged)
    await session.flush()
    await session.execute(_appeared_by_logging(row.id, logged_at))
    used = await session.scalar(
        select(QuestInstanceRow.id)
        .where(
            QuestInstanceRow.quest_id == row.id,
            QuestInstanceRow.status != Status.OFFERED,
        )
        .limit(1)
    )
    if used is None:
        await session.execute(
            delete(QuestInstanceRow).where(QuestInstanceRow.quest_id == row.id)
        )
        await session.delete(row)


async def _reopen(session: AsyncSession, instance: QuestInstanceRow) -> None:
    if await open_instance(session, instance.quest_id):
        raise RuleError("quest.already_open")
    _clear_completion(instance)
    instance.status = Status.ACCEPTED


def _clear_completion(instance: QuestInstanceRow) -> None:
    instance.completed_at = None
    instance.logged_at = None
    instance.status_before_logging = None
    instance.snapshot_name = None
    instance.snapshot_side = None
    instance.snapshot_fun_kind = None
    instance.snapshot_size = None
    instance.snapshot_points = None
    instance.snapshot_was_main = None
    instance.snapshot_was_escalated = None
    instance.snapshot_balance = None
    instance.snapshot_branches = None


async def _complete(
    session: AsyncSession,
    user: UserRow,
    entry: Entry,
    done_at: datetime,
    settings: BalanceSettings,
) -> None:
    """Writes the snapshot: later changes to the quest do not change the past."""
    instance, row = entry
    # Before this quest counts itself: the state of the scale it was done in.
    balance = (await weights(session, user.id, done_at, settings)).fun_share(settings)
    quest = read_quest(row)
    was_main = is_main(quest, calendar_of(user).day_of(done_at))

    instance.status = Status.DONE
    instance.completed_at = done_at
    # Could be left over: the version before this one does not know these columns.
    instance.logged_at = None
    instance.status_before_logging = None
    instance.snapshot_name = row.name
    instance.snapshot_side = row.side
    instance.snapshot_fun_kind = row.fun_kind
    instance.snapshot_size = row.size
    instance.snapshot_points = points_for(row.size, settings)
    instance.snapshot_was_main = was_main
    instance.snapshot_was_escalated = was_main and isinstance(quest.binding, From)
    instance.snapshot_balance = balance
    instance.snapshot_branches = list(row.branches)
