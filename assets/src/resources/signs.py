"""The resource signs as sprites of their own: 64 px at 1x, 128 px at 2x. Anchor: the middle."""
from shared.resources import KINDS, sign
from shared.sprite import sprite

for kind in KINDS:
    sprite(f"resources/{kind}", layer="icon")(lambda p, kind=kind: sign(p, kind, 0, 0, 0.385))
