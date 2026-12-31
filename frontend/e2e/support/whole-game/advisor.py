"""What the engine would do, for the people of a whole game: they do it with their own hands.

    cd ../backend && uv run python ../frontend/e2e/support/whole-game/advisor.py

Reads one JSON object a line, `{"what": "bot" | "legal", "view": SeatView}`, and answers each with one
line: the move of a hard bot, or the legal moves. It gets a player's own view and nothing more.
"""

import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[4] / "backend"))

from tests.e2e import engine  # noqa: E402

for line in sys.stdin:
    asked = json.loads(line)
    if asked["what"] == "legal":
        answer = engine.legal(asked["view"])
    else:
        answer = engine.bot(asked["view"], secrets.token_bytes(256))
    print(json.dumps(answer, separators=(",", ":")), flush=True)
