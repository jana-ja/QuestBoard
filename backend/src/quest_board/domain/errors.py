"""Errors that a user can cause. The text is a code, the frontend translates it.

The codes are listed here so that they end up in openapi.json: the frontend does not
compile while a code has no translation.
"""

from datetime import timedelta
from typing import Literal, LiteralString

from pydantic import ValidationError
from pydantic_core import ErrorDetails, PydanticCustomError

type ErrorCode = Literal[
    "auth.foreign_origin",
    "auth.signed_out",
    "auth.too_many_attempts",
    "auth.wrong_credentials",
    "health.database_unavailable",
    "instance.done_on_another_day",
    "instance.not_accepted",
    "instance.not_done",
    "instance.not_found",
    "instance.not_offered",
    "quest.already_accepted",
    "quest.already_done",
    "quest.already_open",
    "quest.cannot_return_main",
    "quest.deleted",
    "quest.not_available",
    "quest.not_found",
]

# Combinations that a quest must not have.
type QuestRuleCode = Literal[
    "quest.due_date_before_binding",
    "quest.due_date_before_visible",
    "quest.due_date_requires_binding",
    "quest.due_date_requires_once",
    "quest.due_within_requires_always",
    "quest.from_requires_once",
    "quest.from_requires_work",
    "quest.fun_cooldown_not_binding",
    "quest.lifespan_too_long",
]


# What is wrong with a request to log something.
type LogRuleCode = Literal["log.day_out_of_range"]


# What is wrong with the settings in the profile.
type ProfileRuleCode = Literal["profile.invalid_day_start", "profile.unknown_time_zone"]


def broken_rule(
    code: QuestRuleCode | ProfileRuleCode, message: LiteralString
) -> PydanticCustomError:
    """For validators: Pydantic reports it like any other invalid input."""
    return PydanticCustomError(code, message)


class RuleError(Exception):
    """The action is not allowed in the current state."""

    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code)
        self.code: ErrorCode = code


class InvalidInputError(Exception):
    """Input that turns out to be wrong only in the domain, for example because it
    depends on what day it is. The answer looks like the one from Pydantic."""

    def __init__(self, code: LogRuleCode, message: str, field: str) -> None:
        super().__init__(message)
        self.details: list[ErrorDetails] = [
            {"type": code, "loc": (field,), "msg": message, "input": None}
        ]


class InvalidQuestError(Exception):
    """An edited quest breaks a rule. Holds the error details from Pydantic."""

    def __init__(self, error: ValidationError) -> None:
        super().__init__(str(error))
        self.details = error.errors(include_url=False)


class NotFoundError(Exception):
    """It does not exist, or it belongs to somebody else: from outside no difference."""

    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code)
        self.code: ErrorCode = code


class WrongCredentialsError(Exception):
    """Name or password is wrong. Which one stays a secret."""


class TooManyAttemptsError(Exception):
    def __init__(self, retry_after: timedelta) -> None:
        super().__init__(retry_after)
        self.retry_after = retry_after
