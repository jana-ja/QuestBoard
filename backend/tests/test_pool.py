"""Drawing from the pool (concept, section 7). No database needed."""

from collections import Counter
from datetime import date
from random import Random
from typing import Any
from uuid import uuid4

import pytest

from quest_board.config import PoolSettings
from quest_board.domain.quests import FunKind, Quest
from quest_board.services.pool import Candidate, FunDone, draw, slots_for_fun

from .test_quest_rules import FUN, ONCE, SIDE, WORK

TODAY = date(2027, 1, 5)


def candidate(
    name: str, side: dict[str, Any], *, offered: int = 0, main_from: str | None = None
) -> Candidate:
    details = {
        "id": uuid4(),
        "user_id": uuid4(),
        "name": name,
        "side": side,
        "recurrence": ONCE,
        "binding": {"type": "from", "date": main_from} if main_from else SIDE,
        "size": "m",
    }
    return Candidate(Quest.model_validate(details), offered)


def many(work: int, fun: int) -> list[Candidate]:
    return [
        *(candidate("work", WORK) for _ in range(work)),
        *(candidate("fun", FUN) for _ in range(fun)),
    ]


def names(
    candidates: list[Candidate],
    seed: int = 0,
    fun_done: FunDone | None = None,
    missing_fun: float = 0,
    fixed_work: int = 0,
    **options: Any,
) -> Counter[str]:
    settings = PoolSettings(**options)
    fun_slots = slots_for_fun(missing_fun, fixed_work, settings)
    drawn = draw(candidates, fun_slots, fun_done or {}, TODAY, settings, Random(seed))
    assert len({quest.id for quest in drawn}) == len(drawn)  # nothing twice
    return Counter(quest.name for quest in drawn)


def frequency(candidates: list[Candidate], **options: Any) -> Counter[str]:
    """How often each name comes up in 1000 draws."""
    total: Counter[str] = Counter()
    for seed in range(1000):
        total += names(candidates, seed, **options)
    return total


@pytest.mark.parametrize(
    ("work", "fun", "expected"),
    [
        (20, 20, {"work": 3, "fun": 3}),
        # What one side cannot fill goes to the other one.
        (20, 0, {"work": 6}),
        (0, 20, {"fun": 6}),
        (20, 1, {"work": 5, "fun": 1}),
        (1, 20, {"work": 1, "fun": 5}),
        # Not enough for a full board.
        (2, 3, {"work": 2, "fun": 3}),
        (0, 0, {}),
    ],
)
def test_slots_are_shared(work: int, fun: int, expected: dict[str, int]) -> None:
    assert names(many(work, fun)) == expected


@pytest.mark.parametrize("slots", [4, 5, 7, 8])
def test_each_side_has_at_least_two(slots: int) -> None:
    drawn = names(many(20, 20), slots=slots)

    assert drawn.total() == slots
    assert min(drawn["work"], drawn["fun"]) >= 2


@pytest.mark.parametrize(
    ("missing_fun", "work", "fun"),
    [
        (0, 3, 3),
        # Exactly on the edge of the balanced zone
        (0.5 - 0.4, 3, 3),
        (0.5 - 0.6, 3, 3),
        (0.11, 2, 4),
        (-0.11, 4, 2),
        (0.5, 2, 4),
        (-0.5, 4, 2),
    ],
)
def test_slots_follow_the_balance(missing_fun: float, work: int, fun: int) -> None:
    drawn = names(many(20, 20), missing_fun=missing_fun)

    assert drawn == {"work": work, "fun": fun}


@pytest.mark.parametrize("slots", [4, 5, 7, 8, 12])
@pytest.mark.parametrize("missing_fun", [-0.5, 0.5])
def test_even_the_heavy_side_keeps_two(slots: int, missing_fun: float) -> None:
    drawn = names(many(20, 20), missing_fun=missing_fun, slots=slots)

    assert min(drawn["work"], drawn["fun"]) == 2
    assert drawn.total() == slots


def test_the_balance_does_not_leave_slots_empty() -> None:
    assert names(many(20, 1), missing_fun=0.5) == {"work": 5, "fun": 1}
    assert names(many(1, 20), missing_fun=-0.5) == {"work": 1, "fun": 5}


