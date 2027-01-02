from fastapi import APIRouter

from quest_board.api.dependencies import BalanceSettingsDep, CurrentUserDep, NowDep
from quest_board.api.errors import NEEDS_USER
from quest_board.db.session import SessionDep
from quest_board.schemas.balance import BalanceResponse
from quest_board.services.balance import weights
from quest_board.services.pool import offers_by_side
from quest_board.services.quests import calendar_of

router = APIRouter(prefix="/balance", tags=["balance"], responses=NEEDS_USER)


@router.get("")
async def read_balance(
    session: SessionDep, user: CurrentUserDep, now: NowDep, settings: BalanceSettingsDep
) -> BalanceResponse:
    """The scales of work and fun, as they are right now."""
    return BalanceResponse.of(
        await weights(session, user.id, now, settings),
        await offers_by_side(session, user, calendar_of(user).day_of(now)),
        settings,
    )
