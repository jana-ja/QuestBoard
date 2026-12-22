from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Same shape as FastAPI's HTTPException: detail holds a code, not a sentence."""

    detail: str
