"""Stores a whole finished game, as the server stores one, and prints its id. GAME is a seed
for the engine's bots, or a file of contracts/games. No endpoint can finish a game within the time of a test.

    cd ../backend && uv run python ../frontend/e2e/support/past-game.py DB_URL GAME USER_ID...

The people sit from seat 0; "-" is a bot. With RULES_VERSION in the environment, the game says
that it was played with those rules. EXPANSION is the choice of an expansion, as JSON: then GAME is a seed.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3] / "backend"))

from tests.e2e.engine import view  # noqa: E402
from tests.e2e.past_games import play_a_game, replay_a_recorded_game, store  # noqa: E402
from tests.e2e.stack import Database  # noqa: E402

url, played, *users = sys.argv[1:]
columns = {}
if version := os.environ.get("RULES_VERSION"):
    columns["rules_version"] = int(version)
people = [None if user == "-" else user for user in users]
if played.endswith(".json"):
    game = replay_a_recorded_game(played)
else:
    expansion = json.loads(os.environ.get("EXPANSION", "null"))
    game = play_a_game(int(played), players=len(people), expansion=expansion)
db = Database(url)
game_id = store(db, game, people, **columns)

# What the server writes about each seat when a game ends.
points = [view(game.states[-1], seat)["own"]["points"] for seat in range(len(people))]
for seat, colour in enumerate(game.config["colours"]):
    db.execute(
        "UPDATE game_seats SET colour = %s, points = %s, place = %s, outcome = 'finished' "
        "WHERE game_id = %s AND seat = %s",
        (colour, points[seat], 1 + sum(p > points[seat] for p in points), game_id, seat),
    )
print(game_id)
