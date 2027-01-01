"""What a quest is and which combinations are allowed (concept, sections 2 and 3)."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal, Self, TypedDict
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
    with_config,
)

from quest_board.domain.errors import broken_rule
from quest_board.domain.guilds import Branches


class Model(BaseModel):
    # An unknown field is an error: "lifespan" on a one-time quest must not get lost
    # silently.
    model_config = ConfigDict(frozen=True, extra="forbid")


# Far enough for every plan, and calculating with it never leaves the calendar.
Day = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2999, 12, 31))]


# --- Timespans ------------------------------------------------------------------------


class TimeUnit(StrEnum):
    DAYS = "days"
    WEEKS = "weeks"
    MONTHS = "months"
    YEARS = "years"


class Timespan(Model):
    amount: int = Field(gt=0, le=1000)
    unit: TimeUnit

    def fits_into(self, other: Self) -> bool:
        """Whether this timespan is never longer than the other, on any date."""
        match self._months(), other._months():
            case int(mine), int(others):
                return mine <= others
            case _:
                return self._days(longest=True) <= other._days(longest=False)

    def _months(self) -> int | None:
        match self.unit:
            case TimeUnit.YEARS:
                return self.amount * 12
            case TimeUnit.MONTHS:
                return self.amount
            case TimeUnit.WEEKS | TimeUnit.DAYS:
                return None

    def _days(self, *, longest: bool) -> int:
        # Months and years differ in length, so take the worst case.
        months = self._months()
        if months is None:
            return self.amount * 7 if self.unit is TimeUnit.WEEKS else self.amount
        years, months = divmod(months, 12)
        return years * 366 + months * 31 if longest else years * 365 + months * 28


# --- Side -----------------------------------------------------------------------------


class FunKind(StrEnum):
    REST = "rest"
    EXPLORATION = "exploration"


class Work(Model):
    type: Literal["work"] = "work"


class Fun(Model):
    type: Literal["fun"] = "fun"
    kind: FunKind | None = None


Side = Annotated[Work | Fun, Field(discriminator="type")]


# --- Recurrence -----------------------------------------------------------------------


class Once(Model):
    type: Literal["once"] = "once"


class Cooldown(Model):
    """Comes back some time after it was completed."""

    type: Literal["cooldown"] = "cooldown"
    after: Timespan
    due_within: Timespan | None = None


class Fixed(Model):
    """Appears by the calendar, starting at the anchor."""

    type: Literal["fixed"] = "fixed"
    every: Timespan
    anchor: Day
    lifespan: Timespan | None = None  # None = until the next one appears

    @model_validator(mode="after")
    def _check_lifespan(self) -> Self:
        if self.lifespan and not self.lifespan.fits_into(self.every):
            raise broken_rule(
                "quest.lifespan_too_long", "lifespan is longer than the interval"
            )
        return self


Recurrence = Annotated[Once | Cooldown | Fixed, Field(discriminator="type")]


# --- Binding --------------------------------------------------------------------------


class NotBinding(Model):
    type: Literal["none"] = "none"


class Always(Model):
    type: Literal["always"] = "always"


class From(Model):
    """A side quest that turns into a main quest on this date."""

    type: Literal["from"] = "from"
    date: Day


Binding = Annotated[NotBinding | Always | From, Field(discriminator="type")]


# --- Quest ----------------------------------------------------------------------------


class Size(StrEnum):
    S = "s"
    M = "m"
    L = "l"


Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
        pattern=r"^[^\x00]*$",  # PostgreSQL cannot store NUL
    ),
]


class QuestDetails(Model):
    """Everything about a quest that its owner decides."""

    name: Name
    side: Side
    recurrence: Recurrence
    binding: Binding
    size: Size
    visible_from: Day | None = None
    due_date: Day | None = None
    branches: Branches = ()

    @model_validator(mode="after")
    def _check_rules(self) -> Self:
        # The error type is the code for the API, the frontend translates it.
        # The database checks the same rules: see QuestRow in db/models.py.
        match self:
            case QuestDetails(side=Fun(), binding=From()):
                raise broken_rule(
                    "quest.from_requires_work", "only work can become binding later"
                )
            case QuestDetails(recurrence=Cooldown() | Fixed(), binding=From()):
                raise broken_rule(
                    "quest.from_requires_once",
                    "only a one-time quest can become binding later",
                )
            case QuestDetails(side=Fun(), recurrence=Cooldown(), binding=Always()):
                raise broken_rule(
                    "quest.fun_cooldown_not_binding",
                    "fun is only binding as an appointment or a ritual",
                )
            case QuestDetails(due_date=date(), binding=NotBinding()):
                raise broken_rule(
                    "quest.due_date_requires_binding", "a side quest has no due date"
                )
            case QuestDetails(due_date=date(), recurrence=Cooldown() | Fixed()):
                raise broken_rule(
                    "quest.due_date_requires_once",
                    "only a one-time quest has a due date",
                )
            case QuestDetails(
                recurrence=Cooldown(due_within=Timespan()), binding=NotBinding()
            ):
                raise broken_rule(
                    "quest.due_within_requires_always",
                    "only a main quest can be due within a timespan",
                )
            case _:
                return self


class PlannedQuest(QuestDetails):
    """What somebody wants to save, new or edited.

    Stricter than what is read: a quest that was saved before this rule existed must
    still load, or it would take the whole board with it. The database does not check
    the rule either.
    """

    @model_validator(mode="after")
    def _check_due_date(self) -> Self:
        # On the same day is fine, and so is a due date in the past.
        match self:
            case QuestDetails(
                due_date=date() as due, visible_from=date() as visible
            ) if due < visible:
                raise broken_rule(
                    "quest.due_date_before_visible", "due before the quest appears"
                )
            case QuestDetails(
                due_date=date() as due, binding=From(date=binding_from)
            ) if due < binding_from:
                raise broken_rule(
                    "quest.due_date_before_binding", "due before the quest is binding"
                )
            case _:
                return self


@with_config(ConfigDict(extra="forbid"))
class QuestChanges(TypedDict, total=False):
    """Only what changes. A dictionary, because a missing field ("leave it as it is")
    is something else than null ("remove it")."""

    name: Name
    side: Side
    recurrence: Recurrence
    binding: Binding
    size: Size
    visible_from: Day | None
    due_date: Day | None
    branches: Branches


class Quest(QuestDetails):
    """The template. When it appears, that is a quest instance."""

    id: UUID
    user_id: UUID
    is_active: bool = True
