"""Roads. The anchor is the middle of the edge. Names say how the road runs on screen: v |, up /, down \\."""
from shared.motifs import along, road_marks
from shared.pen import rect
from shared.spec import PLAYERS, ROAD_WIDTH, RUNS
from shared.sprite import sprite


def road(p, who, run):
    at, side = along(run)
    half = side * 0.74
    p.fill(at(rect(-half, -ROAD_WIDTH / 2, half, ROAD_WIDTH / 2)), PLAYERS[who][0], 0)
    road_marks(p, who, half, ROAD_WIDTH, at)


for who in PLAYERS:
    for run in RUNS:
        sprite(f"pieces/road-{who}-{run}", layer="road", outline=1.2, shadow=True, halo=f"pieces/road-selected-{run}" if who == "blue" else None)(lambda p, who=who, run=run: road(p, who, run))
