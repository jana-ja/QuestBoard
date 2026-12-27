import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import NullPool, create_engine, text

from .conftest import REPOSITORY, Database


@pytest.mark.usefixtures("database")
def test_migrations_match_the_models(alembic_config: Config) -> None:
    # Fails if a model was changed without a migration.
    command.check(alembic_config)


def test_existing_user_keeps_quests_and_gets_no_password(
    separate_database: Database,
) -> None:
    config = Config(
        toml_file=REPOSITORY / "backend" / "pyproject.toml",
        attributes={"database": separate_database.owner},
    )
    command.upgrade(config, "c7d3e5a18f42")
    # Also what the previous version does after the migration, or after a rollback.
    insert = text("""
        WITH u AS (
            INSERT INTO users (id, username, time_zone)
            VALUES (gen_random_uuid(), :name, 'Europe/Berlin') RETURNING id
        )
        INSERT INTO quests
            (id, user_id, name, size, side, recurrence_type, binding_type)
        SELECT gen_random_uuid(), id, 'Quest', 'm', 'work', 'once', 'none' FROM u
    """)
    engine = create_engine(separate_database.api.url, poolclass=NullPool)
    with engine.begin() as connection:
        connection.execute(insert, {"name": "before"})

    command.upgrade(config, "head")

    with engine.begin() as connection:
        connection.execute(insert, {"name": "after"})
        rows = connection.execute(
            text("""
                SELECT username, password_hash, quests.name
                FROM users JOIN quests ON user_id = users.id ORDER BY username DESC
            """)
        ).all()
    assert rows == [("before", None, "Quest"), ("after", None, "Quest")]


def test_existing_instances_stay_valid_without_a_day_of_logging(
    separate_database: Database,
) -> None:
    config = Config(
        toml_file=REPOSITORY / "backend" / "pyproject.toml",
        attributes={"database": separate_database.owner},
    )
    command.upgrade(config, "b41f7c2d90ae")
    engine = create_engine(separate_database.owner.url, poolclass=NullPool)
    with engine.begin() as connection:
        connection.execute(
            text("""
                WITH u AS (
                    INSERT INTO users (id, username, time_zone)
                    VALUES (gen_random_uuid(), 'someone', 'Europe/Berlin')
                    RETURNING id
                ), q AS (
                    INSERT INTO quests
                        (id, user_id, name, size, side, recurrence_type, binding_type)
                    SELECT gen_random_uuid(), id, 'Quest', 'm', 'work', 'once', 'none'
                    FROM u RETURNING id, user_id
                )
                INSERT INTO quest_instances
                    (id, user_id, quest_id, status, logical_day, shown_from)
                SELECT gen_random_uuid(), user_id, id, status, '2027-01-04', now()
                FROM q, unnest(ARRAY['offered', 'expired', 'returned']) AS status
            """)
        )

    command.upgrade(config, "head")

    with engine.begin() as connection:
        rows = connection.execute(
            text("SELECT logged_at, status_before_logging FROM quest_instances")
        ).all()
    assert rows == [(None, None)] * 3
