"""Which paint each colour of this family is. The kit gives every part a colour, and that name is enough:
`OAK` is wood, `ROCKS[0]` is stone. What is in no list is cloth from rough 0.95 on, and else plain paint."""
import carve
from common import paint
from common.nodes import axis, mix, noise, step, stretch
from common.palette import linear

OAK, DARK, PINE, GREY, GREYER = "#94683a", "#4f3422", "#c79a62", "#b3ada2", "#958f86"
OAKS, GREYS = (OAK, "#a87a4a", "#7e5732"), (GREY, "#a29c91", "#c3bdb2")
SHAKES = ("#8f9094", "#7f8186", "#a0a1a4")  # grey boards of a roof
WOODS, SILVER = {DARK, PINE, *OAKS}, {GREYER, *GREYS, *SHAKES}  # painted wood, and wood that nobody ever painted
ROCKS, WARM, SOOTY = ("#9a9ca4", "#85878f", "#aeb0b5"), ("#c2b395", "#aa9b7e", "#d3c6a8"), ("#6b6a70", "#5a595f", "#7b7a80")
PALE = ("#d9cfb8", "#e4dbc7", "#cbbfa6")
KERB = ("#cfbd92", "#dccda6", "#bca97e")  # of sand, not white: it lies on white roads too
STONES = {*ROCKS, *WARM, *SOOTY, *PALE, *KERB}
TILES, SLATES = ("#b4552f", "#c4643c", "#9c4526"), ("#5a6880", "#4c5a70", "#697890")
STRAW, PLASTER, MORTAR, EARTH = "#e0b95f", "#eadcba", "#5c5346", "#7a5c3c"
STRAWS, FRESH = (STRAW, "#d2a84e", "#ecca78"), ("#f2dc9c", "#e6cc86", "#faeab8")  # FRESH: the mill, which must show on every land
LEAF, REED = "#5c8a3c", "#7d8f3e"
IRON, INK, CREAM = "#4a4a52", "#1d1512", "#f0e3c4"
GOLD = "#e3a942"
LAMP, FLAME, TIP, EMBER = carve.LAMP, "#ffb21c", "#ff7a14", "#ee4a1a"
GLASS = {"#d8432e": (1.0, 0.05, 0.02), "#e9b23a": (1.0, 0.42, 0.03), "#2f8f6a": (0.05, 0.62, 0.22), "#2c62b8": (0.05, 0.20, 1.0), "#8a4fb0": (0.42, 0.10, 0.85)}
# What burns by night. Embers are redder than lamps, and the glass of the glazier shines in its colours.
carve.LIGHTS.update({FLAME: (0.95, 0.30, 0.02), TIP: (0.90, 0.13, 0.006), EMBER: (0.80, 0.06, 0.004), **{glass: tuple(v * 0.42 for v in light) for glass, light in GLASS.items()}})
WATER, BANK = "#2f8296", "#b7a27b"


@paint.material
def player_cloth(p, seed, colour):
    """The white of a dyed cloth: soft folds, no grain."""
    folds = noise(stretch(p, 1, 1, 0.2), 30, 3)
    return dict(colour=mix(paint.shade(colour, 0.86), linear(colour), step(folds, 0.3, 0.6)), height=folds * 0.002, rough=0.9, edge=0.7, brush=0.05)


@paint.material
def calm(p, seed, colour, low=0.84, high=1.10, rough=0.88, grain=1.0):
    """Stone, brick, slate and old boards. Every stone is a part of its own, so its edges and joints say what
    it is: on a piece of 60 pixels the clouds of paint.stone() would hide them."""
    cloud = noise(stretch(p, 1, 1, grain), 24, 3)
    return dict(colour=mix(paint.shade(colour, low), paint.shade(colour, high), step(cloud, 0.32, 0.66)), height=cloud * 0.004, rough=rough, edge=0.9, brush=0.16)


@paint.material
def straw(p, seed, colour):
    """Fresh thatch, brighter than that of the fields: small roofs must not turn into a brown spot."""
    t = noise(stretch(p, 1, 1, 0.10), 80, 3, 0.7)
    return dict(colour=mix(paint.shade(colour, 0.72), paint.shade(colour, 1.28), step(t, 0.30, 0.58)), height=t * 0.006, rough=0.95, edge=0.6)


@paint.material
def stream(p, seed):
    """Water that runs. p is not a place but (along the river, from the middle 0 to the shore 1, how much
    it runs 0 to 1): at a corner nothing runs, so the pieces that meet there have the same colour."""
    along, across, runs = axis(p, 0), axis(p, 1), axis(p, 2)
    shore = step(across, 0.58, 1.0)
    c = mix(linear("#1e6a80"), linear("#3b93a0"), step(across, 0.0, 0.75))
    c = mix(c, linear("#8cc7b6"), shore * 0.8)
    lines = noise(stretch(p, 1.6, 7.0, 0), 5, 3, 0.55, 0.6)
    foam = step(lines, 0.56, 0.68) * runs
    c = mix(c, linear("#d5ece2"), foam * 0.75)
    return dict(colour=c, height=lines * runs * 0.006, rough=0.16, edge=0.0, cavity=0.3, brush=0)


@paint.material
def bank(p, seed):
    """Gravel and sand of a shore, the same tone at both ends of each piece."""
    runs = axis(p, 2)
    grit = noise(stretch(p, 1, 1, 0), 62, 3)
    c = mix(linear("#8f7a55"), linear("#cdb98f"), step((grit - 0.5) * (runs * 0.7 + 0.3) + 0.5, 0.32, 0.64))
    return dict(colour=c, height=grit * 0.004, rough=0.95, edge=0.3, brush=0)


def material(key, player):
    colour, metal, rough = key
    if player:
        return player_cloth(colour) if rough >= 0.95 else carve.material(key, True)
    if metal:
        return paint.gold(colour) if colour == GOLD else paint.iron(colour)
    if colour in carve.LIGHTS:
        return paint.painted(colour, rough=rough)
    if colour in SILVER:
        return calm(colour, 0.72, 1.10, grain=0.12)
    if colour in WOODS:
        return paint.wood(colour)
    if colour in STONES or colour in TILES:
        return calm(colour)
    if colour in SLATES:
        return calm(colour, 0.86, 1.16, 0.6)
    if colour == WATER:
        return stream()
    if colour == BANK:
        return bank()
    named = {**dict.fromkeys((*STRAWS, *FRESH), straw), PLASTER: paint.plaster, EARTH: paint.soil, LEAF: paint.leaves, REED: paint.wheat}
    if colour in named:
        return named[colour](colour)
    return carve.cloth(colour) if rough >= 0.95 else paint.painted(colour, rough=rough)
