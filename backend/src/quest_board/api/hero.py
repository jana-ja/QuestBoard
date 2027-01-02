from fastapi import APIRouter

from quest_board.api.dependencies import CurrentUserDep, GuildSettingsDep
from quest_board.api.errors import NEEDS_USER
from quest_board.db.session import SessionDep
from quest_board.schemas.hero import GuildStanding, HeroResponse
from quest_board.services.guilds import points_by_guild

router = APIRouter(prefix="/hero", tags=["hero"], responses=NEEDS_USER)


@router.get("")
async def read_hero(
    session: SessionDep, user: CurrentUserDep, settings: GuildSettingsDep
) -> HeroResponse:
    """What the user has achieved. The guilds come in the order to show them."""
    points = await points_by_guild(session, user.id)
    return HeroResponse(
        guilds=[
            GuildStanding.of(guild, earned, settings)
            for guild, earned in points.items()
        ]
    )
