from pydantic import BaseModel

from quest_board.domain.errors import ErrorCode, LogRuleCode, QuestRuleCode


class ErrorResponse(BaseModel):
    """Same shape as FastAPI's HTTPException: detail holds a code, not a sentence."""

    detail: ErrorCode


class InvalidQuestDetail(BaseModel):
    loc: list[str | int]
    msg: str
    type: QuestRuleCode | LogRuleCode | str  # str: what Pydantic itself complains about


class InvalidQuestResponse(BaseModel):
    """Only for the documentation: FastAPI's own answer to invalid input, but its
    description does not mention the codes for forbidden combinations."""

    detail: list[InvalidQuestDetail]
