"""The tables. Rules that must never be broken are constraints: they also hold for
bugs in our code and for SQL that somebody types in by hand."""

from datetime import date, datetime, time
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    ColumnElement,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from quest_board.db.base import Base
from quest_board.domain.guilds import GuildBranch
from quest_board.domain.instances import Origin, Status
from quest_board.domain.quests import FunKind, Size, TimeUnit


class SideType(StrEnum):
    WORK = "work"
    FUN = "fun"


class RecurrenceType(StrEnum):
    ONCE = "once"
    COOLDOWN = "cooldown"
    FIXED = "fixed"


class BindingType(StrEnum):
    NONE = "none"
    ALWAYS = "always"
    FROM = "from"


def values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


def one_of(enum: type[StrEnum], column: str) -> Enum:
    """Text plus a CHECK: easier to extend later than a native PostgreSQL enum."""
    return Enum(
        enum,
        name=column,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=values,
    )


def timespan(prefix: str) -> CheckConstraint:
    """Amount and unit belong together: both or none, and the amount is positive."""
    return CheckConstraint(
        f"({prefix}_amount IS NULL) = ({prefix}_unit IS NULL) AND {prefix}_amount > 0",
        name=f"{prefix}_timespan",
    )


def known_branches(column: str) -> CheckConstraint:
    known = ", ".join(f"'{branch}'" for branch in GuildBranch)
    return CheckConstraint(f"{column} <@ ARRAY[{known}]::text[]", name=column)


# Always with time zone: PostgreSQL stores UTC.
Timestamp = DateTime(timezone=True)


class UserRow(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    username: Mapped[str]
    # Argon2. NULL: cannot sign in yet, see set_password.py.
    password_hash: Mapped[str | None]
    time_zone: Mapped[str]  # IANA name like "Europe/Berlin"
    day_start: Mapped[time] = mapped_column(server_default=text("'04:00'"))
    # The logical day the last rollover ran for, NULL before the first one.
    last_rollover_day: Mapped[date | None]
    # Set when the user changes the time zone or the start of the day, see UserCalendar.
    anchor_day: Mapped[date | None]
    anchor_start: Mapped[datetime | None] = mapped_column(Timestamp)
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())

    # Phones like to start a word with a capital letter, so "hero" is also "Hero".
    __table_args__ = (
        Index("uq_users_username_lower", text("lower(username)"), unique=True),
        CheckConstraint(
            "(anchor_day IS NULL) = (anchor_start IS NULL)", name="anchor_columns"
        ),
    )

    @classmethod
    def is_named(cls, username: str) -> ColumnElement[bool]:
        """The condition to find a user, no matter how the name is capitalized."""
        return func.lower(cls.username) == func.lower(username)


class LoginSessionRow(Base):
    """A browser in which a user is signed in. Not called SessionRow, because a Session
    in SQLAlchemy is something else."""

    __tablename__ = "sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    # Only the hash of what is in the cookie.
    token_hash: Mapped[bytes] = mapped_column(unique=True)
    device: Mapped[str | None]  # what the browser says about itself
    created_at: Mapped[datetime] = mapped_column(Timestamp)
    last_used_at: Mapped[datetime] = mapped_column(Timestamp)
    expires_at: Mapped[datetime] = mapped_column(Timestamp)


class QuestRow(Base):
    """A quest with its variants as flat columns, see mapping.py.

    One rule is missing here because it needs calendar arithmetic: the lifespan must
    not be longer than the interval. Only domain/quests.py checks it.
    """

    __tablename__ = "quests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str]
    size: Mapped[Size] = mapped_column(one_of(Size, "size"))

    side: Mapped[SideType] = mapped_column(one_of(SideType, "side"))
    fun_kind: Mapped[FunKind | None] = mapped_column(one_of(FunKind, "fun_kind"))

    recurrence_type: Mapped[RecurrenceType] = mapped_column(
        one_of(RecurrenceType, "recurrence_type")
    )
    cooldown_amount: Mapped[int | None]
    cooldown_unit: Mapped[TimeUnit | None] = mapped_column(
        one_of(TimeUnit, "cooldown_unit")
    )
    due_within_amount: Mapped[int | None]
    due_within_unit: Mapped[TimeUnit | None] = mapped_column(
        one_of(TimeUnit, "due_within_unit")
    )
    every_amount: Mapped[int | None]
    every_unit: Mapped[TimeUnit | None] = mapped_column(one_of(TimeUnit, "every_unit"))
    anchor: Mapped[date | None]
    lifespan_amount: Mapped[int | None]
    lifespan_unit: Mapped[TimeUnit | None] = mapped_column(
        one_of(TimeUnit, "lifespan_unit")
    )

    binding_type: Mapped[BindingType] = mapped_column(
        one_of(BindingType, "binding_type")
    )
    binding_from: Mapped[date | None]

    visible_from: Mapped[date | None]
    due_date: Mapped[date | None]
    # An array and not a table: they are always read and written as a whole.
    branches: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default=text("'{}'")
    )
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())

    __table_args__ = (
        CheckConstraint("btrim(name) <> ''", name="name_not_empty"),
        known_branches("branches"),
        # Which columns belong to which variant.
        CheckConstraint("side = 'fun' OR fun_kind IS NULL", name="fun_kind_only_fun"),
        CheckConstraint(
            "(recurrence_type = 'cooldown') = (cooldown_amount IS NOT NULL)",
            name="cooldown_columns",
        ),
        CheckConstraint(
            "(recurrence_type = 'fixed') = (every_amount IS NOT NULL)"
            " AND (recurrence_type = 'fixed') = (anchor IS NOT NULL)"
            " AND (recurrence_type = 'fixed' OR lifespan_amount IS NULL)",
            name="fixed_columns",
        ),
        CheckConstraint(
            "(binding_type = 'from') = (binding_from IS NOT NULL)",
            name="binding_columns",
        ),
        timespan("cooldown"),
        timespan("due_within"),
        timespan("every"),
        timespan("lifespan"),
        # The rules from the concept, same as in QuestDetails.
        CheckConstraint(
            "binding_type <> 'from' OR side = 'work'", name="from_requires_work"
        ),
        CheckConstraint(
            "NOT (side = 'fun' AND recurrence_type = 'cooldown'"
            " AND binding_type = 'always')",
            name="fun_cooldown_not_binding",
        ),
        CheckConstraint(
            "due_date IS NULL OR binding_type <> 'none'",
            name="due_date_requires_binding",
        ),
        CheckConstraint(
            "binding_type <> 'from' OR recurrence_type = 'once'",
            name="from_requires_once",
        ),
        CheckConstraint(
            "due_date IS NULL OR recurrence_type = 'once'",
            name="due_date_requires_once",
        ),
        CheckConstraint(
            "due_within_amount IS NULL"
            " OR (recurrence_type = 'cooldown' AND binding_type = 'always')",
            name="due_within_requires_always",
        ),
        # Target of the foreign key in quest_instances.
        UniqueConstraint("id", "user_id"),
    )


