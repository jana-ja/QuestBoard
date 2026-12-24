"""Create the user of this Quest Board.

Usage: python -m quest_board.create_user <username> [--time-zone Europe/Berlin]
       [--day-start 04:00]
"""

import argparse
import sys
from datetime import time
from zoneinfo import available_timezones

from sqlalchemy import NullPool, create_engine, select
from sqlalchemy.orm import Session

from quest_board.config import ApiDatabaseSettings
from quest_board.db.models import UserRow


class UserExistsError(Exception):
    pass


def create_user(
    database: ApiDatabaseSettings, username: str, time_zone: str, day_start: time
) -> None:
    with Session(create_engine(database.url, poolclass=NullPool)) as session:
        # Without a login the API could not tell two users apart, see
        # api/dependencies.py. This check goes away with the login (M3).
        if session.scalar(select(UserRow.id).limit(1)):
            raise UserExistsError
        session.add(
            UserRow(username=username, time_zone=time_zone, day_start=day_start)
        )
        session.commit()


def _username(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError("must not be empty")
    return value.strip()


def _time_zone(value: str) -> str:
    if value not in available_timezones():
        raise argparse.ArgumentTypeError(f"unknown time zone {value!r}")
    return value


def _day_start(value: str) -> time:
    try:
        hour, minute = value.split(":")
        return time(int(hour), int(minute))
    except ValueError:
        raise argparse.ArgumentTypeError("must look like 04:00") from None


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m quest_board.create_user")
    parser.add_argument("username", type=_username)
    parser.add_argument("--time-zone", type=_time_zone, default="Europe/Berlin")
    parser.add_argument("--day-start", type=_day_start, default="04:00")
    args = parser.parse_args()
    try:
        create_user(
            ApiDatabaseSettings(),  # pyright: ignore[reportCallIssue]
            args.username,
            args.time_zone,
            args.day_start,
        )
    except UserExistsError:
        sys.exit("Error: there is already a user, and until the login only one works")
    print(f"Created user {args.username}")


if __name__ == "__main__":
    main()
