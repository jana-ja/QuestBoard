"""Points and ranks of the guilds (concept, section 10)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import update
from sqlalchemy.orm import Session

from quest_board.config import GuildSettings
from quest_board.db.models import QuestInstanceRow
from quest_board.domain.guilds import Guild
from quest_board.domain.ranks import NextRank, Rank, rank_for

from .test_editing_api import edit
from .test_logbook_api import accept, act
from .test_quests_api import create


def complete(api: TestClient, **quest: Any) -> dict[str, Any]:
    return act(api, f"instances/{accept(api, create(api, **quest))}/complete")


def standing(api: TestClient) -> dict[str, tuple[int, str | None]]:
    """Points and rank of the guilds that have points."""
    guilds = api.get("/api/hero").json()["guilds"]
    return {g["guild"]: (g["points"], g["rank"]) for g in guilds if g["points"]}


# --- Curve ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("points", "rank"),
    [
        (0, None),
        (1, Rank.NEWCOMER),
        (9, Rank.NEWCOMER),
        (10, Rank.APPRENTICE),
        (30, Rank.JOURNEYMAN),
        (80, Rank.MASTER),
        (199, Rank.MASTER),
        (200, Rank.COUNCIL),
        (500, Rank.LEGEND),
        (9999, Rank.LEGEND),
    ],
)
def test_rank_for_points(points: int, rank: Rank | None) -> None:
    assert rank_for(points, GuildSettings()) == rank


def test_the_next_rank() -> None:
    settings = GuildSettings()

    assert NextRank.after(0, settings) == (Rank.NEWCOMER, 1)
    assert NextRank.after(10, settings) == (Rank.JOURNEYMAN, 30)
    assert NextRank.after(500, settings) is None


def test_the_curve_can_be_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GUILD_APPRENTICE", "5")
    monkeypatch.setenv("GUILD_LEGEND", "")  # Compose passes on empty values

    assert rank_for(5, GuildSettings()) is Rank.APPRENTICE
    assert GuildSettings().legend == 500


def test_the_curve_has_to_rise() -> None:
    with pytest.raises(ValidationError, match="more points than the one before"):
        GuildSettings(master=30)


# --- Points ---------------------------------------------------------------------------


def test_everybody_starts_outside(api: TestClient) -> None:
    guilds = api.get("/api/hero").json()["guilds"]

    assert [g["guild"] for g in guilds] == list(Guild)
    assert guilds[0] == {
        "guild": "household",
        "points": 0,
        "rank": None,
        "next": {"rank": "newcomer", "at": 1, "missing": 1},
    }


def test_every_guild_gets_all_points_but_only_once(api: TestClient) -> None:
    complete(api, size="l", branches=["sport", "health", "friends"])
    complete(api, size="s", branches=["self_care"])
    complete(api, size="l")  # belongs to no guild

    assert standing(api) == {"body": (4, "newcomer"), "community": (3, "newcomer")}


def test_only_what_is_done_counts(api: TestClient) -> None:
    accept(api, create(api, branches=["art"]))

    assert standing(api) == {}


def test_logging_afterwards_counts(api: TestClient) -> None:
    entry = act(
        api,
        "log-afterwards",
        type="new",
        quest={"name": "Quest", "branches": ["family"]},
    )

    assert entry["promotions"] == [{"guild": "community", "rank": "newcomer"}]
    assert standing(api) == {"community": (2, "newcomer")}

    act(api, f"instances/{entry['instance_id']}/undo-logging")
    assert standing(api) == {}


def test_editing_or_deleting_the_quest_leaves_the_points(api: TestClient) -> None:
    quest = create(
        api,
        branches=["art"],
        recurrence={"type": "cooldown", "after": {"amount": 3, "unit": "days"}},
    )
    act(api, f"instances/{accept(api, quest)}/complete")

    edit(api, quest, branches=["family"], size="l")
    assert api.delete(f"/api/quests/{quest['id']}").is_success

    assert standing(api) == {"creation": (2, "newcomer")}


def test_what_was_done_before_there_were_guilds_gives_no_points(
    api: TestClient, session: Session
) -> None:
    complete(api, branches=["art"])
    session.execute(update(QuestInstanceRow).values(snapshot_branches=None))
    session.commit()

    assert standing(api) == {}


# --- Promotions -----------------------------------------------------------------------


def test_tells_only_about_ranks_that_are_new(api: TestClient) -> None:
    first = complete(api, size="l", branches=["sport"])
    assert first["promotions"] == [{"guild": "body", "rank": "newcomer"}]

    for _ in range(2):
        assert complete(api, size="l", branches=["sport"])["promotions"] == []

    # Now 9 points: one more is enough in one guild, and it is the first in the other.
    last = complete(api, size="s", branches=["sport", "friends"])
    assert last["promotions"] == [
        {"guild": "body", "rank": "apprentice"},
        {"guild": "community", "rank": "newcomer"},
    ]
    assert standing(api)["body"] == (10, "apprentice")

    act(api, f"instances/{last['instance_id']}/reopen")
    assert standing(api) == {"body": (9, "newcomer")}


def test_no_promotion_without_a_guild(api: TestClient) -> None:
    assert complete(api)["promotions"] == []
