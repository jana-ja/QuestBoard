"""The settings of the user."""

from fastapi import APIRouter

from quest_board.api.dependencies import CurrentUserDep, NowDep
from quest_board.api.errors import INVALID_QUEST, NEEDS_USER
from quest_board.db.session import SessionDep
from quest_board.schemas.profile import ProfileRequest, ProfileResponse
from quest_board.services import profile

router = APIRouter(prefix="/profile", tags=["profile"], responses=NEEDS_USER)


@router.get("")
async def read_profile(user: CurrentUserDep) -> ProfileResponse:
    return ProfileResponse.of(user)


@router.put("", responses=INVALID_QUEST)
async def update_profile(
    request: ProfileRequest, session: SessionDep, user: CurrentUserDep, now: NowDep
) -> ProfileResponse:
    """Applies at once. Today can get shorter or longer, but no day is repeated or
    skipped."""
    changed = await profile.update_profile(
        session, user, request.time_zone, request.day_start, now
    )
    return ProfileResponse.of(changed)
