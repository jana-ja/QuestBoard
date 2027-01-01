"""The validation rules from the concept, section 2. No database needed."""

from typing import Any

import pytest
from pydantic import ValidationError

from quest_board.domain.quests import PlannedQuest, QuestDetails, Timespan, TimeUnit

WORK = {"type": "work"}
FUN = {"type": "fun"}

ONCE = {"type": "once"}
COOLDOWN = {"type": "cooldown", "after": {"amount": 6, "unit": "months"}}
WEEKLY = {
    "type": "fixed",
    "every": {"amount": 1, "unit": "weeks"},
    "anchor": "2027-01-04",
}

SIDE = {"type": "none"}
MAIN = {"type": "always"}
LATER = {"type": "from", "date": "2027-05-01"}


def quest(**changes: Any) -> QuestDetails:
    details = {
        "name": "Clean the bathroom",
        "side": WORK,
        "recurrence": ONCE,
        "binding": SIDE,
        "size": "m",
    }
    return QuestDetails.model_validate(details | changes)


def error_codes(**changes: Any) -> list[str]:
    with pytest.raises(ValidationError) as error:
        quest(**changes)
    return [e["type"] for e in error.value.errors()]


# Every row of the table in section 3 of the concept.
KINDS: dict[str, dict[str, Any]] = {
    "side_fixed": {"recurrence": WEEKLY},
    "main_fixed": {"recurrence": WEEKLY, "binding": MAIN},
    "side_once": {"visible_from": "2027-02-01"},
    "side_cooldown": {"recurrence": COOLDOWN},
    "main_cooldown": {
        "recurrence": COOLDOWN | {"due_within": {"amount": 2, "unit": "weeks"}},
        "binding": MAIN,
    },
    "side_escalating": {"binding": LATER, "due_date": "2027-07-31"},
    "main_once": {"binding": MAIN, "due_date": "2027-02-01"},
    "main_appointment": {
        "side": FUN,
        "binding": MAIN,
        "visible_from": "2027-02-01",
        "due_date": "2027-02-08",
    },
    "fun_cooldown": {"side": FUN | {"kind": "rest"}, "recurrence": COOLDOWN},
    "fun_once": {"side": FUN | {"kind": "exploration"}},
    "fun_ritual": {
        "side": FUN,
        "recurrence": WEEKLY | {"lifespan": {"amount": 2, "unit": "days"}},
    },
    "with_branches": {"branches": ["sport", "friends"]},
    "fun_main_ritual": {"side": FUN, "recurrence": WEEKLY, "binding": MAIN},
}


@pytest.mark.parametrize("changes", KINDS.values(), ids=KINDS.keys())
def test_all_kinds_are_allowed(changes: dict[str, Any]) -> None:
    quest(**changes)


def test_only_work_can_become_binding_later() -> None:
    assert error_codes(side=FUN, binding=LATER) == ["quest.from_requires_work"]


def test_fun_with_cooldown_cannot_be_binding() -> None:
    assert error_codes(side=FUN, recurrence=COOLDOWN, binding=MAIN) == [
        "quest.fun_cooldown_not_binding"
    ]


def test_side_quest_has_no_due_date() -> None:
    assert error_codes(due_date="2027-02-01") == ["quest.due_date_requires_binding"]


@pytest.mark.parametrize("recurrence", [COOLDOWN, WEEKLY])
def test_only_one_time_quests_become_binding_later(recurrence: dict[str, Any]) -> None:
    assert error_codes(recurrence=recurrence, binding=LATER) == [
        "quest.from_requires_once"
    ]


@pytest.mark.parametrize("recurrence", [COOLDOWN, WEEKLY])
def test_only_one_time_quests_have_a_due_date(recurrence: dict[str, Any]) -> None:
    assert error_codes(recurrence=recurrence, binding=MAIN, due_date="2027-02-01") == [
        "quest.due_date_requires_once"
    ]


