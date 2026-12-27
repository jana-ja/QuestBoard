from fastapi import APIRouter

from quest_board.api.dependencies import CurrentUserDep, NowDep
from quest_board.api.errors import NEEDS_USER
from quest_board.db.session import SessionDep
from quest_board.schemas.board import BoardResponse
from quest_board.services.board import read_board
from quest_board.services.quests import calendar_of

router = APIRouter(
    prefix="/board",
    tags=["board"],
    responses=NEEDS_USER,
)


@router.get("")
async def get_board(
    session: SessionDep, user: CurrentUserDep, now: NowDep
) -> BoardResponse:
    """What can be accepted today: all side quests with a fixed schedule that are due,
    and a selection from the pool, drawn once a day."""
    return BoardResponse.of(await read_board(session, user), now, calendar_of(user))
