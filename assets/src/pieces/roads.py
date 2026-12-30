"""Roads. The anchor is the middle of the edge. Names say how the road runs on screen: v |, up /, down \\."""
import math

from shared.motifs import saltire
from shared.pen import circle, place, rect
from shared.spec import CORNERS, MARKS, PLAYERS
from shared.sprite import sprite

RUNS = {"v": (CORNERS[4], CORNERS[5]), "up": (CORNERS[1], CORNERS[0]), "down": (CORNERS[0], CORNERS[5])}
WIDTH = 0.108


def road(p, who, run):
    (ax, ay), (bx, by) = RUNS[run]
    turn, half = math.atan2(by - ay, bx - ax), math.hypot(bx - ax, by - ay) * 0.37
    body, _, shade, mark = PLAYERS[who]
    at = lambda pts: place(pts, 0, 0, 1, turn)
    p.fill(at(rect(-half, -WIDTH / 2, half, WIDTH / 2)), body, 0)
    # Thin marks, three to a road: from afar a road is one colour.
    kind = MARKS[who]
    if kind == "line":
        p.fill(at(rect(-half * 0.80, -0.0125, half * 0.80, 0.0125)), mark, 0)
        return
    for x in (-half * 0.6, 0, half * 0.6):
        if kind == "bars":
            p.fill(at(rect(x - 0.0125, -WIDTH / 2, x + 0.0125, WIDTH / 2)), mark, 0)
        elif kind == "dot":
            p.fill(at(circle(x, 0, 0.025, 16)), mark, 0)
        elif kind == "diamond":
            p.fill(at([(x - 0.032, 0), (x, -0.036), (x + 0.032, 0), (x, 0.036)]), mark, 0)
        elif kind == "cross":
            p.fill(at(saltire(x, 0, 0.032, 0.013)), mark, 0)
        else:
            y = WIDTH * 0.36
            p.fill(at([(x - 0.028, -y), (x - 0.004, -y), (x + 0.026, 0), (x - 0.004, y), (x - 0.028, y), (x + 0.002, 0)]), mark, 0)


for who in PLAYERS:
    for run in RUNS:
        sprite(f"pieces/road-{who}-{run}", layer="road", outline=1.2, shadow=True, halo=f"pieces/road-selected-{run}" if who == "blue" else None)(lambda p, who=who, run=run: road(p, who, run))
