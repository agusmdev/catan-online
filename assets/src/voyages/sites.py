"""The three sites without a people: den, grove and infirmary. A site is no land hex, so its ground is a colour
that no terrain has."""
import math

from shared.motifs import tuft
from shared.pen import curve, place, rect
from shared.spec import CREAM, GOLD, INK, WALL_SHADE
from shared.sprite import sprite
from shared.tile import SIDE, frame
from voyages.motifs import LEAF, NIGHT, crescent, flame, ground, moonbloom, plaque

ROCK, ROCK_LIT, ROCK_DARK = "#54463f", "#7d6a5c", "#372c2b"


@sprite("voyages/den", layer="tile", clip=True)
def den(p):
    """Two crags with a watchfire on each and a palisade between them. The middle is free for the disc, and the
    foot for the crews that wait: spec.DEN."""
    ground(p, "#b39c86")
    for s in (-1, 1):
        x = s * SIDE
        crag = [(-0.155, -0.16), (-0.135, 0.02), (-0.085, 0.055), (-0.075, 0.150), (0.070, 0.150), (0.085, 0.03), (0.130, 0.0), (0.155, -0.16)]
        p.fill(place(crag, x, 0, 1, 0, s > 0), ROCK)
        p.fill(place([(-0.075, 0.150), (0.0, 0.150), (-0.020, 0.02), (-0.045, -0.16), (-0.155, -0.16), (-0.135, 0.02), (-0.085, 0.055)], x), ROCK_LIT, 0)
        p.line(place(crag, x, 0, 1, 0, s > 0), closed=True)
        flame(p, x, 0.150, 0.165)
    for i in range(-5, 6):  # stakes, taller towards the crags
        x, h = i * 0.077, 0.155 + 0.004 * i * i
        p.fill([(x - 0.034, -0.27), (x + 0.034, -0.27), (x + 0.034, -0.27 + h), (x, -0.215 + h), (x - 0.034, -0.27 + h)], "#8a5a34", 0.018)
    p.line([(-0.46, -0.150), (0.46, -0.150)], 0.030, INK, round_ends=False)
    p.line([(-0.46, -0.150), (0.46, -0.150)], 0.012, "#c98d4c", round_ends=False)
    p.fill([(-0.5, -0.24), (0.5, -0.24), (0.5, -0.5), (-0.5, -0.5)], "#cbb59c", 0)
    p.line([(-0.46, -0.24), (0.46, -0.24)])
    frame(p)


@sprite("voyages/grove", layer="tile", clip=True)
def grove(p):
    """Night in a garden: three moonblooms open under the moon."""
    ground(p, NIGHT)
    p.fill([(-0.5, -0.09), (-0.2, -0.045), (0.2, -0.045), (0.5, -0.09), (0.5, -0.5), (-0.5, -0.5)], "#3a5a66", 0)
    p.fill(crescent(0.0, 0.335, 0.075), "#ffe9a3", 0.016)
    for x, y in ((-0.17, 0.305), (0.18, 0.315), (-0.34, 0.235), (0.35, 0.225)):
        p.dot(x, y, 0.013, "#ffe9a3")
    for x, y, s in ((-0.295, 0.005, 0.27), (0.295, 0.005, 0.27), (0.0, 0.075, 0.36)):
        p.line([(x, y - 0.05), (x, -0.21)], 0.030, INK)
        p.line([(x, y - 0.05), (x, -0.21)], 0.014, LEAF)
        for k in (-1, 1):
            p.fill(place(curve([(0, 0), (0.05, 0.085), (0.02, 0.18), (-0.045, 0.085)], 5), x, -0.215, 0.92, -k * 0.85), LEAF, 0.018)
        moonbloom(p, x, y, s)
    plaque(p)
    frame(p)


@sprite("voyages/infirmary", layer="tile", clip=True)
def infirmary(p):
    """The House of Healing: a white hall with a dome and an open arcade, the flower over its door, herbs in beds."""
    ground(p, "#a8d3bf")
    p.fill([(-0.5, -0.155), (0.5, -0.155), (0.5, -0.5), (-0.5, -0.5)], "#cfe6c4", 0)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.13, s * 0.395))
        p.fill(rect(x0, -0.16, x1, 0.045), CREAM)
        p.fill(rect(x0 - 0.012, 0.035, x1 + 0.012, 0.085), "#5b9fb0")
        for k in (0.205, 0.315):
            p.fill([(s * k - 0.034, -0.16), (s * k + 0.034, -0.16)] + [(s * k + 0.034 * math.cos(a), -0.055 + 0.040 * math.sin(a)) for a in [math.pi * i / 8 for i in range(9)]], "#3e6f80", 0.014)
    p.fill(rect(-0.155, -0.16, 0.155, 0.155), "#fffaf0")
    p.fill([(0.175 * math.cos(a), 0.150 + 0.165 * math.sin(a)) for a in [math.pi * i / 24 for i in range(25)]], "#5b9fb0")
    p.fill([(0.02 + 0.13 * math.cos(a), 0.158 + 0.140 * math.sin(a)) for a in [math.pi / 2 * i / 10 for i in range(11)]] + [(0.02, 0.158)], "#3f8194", 0)
    p.line([(0, 0.315), (0, 0.375)], 0.022)
    p.dot(0, 0.375, 0.022, GOLD, 0.012)
    moonbloom(p, 0, 0.058, 0.165, 0.013)
    p.fill([(-0.056, -0.16), (0.056, -0.16)] + [(0.056 * math.cos(a), -0.095 + 0.056 * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]], INK, 0)
    for s in (-1, 1):  # two beds of herbs along the path
        p.fill([(s * 0.075, -0.225), (s * 0.355, -0.225), (s * 0.235, -0.335), (s * 0.075, -0.335)], "#8a5f43", 0.018)
        for x, y in ((0.125, -0.315), (0.205, -0.315), (0.135, -0.26), (0.215, -0.26), (0.295, -0.26)):
            tuft(p, s * x, y - 0.005, "#a5cb5e", 0.75)
    p.fill([(-0.040, -0.17), (0.040, -0.17), (0.055, -0.46), (-0.055, -0.46)], WALL_SHADE, 0)
    frame(p)
