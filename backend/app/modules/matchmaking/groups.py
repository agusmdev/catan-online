"""Who plays with whom: people of a similar rating, less strictly the longer they wait.

Everybody accepts a gap that grows with their own waiting time, and a group is only made
if its best and worst player are within the gap of each of its members. So someone who
just came does not get a game that is far too hard because another person waited a bit.

But whoever has a rare rating would wait for ever, while others keep coming and accept
little. So after ``PATIENT_AFTER_SECONDS`` a person's own gap decides for the whole
group: the longest wait chooses first, and gets the closest ratings.

Two people of whom one blocked the other get other company. Only when there is none, and
both have waited long, do they play together: otherwise a block could stop a whole table.
"""

import bisect
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from itertools import combinations
from uuid import UUID

# In rating points: 400 after a minute, 1,000 after 3 minutes and 1,900 after 6. Someone
# further than that from everybody else waits longer.
FIRST_GAP = 100
GAP_PER_SECOND = 5
# Four play if they can. Three do once one of them has waited this long.
THREE_AFTER_SECONDS = 30
# From then on the others accept the gap of the one who waits.
PATIENT_AFTER_SECONDS = 180
# Two people of whom one blocked the other may play together once both waited this long.
BLOCKED_AFTER_SECONDS = 60
# With a block nearby, how many neighbours on each side to choose the others from.
_NEIGHBOURS = 8

Pairs = AbstractSet[frozenset[UUID]]


@dataclass(frozen=True)
class Candidate:
    user_id: UUID
    rating: int
    waited: float  # Seconds.

    @property
    def gap(self) -> float:
        return FIRST_GAP + GAP_PER_SECOND * self.waited


def form_groups(
    candidates: Sequence[Candidate], blocked: Pairs = frozenset()
) -> list[list[Candidate]]:
    """Return the groups that can play now. Nobody is in two of them."""
    waited_long = {c.user_id for c in candidates if c.waited >= BLOCKED_AFTER_SECONDS}
    groups, left = _groups_with(candidates, blocked)
    still_apart = {pair for pair in blocked if not pair <= waited_long}
    if len(still_apart) < len(blocked):
        groups += _groups_with(left, still_apart)[0]
    return groups


def _groups_with(
    candidates: Sequence[Candidate], apart: Pairs
) -> tuple[list[list[Candidate]], list[Candidate]]:
    """Return the groups without any of these pairs, and who is left."""
    patient, left = _groups_of_the_patient(candidates, apart)
    fours, left = _groups_of(4, left, 0, apart)
    threes, left = _groups_of(3, left, THREE_AFTER_SECONDS, apart)
    return patient + fours + threes, left


def _groups_of_the_patient(
    candidates: Sequence[Candidate], apart: Pairs
) -> tuple[list[list[Candidate]], list[Candidate]]:
    """Return the groups around those who waited long, and who is left."""
    groups = []
    waiting = sorted(candidates, key=lambda c: c.rating)
    for person in sorted(candidates, key=lambda c: -c.waited):
        if person.waited < PATIENT_AFTER_SECONDS:
            break
        if person not in waiting:
            continue
        at = waiting.index(person)
        group = _closest(4, waiting, at, apart) or _closest(3, waiting, at, apart)
        if group:
            groups.append(group)
            waiting = [c for c in waiting if c not in group]
    return groups, waiting


def _groups_of(
    size: int, candidates: Sequence[Candidate], longest_wait: float, apart: Pairs
) -> tuple[list[list[Candidate]], list[Candidate]]:
    """Return the groups that every member accepts, and who is left.

    People are added from the longest wait to the shortest. So the last one added has
    the smallest gap, which is the one that counts for any group they are in.
    """
    groups = []
    waiting: list[Candidate] = []  # By rating.
    for person in sorted(candidates, key=lambda c: -c.waited):
        at = bisect.bisect(waiting, person.rating, key=lambda c: c.rating)
        waiting.insert(at, person)
        if group := _closest(size, waiting, at, apart, longest_wait):
            groups.append(group)
            waiting = [c for c in waiting if c not in group]
    return groups, waiting


def _closest(
    size: int,
    waiting: Sequence[Candidate],
    at: int,
    apart: Pairs,
    longest_wait: float = 0,
) -> list[Candidate] | None:
    """Return the group with the person at ``at`` whose ratings are closest, if they
    accept its gap.
    """
    possible = [
        group
        for group in _groups_around(at, waiting, size, apart)
        if group[-1].rating - group[0].rating <= waiting[at].gap
        and max(c.waited for c in group) >= longest_wait
    ]
    return min(possible, key=lambda g: g[-1].rating - g[0].rating, default=None)


def _groups_around(
    at: int, waiting: Sequence[Candidate], size: int, apart: Pairs
) -> list[list[Candidate]]:
    """Return groups with the person at this place, by rating. The best one is a run of
    neighbours, unless somebody has to be left out.
    """
    near = waiting[max(0, at - size + 1) : at + size]
    if not _has_pair(near, apart):
        return [list(near[i : i + size]) for i in range(len(near) - size + 1)]
    person = waiting[at]
    others = [
        c
        for c in waiting[max(0, at - _NEIGHBOURS) : at + _NEIGHBOURS + 1]
        if c is not person and not _has_pair([c, person], apart)
    ]
    return [
        sorted([person, *chosen], key=lambda c: c.rating)
        for chosen in combinations(others, size - 1)
        if not _has_pair(chosen, apart)
    ]


def _has_pair(people: Sequence[Candidate], pairs: Pairs) -> bool:
    return bool(pairs) and any(
        frozenset((one.user_id, other.user_id)) in pairs
        for one, other in combinations(people, 2)
    )
