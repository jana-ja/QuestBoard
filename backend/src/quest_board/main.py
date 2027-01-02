from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from math import ceil

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from quest_board.api.router import api_router
from quest_board.config import (
    ApiDatabaseSettings,
    AuthSettings,
    BalanceSettings,
    GuildSettings,
    PoolSettings,
)
from quest_board.domain.errors import (
    InvalidInputError,
    InvalidQuestError,
    NotFoundError,
    RuleError,
    TooManyAttemptsError,
    WrongCredentialsError,
)
from quest_board.services.auth import LoginGuard
from quest_board.services.passwords import dummy_hash


async def answer_with_code(request: Request, error: Exception) -> JSONResponse:
    """Translates errors from the domain into HTTP, in the shape of ErrorResponse."""
    assert isinstance(error, NotFoundError | RuleError)
    status_code = (
        status.HTTP_404_NOT_FOUND
        if isinstance(error, NotFoundError)
        else status.HTTP_409_CONFLICT
    )
    return JSONResponse({"detail": error.code}, status_code)


async def answer_like_invalid_input(request: Request, error: Exception) -> JSONResponse:
    """The same answer as for a new quest that breaks a rule."""
    assert isinstance(error, InvalidQuestError | InvalidInputError)
    details = [{**e, "loc": ("body", *e["loc"])} for e in error.details]
    return JSONResponse(
        {"detail": jsonable_encoder(details)}, status.HTTP_422_UNPROCESSABLE_CONTENT
    )


async def answer_wrong_credentials(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(
        {"detail": "auth.wrong_credentials"}, status.HTTP_401_UNAUTHORIZED
    )


async def answer_too_many_attempts(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, TooManyAttemptsError)
    return JSONResponse(
        {"detail": "auth.too_many_attempts"},
        status.HTTP_429_TOO_MANY_REQUESTS,
        {"Retry-After": str(ceil(error.retry_after.total_seconds()))},
    )


def create_app(
    database: ApiDatabaseSettings | None = None, auth: AuthSettings | None = None
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        # Settings are read at startup, not in create_app: exporting the OpenAPI
        # description needs no database. Without a password the API does not start.
        settings = database or ApiDatabaseSettings()  # pyright: ignore[reportCallIssue]
        # pool_pre_ping replaces connections that died, e.g. after a database restart.
        engine = create_async_engine(settings.url, pool_pre_ping=True)
        app.state.auth = auth or AuthSettings()
        app.state.login_guard = LoginGuard(app.state.auth)
        dummy_hash()  # now, or the first login with an unknown name would take longer
        app.state.balance = BalanceSettings()
        app.state.guilds = GuildSettings()
        app.state.pool = PoolSettings()
        app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
        yield
        await engine.dispose()

    app = FastAPI(
        title="Quest Board API",
        lifespan=lifespan,
    )

    app.add_exception_handler(NotFoundError, answer_with_code)
    app.add_exception_handler(RuleError, answer_with_code)
    app.add_exception_handler(InvalidQuestError, answer_like_invalid_input)
    app.add_exception_handler(InvalidInputError, answer_like_invalid_input)
    app.add_exception_handler(WrongCredentialsError, answer_wrong_credentials)
    app.add_exception_handler(TooManyAttemptsError, answer_too_many_attempts)
    app.include_router(api_router, prefix="/api")

    return app
