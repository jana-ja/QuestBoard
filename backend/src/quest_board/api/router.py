from fastapi import APIRouter

from quest_board.api.health import router as health_router
from quest_board.api.logbook import router as logbook_router
from quest_board.api.quests import router as quests_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(quests_router)
api_router.include_router(logbook_router)
