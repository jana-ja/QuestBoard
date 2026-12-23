from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from testcontainers.community.postgres import PostgresContainer

from quest_board.config import ApiDatabaseSettings, OwnerDatabaseSettings
from quest_board.main import create_app
from quest_board.migrate import migrate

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


@pytest.fixture(scope="session")
def server() -> Iterator[Server]:
    # Same image as in infra/compose.yaml, started once per test run.
    container = (
        PostgresContainer("postgres:18")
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


@pytest.fixture
def client(database: Database) -> Iterator[TestClient]:
    with TestClient(create_app(database.api)) as c:
        yield c
