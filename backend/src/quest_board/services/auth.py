"""Signing in and out. The browser holds a random token, the database only its hash:
whoever reads the table cannot use the sessions in it."""

import asyncio
import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from quest_board.config import AuthSettings
from quest_board.db.models import LoginSessionRow, UserRow
from quest_board.domain.errors import TooManyAttemptsError, WrongCredentialsError
from quest_board.services.login_limit import AttemptLimit, network_of
from quest_board.services.passwords import dummy_hash, verify_password

logger = logging.getLogger(__name__)

# Extending a session writes to the database, so not with every request.
RENEW_AFTER = timedelta(days=1)

# Each check needs 64 MiB of memory, and the server is small.
PARALLEL_PASSWORD_CHECKS = 2


class SignedIn(NamedTuple):
    user: UserRow
    session_id: UUID
    renewed: bool


class LoginGuard:
    """What all login requests share: the counted failures, and the queue for checking
    passwords. One per app."""

    def __init__(self, settings: AuthSettings) -> None:
        window = timedelta(minutes=settings.attempts_window_minutes)
        self._per_name = AttemptLimit(settings.attempts_per_name, window)
        self._per_ip = AttemptLimit(settings.attempts_per_ip, window)
        self._checks = asyncio.Semaphore(PARALLEL_PASSWORD_CHECKS)

    def begin(self, username: str, ip: str, now: datetime) -> None:
        """Counts the attempt before the password is checked. Otherwise many at the same
        time would all get through."""
        waits = (
            self._per_name.retry_after(username, now),
            self._per_ip.retry_after(network_of(ip), now),
        )
        if blocked := [wait for wait in waits if wait]:
            raise TooManyAttemptsError(max(blocked))
        self._per_name.add(username, now)
        self._per_ip.add(network_of(ip), now)

    def succeeded(self, username: str, ip: str, now: datetime) -> None:
        self._per_name.clear(username)
        # Only this attempt: with an own account somebody could otherwise reset the
        # count between guessing the passwords of others.
        self._per_ip.take_back(network_of(ip), now)

    async def check(self, password_hash: str | None, password: str) -> bool:
        """In a thread, so other requests go on meanwhile. Without a hash it takes just
        as long: the time must not tell which names exist."""
        async with self._checks:
            matches = await asyncio.to_thread(
                verify_password, password_hash or dummy_hash(), password
            )
        return matches and password_hash is not None


def hash_token(token: str) -> bytes:
    # Fast is fine here: unlike a password, 256 random bits cannot be guessed.
    return hashlib.sha256(token.encode()).digest()


async def login(
    session: AsyncSession,
    guard: LoginGuard,
    username: str,
    password: str,
    *,
    ip: str,
    device: str | None,
    old_token: str | None,
    now: datetime,
    settings: AuthSettings,
) -> tuple[UserRow, str]:
    """Returns the user and the token for the cookie."""
    # Every way to capitalize a name shares one count of failures.
    counted_name = username.lower()
    try:
        guard.begin(counted_name, ip, now)
    except TooManyAttemptsError:
        logger.warning("login refused, too many attempts: %s", ip)
        raise

    user = await session.scalar(select(UserRow).where(UserRow.is_named(username)))
    # Gives the connection back while waiting for the slow check.
    await session.commit()
    checked_hash = user.password_hash if user else None
    if not await guard.check(checked_hash, password) or user is None:
        # Without the name: sometimes people type their password there.
        logger.warning("login failed: %s", ip)
        raise WrongCredentialsError

    # The password may have been reset meanwhile. The lock makes a reset wait until this
    # session is there, and then delete it.
    current_hash = await session.scalar(
        select(UserRow.password_hash).where(UserRow.id == user.id).with_for_update()
    )
    if current_hash != checked_hash:
        raise WrongCredentialsError

    # A good moment to clean up: expired sessions, and the one this browser replaces.
    await session.execute(
        delete(LoginSessionRow).where(LoginSessionRow.expires_at <= now)
    )
    if old_token:
        await logout_token(session, old_token)
    token = secrets.token_urlsafe(32)
    session.add(
        LoginSessionRow(
            user_id=user.id,
            token_hash=hash_token(token),
            device=device[:200] if device else None,
            created_at=now,
            last_used_at=now,
            expires_at=now + timedelta(days=settings.session_days),
        )
    )
    await session.commit()
    guard.succeeded(counted_name, ip, now)
    return user, token


async def find_signed_in(
    session: AsyncSession, token: str, now: datetime, settings: AuthSettings
) -> SignedIn | None:
    """Whose session it is. Using it extends it."""
    row = (
        await session.execute(
            select(LoginSessionRow, UserRow)
            .join(UserRow, UserRow.id == LoginSessionRow.user_id)
            .where(
                LoginSessionRow.token_hash == hash_token(token),
                LoginSessionRow.expires_at > now,
            )
        )
    ).one_or_none()
    if row is None:
        return None
    login_session, user = row
    renew = login_session.last_used_at + RENEW_AFTER <= now
    if renew:
        # Not through the object: signing out at the same time may have deleted it.
        await session.execute(
            update(LoginSessionRow)
            .where(LoginSessionRow.id == login_session.id)
            .values(
                last_used_at=now,
                expires_at=now + timedelta(days=settings.session_days),
            )
            .execution_options(synchronize_session=False)
        )
        await session.commit()
    return SignedIn(user, login_session.id, renew)


async def logout_token(session: AsyncSession, token: str) -> None:
    await session.execute(
        delete(LoginSessionRow).where(LoginSessionRow.token_hash == hash_token(token))
    )


async def logout(session: AsyncSession, signed_in: SignedIn) -> None:
    await session.execute(
        delete(LoginSessionRow).where(LoginSessionRow.id == signed_in.session_id)
    )
    await session.commit()


async def logout_everywhere(session: AsyncSession, user: UserRow) -> None:
    await session.execute(
        delete(LoginSessionRow).where(LoginSessionRow.user_id == user.id)
    )
    await session.commit()
