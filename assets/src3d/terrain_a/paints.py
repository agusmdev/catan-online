"""The paints of the props: from the shared box where it has one, else mixed here in the same way."""
from common.nodes import attribute, axis, cells, mix, node, noise, step, stretch
from common.paint import bark, clay, iron, material, painted, shade, soil, stone, thatch, water, wood, wool
from common.palette import linear


def mask():
    return attribute("mask", "Factor")


@material
def needles(p, seed, deep="#0f3331", body="#2b6b55", tip="#7fae72"):
    t = mask() + (noise(stretch(p, 1, 1, 0.5), 55, 3) - 0.5) * 0.7
    c = mix(mix(linear(deep), linear(body), step(t, 0.15, 0.55)), linear(tip), step(t, 0.72, 1.05))
    return dict(colour=c, height=noise(p, 60, 2) * 0.012, rough=0.9, edge=0.25, brush=0.10)


@material
def foliage(p, seed, deep="#1f3d1c", body="#4c7c2f", tip="#b3c556"):
    """A crown: shadow below, two greens in clumps, light on what looks up."""
    up = axis(node("NewGeometry", "Normal"), 2)
    clump = noise(p, 13, 2)
    dab = step(cells(p, 30), 0.60, 0.12)
    t = mask() * 0.45 + up * 0.30 + (clump - 0.5) * 0.55 + dab * 0.16
    c = mix(mix(linear(deep), linear(body), step(t, 0.05, 0.42)), linear(tip), step(t, 0.48, 0.92))
    return dict(colour=c, height=dab * 0.014 + clump * 0.01, rough=0.88, edge=0.25, brush=0.06)


@material
def blades(p, seed, low="#4c6b2a", tip="#c9d67a"):
    return dict(colour=mix(linear(low), linear(tip), step(mask(), -0.3, 0.8)), rough=0.9, edge=0.0, cavity=0.1)


@material
def rings(p, seed):
    """A sawn end: pale, with the rings of the years."""
    x, y = axis(p, 0), axis(p, 1)
    r = (x * x + y * y) ** 0.5
    ring = ((r + (noise(p, 30) - 0.5) * 0.006) * 900).sin() * 0.5 + 0.5
    c = mix(linear("#d9a765"), linear("#f3d29a"), ring)
    return dict(colour=c, height=ring * 0.001, rough=0.8, edge=0.5)


@material
def masonry(p, seed, colour="stone", dark="stone_dark"):
    """Field stones set in mortar."""
    gap = step(cells(p, 26, "DISTANCE_TO_EDGE"), 0.03, 0.16)
    tone = noise(p, 15, 3)
    c = mix(shade(dark, 0.9), shade(colour, 1.35), step(tone, 0.3, 0.7))
    return dict(colour=mix(shade(dark, 0.35), c, gap), height=gap * 0.010 + tone * 0.006, rough=0.9, edge=0.9)


@material
def strata(p, seed):
    """Cut clay: beds of red, cream and dark, with the marks of the spade."""
    z = axis(p, 2) + (noise(stretch(p, 1, 1, 0.0), 6, 2) - 0.5) * 0.030
    bed = noise(node("CombineXYZ", 0, X=z * 1.0, Y=0.37, Z=0.11), 34, 1)
    cream = step((z * 13.5 + 0.10).fract(), 0.60, 0.67) - step((z * 13.5 + 0.10).fract(), 0.90, 0.97)
    c = mix(linear("#84301b"), linear("#b9532e"), step(bed, 0.35, 0.65))
    c = mix(c, linear("#f5c994"), cream * 0.95)
    cuts = noise(stretch(p, 1, 1, 0.10), 44, 2)
    c = mix(c, linear("#6e2817"), step(cuts, 0.60, 0.74) * 0.55)
    c = mix(c, linear("#3d150f"), step(mask(), 0.42, 0.0) * 0.6)  # shade at the foot of each step
    return dict(colour=c, height=cuts * 0.012 + cream * 0.004, rough=0.93, edge=0.8)


@material
def ember(p, seed):
    d = noise(p, 40, 2)
    return dict(colour=mix(linear("#2a0f0a"), linear("#ff9a2e"), step(d, 0.42, 0.62)), rough=0.9, edge=0.0, cavity=0.2)


@material
def puff(p, seed):
    curl = step(cells(p, 24), 0.7, 0.1)
    return dict(colour=mix(linear("#c9c3c0"), linear("#fbf6ec"), curl * 0.5 + mask() * 0.5), height=curl * 0.01, rough=1.0, edge=0.1, cavity=0.15, brush=0.04)


@material
def side(p, seed, soil_="#6b432c", top="#4d7a3e"):
    """The cut edge of a tile: a lip of turf over dark earth with stones in it."""
    z = axis(attribute("spot"), 2)
    lip = step(z + (noise(stretch(p, 1, 1, 0.0), 22, 2) - 0.5) * 0.045, -0.040, -0.030)
    pebble = step(cells(p, 17), 0.30, 0.20) * step(noise(p, 6), 0.45, 0.55)
    beds = noise(stretch(p, 0.25, 0.25, 1), 40, 3)
    c = mix(shade(soil_, 0.55), shade(soil_, 1.25), step(beds, 0.3, 0.7))
    c = mix(c, linear("#a99a86"), pebble * 0.75)
    return dict(colour=mix(c, linear(top), lip), height=beds * 0.008 + pebble * 0.008 + lip * 0.010, rough=0.95, edge=0.5)


def all_paints():
    return {
        "needles": needles(), "needles2": needles("#12302a", "#3f7a4c", "#a3b85f"), "leaves": foliage(),
        "leaves2": foliage("#34451a", "#6f8a30", "#d3c55c"), "bark": bark(), "rings": rings(), "wood": wood("oak"), "cut": wood("pine"),
        "handle": wood("#d8a860", worn=0.4), "wheel": wood("oak_dark"), "steel": iron("#aab0ba"), "cream": painted("#f3e6c8"), "cap": painted("#cf3420"),
        "fern": blades("#2f5a2a", "#b4c85a"), "grass": blades("#6f9a3a", "#cddb74"), "dry": blades("#b08a3e", "#f3dc8c"), "reed": blades("#3f6a3a", "#b7bd62"),
        "brick": clay("#b84a2a"), "brick2": clay("#d0703f"), "kiln": clay("#c98a62"), "stones": masonry(), "soot": soil("#2a201d"), "ember": ember(),
        "smoke": puff(), "clay": soil("#b9502e"), "strata": strata(), "claytop": soil("#b8623a"),
        "wool": wool("#f7f0e0"), "black": wool("#3a3138"), "face": painted("#2d2529", 0.8), "pale": painted("#e9d8bd", 0.8),
        "stone": stone("#a9a8a6", "#6d6c70"), "stone2": stone("#c0b49c", "#7d7160"), "withy": wood("#9a7448", worn=0.9), "thatch": thatch(), "water": water("#3f8fb0", "#a8dcdc"),
        "gold": painted("#f6c431"), "violet": painted("#8d62c4"), "white": painted("#fffaf0"), "poppy": painted("#d8402c"),
        "side_forest": side("#5d3d29", "#547a40"), "side_hills": side("#7c3520", "#b8733f"), "side_pasture": side("#74502f", "#7fa444"),
    }
