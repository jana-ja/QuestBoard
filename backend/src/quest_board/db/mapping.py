"""The only place that knows both shapes of a quest: variants in the code, flat columns
in the database."""

from typing import Any, assert_never

from quest_board.db.models import BindingType, QuestRow, RecurrenceType, SideType
from quest_board.domain.quests import (
    Always,
    Cooldown,
    Fixed,
    From,
    Fun,
    FunKind,
    NotBinding,
    Once,
    Quest,
    QuestDetails,
    Side,
    Timespan,
    TimeUnit,
    Work,
)


def write_details(row: QuestRow, details: QuestDetails) -> None:
    """Sets every column, so nothing of a previous variant is left behind."""
    row.name = details.name
    row.size = details.size
    row.visible_from = details.visible_from
    row.due_date = details.due_date
    row.branches = list(details.branches)

    row.fun_kind = None
    match details.side:
        case Work():
            row.side = SideType.WORK
        case Fun(kind=kind):
            row.side = SideType.FUN
            row.fun_kind = kind
        case _ as unreachable:
            assert_never(unreachable)

    cooldown = due_within = every = lifespan = None
    row.anchor = None
    match details.recurrence:
        case Once():
            row.recurrence_type = RecurrenceType.ONCE
        case Cooldown(after=cooldown, due_within=due_within):
            row.recurrence_type = RecurrenceType.COOLDOWN
        case Fixed(every=every, anchor=anchor, lifespan=lifespan):
            row.recurrence_type = RecurrenceType.FIXED
            row.anchor = anchor
        case _ as unreachable:
            assert_never(unreachable)
    row.cooldown_amount, row.cooldown_unit = _split(cooldown)
    row.due_within_amount, row.due_within_unit = _split(due_within)
    row.every_amount, row.every_unit = _split(every)
    row.lifespan_amount, row.lifespan_unit = _split(lifespan)

    row.binding_from = None
    match details.binding:
        case NotBinding():
            row.binding_type = BindingType.NONE
        case Always():
            row.binding_type = BindingType.ALWAYS
        case From(date=day):
            row.binding_type = BindingType.FROM
            row.binding_from = day
        case _ as unreachable:
            assert_never(unreachable)


def read_quest(row: QuestRow) -> Quest:
    # Validated like input from outside: a row that breaks a rule fails loudly here.
    return Quest.model_validate(
        {
            "id": row.id,
            "user_id": row.user_id,
            "is_active": row.is_active,
            "name": row.name,
            "size": row.size,
            "visible_from": row.visible_from,
            "due_date": row.due_date,
            "branches": row.branches,
            "side": read_side(row.side, row.fun_kind),
            "recurrence": _recurrence(row),
            "binding": _binding(row),
        }
    )


def read_side(side: SideType, fun_kind: FunKind | None) -> Side:
    match side:
        case SideType.WORK:
            return Work()
        case SideType.FUN:
            return Fun(kind=fun_kind)


def _recurrence(row: QuestRow) -> dict[str, Any]:
    match row.recurrence_type:
        case RecurrenceType.ONCE:
            return {"type": "once"}
        case RecurrenceType.COOLDOWN:
            return {
                "type": "cooldown",
                "after": _join(row.cooldown_amount, row.cooldown_unit),
                "due_within": _join(row.due_within_amount, row.due_within_unit),
            }
        case RecurrenceType.FIXED:
            return {
                "type": "fixed",
                "every": _join(row.every_amount, row.every_unit),
                "anchor": row.anchor,
                "lifespan": _join(row.lifespan_amount, row.lifespan_unit),
            }


def _binding(row: QuestRow) -> dict[str, Any]:
    match row.binding_type:
        case BindingType.NONE:
            return {"type": "none"}
        case BindingType.ALWAYS:
            return {"type": "always"}
        case BindingType.FROM:
            return {"type": "from", "date": row.binding_from}


def _split(timespan: Timespan | None) -> tuple[int | None, TimeUnit | None]:
    return (timespan.amount, timespan.unit) if timespan else (None, None)


def _join(amount: int | None, unit: TimeUnit | None) -> dict[str, Any] | None:
    return None if amount is None else {"amount": amount, "unit": unit}
