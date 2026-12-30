"""Time the native build on the contract's example states: bench.py [calls]. Run ./verify.sh first."""

import ctypes
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "contracts/examples/engine"
calls = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
engine = ctypes.CDLL(str(HERE.parent / "dist/libengine.so"))
buffer = ctypes.create_string_buffer(1 << 16)


def scramble(value):
    if isinstance(value, dict):
        return {k: scramble(value[k]) for k in sorted(value, key=lambda k: (len(k), k))}
    return [scramble(v) for v in value] if isinstance(value, list) else value


def bench(label, name, value):
    function = getattr(engine, name)
    function.restype, function.argtypes = ctypes.c_uint64, [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
    data = json.dumps(value, separators=(",", ":")).encode()
    times = []
    for _ in range(calls):
        start = time.perf_counter_ns()
        size = function(data, len(data), buffer, len(buffer))
        times.append(time.perf_counter_ns() - start)
    assert json.loads(buffer.raw[:size])["type"] == "ok", buffer.raw[:size]
    times.sort()
    at = lambda q: times[int(len(times) * q)] / 1000
    print(f"{label:42} {len(data):5} B in {size:5} B out   p50 {at(0.5):6.1f} us   p99 {at(0.99):6.1f} us")


state = json.loads((EXAMPLES / "State/main.json").read_text())
# Nobody near an award, so that the numbers compare with older runs.
state["longest_road"] = state["largest_army"] = None
state["roads"] = [seat if edge % 2 else None for edge, seat in enumerate(state["roads"])]
for player in state["players"]:
    state["deck"] += ["knight"] * player["played"]["knight"]
    player["played"]["knight"] = 0
move = {"state": state, "seat": state["phase"]["turn"]["active"], "move": {"type": "end_turn"}, "entropy": "00" * 8}
bench("engine_apply end_turn", "engine_apply", move)
bench("engine_apply end_turn, keys as in jsonb", "engine_apply", scramble(move))
bench("engine_view", "engine_view", {"state": state, "viewer": {"type": "seat", "seat": 0}})
