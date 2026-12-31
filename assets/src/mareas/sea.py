"""What stands out at sea. The anchor is the middle of the sea hex.

    sea/lighthouse-dark, sea/lighthouse-<colour>    nobody lit it, or this player did
    sea/lair, sea/lair-fallen                       the den of the corsair, and what is left of it
"""
import math

from shared.motifs import crest
from shared.pen import circle, curve, place, rect
from shared.spec import GOLD, INK, PLAYERS, VERMILION
from shared.sprite import sprite

STONE, STONE_LIT, STONE_DARK = "#b9ab95", "#ded3bd", "#8a7b69"
ROCK, ROCK_LIT, ROCK_DARK = "#7c6a78", "#a08d97", "#54465a"
FOAM = "#e6f4ee"
EDGE = 0.016


def reef(p, w, y):
    """Foam and the rock that something stands on."""
    p.fill(curve([(-w - 0.055, y - 0.012), (-w * 0.5, y + 0.035), (w * 0.5, y + 0.035), (w + 0.055, y - 0.012), (w * 0.62, y - 0.062), (0, y - 0.075), (-w * 0.62, y - 0.062)], 5), FOAM, 0)
    p.fill([(-w, y - 0.012), (-w * 0.72, y + 0.066), (-w * 0.30, y + 0.050), (0, y + 0.092), (w * 0.45, y + 0.052), (w * 0.80, y + 0.060), (w, y - 0.012), (w * 0.5, y - 0.045), (-w * 0.5, y - 0.045)], ROCK, 0.014)
    p.fill([(w * 0.1, y - 0.042), (w * 0.45, y + 0.046), (w * 0.80, y + 0.054), (w * 0.97, y - 0.012), (w * 0.5, y - 0.040)], ROCK_DARK, 0)


def lighthouse(p, who=None):
    body, lit, shade, _ = PLAYERS[who] if who else (STONE, STONE_LIT, STONE_DARK, INK)
    if who:  # eight rays, so that a light is a light in grey too
        for i in range(8):
            a = math.pi * i / 4 + math.pi / 8
            p.fill(place([(0.125, -0.026), (0.235 if i % 2 else 0.205, 0), (0.125, 0.026)], 0, 0.205, 1, a), "#ffd23f", 0)
    reef(p, 0.195, -0.260)
    tower = [(-0.112, -0.215), (0.112, -0.215), (0.070, 0.125), (-0.070, 0.125)]
    p.fill(tower, lit, 0)
    p.fill([(0.040, -0.215), (0.112, -0.215), (0.070, 0.125), (0.026, 0.125)], shade, 0)
    if who:
        crest(p, who, -0.006, -0.010, 0.128)
    else:
        for y, x in ((-0.115, -0.040), (0.020, -0.015), (-0.050, 0.020)):  # bare stone, and moss
            p.line([(x - 0.030, y), (x + 0.030, y)], 0.015, STONE_DARK, round_ends=False)
    p.fill([(-0.032, -0.215), (0.032, -0.215), (0.032, -0.135), (0, -0.108), (-0.032, -0.135)], INK, 0)
    p.fill(rect(-0.100, 0.118, 0.100, 0.150), body if who else STONE_DARK, 0.012)
    p.fill(rect(-0.062, 0.150, 0.062, 0.258), "#ffe88a" if who else "#3a3148", 0.014)
    if who:
        p.fill(curve([(0, 0.160), (0.034, 0.180), (0.020, 0.215), (0, 0.248), (-0.020, 0.215), (-0.034, 0.180)], 5), "#f08a1c", 0)
    else:
        p.line([(0, 0.152), (0, 0.256)], 0.012, "#7a6f86", round_ends=False)
    p.fill([(-0.092, 0.255), (0.092, 0.255), (0, 0.345)], GOLD if who else STONE_DARK, 0.014)


sprite("sea/lighthouse-dark", layer="ship", outline=1.0, shadow=True)(lighthouse)
for who in PLAYERS:
    sprite(f"sea/lighthouse-{who}", layer="ship", outline=1.0, shadow=True)(lambda p, who=who: lighthouse(p, who))


def crag(p, pts, light):
    p.fill(pts, ROCK, 0.016)
    p.fill(light, ROCK_LIT, 0)


