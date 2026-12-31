"""Prove what no HTTP test can reach yet: threads, traps, memory, equal bytes.

In ``backend/``: ``uv run python -m app.engine.prove [calls]`` (default 100000, about
a minute). It needs the whole checkout. Not part of the test suite.
"""

import copy
import json
import random
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import Secret

from app.core.metrics.meters import registry
from app.engine import client, library
from app.engine.build import ENGINE_SOURCE, compile_library, copy_sources
from app.engine.contract import SeatViewer

THREADS = 4
EXAMPLES = ENGINE_SOURCE.parent / "contracts/examples/engine"
OUTPUT_OF = {
    "engine_new": "New",
    "engine_apply": "Apply",
    "engine_view": "View",
    "engine_legal": "Legal",
}


def compact(value: Any) -> bytes:
    return json.dumps(value, separators=(",", ":")).encode()


def example(name: str) -> Any:
    return json.loads((EXAMPLES / name).read_text())


def examples(kind: str) -> dict[str, Any]:
    return {
        path.stem: json.loads(path.read_text())
        for path in sorted((EXAMPLES / kind).glob("*.json"))
    }


def memory_kb() -> int:
    return int(Path("/proc/self/statm").read_text().split()[1]) * 4


def say(text: str) -> None:
    sys.stdout.write(text + "\n")


def equal_bytes() -> None:
    """Give the contract's inputs, expect the contract's outputs, byte for byte."""
    engine = library.load(1)
    known = [
        ("engine_view", {"state": example(f"State/{name.split('.')[0]}.json"),
         "viewer": {k: view[k] for k in ("type", "seat") if k in view}},
         {"type": "ok", "view": view})
        for name, view in examples("View").items()
    ]  # fmt: skip
    for export, kind in OUTPUT_OF.items():
        outputs = examples(f"{kind}Output")
        for name, value in examples(f"{kind}Input").items():
            if name in outputs:
                known.append((export, value, outputs[name]))
    for export, value, want in known:
        answer = engine.call(export, compact(value))
        assert isinstance(answer, bytes)
        assert answer == compact(want), (export, answer[:200])
        # Through the types and back, and with a buffer that must grow.
        typed = client._OUTPUTS[export].validate_json(answer)
        assert compact(typed) == answer
        assert engine.call(export, compact(value), room=7) == answer
    say(f"equal bytes: {len(known)} answers")


def calls() -> list[tuple[str, Callable[[], Any]]]:
    """Return calls of every kind: good, refused by the rules, and broken."""
    states = {name: Secret(state) for name, state in examples("State").items()}
    moves = list(examples("Move").values())
    entropy = Secret(bytes(8))
    config = example("Config/variable_3_players.json")
    seed = Secret(bytes(range(192)))
    made: list[tuple[str, Callable[[], Any]]] = [
        ("new", lambda: client.first_state(1, config, None, seed)),
    ]
    for state in states.values():
        made += [
            ("view", lambda s=state: client.view(1, s, {"type": "seat", "seat": 1})),
            ("view", lambda s=state: client.view(1, s, {"type": "spectator"})),
        ]
        for move in moves:
            made.append(
                (
                    "apply",
                    lambda s=state, m=move: client.apply_move(1, s, 0, m, entropy),
                )
            )
        broken = copy.deepcopy(state.get_secret_value())
        del broken["players"]
        made += [
            (
                "broken",
                lambda s=Secret(broken): client.view(1, s, {"type": "spectator"}),
            ),
            ("broken", lambda s=state: client.apply_move(9, s, 0, moves[0], entropy)),
            ("broken", lambda s=state: client.view(1, s, {"type": "seat", "seat": 9})),
        ]
    for seen in examples("View").values():
        if seen["type"] == "seat":
            made.append(("legal", lambda v=seen: client.legal_moves(1, v)))
    return made


def plain(result: Any) -> str:
    """Show a result with its state, which its repr hides."""
    state = getattr(result, "state", None)
    return repr((result, state.get_secret_value() if state else None))


