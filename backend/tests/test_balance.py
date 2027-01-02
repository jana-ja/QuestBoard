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
from .test_quest_rules import FUN
from .test_quests_api import create

LEVEL = {"state": "balance.empty", "tilt": 0, "work": 0, "fun": 0}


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
