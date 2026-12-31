"""The signs of resources and goods as pictures of their own, for the bank, costs and trades. Sharp from 16 px up."""
from kit import art
from shared.murallas import GOODS, good
from shared.resources import KINDS, sign

for kinds, draw in ((KINDS, sign), (GOODS, good)):
    for kind in kinds:
        art(f"resources/{kind}", (-0.5, -0.5, 0.5, 0.5), "icon")(lambda p, kind=kind, draw=draw: draw(p, kind, 0, 0, 0.97))
