"""Bot games of Voyages through the strict checks of the server: strict.py SEED SCENARIO_INDEX... (run in backend/)"""
import sys, json, random, time
sys.path.insert(0, ".")
from pydantic import Secret
from app.engine import first_state, apply_move, view, legal_moves, bot_move, EngineFault, Applied
from tests.e2e.table import COLOURS
S = ("first_light","watchfires","moon_gardens","four_hearths","whole_horizon")
seed = int(sys.argv[1]); bad = 0
def ok(x, what):
    if isinstance(x, EngineFault): raise SystemExit(f"FAULT {what}: {x}")
    return x
for i in map(int, sys.argv[2:]):
    for players in (3, 4, 5, 6):
        t = time.time(); rng = random.Random(seed * 100 + players); moves = most = 0
        state = ok(first_state(1, {"mode": "variable", "colours": list(COLOURS[:players])}, {"type": "voyages", "scenario": S[i]}, Secret(rng.randbytes(1024))), "new").state
        while state.get_secret_value()["phase"]["type"] != "finished":
            who = (f"{S[i]} {players}p seed {seed} move {moves}")
            seen = [ok(view(1, state, {"type": "seat", "seat": s}), who) for s in range(players)]
            todo = seen[0]["public"]["must_act"]; ok(view(1, state, {"type": "spectator"}), who)
            for s in todo: ok(legal_moves(1, seen[s]), who)
            for s in [*[s for s in range(players) if s not in todo], *todo]:
                m = ok(bot_move(1, seen[s], "medium"), who)
                m = getattr(m, "move", m)
                if m is not None: break
            r = ok(apply_move(1, state, s, m, Secret(rng.randbytes(256))), who)
            if not isinstance(r, Applied): raise SystemExit(f"REFUSED {who}: {r}")
            for d in r.deliveries:
                for e in d["events"]:
                    if e["type"] == "resources_produced": most = max(most, len(e["hexes"]))
            state = r.state; moves += 1
        print(f"ok {S[i]} {players} players {moves} moves, most hexes {most}, {time.time()-t:.0f} s", flush=True)
