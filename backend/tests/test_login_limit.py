from datetime import timedelta

import pytest

from quest_board.services.login_limit import AttemptLimit, network_of

from .conftest import NOW

MINUTE = timedelta(minutes=1)


def test_waits_until_the_oldest_attempt_is_forgotten() -> None:
    limit = AttemptLimit(2, 15 * MINUTE)
    limit.add("a", NOW)
    assert limit.retry_after("a", NOW + MINUTE) is None
    limit.add("a", NOW + MINUTE)

    assert limit.retry_after("a", NOW + 5 * MINUTE) == 10 * MINUTE
    assert limit.retry_after("b", NOW + 5 * MINUTE) is None
    assert limit.retry_after("a", NOW + 15 * MINUTE) is None


def test_taking_back_removes_one_attempt_only() -> None:
    limit = AttemptLimit(1, 15 * MINUTE)
    limit.add("a", NOW)
    limit.add("a", NOW)

    limit.take_back("a", NOW)
    assert limit.retry_after("a", NOW)

    limit.take_back("a", NOW)
    limit.take_back("a", NOW)
    assert limit.retry_after("a", NOW) is None


@pytest.mark.parametrize(
    ("address", "network"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("::ffff:203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        ("unknown", "unknown"),
    ],
)
def test_one_household_is_one_source(address: str, network: str) -> None:
    assert network_of(address) == network
