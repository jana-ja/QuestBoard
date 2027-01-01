from datetime import date, datetime, timedelta
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from quest_board.db.mapping import read_quest
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.guilds import Guild, guilds_of
from quest_board.domain.quests import From, Recurrence, Side, Size, Work
from quest_board.services.board import Board, Offer


class BoardEntry(BaseModel):
    instance_id: UUID
    quest_id: UUID
    name: str
    side: Side
    size: Size
    recurrence: Recurrence
    guilds: list[Guild]
    main_from: date | None  # turns into a main quest on this day
    available_until: date | None  # last day, only on the fixed side
    # Badge: how often it was skipped (fixed side) or offered before (pool side).
    # Never for fun, null means there is nothing to show.
    times_passed: int | None

    @classmethod
    def of(cls, offer: Offer, calendar: UserCalendar) -> Self:
        instance = offer.instance
        quest = read_quest(offer.quest)
        end = instance.expires_at
        shows_badge = isinstance(quest.side, Work) and offer.times_passed > 0
        return cls(
            instance_id=instance.id,
            quest_id=quest.id,
            name=quest.name,
            side=quest.side,
            size=quest.size,
            recurrence=quest.recurrence,
            guilds=guilds_of(quest.branches),
            main_from=quest.binding.date if isinstance(quest.binding, From) else None,
            available_until=calendar.day_of(end) - timedelta(days=1) if end else None,
            times_passed=offer.times_passed if shows_badge else None,
        )


class BoardResponse(BaseModel):
    today: date  # the logical day, it does not change at midnight
    fixed: list[BoardEntry]
    pool: list[BoardEntry]

    @classmethod
    def of(cls, board: Board, now: datetime, calendar: UserCalendar) -> Self:
        return cls(
            today=calendar.day_of(now),
            fixed=[BoardEntry.of(offer, calendar) for offer in board.fixed],
            pool=[BoardEntry.of(offer, calendar) for offer in board.pool],
        )
