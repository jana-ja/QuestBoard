"""Every endpoint: closed without a session, and nobody reaches the quests of others.

The tests compare with the routes of the app, so a new endpoint without an entry here
fails."""

from collections.abc import Callable
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from quest_board.api.dependencies import SESSION_COOKIE
from quest_board.db.models import UserRow
from quest_board.main import create_app
from quest_board.services.passwords import hash_password

from .test_quest_rules import WEEKLY
from .test_quests_api import create

type Endpoint = tuple[str, str]  # method and path

OPEN: set[Endpoint] = {("GET", "/api/health"), ("POST", "/api/auth/login")}
# They only know the user itself: test_auth_api.py.
ABOUT_THE_SESSION: set[Endpoint] = {
    ("GET", "/api/auth/me"),
    ("POST", "/api/auth/logout"),
    ("POST", "/api/auth/logout-everywhere"),
}
ENDPOINTS: set[Endpoint] = {
    (method.upper(), path)
    for path, methods in create_app().openapi()["paths"].items()
    for method in methods
}
QUEST_ENDPOINTS = ENDPOINTS - OPEN - ABOUT_THE_SESSION


def named(endpoints: set[Endpoint]) -> list[Any]:
    return [pytest.param(*e, id=" ".join(e)) for e in sorted(endpoints)]


@pytest.mark.parametrize(("method", "path"), named(ENDPOINTS - OPEN))
def test_needs_a_session(client: TestClient, method: str, path: str) -> None:
    path = path.format(quest_id=uuid4(), instance_id=uuid4())

    for token in (None, "made-up"):
        if token:
            client.cookies.set(SESSION_COOKIE, token)
        response = client.request(method, path)
        assert response.status_code == 401
        assert response.json() == {"detail": "auth.signed_out"}


# --- Two users ------------------------------------------------------------------------


class Player:
    """One of two users. Both share the app, each has an own session."""

    def __init__(self, client: TestClient, session: Session) -> None:
        name = uuid4().hex
        session.add(
            UserRow(
                username=name,
                time_zone="Europe/Berlin",
                password_hash=hash_password("password"),
            )
        )
        session.commit()
        self._client = client
        credentials = {"username": name, "password": "password"}
        assert client.post("/api/auth/login", json=credentials).is_success
        self._token = client.cookies[SESSION_COOKIE]

    @property
    def api(self) -> TestClient:
        self._client.cookies.clear()
        self._client.cookies.set(SESSION_COOKIE, self._token)
        return self._client

    def get(self, view: str) -> Any:
        response = self.api.get(f"/api/{view}")
        assert response.status_code == 200, response.text
        return response.json()

    def act(self, instance_id: str, action: str) -> None:
        response = self.api.post(f"/api/instances/{instance_id}/{action}")
        assert response.is_success, response.text

    def everything(self) -> list[Any]:
        return [self.get(view) for view in ("board", "logbook", "quests")]


@pytest.fixture
def owner(client: TestClient, session: Session) -> Player:
    return Player(client, session)


@pytest.fixture
def stranger(client: TestClient, session: Session) -> Player:
    client.cookies.clear()  # or the login would replace the session of the owner
    return Player(client, session)


# What the owner has, as path parameters. In each case the action is possible.


def on_the_board(owner: Player) -> dict[str, str]:
    quest = create(owner.api, recurrence=WEEKLY)
    [entry] = owner.get("board")["fixed"]
    return {"quest_id": quest["id"], "instance_id": entry["instance_id"]}


def accepted(owner: Player) -> dict[str, str]:
    ids = on_the_board(owner)
    owner.act(ids["instance_id"], "accept")
    return ids


def completed(owner: Player) -> dict[str, str]:
    ids = accepted(owner)
    owner.act(ids["instance_id"], "complete")
    return ids


def logged(owner: Player) -> dict[str, str]:
    quest = create(owner.api)
    body = {"type": "existing", "quest_id": quest["id"]}
    response = owner.api.post("/api/log-afterwards", json=body)
    assert response.status_code == 201, response.text
    return {"quest_id": quest["id"], "instance_id": response.json()["instance_id"]}


