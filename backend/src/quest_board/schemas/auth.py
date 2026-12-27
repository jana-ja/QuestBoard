from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, SecretStr, StringConstraints

from quest_board.db.models import UserRow
from quest_board.services.passwords import MAX_PASSWORD_LENGTH

MAX_USERNAME_LENGTH = 200


def without_broken_characters(value: object) -> object:
    """JSON can contain halves of characters, which cannot be sent to the database."""
    if isinstance(value, str):
        return value.encode(errors="replace").decode()
    return value


class LoginRequest(BaseModel):
    # Phones like to add a space when they complete a word. PostgreSQL cannot search
    # for a zero character.
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=MAX_USERNAME_LENGTH,
            pattern=r"^[^\x00]*$",
        ),
        BeforeValidator(without_broken_characters),
    ]
    password: Annotated[SecretStr, Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)]


class MeResponse(BaseModel):
    username: str

    @classmethod
    def of(cls, user: UserRow) -> "MeResponse":
        return cls(username=user.username)
