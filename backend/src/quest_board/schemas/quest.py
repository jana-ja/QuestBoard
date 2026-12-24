from datetime import date
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from quest_board.domain.appearance import is_main
from quest_board.domain.quests import (
    Binding,
    NotBinding,
    Once,
    QuestDetails,
    Recurrence,
    Side,
    Size,
    Work,
)
from quest_board.services.quests import QuestState


class CreateQuestRequest(QuestDetails):
    """With only a name it is a one-time, medium-sized side quest for work."""

    side: Side = Work()
    recurrence: Recurrence = Once()
    binding: Binding = NotBinding()
    size: Size = Size.M


class QuestResponse(BaseModel):
    id: UUID
    name: str
    is_main: bool
    can_accept: bool
    side: Side
    recurrence: Recurrence
    binding: Binding
    size: Size
    visible_from: date | None
    due_date: date | None

    @classmethod
    def of(cls, state: QuestState, today: date) -> Self:
        quest = state.quest
        return cls(
            id=quest.id,
            name=quest.name,
            is_main=is_main(quest, today),
            can_accept=state.can_accept,
            side=quest.side,
            recurrence=quest.recurrence,
            binding=quest.binding,
            size=quest.size,
            visible_from=quest.visible_from,
            due_date=quest.due_date,
        )
