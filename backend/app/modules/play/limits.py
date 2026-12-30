"""How much one socket may send (WS-LIMIT-1)."""

import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

MAX_MESSAGE_BYTES = 4096
_REFUSALS_PER_MINUTE = 50
_REACTION_EVERY_S = 3.0


@dataclass(frozen=True)
class AddressCount:
    """The sockets of one client address: all of them, and those still at the door."""

    open: int = 0
    unsigned: int = 0


class AddressLimit:
    """How many sockets one address may have, and how many without a good ``hello``.

    ``elsewhere`` counts those of the other server processes. They are known a moment
    late, so a sudden crowd can take the places of each process once.
    """

    def __init__(
        self,
        open_ones: int,
        unsigned: int,
        elsewhere: Callable[[str], AddressCount],
    ) -> None:
        self._most = AddressCount(open_ones, unsigned)
        self._elsewhere = elsewhere
        self._counts: dict[str, AddressCount] = {}

    def counts(self) -> dict[str, AddressCount]:
        return dict(self._counts)

    def enter(self, address: str) -> bool:
        """Take a place at the door, to give back with ``pass_door`` and ``leave``. False: none."""
        here = self._counts.get(address, AddressCount())
        there = self._elsewhere(address)
        if (
            here.open + there.open >= self._most.open
            or here.unsigned + there.unsigned >= self._most.unsigned
        ):
            return False
        self._counts[address] = AddressCount(here.open + 1, here.unsigned + 1)
        return True

    def pass_door(self, address: str) -> None:
        """The socket signed in, or is about to end."""
        here = self._counts[address]
        self._counts[address] = AddressCount(here.open, here.unsigned - 1)

    def leave(self, address: str) -> None:
        """The socket ended, after ``pass_door``."""
        here = self._counts.pop(address)
        if here.open > 1:
            self._counts[address] = AddressCount(here.open - 1, here.unsigned)


class MessageLimit:
    """A burst, then a steady rate. Too many refused messages close the socket."""

    def __init__(self, per_second: float, burst: int) -> None:
        self._per_second = per_second
        self._burst = burst
        self._left = float(burst)
        self._counted_at = time.monotonic()
        self._reacted_at = -_REACTION_EVERY_S
        self._refused_at: deque[float] = deque(maxlen=_REFUSALS_PER_MINUTE)

    def admits(self) -> bool:
        """Count one message, and tell whether to handle it."""
        now = time.monotonic()
        refill = (now - self._counted_at) * self._per_second
        self._left = min(self._burst, self._left + refill)
        self._counted_at = now
        if self._left < 1:
            return False
        self._left -= 1
        return True

    def admits_reaction(self) -> bool:
        now = time.monotonic()
        if now - self._reacted_at < _REACTION_EVERY_S:
            return False
        self._reacted_at = now
        return True

    def refuse(self) -> bool:
        """Count one refused message, and tell whether they are too many."""
        now = time.monotonic()
        self._refused_at.append(now)
        return (
            len(self._refused_at) == _REFUSALS_PER_MINUTE
            and now - self._refused_at[0] < 60
        )
