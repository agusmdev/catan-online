"""The event die: six faces and three tumbling frames, in the shape and size of the other two. Anchor: the middle.

One raven is one day of the raid, two are two days. A raised banner is the muster. The rest are the branches.
"""
import importlib.util
from pathlib import Path

import numpy as np

from shared.murallas import BRANCHES, branch, raven
from shared.pen import rect
from shared.spec import INK
from shared.sprite import REGISTRY, sprite

known = set(REGISTRY)
s = importlib.util.spec_from_file_location("dice", Path(__file__).parents[1] / "dice" / "dice.py")
dice = importlib.util.module_from_spec(s)
s.loader.exec_module(dice)
for name in set(REGISTRY) - known:  # the shape of the die is wanted here, not its sprites
    del REGISTRY[name]
GILT, DEEP = "#eeb73c", "#a8241a"
dice.BODY["event"] = (GILT, GILT)  # its pips do not show


def march(p):
    p.fill(raven(0.02, 0.02, 1.62), INK, 0)


def forced_march(p):
    p.fill(raven(-0.32, 0.38, 1.12), INK, 0)
    p.fill(raven(0.34, -0.40, 1.12), INK, 0)


def muster(p):
    p.fill(rect(-0.60, -0.82, -0.43, 0.84), INK, 0)
    p.fill([(-0.43, 0.80), (0.74, 0.80), (0.38, 0.41), (0.74, 0.02), (-0.43, 0.02)], DEEP, 0)
    p.fill([(-0.86, -0.84), (-0.17, -0.84), (-0.33, -0.60), (-0.70, -0.60)], INK, 0)


SIGNS = {"march": march, "forced-march": forced_march, "muster": muster} | {k: lambda p, k=k: branch(p, k, 0, 0, 1.62, INK, DEEP) for k in BRANCHES}


def on_face(p, sign, m, u, v, w):
    """Draw a sign in a square from -1 to 1 and lay it on the face w of a die seen through the rotation m."""
    n = len(p.v)
    sign(p)
    lay = lambda a, b: (m @ (w + u * a + v * b) * dice.SIZE / 2)[:2]
    p.v[n:] = [(*map(float, lay(x, y)), z) for x, y, z in p.v[n:]]


X, Y, Z = np.eye(3)
FACES = [(X, Y, Z), (-X, Y, -Z), (X, Z, -Y), (-X, Z, Y), (Y, Z, X), (-Y, Z, -X)]


def resting(p, sign):
    m = dice.turn(-22, 0, 0)
    dice.die(p, "event", 6, m, True)
    on_face(p, sign, m, *FACES[0])


def rolling(p, m):
    dice.die(p, "event", 6, m)
    for sign, (u, v, w) in zip(SIGNS.values(), FACES):
        if (m @ w)[2] >= 0.08:
            on_face(p, sign, m, u, v, w)


for kind, sign in SIGNS.items():
    sprite(f"murallas/die-{kind}", layer="die", outline=True, shadow=True)(lambda p, s=sign: resting(p, s))
for i, spin in enumerate(dice.SPIN):
    sprite(f"murallas/die-roll-{i + 1}", layer="die", outline=True)(lambda p, s=spin: rolling(p, dice.turn(*s)))