class QuestInstanceRow(Base):
    """One appearance of a quest. The snapshot keeps the past as it was, even if the
    quest is edited later."""

    __tablename__ = "quest_instances"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(index=True)
    quest_id: Mapped[UUID] = mapped_column(index=True)
    status: Mapped[Status] = mapped_column(one_of(Status, "status"))
    origin: Mapped[Origin | None] = mapped_column(one_of(Origin, "origin"))
    logical_day: Mapped[date]
    shown_from: Mapped[datetime] = mapped_column(Timestamp)
    expires_at: Mapped[datetime | None] = mapped_column(Timestamp)
    due_at: Mapped[datetime | None] = mapped_column(Timestamp)
    accepted_at: Mapped[datetime | None] = mapped_column(Timestamp)
    completed_at: Mapped[datetime | None] = mapped_column(Timestamp)
    # Only if it was logged afterwards: when that was, and the status before. Without
    # a status, logging has created the instance.
    logged_at: Mapped[datetime | None] = mapped_column(Timestamp)
    status_before_logging: Mapped[Status | None] = mapped_column(
        one_of(Status, "status_before_logging")
    )

    snapshot_name: Mapped[str | None]
    snapshot_side: Mapped[SideType | None] = mapped_column(
        one_of(SideType, "snapshot_side")
    )
    snapshot_fun_kind: Mapped[FunKind | None] = mapped_column(
        one_of(FunKind, "snapshot_fun_kind")
    )
    snapshot_size: Mapped[Size | None] = mapped_column(one_of(Size, "snapshot_size"))
    snapshot_points: Mapped[int | None]
    snapshot_was_main: Mapped[bool | None]
    snapshot_was_escalated: Mapped[bool | None]
    snapshot_balance: Mapped[float | None]
    # NULL: completed before there were guilds.
    snapshot_branches: Mapped[list[str] | None] = mapped_column(ARRAY(Text))

    __table_args__ = (
        # Both columns together: an instance always has the same owner as its quest.
        # No cascade: the history must not disappear by accident.
        ForeignKeyConstraint(["quest_id", "user_id"], ["quests.id", "quests.user_id"]),
        Index(
            "uq_quest_instances_open",
            "quest_id",
            unique=True,
            postgresql_where=text("status IN ('offered', 'accepted')"),
        ),
        CheckConstraint(
            "CASE status"
            " WHEN 'offered' THEN accepted_at IS NULL AND origin IS NULL"
            " WHEN 'accepted' THEN accepted_at IS NOT NULL AND origin IS NOT NULL"
            " WHEN 'done' THEN origin IS NOT NULL"
            " ELSE true END",
            name="accepted_columns",
        ),
        # Completed: everything is there. Otherwise: nothing.
        CheckConstraint(
            "num_nonnulls(completed_at, snapshot_name, snapshot_side, snapshot_size,"
            " snapshot_points, snapshot_was_main, snapshot_was_escalated,"
            " snapshot_balance) = CASE WHEN status = 'done' THEN 8 ELSE 0 END",
            name="done_columns",
        ),
        CheckConstraint(
            "snapshot_fun_kind IS NULL OR (snapshot_side IS NOT NULL"
            " AND snapshot_side = 'fun')",
            name="snapshot_fun_kind_only_fun",
        ),
        CheckConstraint(
            "status_before_logging IS NULL OR logged_at IS NOT NULL",
            name="logged_columns",
        ),
        known_branches("snapshot_branches"),
        CheckConstraint("snapshot_points > 0", name="snapshot_points_positive"),
        CheckConstraint(
            "snapshot_balance BETWEEN 0 AND 1", name="snapshot_balance_range"
        ),
    )
