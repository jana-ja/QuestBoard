from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from quest_board.api.router import api_router
from quest_board.config import ApiDatabaseSettings


def create_app(database: ApiDatabaseSettings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        # Settings are read at startup, not in create_app: exporting the OpenAPI
        # description needs no database. Without a password the API does not start.
        settings = database or ApiDatabaseSettings()  # pyright: ignore[reportCallIssue]
        # pool_pre_ping replaces connections that died, e.g. after a database restart.
        engine = create_async_engine(settings.url, pool_pre_ping=True)
        app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
        yield
        await engine.dispose()

    app = FastAPI(
        title="Quest Board API",
        lifespan=lifespan,
    )

    app.include_router(api_router, prefix="/api")

    return app
