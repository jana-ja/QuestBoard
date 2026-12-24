"""The logbook and everything that can be done with the quests in it."""

from typing import Any, assert_never
from uuid import UUID

from fastapi import APIRouter, status

from quest_board.api.dependencies import BalanceSettingsDep, CurrentUserDep, NowDep
from quest_board.db.session import SessionDep
from quest_board.schemas.error import ErrorResponse
from quest_board.schemas.logbook import (
    LogAfterwardsRequest,
    LogbookEntry,
    LogbookResponse,
    LogExistingQuest,
    LogNewQuest,
)
from quest_board.services import logbook
from quest_board.services.quests import calendar_of

type Responses = dict[int | str, dict[str, Any]]


def errors(not_found: str, *conflicts: str) -> Responses:
    """Documents the codes an action can answer with."""
    return {
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": f"`{not_found}`",
        },
        status.HTTP_409_CONFLICT: {
            "model": ErrorResponse,
            "description": ", ".join(f"`{code}`" for code in conflicts),
        },
    }


router = APIRouter(
    tags=["logbook"],
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "`user.not_set_up`",
        }
    },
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
) -> LogbookEntry:
    entry = await logbook.complete_instance(session, user, instance_id, now, settings)
    return LogbookEntry.of(entry, now, calendar_of(user))


@router.post(
    "/instances/{instance_id}/return",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errors(
        "instance.not_found", "instance.not_accepted", "quest.cannot_return_main"
    ),
)
async def return_instance(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> None:
    await logbook.return_instance(session, user, instance_id, now)


@router.post(
    "/instances/{instance_id}/reopen",
    responses=errors(
        "instance.not_found",
        "instance.not_done",
        "instance.done_on_another_day",
        "quest.already_open",
        "quest.deleted",
    ),
)
async def reopen_instance(
    instance_id: UUID, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> LogbookEntry:
    entry = await logbook.reopen_instance(session, user, instance_id, now)
    return LogbookEntry.of(entry, now, calendar_of(user))


@router.post(
    "/log-afterwards",
    status_code=status.HTTP_201_CREATED,
    responses=errors("quest.not_found", "quest.already_done"),
)
async def log_afterwards(
    request: LogAfterwardsRequest,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
    settings: BalanceSettingsDep,
) -> LogbookEntry:
    """Something that is already done: an existing quest or a new one."""
    match request:
        case LogExistingQuest(quest_id=quest_id):
            entry = await logbook.log_quest_afterwards(
                session, user, quest_id, now, settings
            )
        case LogNewQuest(quest=quest):
            entry = await logbook.log_new_quest_afterwards(
                session, user, quest, now, settings
            )
        case _ as unreachable:
            assert_never(unreachable)
    return LogbookEntry.of(entry, now, calendar_of(user))
