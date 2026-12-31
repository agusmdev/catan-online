"""The pieces of the voyages: wharf, voyager and crew in the colour of a player, and the raider, which has none.

They have to be told apart by silhouette alone, on a map of nine hexagons across a phone: a settlement is a gable,
a city a tower, a wharf a round vault on posts. A voyager has one square sail, a raider two slanted ones."""
import math

from shared.motifs import crest
from shared.pen import circle, curve, place, rect
from shared.spec import INK, PLAYERS, VERMILION
from shared.sprite import sprite

EDGE = 0.016
SKIN = "#c98d5a"


def vault(x, y, r, h, n=20):
    return [(x + r * math.cos(math.pi * i / n), y + h * math.sin(math.pi * i / n)) for i in range(n + 1)]


def wharf(p, who):
    """A boathouse with a round vault on a wide deck. The posts of the deck stand free in the water."""
    body, lit, shade, _ = PLAYERS[who]
    for x in (-0.185, 0.0, 0.185):
        p.fill(rect(x - 0.026, -0.165, x + 0.026, -0.05), shade, 0)
    p.fill(rect(-0.225, -0.085, 0.225, -0.030), body, 0)
    p.line([(-0.225, -0.030), (0.225, -0.030)], EDGE, INK, round_ends=False)
    p.fill(vault(0, -0.022, 0.158, 0.245), lit, 0)
    p.fill([(0, -0.022)] + [q for q in vault(0, -0.022, 0.158, 0.245) if q[0] >= -1e-6], shade, 0)
    p.fill(vault(0, -0.022, 0.080, 0.090), INK, 0)
    crest(p, who, 0, 0.140, 0.105)


def voyager(p, who):
    """The ship of a player, seen from the side: stems that rise at both ends, one full sail with the mark, a pennant."""
    body, lit, shade, _ = PLAYERS[who]
    p.fill(rect(-0.013, -0.09, 0.013, 0.250), INK, 0)
    p.fill([(-0.013, 0.205), (-0.013, 0.262), (-0.100, 0.236)], lit, 0)
    keel = curve([(-0.205, 0.045), (-0.165, -0.060), (-0.100, -0.125), (0.0, -0.142), (0.100, -0.125), (0.165, -0.060), (0.205, 0.045)], 6, closed=False)
    p.fill(keel + [(0.150, -0.020), (0.090, -0.046), (0.0, -0.054), (-0.090, -0.046), (-0.150, -0.020)], body, 0)
    p.line([(-0.130, -0.076), (0.0, -0.098), (0.130, -0.076)], 0.017, shade if who != "brown" else "#7a4a30", round_ends=False)
    sail = curve([(-0.112, 0.190), (0.112, 0.190), (0.138, 0.085), (0.108, -0.012), (0.0, 0.002), (-0.108, -0.012), (-0.138, 0.085)], 5)
    p.fill(sail, lit, 0)
    p.line([(-0.122, 0.192), (0.122, 0.192)], 0.022, INK)
    crest(p, who, 0, 0.085, 0.145)


def crew(p, who):
    """One of the crew, with an oar over the shoulder. The anchor is the foot."""
    body, lit, shade, _ = PLAYERS[who]
    p.line([(0.055, 0.02), (0.112, 0.200)], 0.022, "#8a5a34")
    p.fill(place(rect(-0.026, 0, 0.026, 0.115), 0.108, 0.180, 1, -0.31), "#d39a58", 0)
    p.fill([(-0.092, 0), (0.074, 0), (0.054, 0.115), (0.025, 0.150), (-0.043, 0.150), (-0.072, 0.115)], body, 0)
    p.fill([(0.024, 0), (0.074, 0), (0.054, 0.115), (0.025, 0.150), (0.010, 0.150)], shade, 0)
    p.fill(circle(-0.009, 0.188, 0.048), SKIN, 0)
    p.fill(vault(-0.009, 0.194, 0.058, 0.060), lit, 0)
    p.line([(-0.067, 0.194), (0.049, 0.194)], EDGE, INK, round_ends=False)
    crest(p, who, -0.009, 0.068, 0.095)


@sprite("voyages/raider", layer="robber", outline=1.2, shadow=True, halo="voyages/raider-selected")
def raider(p):
    """A lean galley that belongs to nobody: a low hull with a ram, oars out, and two slanted sails."""
    plum, fold = "#2c2233", "#54445f"
    for i in range(5):
        x = -0.135 + i * 0.066
        p.line([(x, -0.085), (x - 0.035, -0.165)], 0.020, "#8a5a34")
    p.fill([(-0.215, 0.030), (-0.175, -0.050), (0.120, -0.050), (0.265, -0.075), (0.150, -0.128), (-0.130, -0.128), (-0.195, -0.075)], plum, 0)
    p.line([(-0.170, -0.078), (0.150, -0.078)], 0.018, VERMILION, round_ends=False)
    for x, s in ((-0.075, 1.0), (0.085, 0.80)):
        p.line([(x, -0.06), (x, 0.13 * s)], 0.018, INK)
        sail = [(-0.115, -0.025), (0.095, 0.225), (0.085, 0.060), (0.045, -0.025)]
        at = lambda q: place(q, x, 0, s)
        p.fill(at(sail), fold, 0)
        p.fill(at([(-0.032, 0.074), (0.024, 0.140), (0.090, 0.110), (0.086, 0.060)]), VERMILION, 0)
        p.line(at(sail), 0.013, INK, closed=True)


for who in PLAYERS:
    for name, draw in (("wharf", wharf), ("voyager", voyager), ("crew", crew)):
        halo = f"voyages/{name}-selected" if who == "blue" else None  # one shape for all colours
        sprite(f"voyages/{name}-{who}", layer="piece", outline=1.2 if name != "crew" else 1.0, shadow=True, halo=halo)(lambda p, draw=draw, who=who: draw(p, who))
