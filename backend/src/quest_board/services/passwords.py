"""Hashing passwords with Argon2: slow and hungry for memory on purpose, so that
guessing is expensive even for somebody who has the database."""

from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from argon2.profiles import RFC_9106_LOW_MEMORY

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 1000

_hasher = PasswordHasher.from_parameters(RFC_9106_LOW_MEMORY)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        # JSON can contain broken characters, then no password matches.
        return _hasher.verify(password_hash, password.encode(errors="surrogatepass"))
    except VerifyMismatchError:
        return False


@cache
def dummy_hash() -> str:
    """Checked when there is no real hash, so that the answer takes just as long."""
    return hash_password("nobody has this password")
