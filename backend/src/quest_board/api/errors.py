"""Errors in the API: how they are raised outside the domain and documented."""

from typing import Any

from fastapi import HTTPException, status

from quest_board.domain.errors import ErrorCode
from quest_board.schemas.error import ErrorResponse, InvalidQuestResponse

type Responses = dict[int | str, dict[str, Any]]


def unavailable(code: ErrorCode) -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=code)


def refused(status_code: int, code: ErrorCode) -> HTTPException:
    return HTTPException(status_code, detail=code)


def documented(status_code: int, *codes: ErrorCode) -> Responses:
    """Documents the codes an endpoint can answer with."""
    return {
        status_code: {
            "model": ErrorResponse,
            "description": ", ".join(f"`{code}`" for code in codes),
        }
    }


SIGNED_OUT = documented(status.HTTP_401_UNAUTHORIZED, "auth.signed_out")
# Only for requests that change something.
FOREIGN_ORIGIN = documented(status.HTTP_403_FORBIDDEN, "auth.foreign_origin")
# Every endpoint that belongs to a user.
NEEDS_USER = (
    SIGNED_OUT
    | FOREIGN_ORIGIN
    | documented(status.HTTP_503_SERVICE_UNAVAILABLE, "user.not_set_up")
)
INVALID_QUEST: Responses = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": InvalidQuestResponse,
        "description": "Invalid input or a forbidden combination",
    }
}
