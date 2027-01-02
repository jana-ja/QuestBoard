"""The scales of work and fun (concept, section 9)."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from quest_board.config import BalanceSettings
from quest_board.domain.balance import BalanceState, Weights

from .conftest import NOW
from .test_logbook_api import accept, act
from .test_quest_rules import FUN, WEEKLY, WORK
from .test_quests_api import create

LEVEL = {
    "state": "balance.empty",
    "tilt": 0,
    "work": 0,
    "fun": 0,
    "board_helps": False,
}


def balance(api: TestClient) -> dict[str, Any]:
    response = api.get("/api/balance")
    assert response.is_success, response.text
    return response.json()


def complete(api: TestClient, **quest: Any) -> str:
    instance = accept(api, create(api, **quest))
    act(api, f"instances/{instance}/complete")
    return instance


# --- Zones ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("work", "fun", "state"),
    [
        (0, 0, BalanceState.EMPTY),
        (0.4, 0, BalanceState.EMPTY),
        (0.25, 0.25, BalanceState.EVEN),
        # 4 neutral points on each side: exactly 40 and 60 % are still balanced.
        (2, 0, BalanceState.EVEN),
        (2.01, 0, BalanceState.WORK_HEAVY),
        (0, 2, BalanceState.EVEN),
        (0, 2.01, BalanceState.FUN_HEAVY),
        (20, 20, BalanceState.EVEN),
        (20, 10, BalanceState.WORK_HEAVY),
    ],
)
def test_zones(work: float, fun: float, state: BalanceState) -> None:
    assert Weights(work, fun).state(BalanceSettings()) is state


def test_everything_refers_to_the_target() -> None:
    settings = BalanceSettings(target=0.3)
    # 30 % fun
    on_target = Weights(work=10, fun=2)

    assert on_target.tilt(settings) == pytest.approx(0)
    assert on_target.state(settings) is BalanceState.EVEN
    assert Weights(10, 10).state(settings) is BalanceState.FUN_HEAVY


def test_tilt_stays_within_its_limits() -> None:
    for target in (0.2, 0.5, 0.8):
        settings = BalanceSettings(target=target)
        assert -1 <= Weights(1e6, 0).tilt(settings) < -0.99
        assert 0.99 < Weights(0, 1e6).tilt(settings) <= 1


def test_the_target_has_to_be_possible() -> None:
    with pytest.raises(ValidationError):
        BalanceSettings(target=1)


# --- API ------------------------------------------------------------------------------


def test_the_scales_follow_completing_and_undoing(api: TestClient) -> None:
    assert balance(api) == LEVEL

    instance = complete(api, size="l")
    after = balance(api)
    assert after["state"] == "balance.work_heavy"
    assert after["tilt"] == pytest.approx((4 / 11 - 0.5) / 0.5)
    assert (after["work"], after["fun"]) == (pytest.approx(0.3), 0)

    complete(api, side=FUN, size="l")
    assert balance(api)["state"] == "balance.even"

    act(api, f"instances/{instance}/reopen")
    assert balance(api)["state"] == "balance.fun_heavy"


def test_logging_afterwards_counts_less_for_an_older_day(api: TestClient) -> None:
    quest = {"name": "Quest", "size": "l"}

    act(api, "log-afterwards", type="new", quest=quest, done_on="2027-01-02")

    assert 0 < balance(api)["work"] < 0.3


def test_the_pans_are_never_more_than_full(api: TestClient) -> None:
    for _ in range(4):
        complete(api, size="l")

    assert balance(api)["work"] == 1


def test_the_scales_get_empty_with_time(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    complete(api, size="l")

    travel(NOW + timedelta(days=3))
    assert balance(api)["work"] == pytest.approx(0.15)
    assert balance(api)["state"] == "balance.even"
    travel(NOW + timedelta(days=9))
    assert balance(api)["state"] == "balance.empty"


# --- Effect on the board --------------------------------------------------------------


def offers(api: TestClient) -> tuple[int, int]:
    """Work and fun among the offers from the pool."""
    sides = [entry["side"]["type"] for entry in api.get("/api/board").json()["pool"]]
    return sides.count("work"), sides.count("fun")


def fill_pool(api: TestClient) -> None:
    for side in (WORK, FUN):
        for _ in range(8):
            create(api, side=side)


@pytest.mark.parametrize(
    ("done", "expected", "helps"),
    [(None, (3, 3), False), (WORK, (2, 4), True), (FUN, (4, 2), True)],
)
def test_the_board_offers_more_of_what_is_missing(
    api: TestClient,
    travel: Callable[[datetime], None],
    done: dict[str, Any] | None,
    expected: tuple[int, int],
    helps: bool,
) -> None:
    fill_pool(api)
    if done:
        for _ in range(3):
            complete(api, side=done, size="l")

    travel(NOW + timedelta(days=1))

    assert offers(api) == expected
    assert balance(api)["board_helps"] is helps


def test_the_offer_stays_the_same_all_day(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    fill_pool(api)
    travel(NOW + timedelta(days=1))
    assert offers(api) == (3, 3)

    for _ in range(3):
        complete(api, size="l")

    assert offers(api) == (3, 3)
    scales = balance(api)
    assert (scales["state"], scales["board_helps"]) == ("balance.work_heavy", False)


def test_accepting_an_offer_does_not_change_what_the_board_did(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    fill_pool(api)
    for _ in range(4):
        complete(api, size="l")
    travel(NOW + timedelta(days=1))
    for entry in api.get("/api/board").json()["pool"]:
        if entry["side"]["type"] == "fun":
            act(api, f"instances/{entry['instance_id']}/accept")

    assert offers(api) == (2, 0)
    assert balance(api)["board_helps"] is True


def test_only_open_work_on_the_fixed_side_counts(
    api: TestClient, travel: Callable[[datetime], None]
) -> None:
    fill_pool(api)
    for _ in range(6):
        create(api, side=FUN, recurrence=WEEKLY)
    chores = [create(api, recurrence=WEEKLY) for _ in range(4)]

    travel(NOW + timedelta(days=1))
    assert offers(api) == (2, 4)

    accept(api, chores[0])
    travel(NOW + timedelta(days=2))
    assert offers(api) == (3, 3)
