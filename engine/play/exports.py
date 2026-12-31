#!/usr/bin/env python3
"""Whole games through the real exports, as the server and the browser use them.

    exports.py CASES_FILE FIRST GAMES [LOOK_EVERY]

`play trace` gives the logs, or the program in the variable PLAY. Each is played again through dist/libengine.so with JSON, and must end in the same bytes
(INV-7). Some states also go in with their keys in the order of Postgres. Every LOOK_EVERY moves, every audience asks
for its view and every seat for its legal moves, the default and a listed move are played, and a wrong seat and a
broken move are refused. The calls are saved for parity/wasm.mjs, which must give the same bytes (INV-6).
"""

import ctypes
import json
import os
import pathlib
import random
import struct
import subprocess
import sys
import time

DIST = pathlib.Path(__file__).resolve().parents[1] / "dist"
PLAY = os.environ.get("PLAY", str(DIST / "play"))
engine = ctypes.CDLL(os.environ.get("ENGINE", str(DIST / "libengine.so")))
for name in ("engine_new", "engine_apply", "engine_view", "engine_legal"):
    getattr(engine, name).restype = ctypes.c_uint64
    getattr(engine, name).argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
ROOM = 1 << 16
ENTROPY = 160  # more than any move needs. What is left over is ignored (O-RAND-6)
buffer = ctypes.create_string_buffer(ROOM)
APPLIED = b'{"type":"ok","state":'
times, work = [], []  # by the clock, and by what the processor did: on a busy machine they differ


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()


def call(cases, name, data, timed=False):
    function = getattr(engine, name)
    start, busy = time.perf_counter_ns(), time.thread_time_ns()
    size = function(data, len(data), buffer, ROOM)
    if timed:
        work.append(time.thread_time_ns() - busy)
        times.append(time.perf_counter_ns() - start)
    assert engine.blood_last_trap_code() == 0, f"trap in {name}: {data.decode()}"
    answer = ctypes.string_at(buffer, size)
    if cases is not None:
        cases.write(struct.pack("<BIIII", len(name), len(data), ROOM, size, size) + name.encode() + data + answer)
    return answer


def as_jsonb(value):
    """Postgres orders keys by length, then by bytes."""
    if isinstance(value, dict):
        return {k: as_jsonb(value[k]) for k in sorted(value, key=lambda k: (len(k), k))}
    return [as_jsonb(v) for v in value] if isinstance(value, list) else value


def state_of(answer):
    """The bytes of the state in an answer of engine_apply."""
    assert answer.startswith(APPLIED), answer[:300]
    return answer[len(APPLIED) : answer.rindex(b',"deliveries":[')]


def apply(cases, state, seat, move, entropy, timed=False):
    return call(cases, "engine_apply", b'{"state":%b,"seat":%d,"move":%b,"entropy":"%b"}' % (state, seat, move, entropy), timed)


def look(cases, state, rng):
    """INV-4, INV-5 and INV-11 on JSON."""
    seats = len(json.loads(state)["players"])
    everyone = call(cases, "engine_view", b'{"state":%b,"viewer":{"type":"spectator"}}' % state)
    public = everyone[everyone.index(b'"public":') : -2]
    must_act = json.loads(everyone)["view"]["public"]["must_act"]
    for seat in range(seats):
        view = call(cases, "engine_view", b'{"state":%b,"viewer":{"type":"seat","seat":%d}}' % (state, seat))
        assert view[view.index(b'"public":') : -2] == public, "the public part differs between viewers"
        legal = json.loads(call(cases, "engine_legal", b'{"view":%b}' % view[len(b'{"type":"ok","view":') : -1]))["legal"]
        assert (legal["default"] is not None) == (seat in must_act), "INV-11"
        tries = rng.sample(legal["moves"], min(2, len(legal["moves"]))) + [legal["default"]] * (legal["default"] is not None)
        for move in tries:
            answer = apply(cases, state, seat, compact(move), rng.randbytes(ENTROPY).hex().encode())
            assert answer.startswith(APPLIED), f"INV-4: {move} is refused: {answer.decode()}"
        for move in ({"type": "pass"}, {"type": "build_road", "edge": 109}, {"type": "trade_supply", "give": "ore", "rate": 5, "get": "wood"}):
            answer = json.loads(apply(cases, state, seat, compact(move), b"00" * ENTROPY))
            assert answer["type"] == "error" and answer["error"]["code"] != "invalid_input", (move, answer)


def game(cases, log, rng, look_every):
    head, *moves, last = log.splitlines()
    assert last.startswith(b"="), "the game did not end"
    answer = call(cases, "engine_new", head)
    state = answer[len(b'{"type":"ok","state":') : -1]
    offset = rng.randrange(look_every)
    for number, line in enumerate(moves):
        seat, entropy, move = line.split(b" ")
        if number % look_every == offset:
            look(cases, state, rng)
            mixed = apply(cases, compact(as_jsonb(json.loads(state))), int(seat), move, entropy)
            assert mixed == apply(cases, state, int(seat), move, entropy), "the order of keys changes the answer"
        state = state_of(apply(cases, state, int(seat), move, entropy, timed=True))
    look(cases, state, rng)
    assert state == last[1:], "INV-7: the exports end in another state than the simulator"
    return len(moves)


def main():
    file, first, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    look_every = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    moves = 0
    with open(file, "wb") as cases:
        for seed in range(first, first + games):
            trace = subprocess.run([PLAY, "trace", str(seed)], capture_output=True)
            assert trace.returncode == 0, f"seed {seed}: {trace.stderr.decode()}"
            try:
                moves += game(cases, trace.stdout, random.Random(seed), look_every)
            except AssertionError as error:
                sys.exit(f"exports: seed {seed}: {error}")
    print(f"exports: {games} games, {moves} moves, every last state equal")
    for label, list_ in (("clock", times), ("processor", work)):
        list_.sort()
        p50, p99, p999 = (list_[int(len(list_) * q)] / 1000 for q in (0.5, 0.99, 0.999))
        print(f"engine_apply by the {label}: p50 {p50:.0f} us, p99 {p99:.0f} us, p99.9 {p999:.0f} us, worst {list_[-1] / 1000:.0f} us")


if __name__ == "__main__":
    main()
