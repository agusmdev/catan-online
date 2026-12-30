"""The native library: load it by rules version, call it, notice a trap.

A call is synchronous and safe from any thread, several at once included:

- each call has its own buffer;
- ctypes releases the GIL during a call, and the engine keeps no state between calls;
- the trap record belongs to the thread. A call and the reading of its record are
  one Python function without an ``await``, so nothing can come between them.
"""

import ctypes
import threading
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from loguru import logger

from app.core.config import settings
from app.engine.build import LIBRARY, BuildError, built_library_dir, damage

EXPORTS = ("engine_new", "engine_apply", "engine_view", "engine_legal", "engine_bot")
# Answers are 4 to 8 KB. A longer one costs a second call.
_ROOM = 16 * 1024
# No answer is near this. A length above it is a fault, not a reason to allocate.
_MAX_ANSWER = 1024 * 1024


@dataclass(frozen=True)
class Trap:
    code: int
    message: str


@dataclass(frozen=True)
class WrongLength:
    length: int


class UnknownVersionError(Exception):
    """No library for this rules version."""


class DamagedLibraryError(Exception):
    """The file is there, but it is not what the build wrote."""


class Library:
    """One loaded ``libengine.so``."""

    def __init__(self, path: Path) -> None:
        """Raise OSError or AttributeError when the file is not an engine.

        A damaged one can stop the process instead: ``load`` checks it first.
        """
        library = ctypes.CDLL(str(path))  # its names stay private to this handle
        self._exports = {name: getattr(library, name) for name in EXPORTS}
        for function in self._exports.values():
            function.restype = ctypes.c_uint64
            function.argtypes = [
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
            ]
        self._trap_code = library.blood_last_trap_code
        self._trap_code.restype = ctypes.c_int32
        self._trap_message = library.blood_last_trap_msg
        self._trap_message.restype = ctypes.c_char_p

    def call(
        self, export: str, data: bytes, room: int = _ROOM
    ) -> bytes | Trap | WrongLength:
        function = self._exports[export]
        # The second round has the exact length: the engine is pure, so it repeats it.
        for _ in range(2):
            buffer = ctypes.create_string_buffer(room)
            length = function(data, len(data), buffer, room)
            code = self._trap_code()
            if code != 0:
                traps.add()
                message = self._trap_message() or b""
                return Trap(code, message.decode(errors="replace"))
            if length <= room:
                return ctypes.string_at(buffer, length)
            if length > _MAX_ANSWER:
                break
            room = length
        return WrongLength(length)


class TrapCounter:
    """Traps in this process, of every version. Each one may have leaked memory."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.count = 0

    def add(self) -> None:
        with self._lock:
            self.count += 1


traps = TrapCounter()
_loaded: dict[int, Library] = {}
_loading = threading.Lock()


@cache
def library_dir() -> Path | None:
    """``<this>/<rules version>/libengine.so``. None if a needed build failed."""
    if settings.ENGINE_LIBRARY_DIR:
        return Path(settings.ENGINE_LIBRARY_DIR)
    try:
        return built_library_dir()
    except (BuildError, OSError) as exc:
        logger.error("The rules engine could not be built: {}", exc)
        return None


def load(rules_version: int) -> Library:
    """Return the library of a version. Loaded once, never unloaded."""
    if (library := _loaded.get(rules_version)) is not None:
        return library
    with _loading:
        if rules_version not in _loaded:
            folder = library_dir()
            path = folder / f"{rules_version:d}" / LIBRARY if folder else None
            if path is None or not path.is_file():
                raise UnknownVersionError(f"no library at {path}")
            if (problem := damage(path.parent)) is not None:
                raise DamagedLibraryError(problem)
            _loaded[rules_version] = Library(path)
        return _loaded[rules_version]
