"""Errors that a user can cause. The text is a code, the frontend translates it."""


class RuleError(Exception):
    """The action is not allowed in the current state."""


class NotFoundError(Exception):
    """It does not exist, or it belongs to somebody else: from outside no difference."""
