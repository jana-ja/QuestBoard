"""Saving quests, and what the database itself refuses, even if our code has a bug."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, time
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import NullPool, create_engine, inspect, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CheckConstraint

from quest_board.db.mapping import read_quest, write_details
from quest_board.db.models import Base, QuestInstanceRow, QuestRow, UserRow
from quest_board.domain.instances import Origin, Status

from .conftest import Database
from .test_quest_rules import COOLDOWN, FUN, KINDS, LATER, MAIN, WEEKLY, quest

NOW = datetime(2027, 1, 4, 9, 0, tzinfo=UTC)


@pytest.fixture
def session(database: Database) -> Iterator[Session]:
    """Works as the API user. Nothing is committed, so tests do not see each other."""
    engine = create_engine(database.api.url, poolclass=NullPool)
    with Session(engine) as session:
        yield session


@pytest.fixture
def user(session: Session) -> UserRow:
    return add_user(session)


def add_user(session: Session) -> UserRow:
    user = UserRow(username=uuid4().hex, time_zone="Europe/Berlin")
    session.add(user)
    session.flush()
    return user


def add_quest(session: Session, user: UserRow, **changes: Any) -> QuestRow:
    row = QuestRow(user_id=user.id)
    write_details(row, quest(**changes))
    session.add(row)
    session.flush()
    return row


def add_instance(
    session: Session, quest: QuestRow, status: Status, **changes: Any
) -> QuestInstanceRow:
    values: dict[str, Any] = {
        "user_id": quest.user_id,
        "quest_id": quest.id,
        "status": status,
        "logical_day": date(2027, 1, 4),
        "shown_from": NOW,
    }
    if status in (Status.ACCEPTED, Status.DONE):
        values |= {"accepted_at": NOW, "origin": Origin.BOARD}
    if status is Status.DONE:
        values |= {
            "completed_at": NOW,
            "snapshot_name": quest.name,
            "snapshot_side": quest.side,
            "snapshot_size": quest.size,
            "snapshot_points": 2,
            "snapshot_was_main": False,
            "snapshot_was_escalated": False,
            "snapshot_balance": 0.5,
        }
    row = QuestInstanceRow(**values | changes)
    session.add(row)
    session.flush()
    return row


def test_user_defaults(session: Session, user: UserRow) -> None:
    session.refresh(user)

    assert user.day_start == time(4, 0)
    assert user.last_rollover_day is None


# --- Quests ---------------------------------------------------------------------------


@pytest.mark.parametrize("changes", KINDS.values(), ids=KINDS.keys())
def test_all_kinds_survive_saving(
    session: Session, user: UserRow, changes: dict[str, Any]
) -> None:
    row = add_quest(session, user, **changes)
    session.expire(row)

    saved = read_quest(row)

    assert saved.model_dump(exclude={"id", "user_id", "is_active"}) == (
        quest(**changes).model_dump()
    )
    assert (saved.id, saved.user_id, saved.is_active) == (row.id, user.id, True)


def test_changing_the_variant_leaves_nothing_behind(
    session: Session, user: UserRow
) -> None:
    lifespan = {"lifespan": {"amount": 2, "unit": "days"}}
    row = add_quest(
        session, user, side=FUN | {"kind": "rest"}, recurrence=WEEKLY | lifespan
    )

    write_details(row, quest())
    session.flush()
    session.expire(row)

    assert read_quest(row).model_dump(exclude={"id", "user_id", "is_active"}) == (
        quest().model_dump()
    )


@pytest.mark.parametrize(
    ("start", "columns", "constraint"),
    [
        ({"binding": LATER}, {"side": "fun"}, "from_requires_work"),
        (
            {"side": FUN, "recurrence": COOLDOWN},
            {"binding_type": "always"},
            "fun_cooldown_not_binding",
        ),
        ({}, {"due_date": date(2027, 2, 1)}, "due_date_requires_binding"),
        (
            {"recurrence": COOLDOWN},
            {"due_within_amount": 1, "due_within_unit": "days"},
            "due_within_requires_always",
        ),
        (
            {"binding": MAIN},
            {"due_within_amount": 1, "due_within_unit": "days"},
            "due_within_requires_always",
        ),
        (
            {"recurrence": COOLDOWN},
            {"binding_type": "from", "binding_from": date(2027, 2, 1)},
            "from_requires_once",
        ),
        (
            {"recurrence": WEEKLY, "binding": MAIN},
            {"due_date": date(2027, 2, 1)},
            "due_date_requires_once",
        ),
        ({}, {"fun_kind": "rest"}, "fun_kind_only_fun"),
        ({}, {"cooldown_amount": 1, "cooldown_unit": "days"}, "cooldown_columns"),
        ({}, {"anchor": date(2027, 1, 4)}, "fixed_columns"),
        ({"recurrence": WEEKLY}, {"anchor": None}, "fixed_columns"),
        ({}, {"lifespan_amount": 1, "lifespan_unit": "days"}, "fixed_columns"),
        ({}, {"binding_type": "from"}, "binding_columns"),
        ({}, {"binding_from": date(2027, 1, 4)}, "binding_columns"),
        ({"recurrence": WEEKLY}, {"every_unit": None}, "every_timespan"),
        ({"recurrence": WEEKLY}, {"every_amount": 0}, "every_timespan"),
        ({}, {"name": "  "}, "name_not_empty"),
    ],
)
def test_database_refuses_forbidden_quests(
    session: Session,
    user: UserRow,
    start: dict[str, Any],
    columns: dict[str, Any],
    constraint: str,
) -> None:
    row = add_quest(session, user, **start)

    with pytest.raises(IntegrityError, match=f'"ck_quests_{constraint}"'):
        session.execute(update(QuestRow).where(QuestRow.id == row.id).values(columns))


# --- Instances ------------------------------------------------------------------------


@pytest.mark.parametrize("status", Status)
def test_every_status_can_be_saved(
    session: Session, user: UserRow, status: Status
) -> None:
    row = add_instance(session, add_quest(session, user), status)
    session.expire(row)

    assert row.status is status
    assert row.shown_from == NOW


@pytest.mark.parametrize("first", [Status.OFFERED, Status.ACCEPTED])
@pytest.mark.parametrize("second", [Status.OFFERED, Status.ACCEPTED])
def test_only_one_open_instance_per_quest(
    session: Session, user: UserRow, first: Status, second: Status
) -> None:
    row = add_quest(session, user)
    add_instance(session, row, first)

    with pytest.raises(IntegrityError, match="uq_quest_instances_open"):
        add_instance(session, row, second)


def test_closed_instances_do_not_block_a_new_one(
    session: Session, user: UserRow
) -> None:
    row = add_quest(session, user)
    for status in (Status.DONE, Status.DONE, Status.EXPIRED, Status.RETURNED):
        add_instance(session, row, status)

    add_instance(session, row, Status.OFFERED)
    # Another quest has its own open instance.
    add_instance(session, add_quest(session, user), Status.OFFERED)


@pytest.mark.parametrize(
    ("status", "changes", "constraint"),
    [
        (Status.OFFERED, {"accepted_at": NOW}, "accepted_columns"),
        (Status.ACCEPTED, {"accepted_at": None}, "accepted_columns"),
        (Status.DONE, {"origin": None}, "accepted_columns"),
        (Status.DONE, {"completed_at": None}, "done_columns"),
        (Status.DONE, {"snapshot_points": None}, "done_columns"),
        (Status.ACCEPTED, {"completed_at": NOW}, "done_columns"),
        (Status.DONE, {"snapshot_fun_kind": "rest"}, "snapshot_fun_kind_only_fun"),
        (Status.DONE, {"status_before_logging": Status.EXPIRED}, "logged_columns"),
        (Status.DONE, {"snapshot_points": 0}, "snapshot_points_positive"),
        (Status.DONE, {"snapshot_balance": 1.1}, "snapshot_balance_range"),
    ],
)
def test_database_refuses_contradicting_instances(
    session: Session,
    user: UserRow,
    status: Status,
    changes: dict[str, Any],
    constraint: str,
) -> None:
    row = add_quest(session, user)

    with pytest.raises(IntegrityError, match=f'"ck_quest_instances_{constraint}"'):
        add_instance(session, row, status, **changes)


def test_instance_belongs_to_the_owner_of_the_quest(
    session: Session, user: UserRow
) -> None:
    row = add_quest(session, user)
    stranger = add_user(session)

    with pytest.raises(IntegrityError, match="fk_quest_instances"):
        add_instance(session, row, Status.OFFERED, user_id=stranger.id)


def test_quest_with_history_cannot_be_deleted(session: Session, user: UserRow) -> None:
    row = add_quest(session, user)
    add_instance(session, row, Status.DONE)

    session.delete(row)
    with pytest.raises(IntegrityError, match="fk_quest_instances"):
        session.flush()


# --- Schema ---------------------------------------------------------------------------


@pytest.mark.parametrize("table", Base.metadata.sorted_tables, ids=lambda t: t.name)
def test_migrations_create_all_check_constraints(
    database: Database, table: Any
) -> None:
    # Alembic does not compare CHECK constraints: without this test a new one could
    # exist in the model only.
    engine = create_engine(database.owner.url, poolclass=NullPool)
    existing = {c["name"] for c in inspect(engine).get_check_constraints(table.name)}
    expected = {
        engine.dialect.identifier_preparer.format_constraint(c)
        for c in table.constraints
        if isinstance(c, CheckConstraint)
    }

    assert existing == expected
