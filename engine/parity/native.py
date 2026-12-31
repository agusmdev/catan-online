"""Feed the examples of the contract, plus damaged and random bytes, to the native build.

    native.py <libengine.so> <libparity.so> <cases file> [seed] [mutations per example]

Checks every answer, that nothing traps, and that every valid value is read and written back byte for byte.
Then it saves the cases for wasm.mjs, which must give the same bytes.
"""

import copy
import ctypes
import json
import pathlib
import random
import struct
import sys

EXAMPLES = pathlib.Path(__file__).resolve().parents[2] / "contracts/examples/engine"
EXPORTS = {"engine_new": "NewInput", "engine_apply": "ApplyInput", "engine_view": "ViewInput", "engine_legal": "LegalInput", "engine_bot": "BotInput"}
NUMBERS = [-1, 0, 1, 3, 4, 7, 19, 20, 53, 54, 71, 72, 79, 80, 108, 109, 255, 256, 2**31, 2**32, 2**64, 10**40, 1.5, 1e999]
CODES = json.loads((EXAMPLES.parents[1] / "engine.schema.json").read_text())["$defs"]["ErrorCode"]["enum"]
FILLER = b"\xa5"

engine, parity = ctypes.CDLL(sys.argv[1]), ctypes.CDLL(sys.argv[2])
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
mutations = int(sys.argv[5]) if len(sys.argv) > 5 else 15
buffer = ctypes.create_string_buffer(1 << 16)
cases, traps, problems = [], 0, []


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()


