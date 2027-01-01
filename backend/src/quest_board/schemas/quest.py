from datetime import date
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from quest_board.domain.appearance import BlockReason, is_main
from quest_board.domain.guilds import Guild, GuildBranch, guilds_of
from quest_board.domain.quests import (
    Binding,
    NotBinding,
    Once,
    PlannedQuest,
    Recurrence,
    Side,
    Size,
    Work,
)
from quest_board.services.quests import QuestState


class NewQuest(PlannedQuest):
    """With only a name it is a one-time, medium-sized side quest for work."""

    side: Side = Work()
    recurrence: Recurrence = Once()
    binding: Binding = NotBinding()
    size: Size = Size.M


class CreateQuestRequest(NewQuest):
    accept: bool = False  # put it into the logbook right away


class BlockResponse(BaseModel):
    """Why a quest cannot be accepted now, and the first day on which that is over."""

    reason: BlockReason
    until: date | None


class QuestResponse(BaseModel):
    id: UUID
    name: str
    is_main: bool
    can_accept: bool
    blocked: BlockResponse | None
    side: Side
    recurrence: Recurrence
    binding: Binding
    size: Size
    visible_from: date | None
    due_date: date | None
    branches: list[GuildBranch]
    guilds: list[Guild]  # follow from the branches

    @classmethod
    def of(cls, state: QuestState, today: date) -> Self:
        quest, blocked = state
        return cls(
            id=quest.id,
            name=quest.name,
            is_main=is_main(quest, today),
            can_accept=blocked is None,
            blocked=BlockResponse(reason=blocked.reason, until=blocked.until)
            if blocked
            else None,
            side=quest.side,
            recurrence=quest.recurrence,
            binding=quest.binding,
            size=quest.size,
            visible_from=quest.visible_from,
            due_date=quest.due_date,
            branches=list(quest.branches),
            guilds=guilds_of(quest.branches),
        )
