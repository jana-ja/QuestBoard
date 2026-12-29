from uuid import UUID

from fastapi import APIRouter, status

from quest_board.api.dependencies import CurrentUserDep, NowDep, PoolSettingsDep
from quest_board.api.errors import INVALID_QUEST, NEEDS_USER, documented
from quest_board.db.session import SessionDep
from quest_board.domain.quests import QuestChanges
from quest_board.schemas.quest import CreateQuestRequest, QuestResponse
from quest_board.services import editing, quests

NOT_FOUND = documented(status.HTTP_404_NOT_FOUND, "quest.not_found")

router = APIRouter(
    prefix="/quests",
    tags=["quests"],
    responses=NEEDS_USER,
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses=INVALID_QUEST
    | documented(status.HTTP_409_CONFLICT, "quest.not_available"),
)
async def create_quest(
    request: CreateQuestRequest,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
    settings: PoolSettingsDep,
) -> QuestResponse:
    """Forbidden combinations are answered with 422, `type` holds the code, for example
    `quest.from_requires_work`. With `accept` the quest is in the logbook right away. If
    that is not possible today, nothing is created."""
    state = await quests.create_quest(
        session, user, request, now, settings, into_logbook=request.accept
    )
    return QuestResponse.of(state, quests.calendar_of(user).day_of(now))


@router.get("")
async def list_quests(
    session: SessionDep, user: CurrentUserDep, now: NowDep
) -> list[QuestResponse]:
    """All quests that can still come up, newest first. Completed one-time quests are
    gone."""
    today = quests.calendar_of(user).day_of(now)
    states = await quests.list_quests(session, user, now)
    return [QuestResponse.of(state, today) for state in states]


@router.patch("/{quest_id}", responses=NOT_FOUND | INVALID_QUEST)
async def update_quest(
    quest_id: UUID,
    changes: QuestChanges,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
) -> QuestResponse:
    """Missing fields stay as they are. `side`, `recurrence` and `binding` are replaced
    as a whole. The rules apply to the result, with the same codes as for a new
    quest."""
    state = await editing.update_quest(session, user, quest_id, changes, now)
    return QuestResponse.of(state, quests.calendar_of(user).day_of(now))


@router.delete(
    "/{quest_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
async def delete_quest(
    quest_id: UUID, session: SessionDep, user: CurrentUserDep
) -> None:
    """Open instances disappear as well. What was completed stays in the history."""
    await editing.delete_quest(session, user, quest_id)
