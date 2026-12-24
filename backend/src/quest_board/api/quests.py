from fastapi import APIRouter, status

from quest_board.api.dependencies import CurrentUserDep, NowDep
from quest_board.db.session import SessionDep
from quest_board.schemas.error import ErrorResponse
from quest_board.schemas.quest import CreateQuestRequest, QuestResponse
from quest_board.services import quests

router = APIRouter(
    prefix="/quests",
    tags=["quests"],
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "`user.not_set_up`",
        }
    },
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_quest(
    request: CreateQuestRequest, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> QuestResponse:
    """Forbidden combinations are answered with 422, `type` holds the code, for example
    `quest.from_requires_work`."""
    state = await quests.create_quest(session, user, request, now)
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
