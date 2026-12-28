"""What a change to a quest means for its schedule (concept, section 6)."""

from datetime import date, timedelta

from pydantic import ValidationError

from quest_board.domain.calendar import Occurrence, add, latest_occurrence
from quest_board.domain.errors import InvalidQuestError
from quest_board.domain.quests import Fixed, PlannedQuest, QuestChanges, QuestDetails


def apply_changes(quest: QuestDetails, changes: QuestChanges) -> QuestDetails:
    """The rules apply to the result, not to the changes alone."""
    current = {name: getattr(quest, name) for name in QuestDetails.model_fields}
    try:
        return PlannedQuest.model_validate(current | changes)
    except ValidationError as error:
        raise InvalidQuestError(error) from error


def move_anchor(
    old: QuestDetails, new: QuestDetails, last_shown: date | None
) -> QuestDetails:
    """With a new interval, the schedule counts from the last appearance.

    An anchor that the user has changed as well wins, and so does one that is still
    ahead.
    """
    match old.recurrence, new.recurrence:
        case Fixed() as before, Fixed() as after if (
            before.every != after.every
            and before.anchor == after.anchor
            and last_shown is not None
            and last_shown > after.anchor
        ):
            recurrence = after.model_copy(update={"anchor": last_shown})
            return new.model_copy(update={"recurrence": recurrence})
        case _:
            return new


def new_end(
    old: QuestDetails, new: QuestDetails, first_day: date, today: date
) -> date | None:
    """The day on which an occurrence is gone now, None if that has not changed.

    Never before tomorrow: today the quest can still be completed.
    """
    match old.recurrence, new.recurrence:
        case Fixed() as before, Fixed() as after if (before.every, before.lifespan) != (
            after.every,
            after.lifespan,
        ):
            end = add(first_day, after.lifespan or after.every)
            return max(end, today + timedelta(days=1))
        case _:
            return None


def has_new_start(old: QuestDetails, new: QuestDetails) -> bool:
    """Whether the user has set a new first day, also by choosing a fixed schedule."""
    match old.recurrence, new.recurrence:
        case Fixed() as before, Fixed() as after:
            return before.anchor != after.anchor
        case _, Fixed():
            return True
        case _:
            return False


def occurrence_after_new_start(
    fixed: Fixed, first_day: date, end: date | None, today: date
) -> Occurrence:
    """What an instance turns into that appeared under the schedule before.

    It takes the place of the occurrence that has started last. If the first one is
    still to come, it stays what it was, but makes way for it.
    """
    latest = latest_occurrence(fixed, today)
    if latest is None:
        return Occurrence(first_day, min(end, fixed.anchor) if end else fixed.anchor)
    # Never over before tomorrow: today the quest can still be completed.
    return latest._replace(end=max(latest.end, today + timedelta(days=1)))


def is_postponed(old: QuestDetails, new: QuestDetails, today: date) -> bool:
    """Whether the quest was moved to a later day and has to disappear until then."""
    return (
        new.visible_from is not None
        and new.visible_from != old.visible_from
        and new.visible_from > today
    )
