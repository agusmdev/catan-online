import sys
sys.path.insert(0, ".")
from tests.e2e import engine
from tests.e2e.past_games import play_a_game, count_from_states
from app.modules.history import statistics
S = ("first_light","watchfires","moon_gardens","four_hearths","whole_horizon")
def diff(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a.keys() | b.keys(): diff(a.get(k), b.get(k), f"{at}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, f"{at}[{i}]")
    elif a != b: print("  ", at, "server", str(a)[:150], "| states", str(b)[:150])
for i, s in enumerate(S[int(sys.argv[1]):int(sys.argv[2])], int(sys.argv[1])):
    p = play_a_game(seed=5, players=3 + i % 4, expansion={"type": "voyages", "scenario": s})
    v = [engine.view(x, None)["public"] for x in p.states]
    got = statistics.count(v[0], [p.events(n, None) for n in range(1, len(p.moves) + 1)], v[-1], [[q["public_points"] for q in x["players"]] for x in v[1:]])
    want = count_from_states(p.states, p.moves)
    import dataclasses
    g = dataclasses.asdict(got); g["dice"] = [d.model_dump() for d in got.dice]; g["points_over_time"] = [d.model_dump() for d in got.points_over_time]; g["seats"] = [d.model_dump() for d in got.seats]
    print(s, len(p.moves), "moves"); diff({k: g[k] for k in want}, want)
