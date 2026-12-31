"""The signs of the goods as sprites, like those of the resources. Anchor: the middle."""
from shared.murallas import GOODS, good
from shared.sprite import sprite

for kind in GOODS:
    sprite(f"resources/{kind}", layer="icon")(lambda p, kind=kind: good(p, kind, 0, 0, 0.385))
