"""The statistics of the last finished games, for all server processes of this machine.

When a game ends, its players open the summary at the same moment, through different
processes, and each process played the whole game again. Now the first one counts, and the
others wait for its result.

It is a file for each game in a folder that only the supervisor's processes use
(``SHARED_FOLDER``). Without a supervisor there is one process, and nothing to share.

It only saves work: if the disk is full or the folder is gone, each process counts again.

**Only what is the same for every reader** may go in here: ``Statistics``, which come from
public events and views. Never a replay, which has every hand. Who may ask is decided before,
by ``HistoryRepository.visible_to``, for each request.
"""

import fcntl
import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import BinaryIO

from pydantic import TypeAdapter, ValidationError

from app.modules.history.statistics import Statistics

# About 6 KB each.
_KEPT = 200

_statistics = TypeAdapter(Statistics)


class Entry:
    """What the processes know of one game."""

    def __init__(self, file: BinaryIO | None) -> None:
        self._file = file

    def read(self) -> Statistics | None:
        """None: nobody has counted this game yet."""
        if self._file is None:
            return None
        self._file.seek(0)
        try:
            return _statistics.validate_json(self._file.read())
        except ValidationError:
            return None  # Empty, or its process ended while it wrote.

    def write(self, statistics: Statistics) -> None:
        if self._file is not None:
            with suppress(OSError):
                self._file.seek(0)
                self._file.truncate()
                self._file.write(_statistics.dump_json(statistics))


class SharedStatistics:
    """Use it in a thread: it reads files, and ``turn`` waits for other processes."""

    def __init__(self, folder: str) -> None:
        self._folder = Path(folder) if folder else None

    @contextmanager
    def turn(self, game_id: uuid.UUID) -> Iterator[Entry]:
        """One process at a time for each game. A process that ends lets go of it."""
        file = self._open(game_id)
        if file is None:
            yield Entry(None)
            return
        with file:
            fcntl.flock(file, fcntl.LOCK_EX)
            yield Entry(file)
        with suppress(OSError):
            self._forget_the_oldest()

    def _open(self, game_id: uuid.UUID) -> BinaryIO | None:
        if self._folder is None:
            return None
        flags = os.O_RDWR | os.O_CREAT
        try:
            # Unbuffered, so that `read` sees what another process wrote.
            descriptor = os.open(self._folder / f"{game_id}.json", flags, 0o600)
            return open(descriptor, "r+b", buffering=0)
        except OSError:
            return None

    def find(self, game_id: uuid.UUID) -> Statistics | None:
        """What is there already, without waiting for anybody."""
        if self._folder is None:
            return None
        try:
            with (self._folder / f"{game_id}.json").open("rb") as file:
                return Entry(file).read()
        except OSError:
            return None

    def _forget_the_oldest(self) -> None:
        assert self._folder is not None
        files = []
        for file in self._folder.iterdir():
            try:
                files.append((file.stat().st_mtime, file))
            except FileNotFoundError:
                pass  # Another process was faster.
        for _, file in sorted(files)[:-_KEPT]:
            # Who holds it goes on. At worst, somebody counts that game again.
            file.unlink(missing_ok=True)
