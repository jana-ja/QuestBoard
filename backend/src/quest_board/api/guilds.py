from fastapi import APIRouter, Depends

from quest_board.api.dependencies import get_current_user
from quest_board.api.errors import NEEDS_USER
from quest_board.domain.guilds import BRANCHES
from quest_board.schemas.guild import GuildResponse

router = APIRouter(prefix="/guilds", tags=["guilds"], responses=NEEDS_USER)


@router.get("", dependencies=[Depends(get_current_user)])
async def list_guilds() -> list[GuildResponse]:
    """All guilds with their branches, in the order to show them. The same for
    everybody."""
    return [
        GuildResponse(guild=guild, branches=list(branches))
        for guild, branches in BRANCHES.items()
    ]
