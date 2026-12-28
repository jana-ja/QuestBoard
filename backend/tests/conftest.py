import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import NullPool, create_engine
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from quest_board.api.dependencies import get_current_user, get_now
from quest_board.config import ApiDatabaseSettings, AuthSettings, OwnerDatabaseSettings
from quest_board.db.models import UserRow
from quest_board.main import create_app
from quest_board.migrate import migrate

# A Tuesday, 10:00 in Berlin. The quest WEEKLY appeared the day before.
NOW = datetime(2027, 1, 5, 9, 0, tzinfo=UTC)

# HTTPS, or the client would not send the session cookie back.
ORIGIN = "https://testserver"
AUTH = AuthSettings(allowed_origins=frozenset({ORIGIN}))

REPOSITORY = Path(__file__).parents[2]


class Database(NamedTuple):
    """One database, seen by its two users."""

    owner: OwnerDatabaseSettings
    api: ApiDatabaseSettings


class Server:
    """A real PostgreSQL in a throwaway container."""

    def __init__(self, container: PostgresContainer) -> None:
        self._container = container

    def superuser(self, database: str, *psql_options: str) -> str:
        psql = ["psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-U", "test"]
        result = self._container.exec([*psql, "-d", database, *psql_options])
        output = result.output.decode()
        assert result.exit_code == 0, output
        return output.strip()

    def create_roles(self, database: str) -> None:
        """Exactly what the service "db-roles" does in infra/compose.yaml."""
        self.superuser(database, "--single-transaction", "--file=/db/roles.sql")

    def connect_to(self, database: str) -> Database:
        host = self._container.get_container_host_ip()
        port = int(self._container.get_exposed_port(5432))
        return Database(
            OwnerDatabaseSettings(
                host=host, port=port, db=database, owner_password=SecretStr("owner")
            ),
            ApiDatabaseSettings(
                host=host, port=port, db=database, api_password=SecretStr("api")
            ),
        )


def postgres_image() -> str:
    """The image from infra/compose.yaml, so the tests run against what we deploy."""
    compose = (REPOSITORY / "infra" / "compose.yaml").read_text()
    images = set(re.findall(r"^\s+image: (postgres:\S+)$", compose, re.MULTILINE))
    assert len(images) == 1, f"db and db-roles need the same image, found: {images}"
    return images.pop()


@pytest.fixture(scope="session")
def server() -> Iterator[Server]:
    # Started once per test run.
    container = (
        PostgresContainer(postgres_image())
        .with_volume_mapping(str(REPOSITORY / "infra" / "db"), "/db", "ro")
        .with_env("POSTGRES_OWNER_PASSWORD", "owner")
        .with_env("POSTGRES_API_PASSWORD", "api")
    )
    with container:
        yield Server(container)


@pytest.fixture(scope="session")
def database(server: Server) -> Database:
    """The database with the schema that the migrations create, like in production."""
    server.create_roles("test")
    database = server.connect_to("test")
    migrate(database.owner)
    return database


@pytest.fixture
def new_database(server: Server) -> Iterator[Callable[[], str]]:
    """Creates separate databases without roles and tables, returns their names."""
    names: list[str] = []

    def create() -> str:
        names.append(f"test_{uuid4().hex}")
        server.superuser("test", "-c", f"CREATE DATABASE {names[-1]}")
        return names[-1]

    yield create
    for name in names:
        server.superuser("test", "-c", f"DROP DATABASE {name}")


@pytest.fixture
def separate_database(server: Server, new_database: Callable[[], str]) -> Database:
    """An own database for tests that bring their own tables or migrations."""
    name = new_database()
    server.create_roles(name)
    return server.connect_to(name)


@pytest.fixture(scope="session")
def alembic_config(database: Database) -> Config:
    return Config(
        toml_file=REPOSITORY / "backend" / "pyproject.toml",
        attributes={"database": database.owner},
    )


def browser(app: FastAPI) -> TestClient:
    """A client that behaves like our own frontend."""
    return TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN})


@pytest.fixture
def client(database: Database) -> Iterator[TestClient]:
    """The API as somebody sees it who is not signed in, on January 5."""
    app = create_app(database.api, AUTH)
    app.dependency_overrides[get_now] = lambda: NOW
    with browser(app) as c:
        yield c


@pytest.fixture
def session(database: Database) -> Iterator[Session]:
    engine = create_engine(database.api.url, poolclass=NullPool)
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def new_user(session: Session) -> Callable[[], UserRow]:
    def create() -> UserRow:
        user = UserRow(username=uuid4().hex, time_zone="Europe/Berlin")
        session.add(user)
        session.commit()
        session.refresh(user)
        session.commit()
        return user

    return create


@pytest.fixture
def app(database: Database, new_user: Callable[[], UserRow]) -> FastAPI:
    """The API as a new user sees it, on January 5."""
    user = new_user()
    app = create_app(database.api, AUTH)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_now] = lambda: NOW
    return app


@pytest.fixture
def api(app: FastAPI) -> Iterator[TestClient]:
    with browser(app) as client:
        yield client


@pytest.fixture
def travel(app: FastAPI) -> Callable[[datetime], None]:
    def to(moment: datetime) -> None:
        app.dependency_overrides[get_now] = lambda: moment

    return to
