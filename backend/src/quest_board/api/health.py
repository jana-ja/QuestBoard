import asyncio
import logging

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from quest_board.db.session import SessionDep
from quest_board.schemas.error import ErrorResponse
from quest_board.schemas.health import HealthResponse

logger = logging.getLogger(__name__)

# Without a limit, connecting to a silent database can take minutes. If an open
# connection freezes, psycopg adds about 10 s for trying to cancel the query.
DATABASE_TIMEOUT_SECONDS = 3

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "`health.database_unavailable`",
        }
    },
)  # response_model is redundant here because of return type annotation
async def check_health(session: SessionDep) -> HealthResponse:
    try:
        async with asyncio.timeout(DATABASE_TIMEOUT_SECONDS):
            await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, TimeoutError) as error:
        # The reason belongs in the log, not in a public response.
        logger.warning("database unavailable: %r", error)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="health.database_unavailable"
        ) from error
    return HealthResponse(status="ok")