BEFORE_VISIBLE = {
    "binding": MAIN,
    "visible_from": "2027-05-01",
    "due_date": "2027-04-30",
}
BEFORE_BINDING = {"binding": LATER, "due_date": "2027-04-30"}


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        (BEFORE_VISIBLE, "quest.due_date_before_visible"),
        (BEFORE_BINDING, "quest.due_date_before_binding"),
    ],
)
def test_due_date_that_nobody_can_meet(changes: dict[str, Any], code: str) -> None:
    # A quest that was saved before the rule existed can still be read.
    saved = quest(**changes)

    with pytest.raises(ValidationError) as error:
        PlannedQuest.model_validate(saved.model_dump())
    assert [e["type"] for e in error.value.errors()] == [code]


@pytest.mark.parametrize(
    "changes",
    [
        BEFORE_VISIBLE | {"due_date": "2027-05-01"},
        BEFORE_BINDING | {"due_date": "2027-05-01"},
        {"binding": MAIN, "due_date": "2020-01-01"},
        # It appears as a main quest right away, which is still in time.
        {"binding": LATER, "visible_from": "2027-05-03", "due_date": "2027-05-03"},
    ],
    ids=["day it appears", "day it is binding", "in the past", "appears binding"],
)
def test_due_date_that_is_allowed(changes: dict[str, Any]) -> None:
    PlannedQuest.model_validate(quest(**changes).model_dump())


def test_due_within_only_for_main_quests() -> None:
    recurrence = COOLDOWN | {"due_within": {"amount": 2, "unit": "weeks"}}

    assert error_codes(recurrence=recurrence) == ["quest.due_within_requires_always"]


def test_lifespan_cannot_be_longer_than_the_interval() -> None:
    recurrence = WEEKLY | {"lifespan": {"amount": 8, "unit": "days"}}

    assert error_codes(recurrence=recurrence) == ["quest.lifespan_too_long"]


def test_fields_of_another_variant_are_rejected() -> None:
    lifespan = {"lifespan": {"amount": 1, "unit": "days"}}
    due_within = {"due_within": {"amount": 1, "unit": "days"}}

    assert error_codes(side=WORK | {"kind": "rest"}) == ["extra_forbidden"]
    assert error_codes(recurrence=ONCE | lifespan) == ["extra_forbidden"]
    assert error_codes(recurrence=WEEKLY | due_within) == ["extra_forbidden"]


def test_name_is_required_and_trimmed() -> None:
    assert quest(name="  Read ").name == "Read"
    assert error_codes(name="   ") == ["string_too_short"]
    assert error_codes(name="a\x00") == ["string_pattern_mismatch"]


def test_timespan_is_positive() -> None:
    recurrence = {"type": "cooldown", "after": {"amount": 0, "unit": "days"}}

    assert error_codes(recurrence=recurrence) == ["greater_than"]


@pytest.mark.parametrize(
    ("lifespan", "interval", "fits"),
    [
        ((7, "days"), (1, "weeks"), True),
        ((8, "days"), (1, "weeks"), False),
        # Months and years among themselves are exact.
        ((1, "months"), (1, "months"), True),
        ((1, "years"), (12, "months"), True),
        ((13, "months"), (1, "years"), False),
        # Otherwise the worst case counts: a month has 28 to 31 days.
        ((4, "weeks"), (1, "months"), True),
        ((29, "days"), (1, "months"), False),
        ((1, "months"), (30, "days"), False),
        ((1, "months"), (31, "days"), True),
        ((365, "days"), (1, "years"), True),
        ((1, "years"), (365, "days"), False),
    ],
)
def test_comparing_timespans(
    lifespan: tuple[int, str], interval: tuple[int, str], fits: bool
) -> None:
    def timespan(value: tuple[int, str]) -> Timespan:
        return Timespan(amount=value[0], unit=TimeUnit(value[1]))

    assert timespan(lifespan).fits_into(timespan(interval)) is fits
