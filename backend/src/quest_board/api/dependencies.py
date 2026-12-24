"""What endpoints need besides the database session, see db/session.py for that."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select

from quest_board.config import BalanceSettings
from quest_board.db.models import UserRow
from quest_board.db.session import SessionDep


def get_now() -> datetime:
    """The only place that asks for the time. Tests replace it."""
    return datetime.now(UTC)


async def get_current_user(session: SessionDep) -> UserRow:
    """Until there is a login (M3), everybody is the one user in the database.

    With several users it would be a guess whose quests to show, so refuse.
    """
    users = (await session.scalars(select(UserRow).limit(2))).all()
    if len(users) != 1:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="user.not_set_up"
        )
    return users[0]


def get_balance_settings(request: Request) -> BalanceSettings:
    return request.app.state.balance


BalanceSettingsDep = Annotated[BalanceSettings, Depends(get_balance_settings)]
NowDep = Annotated[datetime, Depends(get_now)]
CurrentUserDep = Annotated[UserRow, Depends(get_current_user)]
