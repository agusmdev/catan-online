"""Two dice, one ivory and one red: six resting faces and three tumbling frames each. Anchor: the middle."""
import math

import numpy as np

from shared.pen import tint
from shared.spec import CREAM, INK
from shared.sprite import sprite

SIZE = 0.34
BODY = {"ivory": ("#fbf1d8", INK), "red": ("#b3231f", CREAM)}
S = 0.52
PIPS = {1: [(0, 0)], 2: [(-S, S), (S, -S)], 3: [(-S, S), (0, 0), (S, -S)], 4: [(-S, S), (S, S), (-S, -S), (S, -S)]}
PIPS[5] = PIPS[4] + [(0, 0)]
PIPS[6] = PIPS[4] + [(-S, 0), (S, 0)]
LIGHT = np.array([-0.45, 0.60, 0.66])
SPIN = [(-52, 24, 28), (38, -34, -40), (-24, -42, 62)]  # degrees about x, y, z


def turn(x, y, z):
    x, y, z = map(math.radians, (x, y, z))
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def hull(pts):
    pts = sorted(set((round(x, 5), round(y, 5)) for x, y in pts))
    half = []
    for run in (pts, pts[::-1]):
        out = []
        for q in run:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(q)
        half += out[:-1]
    return half


def die(p, colour, top, m, resting=False):
    """A cube seen through the rotation m. Opposite faces add up to 7.

    A resting die shows pips on top only, so nobody adds the wrong face.
    """
    body, ink = BODY[colour]
    front = {1: 2, 2: 6, 3: 1, 4: 5, 5: 3, 6: 4}[top]
    side = next(v for v in range(1, 7) if v not in (top, 7 - top, front, 7 - front))
    X, Y, Z = np.eye(3)
    faces = [(top, X, Y, Z), (7 - top, -X, Y, -Z), (front, X, Z, -Y), (7 - front, -X, Z, Y), (side, Y, Z, X), (7 - side, -Y, Z, -X)]
    r, n = 0.24, 6  # rounded corners
    square = [(sx * (1 - r) + r * math.cos(a), sy * (1 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 90 * k / n) for k in range(n + 1)]]
    k = SIZE / 2
    at = lambda u, v, w, a, b: tuple((m @ (w * 1.0 + u * a + v * b) * k)[:2])
    p.fill(hull([at(u, v, w, a, b) for _, u, v, w in faces for a, b in square]), tint(body, INK, 0.42), 0)
    for value, u, v, w in faces:
        normal = m @ w
        if normal[2] < 0.08:
            continue
        shade = max(0.0, 0.5 - 0.5 * float(normal @ LIGHT))
        p.fill([at(u, v, w, a * 0.965, b * 0.965) for a, b in square], tint(body, "#5a3a2a", shade * 0.75), 0)
        if resting and value != top:
            continue
        size = 0.215 if value == 1 else 0.185
        for x, y in PIPS[value]:
            p.fill([at(u, v, w, x + size * math.cos(t), y + size * math.sin(t)) for t in [2 * math.pi * i / 18 for i in range(18)]], "#d8391f" if value == 1 and colour == "ivory" else ink, 0)


for colour in BODY:
    for value in range(1, 7):
        sprite(f"dice/{colour}-{value}", layer="die", outline=True, shadow=True)(lambda p, c=colour, v=value: die(p, c, v, turn(-22, 0, 0), True))
    for i, spin in enumerate(SPIN):
        sprite(f"dice/{colour}-roll-{i + 1}", layer="die", outline=True)(lambda p, c=colour, i=i, s=spin: die(p, c, (5, 3, 6)[i], turn(*s)))
