"""What endpoints need besides the database session, see db/session.py for that."""

from datetime import UTC, datetime
from random import Random
from typing import Annotated

from fastapi import Depends, Request, Response, status

from quest_board.api.errors import refused
from quest_board.config import (
    AuthSettings,
    BalanceSettings,
    GuildSettings,
    PoolSettings,
)
from quest_board.db.models import UserRow
from quest_board.db.session import SessionDep
from quest_board.services.auth import LoginGuard, SignedIn, find_signed_in
from quest_board.services.rollover import ensure_rollover


def get_now() -> datetime:
    """The only place that asks for the time. Tests replace it."""
    return datetime.now(UTC)


def get_random() -> Random:
    """The only source of chance. Tests replace it."""
    return Random()


def get_pool_settings(request: Request) -> PoolSettings:
    return request.app.state.pool


def get_balance_settings(request: Request) -> BalanceSettings:
    return request.app.state.balance


def get_auth_settings(request: Request) -> AuthSettings:
    return request.app.state.auth


def get_login_guard(request: Request) -> LoginGuard:
    return request.app.state.login_guard


# "__Host-" makes the browser insist on Secure, Path=/ and no Domain. So no other site
# below the same parent domain can plant a cookie with this name.
SESSION_COOKIE = "__Host-session"


def set_session_cookie(response: Response, token: str, settings: AuthSettings) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 24 * 60 * 60,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )


def forget_session_cookie(response: Response) -> None:
    # Finding the session may just have extended the cookie.
    del response.headers["Set-Cookie"]
    # Without the same attributes the browser ignores it.
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax"
    )


def check_origin(
    request: Request, settings: Annotated[AuthSettings, Depends(get_auth_settings)]
) -> None:
    """Only our own pages may change something. Browsers send the cookie along with
    requests that other pages trigger, but also tell truthfully which page it was."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if request.headers.get("Origin") not in settings.allowed_origins:
        raise refused(status.HTTP_403_FORBIDDEN, "auth.foreign_origin")


async def get_signed_in(
    request: Request,
    response: Response,
    session: SessionDep,
    now: Annotated[datetime, Depends(get_now)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
) -> SignedIn:
    token = request.cookies.get(SESSION_COOKIE)
    signed_in = await find_signed_in(session, token, now, settings) if token else None
    if token is None or signed_in is None:
        raise refused(status.HTTP_401_UNAUTHORIZED, "auth.signed_out")
    if signed_in.renewed:
        set_session_cookie(response, token, settings)
    return signed_in


async def get_current_user(
    signed_in: Annotated[SignedIn, Depends(get_signed_in)],
) -> UserRow:
    return signed_in.user


async def get_user_of_today(
    session: SessionDep,
    user: Annotated[UserRow, Depends(get_current_user)],
    now: Annotated[datetime, Depends(get_now)],
    settings: Annotated[PoolSettings, Depends(get_pool_settings)],
    balance_settings: Annotated[BalanceSettings, Depends(get_balance_settings)],
    random: Annotated[Random, Depends(get_random)],
) -> UserRow:
    """Every request that knows the user first makes sure that the day has changed."""
    await ensure_rollover(session, user, now, settings, balance_settings, random)
    return user


def get_guild_settings(request: Request) -> GuildSettings:
    return request.app.state.guilds


AuthSettingsDep = Annotated[AuthSettings, Depends(get_auth_settings)]
LoginGuardDep = Annotated[LoginGuard, Depends(get_login_guard)]
SignedInDep = Annotated[SignedIn, Depends(get_signed_in)]
PoolSettingsDep = Annotated[PoolSettings, Depends(get_pool_settings)]
BalanceSettingsDep = Annotated[BalanceSettings, Depends(get_balance_settings)]
GuildSettingsDep = Annotated[GuildSettings, Depends(get_guild_settings)]
NowDep = Annotated[datetime, Depends(get_now)]
CurrentUserDep = Annotated[UserRow, Depends(get_user_of_today)]
