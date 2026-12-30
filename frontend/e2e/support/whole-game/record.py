"""What the database has of a game, played again with the engine from its first random draw.

    cd ../backend && uv run python ../frontend/e2e/support/whole-game/record.py DB_URL GAME_ID

Prints one line of JSON for the start and for each stored move: the view of every seat and what the
engine told it. The last line is the game as it is stored. It fails if a move is missing, the engine
refuses one, or the replay does not end in the stored state.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[4] / "backend"))

from tests.e2e import engine  # noqa: E402
from tests.e2e.audit import Replay  # noqa: E402
from tests.e2e.stack import Database  # noqa: E402

url, game_id = sys.argv[1:]
db = Database(url)
replay = Replay(db, game_id, [])
ids = {
    seq: str(move_id) if move_id else None
    for seq, move_id in db.fetch_all(
        "SELECT seq, client_move_id FROM game_moves WHERE game_id = %s", (game_id,)
    )
}
seats = range(len(engine.view(replay.states[0], None)["public"]["players"]))
for seq, state in enumerate(replay.states):
    seat, origin, move = replay.moves[seq] or (None, None, None)
    line = {
        "seq": seq,
        "seat": seat,
        "origin": origin,
        "id": ids.get(seq),
        "move": move,
        "views": [engine.view(state, viewer) for viewer in seats],
        "events": [replay.events[seq].get(viewer, []) for viewer in seats],
    }
    print(json.dumps(line, separators=(",", ":")))

status, kind, seq, winner, minutes = db.fetch_one(
    "SELECT status::text, kind::text, seq, winner_seat, "
    "extract(epoch FROM finished_at - started_at)::float / 60 FROM games WHERE id = %s",
    (game_id,),
)
rows = db.fetch_all(
    "SELECT seat, points, place, outcome::text, bot_reason::text FROM game_seats "
    "WHERE game_id = %s ORDER BY seat",
    (game_id,),
)
keys = ("seat", "points", "place", "outcome", "bot_reason")
print(
    json.dumps(
        {
            "status": status,
            "kind": kind,
            "last": seq,
            "winner": winner,
            "minutes": minutes,
            "seats": [dict(zip(keys, row, strict=True)) for row in rows],
        }
    )
)
