import sys, json
sys.path.insert(0, ".")
from pydantic import Secret
from tests.e2e import engine
from tests.e2e.past_games import play_a_game
from app.modules.history.replay import Replay, StoredGame, StoredMove
import app.engine as e
x = {"type": "voyages", "scenario": "first_light"}
p = play_a_game(seed=5, players=3, expansion=x)
j = lambda v: json.loads(json.dumps(v))
g = StoredGame(int(sys.argv[1]) if len(sys.argv) > 1 else p.states[0]["rules_version"], p.config, x, Secret(p.entropy), Secret(j(p.states[-1])), [StoredMove(s, "bot", m, Secret(b)) for s, m, b in p.moves])
r = Replay.of(g)
print("replay", r and r.last_seq)
if r:
    s = json.loads(list(r.steps(r.last_seq, 1, 0))[0])
    print("same view", s["view"] == engine.view(p.states[-1], 0))