def call(name, data, room=len(buffer)):
    """Call an export as FastAPI will. Records the case and returns the answer."""
    global traps
    library = parity if name == "parity_echo" else engine
    function = getattr(library, name)
    function.restype, function.argtypes = ctypes.c_uint64, [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
    ctypes.memset(buffer, FILLER[0], room + 1)
    size = function(data, len(data), buffer, room)
    if library.blood_last_trap_code() != 0:
        traps += 1
        problems.append(f"trap {library.blood_last_trap_code()} in {name}: {data[:300]!r}")
        return b""
    if ctypes.string_at(ctypes.addressof(buffer) + room, 1) != FILLER:
        problems.append(f"{name} wrote past the buffer")
    answer = ctypes.string_at(buffer, min(size, room))
    cases.append((name, data, room, size, answer))
    return answer


def scramble(value):
    """The same value with its keys in another order, as Postgres gives it back."""
    if isinstance(value, dict):
        return {k: scramble(value[k]) for k in sorted(value, key=lambda k: (len(k), k))}
    return [scramble(v) for v in value] if isinstance(value, list) else value


def paths(value, at=()):
    yield at
    if isinstance(value, (dict, list)):
        for key in value if isinstance(value, dict) else range(len(value)):
            yield from paths(value[key], (*at, key))


def damage(value):
    """Change one thing inside a JSON value: a wrong type, number or word, or a missing, extra or moved part."""
    value = copy.deepcopy(value)
    at = rng.choice([p for p in paths(value) if p])
    owner = value
    for key in at[:-1]:
        owner = owner[key]
    kind = rng.randrange(6)
    if kind == 0:
        del owner[at[-1]]
    elif kind == 1 and isinstance(owner, list):
        owner.insert(rng.randrange(len(owner) + 1), copy.deepcopy(owner[at[-1]]))
    elif kind == 2 and isinstance(owner, dict):
        owner[at[-1]] = owner.pop(at[-1])
    elif kind == 3:
        owner[at[-1]] = rng.choice([None, True, "", "wood", "é\"\\", [], {}, [[]], {"type": "main"}])
    else:
        owner[at[-1]] = rng.choice(NUMBERS)
    return value


def damage_bytes(data):
    data = bytearray(data)
    kind = rng.randrange(5)
    at = rng.randrange(len(data))
    if kind == 0:
        del data[at:]
    elif kind == 1:
        data[at] = rng.randrange(256)
    elif kind == 2:
        del data[at : at + rng.randrange(1, 9)]
    elif kind == 3:
        data[at:at] = rng.choice([b"[" * 5000, b'{"a":' * 5000, b"9" * 400, b"\x00", b"\xff\xfe", b" \n\t", b",", b'"', b"-", b"1e9"])
    else:
        data += rng.choice([b"x", b" ", b"{}", b"\x00", b"]"])
    return bytes(data)


def check_answer(name, answer):
    result = json.loads(answer)
    if compact(result) != answer:
        problems.append(f"{name} did not write compact JSON: {answer[:200]!r}")
    if result["type"] == "error" and result["error"]["code"] not in CODES:
        problems.append(f"{name}: unknown error {result}")
    return result


# Every example of every type is read and written back.
examples = {f"{p.parent.name}/{p.name}": json.loads(p.read_text()) for p in sorted(EXAMPLES.glob("*/*.json"))}
echoed = 0
for path, value in examples.items():
    name = path.split("/")[0]
    if name in ("NewInput", "ApplyInput", "BotInput"):  # only ever read
        continue
    data = compact(value)
    if call("parity_echo", f"{name} ".encode() + data) != data:
        problems.append(f"{path} was not written back as it was")
    if call("parity_echo", f"{name} ".encode() + compact(scramble(value))) != data:
        problems.append(f"{path} with its keys in another order was not written back in order")
    echoed += 1

# Every change listed as invalid is refused.
for bad in json.loads((EXAMPLES / "invalid.json").read_text()):
    if bad.get("move_last"):  # the order of keys is free in the input
        continue
    name, value = bad["from"].split("/")[0], copy.deepcopy(examples[bad["from"]])
    *owners, last = [int(k) if k.isdigit() else k for k in bad["at"].strip("/").split("/")]
    owner = value
    for key in owners:
        owner = owner[key]
    if bad.get("remove"):
        del owner[last]
    else:
        owner[last] = bad["set"]
    data = compact(value)
    if name in EXPORTS.values():
        export = next(e for e, of in EXPORTS.items() if of == name)
        refused = check_answer(export, call(export, data))["type"] == "error"
    else:
        refused = call("parity_echo", f"{name} ".encode() + data) == b"refused"
    if not refused:
        problems.append(f"accepted: {bad['why']}")

# Views and answers are those of the examples.
known = [("engine_view", {"state": examples[f"State/{p.split('/')[1].split('.')[0]}.json"], "viewer": {k: v[k] for k in ("type", "seat") if k in v}},
          {"type": "ok", "view": v}, p) for p, v in examples.items() if p.startswith("View/")]
for export, name in EXPORTS.items():
    for p, v in examples.items():
        answer = p.replace("Input/", "Output/")
        if p.startswith(name + "/") and answer in examples:
            known.append((export, v, examples[answer], p))
for export, value, want, path in known:
    result = check_answer(export, call(export, compact(value)))
    if compact(result) != compact(want):
        problems.append(f"{path}: {export} gave {compact(result).decode()}")

# Whole calls: the examples, every move in every state, and damage to all of them.
calls = [(e, v) for e, name in EXPORTS.items() for p, v in examples.items() if p.startswith(name + "/")]
states = [v for p, v in examples.items() if p.startswith("State/")]
moves = [v for p, v in examples.items() if p.startswith("Move/")]
calls += [("engine_apply", {"state": s, "seat": rng.randrange(len(s["players"])), "move": m, "entropy": rng.randbytes(256).hex()}) for s in states for m in moves]  # enough for every expansion
calls += [("engine_view", {"state": s, "viewer": v}) for s in states for v in ({"type": "seat", "seat": len(s["players"]) - 1}, {"type": "spectator"})]
calls += [("engine_legal", {"view": v}) for p, v in examples.items() if p.startswith("View/") and v["type"] == "seat"]
calls += [("engine_bot", {"view": v, "level": level, "entropy": rng.randbytes(8).hex()})
          for p, v in examples.items() if p.startswith("View/") and v["type"] == "seat" for level in ("easy", "medium", "hard")]
for name, value in calls:
    data = compact(value)
    answer = call(name, data)
    result = check_answer(name, answer)
    if result["type"] == "error" and result["error"]["code"] == "invalid_input":
        problems.append(f"{name} refused a sound call: {data[:200]!r}")
    if call(name, json.dumps(value, indent=1).encode()) != answer:
        problems.append(f"{name}: white space changed the answer")
    if call(name, compact(scramble(value))) != answer:
        problems.append(f"{name}: the order of keys changed the answer")
    call(name, data, room=rng.randrange(len(answer) + 1))  # a buffer that is too small
for name, value in calls * max(1, mutations * len(examples) // len(calls)):
    check_answer(name, call(name, compact(damage(value))))
    check_answer(name, call(name, damage_bytes(compact(value))))
for _ in range(500):
    name = rng.choice(list(EXPORTS))
    check_answer(name, call(name, rng.randbytes(rng.randrange(60))))

with open(sys.argv[3], "wb") as f:
    for name, data, room, size, answer in cases:
        f.write(struct.pack("<BIIII", len(name), len(data), room, size, len(answer)) + name.encode() + data + answer)

for problem in problems[:20]:
    print("native:", problem)
print(f"native: {len(cases)} cases, {echoed} examples written back, {len(known)} known answers, {traps} traps, {len(problems)} problems")
sys.exit(1 if problems else 0)
