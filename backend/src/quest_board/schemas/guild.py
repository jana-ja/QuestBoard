from pydantic import BaseModel

from quest_board.domain.guilds import Guild, GuildBranch


class GuildResponse(BaseModel):
    guild: Guild
    branches: list[GuildBranch]
