"""Materials of the painted world. Call one to get it: `wood()`, `wood("oak_dark")`, `gold()`.

A material is six things: colour, height (relief, in units), rough, metal, edge (how much the paint is
worn on sharp edges) and cavity (how much paint gathers in hollows). bake.py turns them into pictures.
Patterns follow the attribute `paint_co`, in units, with the long side of each part along Z and another
start for each part, so two planks never look the same. `paint_seed` is a number from 0 to 1 for a part.
Details under 0.01 units cannot be seen in the game. Put the contrast in marks of 0.02 to 0.1.
"""

from functools import wraps

from .nodes import V, attribute, axis, cells, combine, mix, new_tree, node, noise, put, step, stretch
from .palette import linear

MATERIALS = {}  # name: {"colour", "props", "bsdf", "output"}: what bake.py needs


def material(fn):
    """One material for each set of arguments."""

    @wraps(fn)
    def make(*args, **kwargs):
        name = "-".join([fn.__name__, *map(str, args), *(f"{k}={v}" for k, v in sorted(kwargs.items()))])
        if name not in MATERIALS:
            m = new_tree(name)
            finish(m, **fn(attribute("paint_co"), attribute("paint_seed", "Factor"), *args, **kwargs))
        return MATERIALS[name]["material"]

    return make


def shade(colour, k):
    """Darker (k < 1) or lighter, in linear light."""
    return tuple(min(1.0, v * k) for v in linear(colour))


def finish(m, colour, height=None, rough=0.8, metal=0.0, edge=0.5, cavity=1.0, brush=0.12):
    """Brush marks and a slow change of tone on top of the colour, then the wiring."""
    p, seed = attribute("paint_co"), attribute("paint_seed", "Factor")
    if brush:
        marks = noise(stretch(p, 1, 1, 0.22), 42, 3) - 0.5  # along the part, as a brush goes
        tone = (noise(p, 5, 2) - 0.5) + (seed - 0.5) * 0.7
        light = (marks * 1.3 + tone) * brush * 2 + 1
        n = V.tree.nodes.new("ShaderNodeVectorMath")
        n.operation = "SCALE"
        put(n.inputs[0], colour if isinstance(colour, V) else mix(colour, colour, 0.0))
        put(n.inputs["Scale"], light)
        colour = V(n.outputs[0])
        rough = marks * 0.25 + rough
    inputs = {"Base Color": colour, "Roughness": rough, "Metallic": metal}
    if height is not None:
        inputs["Normal"] = node("Bump", 0, Height=height, Distance=1.0, Strength=1.0)
    bsdf = node("BsdfPrincipled", 0, **inputs)
    out = V.tree.nodes.new("ShaderNodeOutputMaterial")
    V.tree.links.new(bsdf.s, out.inputs[0])
    glow = V.tree.nodes.new("ShaderNodeEmission")
    MATERIALS[m.name] = dict(material=m, tree=m.node_tree, bsdf=bsdf.s, output=out.inputs[0], glow=glow, colour=colour, props=combine(edge, rough, metal), cavity=cavity)


# ---- wood and plants ----


@material
def wood(p, seed, colour="oak", worn=1.0):
    """Planks and beams. The grain runs along the part."""
    grain = noise(stretch(p, 1, 1, 0.07), 46, 4, 0.6, 0.6)
    rings = (axis(p, 0) * 95 + noise(stretch(p, 1, 1, 0.12), 12, 2) * 9).sin() * 0.5 + 0.5
    t = grain * 0.65 + rings * 0.35
    c = mix(shade(colour, 0.42), shade(colour, 1.25), step(t, 0.28, 0.72))
    cracks = step(noise(stretch(p, 1, 1, 0.05), 60, 2), 0.66, 0.74)
    return dict(colour=mix(c, shade(colour, 0.2), cracks), height=t * 0.004 - cracks * 0.004, rough=0.72, edge=worn)


