"""The logbook and everything that can be done with the quests in it."""

from typing import assert_never
from uuid import UUID

from fastapi import APIRouter, status

from quest_board.api.dependencies import (
    BalanceSettingsDep,
    CurrentUserDep,
    GuildSettingsDep,
    NowDep,
)
from quest_board.api.errors import (
    INVALID_QUEST,
    NEEDS_USER,
    Responses,
    documented,
)
from quest_board.db.session import SessionDep
from quest_board.domain.errors import ErrorCode
from quest_board.domain.logging import loggable_days
from quest_board.schemas.logbook import (
    CompletedEntry,
    LogAfterwardsRequest,
    LogbookEntry,
    LogbookResponse,
    LogExistingQuest,
    LoggableDaysResponse,
    LogNewQuest,
    ReturnResponse,
)
from quest_board.services import logbook
from quest_board.services.guilds import promotions_by
from quest_board.services.quests import calendar_of


def errors(not_found: ErrorCode, *conflicts: ErrorCode) -> Responses:
    return documented(status.HTTP_404_NOT_FOUND, not_found) | documented(
        status.HTTP_409_CONFLICT, *conflicts
    )


router = APIRouter(
    tags=["logbook"],
    responses=NEEDS_USER,
)


@router.get("/logbook")
async def read_logbook(
    session: SessionDep, user: CurrentUserDep, now: NowDep
) -> LogbookResponse:
    """Open quests, the most urgent first, and what was completed today."""
    content = await logbook.read_logbook(session, user, now)
    return LogbookResponse.of(content, now, calendar_of(user))


@router.post(
    "/quests/{quest_id}/accept",
    responses=errors(
        "quest.not_found", "quest.already_accepted", "quest.not_available"
    ),
)
async def accept_quest(
    quest_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> LogbookEntry:
    entry = await logbook.accept_quest(session, user, quest_id, now)
    return LogbookEntry.of(entry, now, calendar_of(user))


@router.post(
    "/instances/{instance_id}/accept",
    responses=errors("instance.not_found", "instance.not_offered"),
)
async def accept_instance(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> LogbookEntry:
    entry = await logbook.accept_instance(session, user, instance_id, now)
    return LogbookEntry.of(entry, now, calendar_of(user))


@router.post(
    "/instances/{instance_id}/complete",
    responses=errors("instance.not_found", "instance.not_accepted"),
)
async def complete_instance(
    instance_id: UUID,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
    settings: BalanceSettingsDep,
    guild_settings: GuildSettingsDep,
) -> CompletedEntry:
    entry = await logbook.complete_instance(session, user, instance_id, now, settings)
    return CompletedEntry.with_promotions(
        LogbookEntry.of(entry, now, calendar_of(user)),
        await promotions_by(session, entry.instance, guild_settings),
    )


@router.post(
    "/instances/{instance_id}/return",
    responses=errors(
        "instance.not_found", "instance.not_accepted", "quest.cannot_return_main"
    ),
)
async def return_instance(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> ReturnResponse:
    """An offer of today goes back on the board, an older one into the pool."""
    returned_to = await logbook.return_instance(session, user, instance_id, now)
    return ReturnResponse(returned_to=returned_to)


CANNOT_UNDO = errors(
    "instance.not_found",
    "instance.not_done",
    "instance.done_on_another_day",
    "quest.already_open",
    "quest.deleted",
)


@router.post("/instances/{instance_id}/reopen", responses=CANNOT_UNDO)
async def reopen_instance(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> LogbookEntry:
    entry = await logbook.reopen_instance(session, user, instance_id, now)
    return LogbookEntry.of(entry, now, calendar_of(user))


@router.post(
    "/instances/{instance_id}/undo-logging",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CANNOT_UNDO,
)
async def undo_logging(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> None:
    """As if it had never been logged. Reopening instead leaves the quest in the
    logbook."""
    await logbook.undo_logging(session, user, instance_id, now)


@router.get("/log-afterwards")
async def read_loggable_days(user: CurrentUserDep, now: NowDep) -> LoggableDaysResponse:
    """The days for which something can be logged."""
    return LoggableDaysResponse(days=loggable_days(calendar_of(user).day_of(now)))


@router.post(
    "/log-afterwards",
    status_code=status.HTTP_201_CREATED,
    responses=errors("quest.not_found", "quest.already_done") | INVALID_QUEST,
)
async def log_afterwards(
    request: LogAfterwardsRequest,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
    settings: BalanceSettingsDep,
    guild_settings: GuildSettingsDep,
) -> CompletedEntry:
    """Something that is already done: an existing quest or a new one."""
    match request:
        case LogExistingQuest(quest_id=quest_id):
            entry = await logbook.log_quest_afterwards(
                session, user, quest_id, request.done_on, now, settings
            )
        case LogNewQuest(quest=quest):
            entry = await logbook.log_new_quest_afterwards(
                session, user, quest, request.done_on, now, settings
            )
        case _ as unreachable:
            assert_never(unreachable)
    return CompletedEntry.with_promotions(
        LogbookEntry.of(entry, now, calendar_of(user)),
        await promotions_by(session, entry.instance, guild_settings),
    )
