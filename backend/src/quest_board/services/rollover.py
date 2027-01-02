"""The change of day (concept, section 8): old instances expire, new ones appear.

It runs with the first request of a day and catches up on missed days one by one. The
pool is drawn at the end, only for today. That completed quests become final needs no
code here, reopening checks the day.
"""

from collections.abc import Sequence
from datetime import date, datetime, timedelta
from random import Random
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import BalanceSettings, PoolSettings
from quest_board.db.mapping import read_quest
from quest_board.db.models import QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.appearance import appearance, is_main
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.instances import OPEN, Origin, Status
from quest_board.services.balance import weights
from quest_board.services.pool import (
    Candidate,
    draw,
    fun_done_lately,
    open_fixed_work,
    slots_for_fun,
    times_offered,
)
from quest_board.services.quests import (
    accept,
    build_instance,
    build_offer,
    calendar_of,
    is_in_pool,
    last_completions,
    open_statuses,
)


async def ensure_rollover(
    session: AsyncSession,
    user: UserRow,
    now: datetime,
    settings: PoolSettings,
    balance_settings: BalanceSettings,
    random: Random,
) -> None:
    """Check, lock, check again: cheap for most requests, and only one does the work."""
    today = calendar_of(user).day_of(now)
    if user.last_rollover_day and user.last_rollover_day >= today:
        return

    # A second request waits here until the first one has committed.
    last_day = await session.scalar(
        select(UserRow.last_rollover_day).where(UserRow.id == user.id).with_for_update()
    )
    if last_day is None or last_day < today:
        # The very first time there is nothing to catch up on.
        first = last_day + timedelta(days=1) if last_day else today
        days = [first + timedelta(days=n) for n in range((today - first).days + 1)]
        await _rollover(session, user, days)
        await _draw_pool(session, user, today, settings, balance_settings, random)
        await session.execute(
            update(UserRow).where(UserRow.id == user.id).values(last_rollover_day=today)
        )
    # Also without changes: this releases the lock.
    await session.commit()


async def _rollover(session: AsyncSession, user: UserRow, days: Sequence[date]) -> None:
    # Locked like for every other action, so nothing is completed at the same time.
    # Always in the same order, so two transactions never wait for each other.
    rows = await session.scalars(
        select(QuestRow)
        .where(QuestRow.user_id == user.id, QuestRow.is_active)
        .order_by(QuestRow.id)
        .with_for_update()
    )
    quests = rows.all()
    open_instances = {
        instance.quest_id: instance
        for instance in await session.scalars(
            select(QuestInstanceRow).where(
                QuestInstanceRow.user_id == user.id, QuestInstanceRow.status.in_(OPEN)
            )
        )
    }
    last_shown = await _last_occurrences(session, user)
    last_done = await last_completions(session, user)

    calendar = calendar_of(user)
    new: list[QuestInstanceRow] = []
    for row in quests:
        done_at = last_done.get(row.id)
        new += _catch_up(
            row,
            open_instances.get(row.id),
            last_shown.get(row.id),
            calendar.day_of(done_at) if done_at else None,
            days,
            calendar,
        )
    # First close the old ones: a quest never has two open instances.
    await session.flush()
    session.add_all(new)
    await session.flush()


def _catch_up(
    row: QuestRow,
    instance: QuestInstanceRow | None,
    last_shown: date | None,
    last_done: date | None,
    days: Sequence[date],
    calendar: UserCalendar,
) -> list[QuestInstanceRow]:
    """Plays the days for one quest. Changes its open instance, returns the new ones."""
    quest = read_quest(row)
    new: list[QuestInstanceRow] = []
    for day in days:
        start = calendar.start_of(day)
        if instance and instance.expires_at and instance.expires_at <= start:
            instance.status = Status.EXPIRED
            instance = None
        elif instance and instance.status is Status.OFFERED:
            if is_main(quest, day):
                accept(instance, start, Origin.AUTO_LOGBOOK)
            elif instance.expires_at is None and instance.logical_day < day:
                # Drawn from the pool, but nobody wanted it.
                instance.status = Status.RETURNED
                instance = None

        if instance is None:
            appears = appearance(
                quest, start, calendar, last_shown=last_shown, last_done=last_done
            )
            if appears:
                instance = build_instance(row, appears, start)
                new.append(instance)
                if appears.expires_at:
                    last_shown = appears.logical_day
    return new


async def _draw_pool(
    session: AsyncSession,
    user: UserRow,
    today: date,
    settings: PoolSettings,
    balance_settings: BalanceSettings,
    random: Random,
) -> None:
    calendar = calendar_of(user)
    start = calendar.start_of(today)
    rows = await session.scalars(
        select(QuestRow)
        .where(QuestRow.user_id == user.id, QuestRow.is_active)
        .order_by(QuestRow.id)
    )
    is_open = await open_statuses(session, user)
    last_done = await last_completions(session, user)
    offered = await times_offered(session, user)

    by_id: dict[UUID, QuestRow] = {}
    candidates: list[Candidate] = []
    for row in rows:
        quest = read_quest(row)
        done_at = last_done.get(row.id)
        done_day = calendar.day_of(done_at) if done_at else None
        if row.id not in is_open and is_in_pool(quest, done_day, today):
            by_id[row.id] = row
            candidates.append(Candidate(quest, offered.get(row.id, 0)))

    # Everything as it was when the day began: what is done today counts tomorrow.
    done = await weights(session, user.id, start, balance_settings)
    missing_fun = balance_settings.target - done.fun_share(balance_settings)
    fixed_work = await open_fixed_work(session, user)
    fun_slots = slots_for_fun(missing_fun, fixed_work, settings)
    fun_done = await fun_done_lately(session, user, start, settings)
    for quest in draw(candidates, fun_slots, fun_done, today, settings, random):
        session.add(build_offer(by_id[quest.id], start, calendar))
    await session.flush()


async def _last_occurrences(session: AsyncSession, user: UserRow) -> dict[UUID, date]:
    """Per quest the day of its last occurrence, only for fixed schedules."""
    rows = await session.execute(
        select(QuestInstanceRow.quest_id, func.max(QuestInstanceRow.logical_day))
        .where(
            QuestInstanceRow.user_id == user.id,
            QuestInstanceRow.expires_at.is_not(None),
        )
        .group_by(QuestInstanceRow.quest_id)
    )
    return {quest_id: day for quest_id, day in rows}