@material
def bark(p, seed, colour="bark"):
    ridges = cells(stretch(p, 1, 1, 0.3), 34, "DISTANCE_TO_EDGE")
    t = step(ridges, 0.02, 0.3)
    return dict(colour=mix(shade(colour, 0.4), shade(colour, 1.35), t), height=t * 0.008, rough=0.92, edge=0.4)


@material
def leaves(p, seed, colour="leaf", light="leaf_light"):
    """Crowns of trees and bushes: dabs of light paint over dark."""
    dabs = step(cells(p, 26), 0.55, 0.12)
    c = mix(shade(colour, 0.5), linear(colour), step(noise(p, 14, 2), 0.35, 0.6))
    return dict(colour=mix(c, linear(light), dabs * 0.55), height=dabs * 0.01, rough=0.85, edge=0.7)


@material
def grass(p, seed, colour="grass", dark="grass_dark"):
    """Ground of a meadow."""
    patches = step(noise(p, 4.5, 3), 0.38, 0.62)
    blades = noise(p, 70, 2)
    c = mix(linear(dark), linear(colour), patches * 0.6 + blades * 0.4)
    return dict(colour=c, height=blades * 0.006 + noise(p, 12, 2) * 0.012, rough=0.95, edge=0.3)


@material
def wheat(p, seed, colour="wheat"):
    """Ears and stalks: long marks of gold and brown."""
    t = noise(stretch(p, 1, 1, 0.12), 60, 2)
    return dict(colour=mix(shade(colour, 0.42), shade(colour, 1.2), step(t, 0.3, 0.62)), height=t * 0.008, rough=0.7, edge=0.8)


@material
def thatch(p, seed, colour="straw"):
    """Straw roofs. Long marks follow the part, with dark ends in rows."""
    t = noise(stretch(p, 1, 1, 0.09), 75, 3, 0.7)
    rows = step((axis(p, 2) * 11 + noise(p, 20) * 0.7).fract(), 0.0, 0.3)
    c = mix(shade(colour, 0.35), shade(colour, 1.25), step(t, 0.3, 0.68))
    return dict(colour=mix(shade(colour, 0.3), c, rows * 0.7 + 0.3), height=t * 0.012 + rows * 0.006, rough=0.95, edge=0.6)


@material
def wool(p, seed, colour="wool"):
    curls = step(cells(p, 38), 0.6, 0.1)
    return dict(colour=mix(shade(colour, 0.55), linear(colour), curls * 0.75 + 0.25), height=curls * 0.014, rough=1.0, edge=0.3, brush=0.06)


# ---- earth and stone ----


@material
def soil(p, seed, colour="soil"):
    lumps = noise(p, 26, 4, 0.65)
    return dict(colour=mix(shade(colour, 0.45), shade(colour, 1.2), step(lumps, 0.32, 0.68)), height=lumps * 0.022, rough=0.97, edge=0.35)


@material
def clay(p, seed, colour="clay"):
    """Fired clay: bricks, tiles and pots."""
    soot = step(noise(p, 9, 3), 0.5, 0.75)
    pits = step(cells(p, 48), 0.2, 0.06)
    c = mix(linear(colour), shade("clay_dark", 0.75), soot * 0.6)
    return dict(colour=mix(c, shade(colour, 0.4), pits * 0.5), height=noise(p, 40, 3) * 0.004 - pits * 0.004, rough=0.86, edge=0.75)


@material
def plaster(p, seed, colour="plaster"):
    """Whitewashed walls with stains."""
    stain = step(noise(stretch(p, 1, 1, 0.6), 8, 4), 0.48, 0.75)
    return dict(colour=mix(linear(colour), shade("straw", 0.75), stain * 0.55), height=noise(p, 22, 4) * 0.007, rough=0.92, edge=0.35)