# With the ID of somebody else: as if it did not exist.
FOREIGN_IDS: dict[Endpoint, tuple[Callable[[Player], dict[str, str]], Any]] = {
    ("PATCH", "/api/quests/{quest_id}"): (on_the_board, {"name": "stolen"}),
    ("DELETE", "/api/quests/{quest_id}"): (on_the_board, None),
    ("POST", "/api/quests/{quest_id}/accept"): (on_the_board, None),
    ("POST", "/api/instances/{instance_id}/accept"): (on_the_board, None),
    ("POST", "/api/instances/{instance_id}/complete"): (accepted, None),
    ("POST", "/api/instances/{instance_id}/return"): (accepted, None),
    ("POST", "/api/instances/{instance_id}/reopen"): (completed, None),
    ("POST", "/api/instances/{instance_id}/undo-logging"): (logged, None),
    ("POST", "/api/log-afterwards"): (
        on_the_board,
        {"type": "existing", "quest_id": "{quest_id}"},
    ),
}
# Without an ID: everybody has their own.
OWN_VIEWS: set[Endpoint] = {
    ("GET", "/api/balance"),
    ("GET", "/api/board"),
    ("GET", "/api/logbook"),
    ("GET", "/api/quests"),
    ("POST", "/api/quests"),
    ("GET", "/api/log-afterwards"),  # only days, they depend on the own time zone
    ("GET", "/api/guilds"),  # the same for everybody
    ("GET", "/api/hero"),
    ("GET", "/api/profile"),
    ("PUT", "/api/profile"),
}


def test_every_endpoint_is_covered() -> None:
    assert FOREIGN_IDS.keys() | OWN_VIEWS == QUEST_ENDPOINTS


@pytest.mark.parametrize(("method", "path"), named(set(FOREIGN_IDS)))
def test_ids_of_others_do_not_exist(
    owner: Player, stranger: Player, method: str, path: str
) -> None:
    prepare, body = FOREIGN_IDS[method, path]
    ids = prepare(owner)
    url = path.format(**ids)
    if body:
        body = {key: value.format(**ids) for key, value in body.items()}
    before = owner.everything()
    of_stranger = stranger.everything()

    refused = stranger.api.request(method, url, json=body)

    assert refused.status_code == 404
    assert refused.json()["detail"] in ("quest.not_found", "instance.not_found")
    assert owner.everything() == before
    assert stranger.everything() == of_stranger
    # The owner may: it was refused because of the user and nothing else.
    assert owner.api.request(method, url, json=body).is_success


def test_everybody_sees_only_their_own(owner: Player, stranger: Player) -> None:
    for player, prefix in ((owner, "mine"), (stranger, "theirs")):
        create(player.api, name=f"{prefix} on the board", recurrence=WEEKLY)
        create(player.api, name=f"{prefix} in the logbook", binding={"type": "always"})
        body = {"type": "new", "quest": {"name": f"{prefix} done", "branches": ["art"]}}
        assert player.api.post("/api/log-afterwards", json=body).is_success

    for player, prefix in ((owner, "mine"), (stranger, "theirs")):
        board, logbook = player.get("board"), player.get("logbook")
        names = [e["name"] for part in ("fixed", "pool") for e in board[part]]
        assert names == [f"{prefix} on the board"]
        assert [e["name"] for e in logbook["open"]] == [f"{prefix} in the logbook"]
        assert [e["name"] for e in logbook["done_today"]] == [f"{prefix} done"]
        assert {q["name"] for q in player.get("quests")} == {
            f"{prefix} on the board",
            f"{prefix} in the logbook",
        }
        assert player.get("log-afterwards")["days"]
        points = {g["guild"]: g["points"] for g in player.get("hero")["guilds"]}
        assert points["creation"] == 2
        assert player.get("balance")["work"] == 0.2  # 2 of 10 points


def test_settings_belong_to_one_user(owner: Player, stranger: Player) -> None:
    before = stranger.get("profile")
    settings = {"time_zone": "Asia/Tokyo", "day_start": "06:00"}

    assert owner.api.put("/api/profile", json=settings).is_success

    assert owner.get("profile")["time_zone"] == "Asia/Tokyo"
    assert stranger.get("profile") == before
