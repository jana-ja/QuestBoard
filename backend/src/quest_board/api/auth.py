"""Signing in and out, and who is signed in."""

from fastapi import APIRouter, Request, Response, status

from quest_board.api.dependencies import (
    SESSION_COOKIE,
    AuthSettingsDep,
    LoginGuardDep,
    NowDep,
    SignedInDep,
    forget_session_cookie,
    set_session_cookie,
)
from quest_board.api.errors import FOREIGN_ORIGIN, SIGNED_OUT, documented
from quest_board.db.session import SessionDep
from quest_board.schemas.auth import LoginRequest, MeResponse
from quest_board.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    responses=FOREIGN_ORIGIN
    | documented(status.HTTP_401_UNAUTHORIZED, "auth.wrong_credentials")
    | documented(status.HTTP_429_TOO_MANY_REQUESTS, "auth.too_many_attempts"),
)
async def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    guard: LoginGuardDep,
    now: NowDep,
    settings: AuthSettingsDep,
) -> MeResponse:
    """Sets the session cookie. The answer does not tell whether the name or the
    password was wrong. After too many failures `Retry-After` holds the seconds to
    wait."""
    user, token = await auth.login(
        session,
        guard,
        credentials.username,
        credentials.password.get_secret_value(),
        # Uvicorn has already replaced the address of a trusted proxy with the one the
        # proxy reported, see FORWARDED_ALLOW_IPS in infra/compose.yaml.
        ip=request.client.host if request.client else "unknown",
        device=request.headers.get("User-Agent"),
        old_token=request.cookies.get(SESSION_COOKIE),
        now=now,
        settings=settings,
    )
    set_session_cookie(response, token, settings)
    return MeResponse.of(user)


@router.get("/me", responses=SIGNED_OUT)
async def read_me(signed_in: SignedInDep) -> MeResponse:
    """Who is signed in. Always needs a session, even while the board works without."""
    return MeResponse.of(signed_in.user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=SIGNED_OUT | FOREIGN_ORIGIN,
)
async def logout(
    response: Response, session: SessionDep, signed_in: SignedInDep
) -> None:
    await auth.logout(session, signed_in)
    forget_session_cookie(response)


@router.post(
    "/logout-everywhere",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=SIGNED_OUT | FOREIGN_ORIGIN,
)
async def logout_everywhere(
    response: Response, session: SessionDep, signed_in: SignedInDep
) -> None:
    """Ends all sessions of the user, on every device including this one."""
    await auth.logout_everywhere(session, signed_in.user)
    forget_session_cookie(response)
