"""Games of engine bots in the form of record.py, to try the referee: selfplay.py BACKEND SEED PLAYERS CHOICE_JSON [chance]"""
import json
import random
import sys

sys.path.insert(0, sys.argv[1])
from tests.e2e import engine  # noqa: E402

seed, players, choice = int(sys.argv[2]), int(sys.argv[3]), json.loads(sys.argv[4])
rng = random.Random(seed)
colours = ["blue", "red", "orange", "white", "green", "brown"][:players]
state = engine.new_game({"mode": "variable", "colours": colours}, rng.randbytes(1024), choice)
seats = range(players)


def line(seq, seat, move, events):
    print(json.dumps({"seq": seq, "seat": seat, "origin": "player", "id": None, "move": move,
                      "views": [engine.view(state, one) for one in seats],
                      "events": [events.get(one, []) for one in seats]}, separators=(",", ":")))


line(0, None, None, {})
for seq in range(1, 2500):
    view = engine.view(state, 0)["public"]
    if not view["must_act"]:
        break
    seat = rng.choice(view["must_act"])
    mine = engine.view(state, seat)
    move = None
    if rng.random() < 0.25:
        own = [m for m in engine.legal(mine)["moves"] if m["type"] == "expansion"]
        move = rng.choice(own) if own else None
    move = move or engine.bot(mine, rng.randbytes(256))
    applied = engine.apply(state, seat, move, rng.randbytes(256))
    state = applied["state"]
    line(seq, seat, move, {one.get("seat"): one["events"] for one in applied["deliveries"]})
