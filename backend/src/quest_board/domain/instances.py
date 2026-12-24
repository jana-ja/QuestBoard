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


# A quest has at most one open instance.
OPEN = (Status.OFFERED, Status.ACCEPTED)
