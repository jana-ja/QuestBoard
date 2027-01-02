from fastapi import APIRouter, Depends

from quest_board.api.auth import router as auth_router
from quest_board.api.balance import router as balance_router
from quest_board.api.board import router as board_router
from quest_board.api.dependencies import check_origin
from quest_board.api.guilds import router as guilds_router
from quest_board.api.health import router as health_router
from quest_board.api.hero import router as hero_router
from quest_board.api.logbook import router as logbook_router
from quest_board.api.profile import router as profile_router
from quest_board.api.quests import router as quests_router

# Here and not per endpoint, so nobody can forget it.
api_router = APIRouter(dependencies=[Depends(check_origin)])
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(balance_router)
api_router.include_router(board_router)
api_router.include_router(quests_router)
api_router.include_router(guilds_router)
api_router.include_router(hero_router)
api_router.include_router(logbook_router)
api_router.include_router(profile_router)