def hammer(total: int) -> None:
    """Many threads, each answer compared with the one a single thread got."""
    made = [(kind, call, plain(call())) for kind, call in calls()]
    times: dict[str, list[int]] = {kind: [] for kind, _, _ in made}
    results: Counter[str] = Counter()
    lock = threading.Lock()

    def work(seed: int, count: int) -> None:
        rng = random.Random(seed)
        mine: dict[str, list[int]] = {kind: [] for kind in times}
        seen: Counter[str] = Counter()
        for _ in range(count):
            kind, call, want = rng.choice(made)
            start = time.perf_counter_ns()
            result = call()
            mine[kind].append(time.perf_counter_ns() - start)
            seen[type(result).__name__ if type(result) is not dict else "ok"] += 1
            assert plain(result) == want
        with lock:
            results.update(seen)
            for kind, values in mine.items():
                times[kind] += values

    def round_of(count: int) -> None:
        with ThreadPoolExecutor(THREADS) as pool:
            for job in [pool.submit(work, i, count // THREADS) for i in range(THREADS)]:
                job.result()

    round_of(total // 10)  # warm up
    before = memory_kb()
    for values in times.values():
        values.clear()
    results.clear()
    start = time.perf_counter()
    round_of(total)
    seconds = time.perf_counter() - start
    # The recorded times are Python's own memory: 32 bytes each, in a list of 8.
    grown = memory_kb() - before
    say(f"{total} calls, {THREADS} threads, {seconds:.0f} s, {dict(results)}")
    say(f"memory grew {grown} KB, of which about {total * 40 // 1024} KB are timings")
    assert library.traps.count == 0

    alone: dict[str, list[int]] = {kind: [] for kind in times}
    for _ in range(max(1, 5000 // len(made))):
        for kind, call, _want in made:
            begin = time.perf_counter_ns()
            call()
            alone[kind].append(time.perf_counter_ns() - begin)
    for kind in times:
        row = [f"{kind:7}"]
        for label, values in (("alone", alone[kind]), ("threads", times[kind])):
            values.sort()
            p50, p99 = (values[int(len(values) * q)] / 1000 for q in (0.5, 0.99))
            row.append(f"{label} p50 {p50:6.0f} us p99 {p99:6.0f} us")
        say("  ".join(row))


def trap(count: int) -> None:
    """Use a build that traps for spectators, while other threads view as a seat."""
    with tempfile.TemporaryDirectory(prefix="engine-trap-") as folder:
        copy_sources(Path(folder))
        source = Path(folder, "engine.blood")
        text = source.read_text()
        line = "let call = ViewInput.read(mut r)?"
        assert text.count(line) == 1
        source.write_text(
            text.replace(line, f"{line}\n        assert(call.viewer is .Seat(_))")
        )
        library._loaded[1] = library.Library(compile_library(Path(folder)))
    state = Secret(example("State/main.json"))
    seat = SeatViewer(type="seat", seat=0)
    want = client.view(1, state, seat)
    assert not isinstance(want, client.EngineFault), want
    assert client.check_health().status == "ok"

    def work(traps: bool) -> None:
        for _ in range(count // 2):
            if traps:
                fault = client.view(1, state, {"type": "spectator"})
                assert isinstance(fault, client.EngineFault), fault
                assert fault.kind == "trap"
            assert client.view(1, state, seat) == want

    before = memory_kb()
    with ThreadPoolExecutor(THREADS) as pool:
        for job in [pool.submit(work, i % 2 == 0) for i in range(THREADS)]:
            job.result()
    leaked = (memory_kb() - before) / count
    health = client.check_health()
    say(
        f"{library.traps.count} traps, none seen by another call, {leaked:.2f} KB of memory lost by each"
    )
    say(f"after them: {health}")
    assert library.traps.count == count
    counted = registry.get_sample_value("comarca_engine_faults_total", {"kind": "trap"})
    assert counted == count
    assert health.status == "degraded"


if __name__ == "__main__":
    logger.remove()  # a line per fault, and here they are wanted
    alerts: Counter[str] = Counter()
    logger.add(lambda line: alerts.update([line.record["extra"]["fault"]]))
    equal_bytes()
    hammer(int(sys.argv[1]) if len(sys.argv) > 1 else 100_000)
    trap(client.REPLACE_AFTER_TRAPS)
    say(f"alerts logged: {dict(alerts)}")
