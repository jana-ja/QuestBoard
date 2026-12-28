from datetime import time
from functools import cache
from typing import Annotated, Self
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel

from quest_board.db.models import UserRow
from quest_board.domain.errors import broken_rule

LATEST_DAY_START = time(12, 0)

known_time_zones = cache(available_timezones)


def known_time_zone(value: str) -> str:
    if value not in known_time_zones():
        raise broken_rule("profile.unknown_time_zone", "Not an IANA time zone")
    return value


def valid_day_start(value: time) -> time:
    """Later than noon would mean that it is still yesterday for most of the day."""
    if value.tzinfo or value.second or value.microsecond or value > LATEST_DAY_START:
        raise broken_rule(
            "profile.invalid_day_start", "A time from 00:00 to 12:00, without seconds"
        )
    return value


class ProfileRequest(BaseModel):
    time_zone: Annotated[str, AfterValidator(known_time_zone)]
    day_start: Annotated[time, AfterValidator(valid_day_start)]


class ProfileResponse(BaseModel):
    time_zone: str  # IANA name like "Europe/Berlin"
    day_start: time

    @classmethod
    def of(cls, user: UserRow) -> Self:
        return cls(time_zone=user.time_zone, day_start=user.day_start)
