"""Who is on the way: the caravan, the riders and the wagons. The anchor is the middle of the foot, as for the robber.

`board.caravanas` of the manifest says where that foot goes, seen from the corner or the edge."""
import math

from shared.motifs import crest
from shared.pen import circle, curve, place, rect
from shared.spec import CREAM, GOLD, INK, PLAYERS, VERMILION
from shared.sprite import sprite

LINE = 0.014
WOOD, WOOD_DARK, SKIN = "#b0713c", "#6d3a1c", "#f0cf9c"
MULE, MULE_DARK, FLAME = "#d8cbd0", "#8f8190", "#ffd84d"


def lantern(p, x, y, s=1.0):
    """Hangs from x, y."""
    at = lambda pts: place(pts, x, y, s)
    p.fill(at([(-0.020, -0.014), (0.020, -0.014), (0.033, -0.032), (-0.033, -0.032)]), INK, 0)
    p.fill(at([(-0.029, -0.030), (0.029, -0.030), (0.023, -0.086), (-0.023, -0.086)]), FLAME, LINE)
    p.fill(at(rect(-0.027, -0.098, 0.027, -0.084)), INK, 0)


@sprite("caravanas/caravan", layer="piece", outline=1.2, shadow=True, halo="caravanas/caravan-selected")
def caravan(p):
    """A pale mule in a red cloth, and on its back a pole with three lanterns: the lights are what one sees from afar."""
    for x in (-0.098, -0.050, 0.040, 0.086):
        far = x in (-0.050, 0.040)
        p.fill(rect(x - 0.016, 0, x + 0.016, 0.10), MULE_DARK if far else MULE, 0)
        p.fill(rect(x - 0.018, 0, x + 0.018, 0.018), INK, 0)
    p.line(curve([(-0.112, 0.150), (-0.146, 0.120), (-0.140, 0.060)], 5, closed=False), 0.024, MULE_DARK)
    p.fill(curve([(-0.118, 0.158), (0.0, 0.150), (0.085, 0.160), (0.108, 0.120), (0.090, 0.078), (0.0, 0.066), (-0.100, 0.072), (-0.128, 0.110)], 5), MULE, 0)
    p.fill([(0.050, 0.150), (0.098, 0.262), (0.140, 0.276), (0.212, 0.196), (0.196, 0.164), (0.148, 0.186), (0.112, 0.098)], MULE, 0)  # neck and head
    for x, lean in ((0.104, -0.030), (0.132, 0.006)):  # long ears
        p.fill([(x - 0.015, 0.256), (x + 0.015, 0.262), (x + lean, 0.350)], MULE, 0)
    p.fill([(0.180, 0.226), (0.212, 0.196), (0.196, 0.164), (0.166, 0.178)], MULE_DARK, 0)
    p.dot(0.146, 0.232, 0.012)
    p.line([(0.098, 0.262), (0.128, 0.176)], 0.017, VERMILION, round_ends=False)
    p.line([(-0.022, 0.15), (-0.022, 0.440)], 0.026, WOOD_DARK)
    p.fill([(-0.108, 0.176), (0.062, 0.176), (0.056, 0.052), (-0.102, 0.052)], VERMILION, LINE)
    p.fill(rect(-0.104, 0.052, 0.058, 0.078), GOLD, 0.010)
    p.line([(-0.160, 0.352), (0.116, 0.352)], 0.026, WOOD_DARK)
    lantern(p, -0.156, 0.356, 1.35)
    lantern(p, 0.112, 0.356, 1.35)
    lantern(p, -0.022, 0.500, 1.50)
    p.shift(-0.020, 0, 0.76)


