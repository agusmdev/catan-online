"""Which tests each shard of a run in CI gets (``pytest --shard=1/10``).

Every test is in exactly one shard, also a new one that nobody measured. The shards get
the same amount of work, by the seconds in ``durations.json``, and the tests that need
one more server go together, because each start of a server takes seconds of CPU.

``uv run pytest --store-durations`` stores what the tests of that run took: all of them
anew, or some of them (a path, a shard). The file does not have to be exact: only what a
test takes compared with the others counts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    import pytest

DURATIONS = Path(__file__).with_name("durations.json")
# A test under a second is not in the file, and neither is a new one.
SHORT = 1.0
UNKNOWN = 0.4
# Fixtures that start servers and keep them for other tests, and the seconds for it.
SERVERS = {
    "fast_server": 4.0,
    "quick_server": 4.0,
    "strict": 4.0,  # test_account_limits.py
    "measured": 8.0,  # test_metrics.py
    "other": 4.0,  # test_play_processes.py
}


def divide(
    tests: Sequence[tuple[str, Iterable[str]]],
    total: int,
    durations: Mapping[str, float],
) -> list[list[str]]:
    """Divide tests, given as their id and their fixtures, into ``total`` shards.

    The longest go first, each to the shard that would then have the least work. The
    result depends on nothing but the arguments: every shard and every worker finds the
    same one.
    """
    shards: list[list[str]] = [[] for _ in range(total)]
    work = [0.0] * total
    running: list[set[str]] = [set() for _ in range(total)]
    servers = {test: SERVERS.keys() & set(fixtures) for test, fixtures in tests}
    for test in sorted(servers, key=lambda t: (-durations.get(t, UNKNOWN), t)):

        def work_with(shard: int, test: str = test) -> float:
            new = servers[test] - running[shard]
            started = sum(SERVERS[name] for name in new)
            return work[shard] + durations.get(test, UNKNOWN) + started

        shard = min(range(total), key=lambda n: (work_with(n), n))
        work[shard] = work_with(shard)
        running[shard] |= servers[test]
        shards[shard].append(test)
    return shards


def read_durations() -> dict[str, float]:
    return dict(json.loads(DURATIONS.read_text(encoding="utf-8")))


class DurationRecorder:
    """A pytest plugin that adds up what each test takes, and stores it."""

    def __init__(self) -> None:
        self.seconds: dict[str, float] = {}

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        # Without what other tests use too: the start of a server is in SERVERS.
        took = report.duration - getattr(report, "shared_setup", 0)
        self.seconds[report.nodeid] = self.seconds.get(report.nodeid, 0) + took

    def store(self, *, is_full_run: bool) -> None:
        known = {} if is_full_run else read_durations()
        long = {
            test: round(seconds, 1)
            for test, seconds in sorted({**known, **self.seconds}.items())
            if seconds >= SHORT
        }
        DURATIONS.write_text(
            json.dumps(long, indent=0, ensure_ascii=False) + "\n", encoding="utf-8"
        )
