from datetime import date, datetime, timedelta
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field

from quest_board.db.mapping import read_quest, read_side
from quest_board.domain.appearance import is_main
from quest_board.domain.calendar import UserCalendar
from quest_board.domain.guilds import Guild, GuildBranch, guilds_of
from quest_board.domain.instances import ReturnedTo, Undo
from quest_board.domain.quests import Side, Size
from quest_board.domain.ranks import Promotion, Rank
from quest_board.schemas.quest import NewQuest
from quest_board.services.logbook import Entry, Logbook, undo_for


class LogbookEntry(BaseModel):
    instance_id: UUID
    quest_id: UUID
    name: str
    side: Side
    size: Size
    guilds: list[Guild]
    is_main: bool
    can_return: bool
    accepted_on: date  # since when it is in the logbook
    due_date: date | None  # last day in time
    is_overdue: bool
    available_until: date | None  # last day, only with a fixed schedule
    completed_at: datetime | None
    done_on: date | None  # the logical day, earlier than today if it was logged for it
    undo: Undo | None  # how to take back that it is done

    @classmethod
    def of(cls, entry: Entry, now: datetime, calendar: UserCalendar) -> Self:
        instance, row = entry
        quest = read_quest(row)
        name, side, size = quest.name, quest.side, quest.size
        main = is_main(quest, calendar.day_of(now))
        branches = quest.branches
        done = instance.completed_at is not None
        if (
            instance.snapshot_name is not None
            and instance.snapshot_side is not None
            and instance.snapshot_size is not None
            and instance.snapshot_was_main is not None
        ):
            name = instance.snapshot_name
            side = read_side(instance.snapshot_side, instance.snapshot_fun_kind)
            size = instance.snapshot_size
            main = instance.snapshot_was_main
            branches = [GuildBranch(b) for b in instance.snapshot_branches or ()]

        def last_day(end: datetime | None) -> date | None:
            return calendar.day_of(end) - timedelta(days=1) if end else None

        return cls(
            instance_id=instance.id,
            quest_id=row.id,
            name=name,
            side=side,
            size=size,
            guilds=guilds_of(branches),
            is_main=main,
            can_return=not done and not main,
            # Always accepted when it is in the logbook, the database does not insist.
            accepted_on=calendar.day_of(instance.accepted_at or instance.shown_from),
            due_date=last_day(instance.due_at),
            is_overdue=not done
            and instance.due_at is not None
            and instance.due_at <= now,
            available_until=last_day(instance.expires_at),
            completed_at=instance.completed_at,
            done_on=calendar.day_of(instance.completed_at)
            if instance.completed_at
            else None,
            undo=undo_for(instance, now, calendar),
        )


class PromotionResponse(BaseModel):
    guild: Guild
    rank: Rank


class CompletedEntry(LogbookEntry):
    promotions: list[PromotionResponse]  # the ranks reached by completing it

    @classmethod
    def with_promotions(cls, entry: LogbookEntry, promotions: list[Promotion]) -> Self:
        return cls(
            **entry.model_dump(),
            promotions=[PromotionResponse(**p._asdict()) for p in promotions],
        )


class LogbookResponse(BaseModel):
    today: date  # the logical day, it does not change at midnight
    open: list[LogbookEntry]
    done_today: list[LogbookEntry]

    @classmethod
    def of(cls, logbook: Logbook, now: datetime, calendar: UserCalendar) -> Self:
        return cls(
            today=calendar.day_of(now),
            open=[LogbookEntry.of(e, now, calendar) for e in logbook.open],
            done_today=[LogbookEntry.of(e, now, calendar) for e in logbook.done_today],
        )


class ReturnResponse(BaseModel):
    returned_to: ReturnedTo


class LoggableDaysResponse(BaseModel):
    days: list[date]  # today comes first


class _LogRequest(BaseModel):
    done_on: date | None = None  # today if missing


class LogExistingQuest(_LogRequest):
    type: Literal["existing"]
    quest_id: UUID


class LogNewQuest(_LogRequest):
    type: Literal["new"]
    quest: NewQuest


LogAfterwardsRequest = Annotated[
    LogExistingQuest | LogNewQuest, Field(discriminator="type")
]
