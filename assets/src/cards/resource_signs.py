"""The five resource signs as pictures of their own, for the bank, costs and trades. Sharp from 16 px up."""
from kit import art
from shared.resources import KINDS, sign

for kind in KINDS:
    art(f"resources/{kind}", (-0.5, -0.5, 0.5, 0.5), "icon")(lambda p, kind=kind: sign(p, kind, 0, 0, 0.97))
