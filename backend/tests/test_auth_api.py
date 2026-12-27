"""Signing in and out, from the outside."""

import hashlib
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from quest_board.api.dependencies import SESSION_COOKIE, get_now
from quest_board.db.models import LoginSessionRow, UserRow
from quest_board.services import auth, passwords
from quest_board.services.passwords import hash_password

from .conftest import AUTH, NOW

PASSWORD = "correct horse battery"
WRONG = (401, {"detail": "auth.wrong_credentials"})
BLOCKED = (429, {"detail": "auth.too_many_attempts"})
SIGNED_OUT = (401, {"detail": "auth.signed_out"})
DAY = timedelta(days=1)


@pytest.fixture
def user(session: Session) -> UserRow:
    user = UserRow(
        username=uuid4().hex,
        time_zone="Europe/Berlin",
        password_hash=hash_password(PASSWORD),
    )
    session.add(user)
    session.commit()
    return user


@pytest.fixture
def travel(client: TestClient) -> Callable[[datetime], None]:
    def to(moment: datetime) -> None:
        assert isinstance(client.app, FastAPI)
        client.app.dependency_overrides[get_now] = lambda: moment

    return to


def login(client: TestClient, username: str, password: str = PASSWORD) -> Any:
    return client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )


def answer(response: Any) -> tuple[int, Any]:
    return response.status_code, response.json()


def signed_in(client: TestClient, token: str | None = None) -> bool:
    """Whether the cookie of the client is valid, or another one."""
    if token:
        client.cookies.clear()
        client.cookies.set(SESSION_COOKIE, token, domain="testserver.local")
    response = client.get("/api/auth/me")
    assert response.status_code in (200, 401)
    return response.status_code == 200


def sessions(session: Session, user: UserRow) -> list[LoginSessionRow]:
    session.rollback()
    session.expire_all()
    return list(
        session.scalars(
            select(LoginSessionRow).where(LoginSessionRow.user_id == user.id)
        )
    )


# --- Signing in -----------------------------------------------------------------------


def test_login_sets_a_strict_cookie(client: TestClient, user: UserRow) -> None:
    response = login(client, f" {user.username} ")

    assert answer(response) == (200, {"username": user.username})
    cookie, *attributes = response.headers["Set-Cookie"].split("; ")
    assert cookie.startswith("__Host-session=")
    # Without Domain: "__Host-" forbids it.
    assert {a.lower() for a in attributes} == {
        "httponly",
        "secure",
        "samesite=lax",
        "path=/",
        f"max-age={30 * 24 * 60 * 60}",
    }
    assert answer(client.get("/api/auth/me")) == (200, {"username": user.username})


def test_name_may_be_written_in_any_case(client: TestClient, session: Session) -> None:
    name = f"Jörg-{uuid4().hex}"
    session.add(
        UserRow(
            username=name,
            time_zone="Europe/Berlin",
            password_hash=hash_password(PASSWORD),
        )
    )
    session.commit()

    for typed in (name.lower(), name.upper()):
        # The answer has the name as it was created.
        assert answer(login(client, typed)) == (200, {"username": name})
    assert answer(login(client, name, PASSWORD.upper())) == WRONG


def test_database_holds_only_hashes(
    client: TestClient, session: Session, user: UserRow
) -> None:
    login(client, user.username)
    token = client.cookies[SESSION_COOKIE]

    [row] = sessions(session, user)
    assert row.token_hash == hashlib.sha256(token.encode()).digest()
    assert row.device == "testclient"
    assert user.password_hash
    assert user.password_hash.startswith("$argon2id$")


