"""Slows down guessing passwords."""

from collections import defaultdict
from datetime import datetime, timedelta
from ipaddress import IPv6Address, ip_address, ip_network


class AttemptLimit:
    """Counts attempts per key within a time window.

    It lives in the memory of the one API process: a restart forgets it, and several
    processes would each count on their own.
    """

    def __init__(self, limit: int, window: timedelta) -> None:
        self._limit = limit
        self._window = window
        self._attempts: defaultdict[str, list[datetime]] = defaultdict(list)

    def retry_after(self, key: str, now: datetime) -> timedelta | None:
        """How long to wait, or None if another attempt is allowed."""
        self._forget_old(now)
        attempts = self._attempts.get(key, [])
        if len(attempts) < self._limit:
            return None
        return attempts[-self._limit] + self._window - now

    def add(self, key: str, now: datetime) -> None:
        self._attempts[key].append(now)

    def take_back(self, key: str, moment: datetime) -> None:
        """The attempt from that moment was not a failure."""
        if moment in self._attempts.get(key, []):
            self._attempts[key].remove(moment)

    def clear(self, key: str) -> None:
        self._attempts.pop(key, None)

    def _forget_old(self, now: datetime) -> None:
        # All keys, or made-up names would fill the memory.
        for key, attempts in list(self._attempts.items()):
            recent = [moment for moment in attempts if moment + self._window > now]
            if recent:
                self._attempts[key] = recent
            else:
                del self._attempts[key]


def network_of(address: str) -> str:
    """What counts as one source. With IPv6 every household has a whole /64 network and
    could use a new address for each attempt."""
    try:
        ip = ip_address(address)
    except ValueError:
        return address
    if isinstance(ip, IPv6Address):
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ip_network((ip, 64), strict=False))
    return str(ip)