def test_a_lot_of_fixed_work_moves_slots_to_fun() -> None:
    assert names(many(20, 20), fixed_work=3) == {"work": 3, "fun": 3}
    assert names(many(20, 20), fixed_work=4) == {"work": 2, "fun": 4}
    assert names(many(20, 20), fixed_work=100) == {"work": 2, "fun": 4}
    # Against too much fun they only even out.
    assert names(many(20, 20), missing_fun=-0.11, fixed_work=4) == {"work": 3, "fun": 3}


def test_the_effects_can_be_changed() -> None:
    drawn = names(
        many(20, 20),
        missing_fun=0.5,
        fixed_work=6,
        balance_effect=0,
        fixed_work_effect=0,
    )

    assert drawn == {"work": 3, "fun": 3}


def test_same_chance_same_board() -> None:
    candidates = many(20, 20)

    def board(seed: int) -> list[Quest]:
        return draw(candidates, 3, {}, TODAY, PoolSettings(), Random(seed))

    assert board(1) == board(1)
    assert board(1) != board(2)


def test_work_that_was_passed_over_comes_up_more_often() -> None:
    others = many(20, 20)
    drawn = frequency(
        [
            *others,
            candidate("new", WORK),
            candidate("passed over", WORK, offered=4),
            candidate("ignored for a year", WORK, offered=365),
        ]
    )

    assert drawn["passed over"] > 1.5 * drawn["new"]
    # Limited, otherwise it would be there every day.
    assert drawn["passed over"] < drawn["ignored for a year"] < 500


def test_quest_comes_up_more_often_the_closer_its_date_is() -> None:
    drawn = frequency(
        [
            *many(20, 20),
            candidate("normal", WORK),
            candidate("in a year", WORK, main_from="2028-01-05"),
            candidate("in three weeks", WORK, main_from="2027-01-26"),
            candidate("in four days", WORK, main_from="2027-01-09"),
        ]
    )

    assert drawn["in a year"] == pytest.approx(drawn["normal"], rel=0.3)
    assert drawn["in three weeks"] > 1.5 * drawn["normal"]
    assert drawn["in four days"] > 1.3 * drawn["in three weeks"]


@pytest.mark.parametrize("main_from", ["2027-01-06", "2027-01-08"])
def test_quest_is_certain_to_appear_shortly_before_its_date(main_from: str) -> None:
    soon = candidate("soon", WORK, main_from=main_from)

    assert frequency([*many(50, 20), soon])["soon"] == 1000
    # It takes one of the slots for work.
    assert names([*many(50, 20), soon]) == {"soon": 1, "work": 2, "fun": 3}


def test_board_grows_for_guaranteed_quests() -> None:
    soon = [candidate("soon", WORK, main_from="2027-01-07") for _ in range(5)]

    assert names([*many(20, 20), *soon]) == {"soon": 5, "fun": 3}
    assert names([*many(20, 20), *soon], missing_fun=0.5) == {"soon": 5, "fun": 4}


def test_after_a_lot_of_rest_rather_exploration() -> None:
    candidates = [
        *(candidate("rest", FUN | {"kind": "rest"}) for _ in range(10)),
        *(candidate("exploration", FUN | {"kind": "exploration"}) for _ in range(10)),
        *(candidate("open", FUN) for _ in range(10)),
    ]

    neutral = frequency(candidates)
    rested = frequency(candidates, fun_done={FunKind.REST: 6})

    assert neutral["rest"] == pytest.approx(neutral["exploration"], rel=0.1)
    assert rested["exploration"] > 3 * rested["rest"] > 0
    assert rested["rest"] < rested["open"] < rested["exploration"]


def test_ignored_fun_does_not_push_itself_forward() -> None:
    drawn = frequency(
        [*many(5, 10), candidate("new", FUN), candidate("ignored", FUN, offered=50)]
    )

    assert drawn["ignored"] == pytest.approx(drawn["new"], rel=0.2)


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POOL_SLOTS", "8")
    monkeypatch.setenv("POOL_MAX_WEIGHT", "")  # Compose passes on empty values

    settings = PoolSettings()

    assert (settings.slots, settings.max_weight) == (8, 3)
