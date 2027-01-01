"""Says what a strong player would do now in a running game, for a spec that then does it by hand.

    cd ../backend && uv run python ../frontend/e2e/support/adviser.py DB_URL GAME_ID

Each line of input is a list of seats. The answer is the move of the first of them that the game waits
for, with the number of moves so far: {"seq", "phase", "seat", "move"}. Seat and move are null while it
waits for somebody else, and the phase is "finished" at the end. The bot of the engine knows only what
that seat may see. It never offers a trade, because nobody here would answer. A line can also be
{"after": number, "seat": seat}: the answer is the first move of that seat after that number, or null.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3] / "backend"))

from tests.e2e import engine  # noqa: E402
from tests.e2e.stack import Database  # noqa: E402

url, game = sys.argv[1:]
db = Database(url)
TALK = ("offer_trade", "cancel_offer", "confirm_trade")

for line in sys.stdin:
    seats = json.loads(line)
    if isinstance(seats, dict):
        made = db.fetch_all(
            "SELECT move FROM game_moves WHERE game_id = %s AND seq > %s AND seat = %s "
            "ORDER BY seq LIMIT 1",
            (game, seats["after"], seats["seat"]),
        )
        print(json.dumps(made[0][0] if made else None), flush=True)
        continue
    ((state, seq),) = db.fetch_all(
        "SELECT state, (SELECT count(*) FROM game_moves WHERE game_id = id) FROM games "
        "WHERE id = %s",
        (game,),
    )
    waits = engine.view(state, None)["public"]["must_act"]
    seat = next((one for one in seats if one in waits), None)
    move = None
    if seat is not None:
        view = engine.view(state, seat)
        move = engine.bot(view, os.urandom(8))
        if move["type"] in TALK:
            move = {"type": "end_turn"}
    kind = move["move"]["move"]["type"] if move and move["type"] == "expansion" else ""
    targets = []
    if kind in ("raid", "storm", "cure", "pick_bloom", "give_crate", "land_crew"):
        legal = engine.legal(view)["moves"]
        own = [one["move"]["move"] for one in legal if one["type"] == "expansion"]
        aim = "seat" if kind == "raid" else "hex"
        ship = move["move"]["move"].get("ship")
        targets = [
            one[aim] for one in own if one["type"] == kind and one.get("ship") == ship
        ]
    answer = {"seq": seq, "phase": state["phase"]["type"], "seat": seat, "move": move}
    print(json.dumps({**answer, "targets": targets}), flush=True)