@sprite("sea/lair", layer="ship", outline=1.0, shadow=True)
def lair(p):
    """An arch of rock with a mouth of black water, stakes in front of it and a watch fire on top."""
    p.fill(curve([(-0.43, -0.215), (-0.25, -0.165), (0.25, -0.165), (0.43, -0.215), (0.24, -0.285), (0, -0.300), (-0.24, -0.285)], 5), FOAM, 0)
    arch = [(-0.375, -0.215), (-0.360, 0.020), (-0.300, 0.075), (-0.285, 0.225), (-0.215, 0.330), (-0.165, 0.215), (-0.070, 0.165), (0.030, 0.205), (0.090, 0.150), (0.150, 0.245), (0.235, 0.375), (0.290, 0.190), (0.330, 0.080), (0.375, 0.030), (0.385, -0.215), (0.20, -0.250), (-0.20, -0.250)]
    p.fill(arch, ROCK, 0)
    p.fill([(-0.365, -0.205), (-0.350, 0.025), (-0.290, 0.080), (-0.275, 0.225), (-0.215, 0.318), (-0.205, 0.100), (-0.250, -0.215)], ROCK_LIT, 0)
    p.fill([(0.235, 0.362), (0.282, 0.190), (0.322, 0.085), (0.367, 0.035), (0.377, -0.205), (0.265, -0.228), (0.240, 0.090)], ROCK_DARK, 0)
    mouth = [(-0.205, -0.245)] + curve([(-0.215, -0.120), (-0.165, 0.035), (0, 0.095), (0.165, 0.035), (0.215, -0.120)], 6, closed=False) + [(0.205, -0.245), (0, -0.268)]
    p.fill(mouth, "#17101f", 0.016)
    for s in (-1, 1):
        p.fill(curve([(s * 0.035, -0.045), (s * 0.075, -0.010), (s * 0.120, -0.022), (s * 0.080, -0.058)], 5), "#ffb52e", 0)
    for x, h in ((-0.165, 0.100), (-0.095, 0.075), (0.095, 0.080), (0.165, 0.105)):  # stakes
        p.fill([(x - 0.022, -0.275), (x + 0.022, -0.275), (x + 0.020, -0.275 + h), (x, -0.235 + h), (x - 0.020, -0.275 + h)], "#b9773c", 0.012)
    p.fill(rect(-0.011, 0.16, 0.011, 0.375), "#7d4a22", 0)  # the red rag of the corsair
    p.fill([(0.011, 0.265), (0.150, 0.290), (0.100, 0.320), (0.155, 0.365), (0.011, 0.372)], VERMILION, 0.012)


@sprite("sea/lair-fallen", layer="ship", outline=1.0, shadow=True)
def lair_fallen(p):
    """The same rock without its arch: two stumps that lean apart, open water where the den was, and the snapped pole."""
    p.fill(curve([(-0.43, -0.215), (-0.25, -0.150), (0.25, -0.150), (0.43, -0.215), (0.24, -0.285), (0, -0.300), (-0.24, -0.285)], 5), FOAM, 0)
    p.fill([(-0.375, -0.215), (-0.360, 0.020), (-0.300, 0.075), (-0.285, 0.150), (-0.235, 0.120), (-0.205, 0.165), (-0.130, 0.060), (-0.175, 0.010), (-0.205, -0.120), (-0.185, -0.235), (-0.27, -0.245)], ROCK, 0.014)
    p.fill([(-0.363, -0.205), (-0.348, 0.018), (-0.290, 0.070), (-0.270, -0.050), (-0.285, -0.225)], ROCK_LIT, 0)
    p.fill([(0.385, -0.215), (0.375, -0.020), (0.310, 0.030), (0.270, -0.020), (0.215, 0.050), (0.150, -0.030), (0.190, -0.090), (0.195, -0.235), (0.28, -0.245)], ROCK, 0.014)
    p.fill([(0.375, -0.208), (0.365, -0.025), (0.312, 0.012), (0.290, -0.110), (0.300, -0.228)], ROCK_DARK, 0)
    for x, y, s, c in ((-0.105, -0.215, 0.058, ROCK_LIT), (0.115, -0.205, 0.062, ROCK), (0.030, -0.250, 0.040, ROCK_DARK)):  # what was the arch
        p.fill([(x - s, y - s * 0.7), (x + s, y - s * 0.7), (x + s * 0.8, y + s * 0.4), (x + s * 0.1, y + s * 0.9), (x - s * 0.8, y + s * 0.5)], c, 0.012)
    p.fill([(-0.040, -0.225), (-0.012, -0.225), (0.066, 0.075), (0.050, 0.048), (0.036, 0.085)], "#7d4a22", 0)
    p.fill([(0.018, -0.010), (0.045, 0.062), (0.118, 0.020), (0.128, -0.060), (0.092, -0.040), (0.076, -0.108), (0.044, -0.060)], VERMILION, 0.012)
