"""Guilds and their branches (concept, section 3)."""

from datetime import date
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import NullPool, create_engine, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from quest_board.db.models import QuestInstanceRow, QuestRow
from quest_board.domain.guilds import BRANCHES, Guild, GuildBranch, guilds_of

from .conftest import REPOSITORY, Database
from .test_editing_api import edit
from .test_logbook_api import accept, act, saved
from .test_quest_rules import WEEKLY
from .test_quests_api import create

# --- Rules ----------------------------------------------------------------------------


def test_every_branch_belongs_to_exactly_one_guild() -> None:
    branches = [branch for own in BRANCHES.values() for branch in own]

    assert sorted(branches) == sorted(GuildBranch)
    assert set(BRANCHES) == set(Guild)


def test_two_branches_of_a_guild_count_as_one_guild() -> None:
    branches = [GuildBranch.FRIENDS, GuildBranch.SPORT, GuildBranch.HEALTH]

    assert guilds_of(branches) == [Guild.BODY, Guild.COMMUNITY]
    assert guilds_of([]) == []


def test_the_list_of_guilds_has_everything_to_choose_from(api: TestClient) -> None:
    guilds = api.get("/api/guilds").json()

    assert [entry["guild"] for entry in guilds] == list(Guild)
    assert guilds[0]["branches"] == ["cleaning", "house_and_yard"]


# --- Quests ---------------------------------------------------------------------------


def test_branches_are_saved_once_and_in_order(api: TestClient) -> None:
    quest = create(api, branches=["friends", "sport", "friends"])

    assert quest["branches"] == ["sport", "friends"]
    assert quest["guilds"] == ["body", "community"]
    assert api.get("/api/quests").json() == [quest]


def test_unknown_branches_are_refused(api: TestClient) -> None:
    response = api.post("/api/quests", json={"name": "Quest", "branches": ["dragons"]})

    assert response.status_code == 422


def test_editing_replaces_the_branches_only_if_they_are_sent(api: TestClient) -> None:
    quest = create(api, branches=["sport", "friends"])

    assert edit(api, quest, name="New")["branches"] == ["sport", "friends"]
    assert edit(api, quest, branches=["art"])["guilds"] == ["creation"]
    assert edit(api, quest, branches=[])["guilds"] == []


def test_the_board_shows_the_guilds(api: TestClient) -> None:
    create(api, recurrence=WEEKLY, branches=["cleaning"])

    [entry] = api.get("/api/board").json()["fixed"]
    assert entry["guilds"] == ["household"]


# --- Snapshot -------------------------------------------------------------------------


def done_today(api: TestClient) -> dict[str, Any]:
    [entry] = api.get("/api/logbook").json()["done_today"]
    return entry


def test_an_open_quest_follows_changes_and_a_completed_one_does_not(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=WEEKLY, branches=["sport"])
    instance = accept(api, quest)
    edit(api, quest, branches=["art", "leisure"])
    [entry] = api.get("/api/logbook").json()["open"]
    assert entry["guilds"] == ["creation", "mind"]

    act(api, f"instances/{instance}/complete")
    edit(api, quest, branches=["family"])

    assert done_today(api)["guilds"] == ["creation", "mind"]
    assert saved(session, instance).snapshot_branches == ["art", "leisure"]


def test_reopening_clears_the_branches_of_the_snapshot(
    api: TestClient, session: Session
) -> None:
    instance = accept(api, create(api, branches=["sport"]))
    act(api, f"instances/{instance}/complete")

    act(api, f"instances/{instance}/reopen")

    assert saved(session, instance).snapshot_branches is None


def test_logging_afterwards_keeps_the_branches(
    api: TestClient, session: Session
) -> None:
    quest = create(api, branches=["health"])

    entry = act(
        api,
        "log-afterwards",
        type="existing",
        quest_id=quest["id"],
        done_on="2027-01-03",
    )

    assert entry["guilds"] == ["body"]
    assert saved(session, entry["instance_id"]).snapshot_branches == ["health"]


def test_what_was_done_before_there_were_guilds_belongs_to_none(
    api: TestClient, session: Session
) -> None:
    quest = create(api, recurrence=WEEKLY)
    instance = accept(api, quest)
    act(api, f"instances/{instance}/complete")
    session.execute(
        update(QuestInstanceRow)
        .where(QuestInstanceRow.id == instance)
        .values(snapshot_branches=None)
    )
    session.commit()

    edit(api, quest, branches=["sport"])

    assert done_today(api)["guilds"] == []


# --- Database -------------------------------------------------------------------------


def test_the_database_refuses_unknown_branches(
    api: TestClient, session: Session
) -> None:
    quest = create(api)

    with pytest.raises(IntegrityError, match="ck_quests_branches"):
        session.execute(
            update(QuestRow)
            .where(QuestRow.id == quest["id"])
            .values(branches=["dragons"])
        )


def test_migration_keeps_quests_and_works_with_the_version_before(
    separate_database: Database,
) -> None:
    config = Config(
        toml_file=REPOSITORY / "backend" / "pyproject.toml",
        attributes={"database": separate_database.owner},
    )
    command.upgrade(config, "d5b8e31f7a06")
    # Exactly the columns that the version before knows: one completed quest.
    insert = text("""
        WITH u AS (
            INSERT INTO users (id, username, time_zone)
            VALUES (gen_random_uuid(), :name, 'Europe/Berlin') RETURNING id
        ), q AS (
            INSERT INTO quests
                (id, user_id, name, size, side, recurrence_type, binding_type)
            SELECT gen_random_uuid(), id, 'Quest', 'm', 'work', 'once', 'none' FROM u
            RETURNING id, user_id
        )
        INSERT INTO quest_instances
            (id, user_id, quest_id, status, origin, logical_day, shown_from,
             accepted_at, completed_at, snapshot_name, snapshot_side, snapshot_size,
             snapshot_points, snapshot_was_main, snapshot_was_escalated,
             snapshot_balance)
        SELECT gen_random_uuid(), user_id, id, 'done', 'board', :day, now(), now(),
               now(), 'Quest', 'work', 'm', 2, false, false, 0.5 FROM q
    """)
    engine = create_engine(separate_database.api.url, poolclass=NullPool)
    with engine.begin() as connection:
        connection.execute(insert, {"name": "before", "day": date(2027, 1, 4)})

    command.upgrade(config, "head")

    with engine.begin() as connection:
        connection.execute(insert, {"name": "after", "day": date(2027, 1, 4)})
        rows = connection.execute(
            text("""
                SELECT branches, snapshot_branches
                FROM quests JOIN quest_instances ON quest_id = quests.id
            """)
        ).all()
    assert rows == [([], None)] * 2
