from fastapi import APIRouter, status

from quest_board.api.dependencies import CurrentUserDep
from quest_board.db.session import SessionDep
from quest_board.schemas.board import BoardResponse
from quest_board.schemas.error import ErrorResponse
from quest_board.services.board import read_board
from quest_board.services.quests import calendar_of

router = APIRouter(
    prefix="/board",
    tags=["board"],
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "`user.not_set_up`",
        }
    },
)


@router.get("")
async def get_board(session: SessionDep, user: CurrentUserDep) -> BoardResponse:
    """What can be accepted today: all side quests with a fixed schedule that are due,
    and a selection from the pool, drawn once a day."""
    return BoardResponse.of(await read_board(session, user), calendar_of(user))
