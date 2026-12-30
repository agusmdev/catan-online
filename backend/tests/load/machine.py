"""How much processor and memory each part uses, from /proc and the control groups."""

from __future__ import annotations

import json
import os
import threading
import time
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Any

import psycopg

if TYPE_CHECKING:
    from collections.abc import Callable

_TICKS = os.sysconf("SC_CLK_TCK")
_PAGE = os.sysconf("SC_PAGE_SIZE")
_EVERY_S = 1.0
_WORK = json.dumps([{"a": n, "b": [str(n), n / 7]} for n in range(2000)])
_DATABASE_EVERY = 5
# The programs of rootless Docker that carry every byte between here and a container.
_NETWORK = ("rootlesskit", "docker-proxy", "slirp4netns")
_CONNECTIONS = """
SELECT count(*), count(*) FILTER (WHERE state <> 'idle'),
       count(*) FILTER (WHERE wait_event_type = 'Lock'),
       pg_database_size(current_database()),
       (SELECT count(*) FROM games WHERE status = 'running' AND deadline IS NOT NULL),
       (SELECT count(*) FROM games WHERE deadline < now() - interval '3 seconds')
FROM pg_stat_activity
WHERE backend_type = 'client backend' AND application_name <> 'load-test'
"""


def children_of(pid: int) -> list[int]:
    """In the order of their start. Linux lists them by the thread that started them."""
    lists = Path(f"/proc/{pid}/task").glob("*/children")
    return sorted(int(child) for list_ in lists for child in list_.read_text().split())


def _process(pid: int) -> tuple[float, int]:
    """Processor seconds so far, and bytes of memory now."""
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / _TICKS, int(fields[21]) * _PAGE


def _group(pid: int) -> tuple[float, int]:
    """The same for the whole container of this process."""
    path = Path(f"/proc/{pid}/cgroup").read_text().strip().split("::")[1]
    group = Path("/sys/fs/cgroup") / path.lstrip("/")
    usage = (group / "cpu.stat").read_text().split()
    memory = dict(
        line.split() for line in (group / "memory.stat").read_text().splitlines()
    )
    # Without the file cache, which Linux takes back when it needs it.
    used = int(memory["anon"]) + int(memory["shmem"])
    return int(usage[usage.index("usage_usec") + 1]) / 1e6, used


def _speed() -> float:
    """Milliseconds of processor time for a fixed piece of work. If it changes, the
    machine itself got slower: a full one is, and so is one whose host is busy."""
    began = time.thread_time()
    json.loads(_WORK)
    return (time.thread_time() - began) * 1000


def _killed(pid: int) -> int:
    """How many processes of this container Linux ended for lack of memory."""
    path = Path(f"/proc/{pid}/cgroup").read_text().strip().split("::")[1]
    events = Path("/sys/fs/cgroup") / path.lstrip("/") / "memory.events"
    return int(
        dict(line.split() for line in events.read_text().splitlines())["oom_kill"]
    )


def _network() -> list[int]:
    found = []
    for folder in Path("/proc").glob("[0-9]*"):
        with suppress(OSError):
            name = (folder / "comm").read_text().strip()
            # The child of rootlesskit is called "exe".
            if (
                name in _NETWORK
                or b"--port-driver" in (folder / "cmdline").read_bytes()
            ):
                found.append(int(folder.name))
    return found


def _machine() -> tuple[float, float]:
    """Processor seconds of everything here, and those that the host took away."""
    values = [int(v) for v in Path("/proc/stat").read_text().split("\n")[0].split()[1:]]
    user, nice, system, _idle, _iowait, irq, softirq, steal = values[:8]
    return (user + nice + system + irq + softirq) / _TICKS, steal / _TICKS


class Watch:
    """Writes one line each second to ``machine.jsonl``: the time, the cores that each part
    used since the last line, and its memory."""

    def __init__(
        self,
        file: Path,
        db_url: str,
        containers: Callable[[], dict[str, int]],
        servers: Callable[[], list[int]],
        makers: dict[str, int],
    ) -> None:
        self._file = file
        self._db_url = db_url
        self._find_containers = containers
        self._find_servers = servers
        self._makers = makers
        self._found: tuple[dict[str, int], dict[str, int], list[int]] = ({}, {}, [])
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self.look_for_them()
        self._thread.start()

    def look_for_them(self) -> None:
        """Again after something ended: the new ones have other numbers."""
        containers = self._find_containers()
        servers = {
            f"server {number}": pid
            for number, pid in enumerate(self._find_servers(), 1)
        }
        self._found = (containers, servers, _network())

    def stop(self) -> None:
        self._stop.set()
        self._thread.join()

    def _look(self) -> dict[Any, tuple[float, int]]:
        containers, servers, network = self._found
        seen: dict[Any, tuple[float, int]] = {}
        for name, pid in containers.items():
            with suppress(OSError, ValueError, IndexError):
                seen[name, pid] = _group(pid)
        for name, pid in [*servers.items(), *self._makers.items()]:
            with suppress(OSError):
                seen[name, pid] = _process(pid)
        for pid in network:
            with suppress(OSError):
                seen["docker's network", pid] = _process(pid)
        return seen

    def _run(self) -> None:
        database: psycopg.Connection | None = None
        then, before, machine = time.monotonic(), self._look(), _machine()
        rounds = 0
        with self._file.open("a", buffering=1) as file:
            while not self._stop.wait(_EVERY_S):
                now, seen, total = time.monotonic(), self._look(), _machine()
                cores: dict[str, float] = {}
                memory: dict[str, int] = {}
                for key, (cpu, used) in seen.items():
                    if key in before:
                        name, spent = key[0], (cpu - before[key][0]) / (now - then)
                        cores[name] = cores.get(name, 0) + spent
                    memory[key[0]] = memory.get(key[0], 0) + used
                line: dict[str, Any] = {
                    "at": now,
                    "cores": {name: round(value, 3) for name, value in cores.items()},
                    "memory": memory,
                    "machine": round((total[0] - machine[0]) / (now - then), 3),
                    "work_ms": round(_speed(), 3),
                    "stolen": round((total[1] - machine[1]) / (now - then), 3),
                }
                killed = {}
                for name, pid in self._found[0].items():
                    with suppress(OSError, ValueError, IndexError):
                        killed[name] = _killed(pid)
                line["killed"] = killed
                if rounds % _DATABASE_EVERY == 0:
                    try:
                        database = database or psycopg.connect(
                            self._db_url,
                            autocommit=True,
                            application_name="load-test",
                            connect_timeout=3,
                        )
                        row = database.execute(_CONNECTIONS).fetchone()
                        line["database"] = row
                    except psycopg.Error:
                        database = None
                file.write(json.dumps(line) + "\n")
                rounds += 1
                then, before, machine = now, seen, total
        if database is not None:
            database.close()
