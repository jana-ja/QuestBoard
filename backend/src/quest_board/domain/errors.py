"""Errors that a user can cause. The text is a code, the frontend translates it."""

from pydantic import ValidationError


class RuleError(Exception):
    """The action is not allowed in the current state."""


class InvalidQuestError(Exception):
    """An edited quest breaks a rule. Holds the error details from Pydantic."""

    def __init__(self, error: ValidationError) -> None:
        super().__init__(str(error))
        self.details = error.errors(include_url=False)


class NotFoundError(Exception):
    """It does not exist, or it belongs to somebody else: from outside no difference."""
