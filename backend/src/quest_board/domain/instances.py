"""One appearance of a quest (concept, sections 2 and 4)."""

from enum import StrEnum


class Status(StrEnum):
    OFFERED = "offered"  # on the board
    ACCEPTED = "accepted"  # in the logbook
    DONE = "done"
    EXPIRED = "expired"
    RETURNED = "returned"


class Origin(StrEnum):
    """How an instance got into the logbook."""

    BOARD = "board"
    AUTO_LOGBOOK = "auto_logbook"
    LOGGED_AFTERWARDS = "logged_afterwards"


class ReturnedTo(StrEnum):
    """Where a quest is after it was returned from the logbook."""

    BOARD = "board"
    POOL = "pool"  # out of sight until it is drawn again


class Undo(StrEnum):
    """How to take back that a quest is done."""

    REOPEN = "reopen"  # it is open in the logbook again
    UNDO_LOGGING = "undo_logging"  # as if it had never been logged


# A quest has at most one open instance.
OPEN = (Status.OFFERED, Status.ACCEPTED)
