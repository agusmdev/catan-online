"""Views of games of 6 that the engine's bots play: one in the middle, in `main`, for each scenario."""
import json, sys, random
sys.path.insert(0, "/home/agustin/.t3/worktrees/catan-online/t3-eb6806a8-1a5e611ba2500845/backend")
from tests.e2e import engine
from tests.e2e.past_games import play_a_game
from tests.e2e.engine import view
on = {"chronicles": True, "gentle_robber": True, "harbour_guild": True}
for scenario in sys.argv[1:]:
    game = play_a_game(seed=4, players=6, expansion={"type": "caravanas", "scenario": scenario, "variants": on})
    good = [s for s in game.states if s["phase"]["type"] == "main"]
    state = good[len(good) * 2 // 3]
    seat = state["phase"]["turn"]["active"]
    out = {"main": view(state, seat)}
    for s in game.states:
        p = s["phase"]
        if p["type"] == "expansion" and p["phase"]["phase"]["type"] not in out and p["turn"]["number"] > 12:
            kind = p["phase"]["phase"]["type"]
            who = view(s, None)["public"]["must_act"][0]
            out[kind] = view(s, who)
    json.dump(out, open(f"/tmp/cv/six-{scenario}.json", "w"))
    print(scenario, len(game.states), list(out))
