"""Real examples for the contract: plays games of Voyages through libengine.so and keeps the smallest set of values
that uses every type and every enum value. Run it from the repository root after a change of the shapes."""
import ctypes, json, pathlib, random, sys, time
ROOT = pathlib.Path.cwd(); EX = ROOT / "contracts/examples/engine"
lib = ctypes.CDLL(str(ROOT / "engine/dist/libengine.so")); buf = ctypes.create_string_buffer(1 << 18)
rng = random.Random(5)
def call(name, value):
    data = json.dumps(value, separators=(",", ":")).encode(); f = getattr(lib, name)
    f.restype, f.argtypes = ctypes.c_uint64, [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
    n = f(data, len(data), buf, len(buf)); assert lib.blood_last_trap_code() == 0, (name, value)
    out = json.loads(buf.raw[:n]); assert out["type"] == "ok", (name, out); return out
hx = lambda n: rng.randbytes(n).hex()
def features(v, at=""):
    """What an example shows: the tags and words of Voyages in it."""
    out = set()
    if isinstance(v, dict):
        if "type" in v: out.add(("tag", at, v["type"]))
        for k, x in v.items(): out |= features(x, k)
    elif isinstance(v, list):
        for x in v: out |= features(x, at)
    elif isinstance(v, str) or v is None or isinstance(v, bool): out.add((at, v))
    return out
def play(scenario, seats, wild):
    new = {"config": {"mode": "variable", "colours": ["blue", "red", "orange", "white", "green", "brown"][:seats]}, "entropy": hx(700), "expansion": {"type": "voyages", "scenario": scenario}}
    state = call("engine_new", new)["state"]; found = {"NewInput": [new], "NewOutput": [{"type": "ok", "state": state}], "Pair": [(state, call("engine_view", {"state": state, "viewer": {"type": "spectator"}})["view"])], "Move": [], "GameEvent": []}
    for n in range(1500):
        views = {"type": "spectator"}; spect = call("engine_view", {"state": state, "viewer": views})["view"]
        if state["phase"]["type"] == "finished": break
        seat = spect["public"]["must_act"][0]; view = call("engine_view", {"state": state, "viewer": {"type": "seat", "seat": seat}})["view"]
        move = call("engine_bot", {"view": view, "level": "hard", "entropy": hx(8)})["move"]
        if rng.random() < wild:
            legal = [m for m in call("engine_legal", {"view": view})["legal"]["moves"] if m["type"] == "expansion"]
            if legal: move = rng.choice(legal)
        if move["type"] == "offer_trade": move = {"type": "end_turn"}
        found["Move"].append(move)
        if move["type"] == "expansion" or state["phase"]["type"] == "expansion": found["Pair"] += [(state, view), (state, spect)]
        out = call("engine_apply", {"state": state, "seat": seat, "move": move, "entropy": hx(8)}); state = out["state"]
        found["GameEvent"] += out["deliveries"][-1]["events"]
    return found
pool = {}; t = time.time()
for scenario in ["first_light", "watchfires", "moon_gardens", "four_hearths", "whole_horizon"]:
    for seats, wild in [(3, 0.05), (4, 0.2)]:
        for kind, values in play(scenario, seats, wild).items(): pool.setdefault(kind, []).extend(values)
print({k: len(v) for k, v in pool.items()}, round(time.time() - t), "s")
def write(kind, name, value): (EX / kind / f"voyages_{name}.json").write_text(json.dumps(value))
for old in EX.glob("*/voyages_*.json"): old.unlink()
def inner(v): return v["move"]["move"]["type"] if "move" in v else v["event"]["event"]["type"]
for kind, key in [("Move", lambda v: v["move"]["move"]), ("GameEvent", lambda v: v["event"]["event"])]:
    seen = {}
    for v in pool[kind]:
        if v["type"] != "expansion": continue
        x = key(v); extra = x.get("cargo", {}).get("type", "") if isinstance(x.get("cargo"), dict) else ""
        if x["type"] == "banner_taken": extra = x["mission"]
        if x["type"] in ("ship_built", "wharf_built"): extra = x["source"]
        if x["type"] == "raider_moved" and x["origin"] is None: extra = "hiding"
        seen.setdefault((x["type"], extra), v)
    names = [t for t, _ in seen]
    for (tag, extra), v in seen.items(): write(kind, tag + (f".{extra}" if extra else ""), v)
    print(kind, sorted(set(names)))
# States with a view of each (engine/parity/native.py compares them): greedy, until every feature is shown.
chosen, have = [], set()
vals = rng.sample(pool["Pair"], min(1400, len(pool["Pair"]))); feats = [features(a, "state") | features(b, "view") for a, b in vals]
while len(chosen) < 8:
    i = max(range(len(vals)), key=lambda i: len(feats[i] - have))
    if not feats[i] - have: break
    chosen.append(vals[i]); have |= feats[i]
for n, (state, view) in enumerate(chosen, 1): write("State", f"{n}", state); write("View", f"{n}", view)
for new, out in zip(pool["NewInput"], pool["NewOutput"]):
    name = new["expansion"]["scenario"]
    if len(new["config"]["colours"]) == 3: write("NewInput", name, new)
    if len(new["config"]["colours"]) == 3 and name == "first_light": write("NewOutput", name, out)
event = max((e for e in pool["GameEvent"] if e["type"] == "resources_produced"), key=lambda e: len(e["hexes"]))
write("GameEvent", "resources_produced", event); print("most hexes", len(event["hexes"]))
