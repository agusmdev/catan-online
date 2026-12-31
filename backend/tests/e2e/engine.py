"""The real rules engine, called straight from the tests.

The browser runs the same engine on its own view to know its legal moves, and the
tests do that here. They also replay a stored game with it, to know what each viewer
should have received. Nothing here is app code: this is the compiled library.
"""

from __future__ import annotations

import ctypes
import functools
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from tests.e2e.stack import BACKEND_DIR

_ROOM = 64 * 1024
RULES_VERSION = 1

Json = Any


@functools.cache
def _library() -> ctypes.CDLL:
    built = subprocess.run(
        [sys.executable, "-m", "app.engine"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        check=True,
    )
    path = Path(built.stdout.strip()) / str(RULES_VERSION) / "libengine.so"
    library = ctypes.CDLL(str(path))
    for name in (
        "engine_new",
        "engine_apply",
        "engine_view",
        "engine_legal",
        "engine_bot",
    ):
        function = getattr(library, name)
        function.restype = ctypes.c_uint64
        function.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.c_char_p,
            ctypes.c_size_t,
        ]
    return library


def call(name: str, data: Json) -> Json:
    """Call one export and return its answer, which must be ``ok``."""
    library = _library()
    text = json.dumps(data, separators=(",", ":")).encode()
    buffer = ctypes.create_string_buffer(_ROOM)
    size = getattr(library, name)(text, len(text), buffer, _ROOM)
    assert library.blood_last_trap_code() == 0, f"trap in {name}"
    assert size <= _ROOM
    answer = json.loads(ctypes.string_at(buffer, size))
    assert answer["type"] == "ok", answer
    return answer


def new_game(config: Json, entropy: bytes, expansion: Json = None) -> Json:
    data = {"config": config, "entropy": entropy.hex()}
    if expansion is not None:
        data["expansion"] = expansion
    return call("engine_new", data)["state"]


def apply(state: Json, seat: int, move: Json, entropy: bytes) -> Json:
    """Return ``{"state": ..., "deliveries": [...]}``."""
    return call(
        "engine_apply",
        {"state": state, "seat": seat, "move": move, "entropy": entropy.hex()},
    )


def view(state: Json, seat: int | None) -> Json:
    viewer = {"type": "spectator"} if seat is None else {"type": "seat", "seat": seat}
    return call("engine_view", {"state": state, "viewer": viewer})["view"]


def legal(seat_view: Json) -> Json:
    return call("engine_legal", {"view": seat_view})["legal"]


def bot(seat_view: Json, entropy: bytes) -> Json:
    """Return a good move for this seat, or None if it has nothing to do."""
    call_input = {"view": seat_view, "level": "hard", "entropy": entropy.hex()}
    return call("engine_bot", call_input)["move"]