def test_wrong_name_and_wrong_password_look_the_same(
    client: TestClient,
    session: Session,
    user: UserRow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    without_password = UserRow(username=uuid4().hex, time_zone="Europe/Berlin")
    session.add(without_password)
    session.commit()
    checked: list[str] = []

    def verify(password_hash: str, password: str) -> bool:
        checked.append(password_hash)
        return passwords.verify_password(password_hash, password)

    monkeypatch.setattr(auth, "verify_password", verify)

    for name in (user.username, uuid4().hex, without_password.username):
        assert answer(login(client, name, "wrong")) == WRONG
    # Same duration: every time exactly one check with the same cost.
    assert len(checked) == 3
    assert len({password_hash.rsplit("$", 2)[0] for password_hash in checked}) == 1


def test_dummy_password_opens_nothing(client: TestClient, session: Session) -> None:
    user = UserRow(username=uuid4().hex, time_zone="Europe/Berlin")
    session.add(user)
    session.commit()

    assert answer(login(client, user.username, "nobody has this password")) == WRONG


@pytest.mark.parametrize(
    "body",
    [
        "{}",
        '{"username": "", "password": "x"}',
        '{"username": "a", "password": ""}',
        '{"username": "a\\u0000b", "password": "x"}',
        '{"username": "a", "password": "' + 1001 * "x" + '"}',
    ],
)
def test_nonsense_is_invalid_input(client: TestClient, body: str) -> None:
    response = client.post(
        "/api/auth/login", content=body, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("field", ["username", "password"])
def test_broken_characters_are_just_wrong(client: TestClient, field: str) -> None:
    # Written out as an escape sequence, like a browser could.
    body = json.dumps({"username": "a", "password": "b"} | {field: "\ud800"})

    response = client.post(
        "/api/auth/login", content=body, headers={"Content-Type": "application/json"}
    )

    assert answer(response) == WRONG


def test_password_reset_during_login_wins(
    client: TestClient,
    session: Session,
    user: UserRow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def verify(password_hash: str, password: str) -> bool:
        session.execute(
            update(UserRow).where(UserRow.id == user.id).values(password_hash="new")
        )
        session.commit()
        return passwords.verify_password(password_hash, password)

    monkeypatch.setattr(auth, "verify_password", verify)

    assert answer(login(client, user.username)) == WRONG
    assert sessions(session, user) == []


# --- How long it lasts ----------------------------------------------------------------


def test_using_a_session_extends_it(
    client: TestClient, user: UserRow, travel: Callable[[datetime], None]
) -> None:
    login(client, user.username)

    travel(NOW + timedelta(hours=23))
    assert "Set-Cookie" not in client.get("/api/quests").headers
    travel(NOW + 29 * DAY)
    cookie = client.get("/api/quests").headers["Set-Cookie"]
    assert f"Max-Age={30 * 24 * 60 * 60}" in cookie
    assert client.cookies[SESSION_COOKIE] in cookie
    travel(NOW + 58 * DAY)
    assert signed_in(client)


def test_unused_session_expires(
    client: TestClient,
    session: Session,
    user: UserRow,
    travel: Callable[[datetime], None],
) -> None:
    login(client, user.username)

    travel(NOW + 30 * DAY)
    assert not signed_in(client)
    assert answer(client.get("/api/quests")) == SIGNED_OUT

    # The next login of anybody cleans up.
    login(client, user.username)
    assert len(sessions(session, user)) == 1


def test_new_login_replaces_the_session_of_this_browser(
    client: TestClient, session: Session, user: UserRow
) -> None:
    login(client, user.username)
    old = client.cookies[SESSION_COOKIE]
    login(client, user.username)

    assert client.cookies[SESSION_COOKIE] != old
    assert len(sessions(session, user)) == 1


# --- Signing out ----------------------------------------------------------------------


def two_devices(client: TestClient, user: UserRow) -> tuple[str, str]:
    tokens: list[str] = []
    for _ in range(2):
        client.cookies.clear()
        login(client, user.username)
        tokens.append(client.cookies[SESSION_COOKIE])
    return tokens[0], tokens[1]


def test_logout_ends_this_session_only(client: TestClient, user: UserRow) -> None:
    other, this = two_devices(client, user)

    response = client.post("/api/auth/logout")

    assert response.status_code == 204
    assert SESSION_COOKIE not in client.cookies
    assert not signed_in(client, this)
    assert signed_in(client, other)


def test_logout_everywhere_ends_all_sessions_of_this_user(
    client: TestClient, session: Session, user: UserRow
) -> None:
    stranger = UserRow(
        username=uuid4().hex,
        time_zone="Europe/Berlin",
        password_hash=user.password_hash,
    )
    session.add(stranger)
    session.commit()
    strangers_token, _ = two_devices(client, stranger)
    other, this = two_devices(client, user)

    response = client.post("/api/auth/logout-everywhere")

    assert response.status_code == 204
    assert SESSION_COOKIE not in client.cookies
    assert not signed_in(client, this)
    assert not signed_in(client, other)
    assert signed_in(client, strangers_token)


def test_logout_wins_over_extending(
    client: TestClient, user: UserRow, travel: Callable[[datetime], None]
) -> None:
    login(client, user.username)
    travel(NOW + 2 * DAY)

    response = client.post("/api/auth/logout")

    [cookie] = response.headers.get_list("Set-Cookie")
    assert "Max-Age=0" in cookie
    assert SESSION_COOKIE not in client.cookies


# --- Origin ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "origin",
    [None, "null", "https://evil.sslip.io", "http://testserver", "https://testserver."],
)
def test_other_websites_cannot_change_anything(
    client: TestClient, session: Session, user: UserRow, origin: str | None
) -> None:
    login(client, user.username)
    del client.headers["Origin"]
    headers = {"Origin": origin} if origin else {}

    for path in ("auth/login", "auth/logout", "auth/logout-everywhere", "quests"):
        response = client.post(f"/api/{path}", json={"name": "x"}, headers=headers)
        assert answer(response) == (403, {"detail": "auth.foreign_origin"})

    # Reading is allowed, browsers do not send an origin for it.
    assert client.get("/api/quests").json() == []


# --- Guessing -------------------------------------------------------------------------


def fail(client: TestClient, username: str, times: int) -> None:
    for _ in range(times):
        assert answer(login(client, username, "wrong")) == WRONG


@pytest.fixture
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """The hash does not matter where only attempts are counted."""

    def verify(password_hash: str, password: str) -> bool:
        return password == PASSWORD

    monkeypatch.setattr(auth, "verify_password", verify)


@pytest.mark.usefixtures("_fast")
def test_too_many_failures_block_a_name(
    client: TestClient, user: UserRow, travel: Callable[[datetime], None]
) -> None:
    fail(client, user.username, AUTH.attempts_per_name)

    # Even the right password, or the answer would confirm it.
    response = login(client, user.username)
    assert answer(response) == BLOCKED
    assert response.headers["Retry-After"] == str(15 * 60)

    travel(NOW + timedelta(minutes=15))
    assert login(client, user.username).status_code == 200


@pytest.mark.usefixtures("_fast")
def test_other_case_does_not_get_around_the_limit(
    client: TestClient, user: UserRow
) -> None:
    fail(client, user.username.lower(), AUTH.attempts_per_name - 1)
    fail(client, user.username.upper(), 1)

    assert answer(login(client, user.username)) == BLOCKED


@pytest.mark.usefixtures("_fast")
def test_unknown_names_are_blocked_as_well(client: TestClient) -> None:
    name = uuid4().hex
    fail(client, name, AUTH.attempts_per_name)

    assert answer(login(client, name)) == BLOCKED


@pytest.mark.usefixtures("_fast")
def test_too_many_failures_block_an_address(client: TestClient, user: UserRow) -> None:
    for number in range(AUTH.attempts_per_ip):
        fail(client, uuid4().hex, 1)
        if number == 0:
            # Signing in with an own account does not reset the count.
            assert login(client, user.username).status_code == 200

    assert answer(login(client, user.username)) == BLOCKED


@pytest.mark.usefixtures("_fast")
def test_success_forgets_the_failures_of_a_name(
    client: TestClient, user: UserRow
) -> None:
    for _ in range(2):
        fail(client, user.username, AUTH.attempts_per_name - 1)
        assert login(client, user.username).status_code == 200


def test_many_attempts_at_once_do_not_get_around_the_limit(
    client: TestClient, user: UserRow
) -> None:
    with ThreadPoolExecutor(20) as threads:
        attempts = [
            threads.submit(login, client, user.username, "wrong") for _ in range(20)
        ]
    statuses = [attempt.result().status_code for attempt in attempts]

    assert statuses.count(401) == AUTH.attempts_per_name
    assert statuses.count(429) == 20 - AUTH.attempts_per_name


def test_nothing_is_saved_for_failures(client: TestClient, session: Session) -> None:
    before = session.scalar(select(func.count()).select_from(LoginSessionRow))
    fail(client, uuid4().hex, 1)
    assert session.scalar(select(func.count()).select_from(LoginSessionRow)) == before
