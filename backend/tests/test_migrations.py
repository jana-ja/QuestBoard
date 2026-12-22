import pytest
from alembic import command
from alembic.config import Config


@pytest.mark.usefixtures("database")
def test_migrations_match_the_models(alembic_config: Config) -> None:
    # Fails if a model was changed without a migration.
    command.check(alembic_config)