def rider(p, who):
    """A horse under a long cloth in the colour of its player, and who rides it."""
    body, lit, shade, _ = PLAYERS[who]
    horse, dark = "#d9b98a", "#8a5a36"
    for x in (-0.092, -0.048, 0.040, 0.078):
        p.fill(rect(x - 0.012, 0, x + 0.012, 0.09), dark if x in (-0.048, 0.040) else horse, 0)
        p.fill(rect(x - 0.014, 0, x + 0.014, 0.015), INK, 0)
    p.fill(curve([(-0.112, 0.150), (-0.142, 0.110), (-0.136, 0.045), (-0.120, 0.075)], 5), dark, 0)  # tail
    head = [(0.040, 0.160), (0.082, 0.252), (0.120, 0.274), (0.192, 0.202), (0.178, 0.168), (0.136, 0.186), (0.112, 0.090)]
    p.fill(head, horse, 0)
    p.fill([(0.090, 0.252), (0.122, 0.262), (0.110, 0.312)], horse, 0)
    p.line(curve([(0.048, 0.180), (0.074, 0.236), (0.098, 0.268)], 5, closed=False), 0.028, dark, round_ends=False)
    p.dot(0.128, 0.234, 0.010)
    p.line([(0.150, 0.244), (0.140, 0.186)], 0.013, INK, round_ends=False)
    hem = [(0.098, 0.048), (0.066, 0.034), (0.034, 0.048), (0.002, 0.034), (-0.030, 0.048), (-0.062, 0.034), (-0.094, 0.048), (-0.122, 0.038)]
    p.fill([(-0.116, 0.158), (0.062, 0.166), (0.092, 0.150)] + hem, body, LINE)
    p.fill([(-0.070, 0.155), (0.030, 0.155), (0.026, 0.245), (-0.052, 0.245)], lit, LINE)  # coat
    p.fill([(-0.022, 0.155), (0.030, 0.155), (0.026, 0.240), (-0.012, 0.240)], shade, 0)
    p.line([(-0.008, 0.212), (0.050, 0.182), (0.090, 0.190)], 0.026, INK)
    p.line([(-0.008, 0.212), (0.050, 0.182)], 0.012, lit)
    p.fill(circle(-0.013, 0.274, 0.036), SKIN, LINE)
    p.fill([(-0.066, 0.282), (0.046, 0.282), (0.018, 0.330), (-0.036, 0.330)], body, LINE)  # hat with a brim
    crest(p, who, -0.018, 0.100, 0.115)
    p.shift(-0.012, 0, 0.78)


def wheel(p, x, y, r):
    p.fill(circle(x, y, r), INK, 0)
    p.fill(circle(x, y, r * 0.76), "#dcae72", 0)
    for k in range(3):
        a = math.pi * k / 3 + 0.3
        p.line([(x - r * 0.75 * math.cos(a), y - r * 0.75 * math.sin(a)), (x + r * 0.75 * math.cos(a), y + r * 0.75 * math.sin(a))], 0.012, INK, round_ends=False)
    p.dot(x, y, r * 0.24)


def wagon(p, who):
    """Two wheels, a wooden bed and a cloth on hoops in the colour of its player."""
    body, lit, shade, _ = PLAYERS[who]
    p.line([(0.10, 0.075), (0.182, 0.052)], 0.026, WOOD_DARK)
    top = curve([(-0.128, 0.105), (-0.150, 0.215), (-0.070, 0.252), (0.055, 0.252), (0.145, 0.225), (0.118, 0.105)], 6, closed=False)
    p.fill(top, body, 0)
    p.fill(curve([(0.078, 0.105), (0.082, 0.246), (0.118, 0.240), (0.145, 0.225), (0.118, 0.105)], 5, closed=False), shade, 0)
    p.line(curve([(0.075, 0.105), (0.086, 0.18), (0.082, 0.248)], 5, closed=False), 0.013, INK, round_ends=False)
    p.fill(rect(-0.140, 0.062, 0.130, 0.112), WOOD, LINE)
    p.line([(-0.132, 0.087), (0.122, 0.087)], 0.010, WOOD_DARK, round_ends=False)
    crest(p, who, -0.032, 0.180, 0.112)
    wheel(p, -0.078, 0.050, 0.052)
    wheel(p, 0.072, 0.050, 0.052)
    p.shift(-0.010, 0, 0.84)


for who in PLAYERS:
    halo = lambda kind, who=who: f"caravanas/{kind}-selected" if who == "blue" else None  # one shape for all colours
    sprite(f"caravanas/rider-{who}", layer="piece", outline=True, shadow=True, halo=halo("rider"))(lambda p, who=who: rider(p, who))
    sprite(f"caravanas/wagon-{who}", layer="piece", outline=True, shadow=True, halo=halo("wagon"))(lambda p, who=who: wagon(p, who))