@material
def stone(p, seed, colour="stone", dark="stone_dark"):
    """Rock and masonry, painted by washes and dry brush."""
    t = noise(p, 11, 5, 0.62, 0.4)
    chips = cells(p, 17, "DISTANCE_TO_EDGE")
    crack = step(chips, 0.05, 0.0) * step(noise(p, 6), 0.45, 0.6)
    c = mix(shade(dark, 0.7), shade(colour, 1.2), step(t, 0.34, 0.66))
    return dict(colour=mix(c, shade(dark, 0.3), crack * 0.8), height=t * 0.03 - crack * 0.01, rough=0.88, edge=1.0)


@material
def slate(p, seed, colour="slate"):
    layers = noise(stretch(p, 0.25, 1, 1), 34, 3)
    return dict(colour=mix(shade(colour, 0.55), shade(colour, 1.35), step(layers, 0.3, 0.7)), height=layers * 0.007, rough=0.6, edge=0.95)


@material
def snow(p, seed, colour="snow"):
    drift = noise(p, 9, 2)
    return dict(colour=mix((0.56, 0.68, 0.84), linear(colour), step(drift, 0.25, 0.55)), height=drift * 0.02, rough=0.55, edge=0.1, brush=0.03)


@material
def sand(p, seed, colour="sand"):
    """Wind ripples along Z of the part."""
    ripple = (axis(p, 0) * 62 + noise(p, 5, 2) * 13).sin() * 0.5 + 0.5
    grains = noise(p, 90, 1)
    return dict(colour=mix(shade(colour, 0.68), shade(colour, 1.08), ripple * 0.65 + grains * 0.35), height=ripple * 0.008 + grains * 0.002, rough=0.95, edge=0.2)


@material
def water(p, seed, colour="sea", light="sea_light"):
    """Varnished paint: glossy, with light crests."""
    waves = noise(stretch(p, 1, 0.45, 1), 7, 3, 0.5, 1.2)
    c = mix(shade(colour, 0.6), linear(colour), step(waves, 0.3, 0.55))
    return dict(colour=mix(c, linear(light), step(waves, 0.56, 0.72) * 0.6), height=waves * 0.03, rough=0.18, edge=0.0, brush=0.05)


# ---- made by people ----


@material
def bone(p, seed, colour="bone"):
    veins = noise(stretch(p, 1, 1, 0.15), 24, 3)
    return dict(colour=mix(shade("straw", 0.75), linear(colour), step(veins, 0.22, 0.46)), height=veins * 0.0015, rough=0.38, edge=0.35, brush=0.05)


@material
def painted(p, seed, colour="vermilion", rough=0.6):
    """Plain paint of any colour: cloth, shields, flowers."""
    return dict(colour=linear(colour), height=noise(stretch(p, 1, 1, 0.3), 40, 3) * 0.003, rough=rough, edge=0.8)


@material
def iron(p, seed, colour="iron"):
    """Forged and a little rusty."""
    dents = noise(p, 32, 3)
    rust = step(noise(p, 14, 4), 0.58, 0.74)
    return dict(colour=mix(shade(colour, 1.1), linear("clay_dark"), rust * 0.65), height=dents * 0.006, rough=rust * 0.4 + 0.42, metal=rust * -0.8 + 0.85, edge=0.9)


@material
def gold(p, seed, colour="gold"):
    """Gold leaf: bright, a little crumpled, with red ground showing where it is rubbed."""
    folds = noise(p, 24, 4, 0.6)
    rubbed = step(noise(p, 17, 4), 0.61, 0.72)
    c = mix(shade(colour, 0.8), shade(colour, 1.18), step(folds, 0.35, 0.65))
    return dict(colour=mix(c, shade("clay_dark", 0.9), rubbed * 0.7), height=folds * 0.006, rough=folds * 0.2 + 0.16, metal=rubbed * -0.8 + 1.0, edge=0.5, brush=0.05)


@material
def player(p, seed):
    """The part that carries the player's colour: white, with only brush marks, wear and hollows."""
    return dict(colour=(0.86, 0.86, 0.86), height=noise(stretch(p, 1, 1, 0.25), 38, 3) * 0.004, rough=0.62, edge=0.45, cavity=0.7, brush=0.07)
