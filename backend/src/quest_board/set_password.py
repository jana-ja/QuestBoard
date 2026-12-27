"""Set a new password for a user. This signs the user out on all devices.

Usage: python -m quest_board.set_password <username>
"""

import argparse
import sys
import warnings
from getpass import GetPassWarning, getpass

from sqlalchemy import NullPool, create_engine, delete, select
from sqlalchemy.orm import Session

from quest_board.config import ApiDatabaseSettings
from quest_board.db.models import LoginSessionRow, UserRow
from quest_board.services.passwords import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    hash_password,
)


def ask_password() -> str:
    """Asks twice, without showing the input. Never an argument: that would end up in
    the shell history and in the list of processes."""
    with warnings.catch_warnings():
        # Without a terminal getpass would only warn and then show what is typed.
        warnings.simplefilter("error", GetPassWarning)
        try:
            password = getpass("New password: ")
            if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
                sys.exit(
                    f"Error: the password needs {MIN_PASSWORD_LENGTH} to "
                    f"{MAX_PASSWORD_LENGTH} characters"
                )
            if getpass("Repeat: ") != password:
                sys.exit("Error: the passwords are not the same")
        except GetPassWarning:
            sys.exit("Error: cannot hide the input, run this in a terminal")
    return password


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m quest_board.set_password")
    parser.add_argument("username")
    username = parser.parse_args().username.strip()
    database = ApiDatabaseSettings()  # pyright: ignore[reportCallIssue]
    engine = create_engine(database.url, poolclass=NullPool)

    find = select(UserRow).where(UserRow.username == username)
    with Session(engine) as session:
        if session.scalar(find) is None:
            sys.exit(f"Error: there is no user {username}")
    password_hash = hash_password(ask_password())

    with Session(engine) as session:
        # The lock comes first, see login() in services/auth.py.
        user = session.scalars(find.with_for_update()).one()
        user.password_hash = password_hash
        session.execute(
            delete(LoginSessionRow).where(LoginSessionRow.user_id == user.id)
        )
        session.commit()
    print(f"New password for {username}, signed out on all devices")


if __name__ == "__main__":
    main()
