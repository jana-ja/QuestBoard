from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from testcontainers.community.postgres import PostgresContainer

from quest_board.config import DatabaseSettings
from quest_board.main import create_app

PYPROJECT = Path(__file__).parents[1] / "pyproject.toml"


@pytest.fixture(scope="session")
def empty_database() -> Iterator[DatabaseSettings]:
    """A real PostgreSQL in a throwaway container, started once per test run."""
    # Same image as in infra/compose.yaml.
    with PostgresContainer("postgres:18") as postgres:
        yield DatabaseSettings(
            host=postgres.get_container_host_ip(),
            port=int(postgres.get_exposed_port(5432)),
            user=postgres.username,
            password=SecretStr(postgres.password),
            db=postgres.dbname,
        )


@pytest.fixture(scope="session")
def alembic_config(empty_database: DatabaseSettings) -> Config:
    return Config(toml_file=PYPROJECT, attributes={"database": empty_database})


@pytest.fixture(scope="session")
def database(
    empty_database: DatabaseSettings, alembic_config: Config
) -> DatabaseSettings:
    """The database with the schema that the migrations create, like in production."""
    command.upgrade(alembic_config, "head")
    return empty_database


@pytest.fixture
def client(database: DatabaseSettings) -> Iterator[TestClient]:
    with TestClient(create_app(database)) as c:
        yield c
