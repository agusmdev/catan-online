# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5"]
# ///
"""Prints the palette numbers and fails when a rule is broken. Run: uv run --script assets/src/shared/check_palette.py"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import spec
from shared.colour import SIM, contrast, distance, parse, simulate

players = {k: v[0] for k, v in spec.PLAYERS.items()}
places = {**spec.GROUND, "coast": spec.COAST, "sea": spec.SEA}
bad = []


def rule(ok, text):
    print(("ok    " if ok else "FAIL  ") + text)
    if not ok:
        bad.append(text)


print("Distance (CIE76) between players; about 2 is just visible")
for sim in SIM:
    d = {(a, b): distance(simulate(parse(players[a]), sim), simulate(parse(players[b]), sim)) for a, b in itertools.combinations(players, 2)}
    worst = min(d, key=d.get)
    rule(d[worst] >= 30, f"{sim:7} closest pair {worst[0]}/{worst[1]}: {d[worst]:.0f} (at least 30)")
print("\nDistance from each player to each ground, worst of normal, protan and deutan")
print(" " * 8 + "".join(f"{g:>11}" for g in places))
for p, c in players.items():
    row = [min(distance(simulate(parse(c), s), simulate(parse(g), s)) for s in ("normal", "protan", "deutan")) for g in places.values()]
    print(f"{p:8}" + "".join(f"{v:11.0f}" for v in row))
    rule(min(row) >= 15, f"{p}: closest ground is {list(places)[row.index(min(row))]} at {min(row):.0f} (at least 15; the outline does the rest)")
print("\nThe outline has to separate every piece from every ground: ink against vellum, and one of them against the ground")
rule(contrast(parse(spec.INK), parse(spec.VELLUM)) >= 7, f"ink on vellum {contrast(parse(spec.INK), parse(spec.VELLUM)):.1f}:1 (at least 7)")
for g, c in places.items():
    a, b = contrast(parse(spec.INK), parse(c)), contrast(parse(spec.VELLUM), parse(c))
    rule(max(a, b) >= 3, f"{g:10} ink {a:4.1f}:1  vellum {b:4.1f}:1 (one at least 3)")
print("\nMarks and numbers")
for p, (body, lit, shade, mark) in spec.PLAYERS.items():
    v = min(contrast(parse(mark), parse(c)) for c in (body, lit))
    rule(v >= 3, f"{p:7} mark on its colour {v:.1f}:1 (at least 3)")
rule(contrast(parse(spec.CREAM), parse("#b3231f")) >= 4.5, f"6 and 8: cream on red {contrast(parse(spec.CREAM), parse('#b3231f')):.1f}:1 (at least 4.5)")
sys.exit(1 if bad else 0)
