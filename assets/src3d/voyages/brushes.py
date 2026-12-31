"""The paints of the voyages. terrain_a/paints.py has those of wood, leaves, stone and thatch; here is the rest."""
from common.nodes import axis, cells, mix, noise, step, stretch
from common.paint import iron, material, painted, shade, soil, stone, thatch, water, wood
from common.palette import linear
from paints import all_paints as land_paints
from paints import blades, foliage, mask, masonry, side


@material
def player_tone(p, seed, tone=0.86, boards=0.0):
    """The player's colour: white in the file, a little darker for walls and decks. `boards` in units: the
    width of planks, that run along Z of the part and show as grooves."""
    height = noise(stretch(p, 1, 1, 0.25), 38, 3) * 0.004
    light = 1.0
    if boards:
        at = (axis(p, 0) + axis(p, 1)) * (1 / boards)
        groove = step((at.fract() - 0.5).abs(), 0.40, 0.47)
        height = height - groove * 0.006
        light = groove * -0.42 + 1.0
    return dict(colour=mix((0, 0, 0), (tone,) * 3, light), height=height, rough=0.66, edge=0.45, cavity=0.75, brush=0.07)


@material
def stripes(p, seed, *colours, every=0.05):
    """Woven cloth: bands across Z of the part, with a thread between them."""
    at = (axis(p, 2) * (1 / (every * len(colours)))).fract() * len(colours)
    c = linear(colours[0])
    for i, colour in enumerate(colours[1:], 1):
        c = mix(c, linear(colour), step(at, i - 0.05, i + 0.05))
    thread = step((at.fract() - 0.5).abs(), 0.40, 0.46)
    weave = noise(stretch(p, 1, 1, 0.4), 90, 1)
    return dict(colour=mix(c, shade("ink", 1.4), thread * 0.30), height=weave * 0.003 - thread * 0.002, rough=0.92, edge=0.35, brush=0.06)


@material
def shingles(p, seed, colour="slate", rows=0.045):
    """Roofs of split wood or slate: rows across Z of the part, each with a shadow under its edge."""
    z = axis(p, 2) * (1 / rows) + noise(p, 9) * 0.25
    row = z.fract()
    cut = step(cells(stretch(p, 1, 1, 0.0), 26, "DISTANCE_TO_EDGE"), 0.0, 0.10)
    tone = noise(stretch(p, 1, 1, 0.3), 21, 2)
    c = mix(shade(colour, 0.62), shade(colour, 1.35), step(tone, 0.34, 0.66))
    dark = step(row, 0.22, 0.0) * 0.75 + (cut * -1 + 1) * 0.12
    return dict(colour=mix(c, shade(colour, 0.22), dark.min(1.0)), height=row * 0.007 + cut * 0.003, rough=0.8, edge=0.8)


@material
def sailcloth(p, seed, colour="#6a5a5c", stain="#33272c"):
    """Old canvas that has seen smoke and salt."""
    seams = step((axis(p, 0) * 13).fract(), 0.09, 0.0)
    blot = step(noise(p, 9, 3), 0.42, 0.66)
    c = mix(linear(colour), linear(stain), blot * 0.75)
    return dict(colour=mix(c, linear("#1e171b"), seams * 0.55), height=noise(p, 34, 2) * 0.003 + seams * 0.002, rough=0.95, edge=0.5)


@material
def petal(p, seed, heart="#cfe0f2", tip="#fffdf4"):
    """Moonbloom: white with a cool heart, matt, so that the light of night keeps it pale."""
    return dict(colour=mix(linear(heart), linear(tip), step(mask(), 0.05, 0.7)), rough=0.75, edge=0.0, cavity=0.25, brush=0.02)


@material
def mist(p, seed, rim="#a3aeb6", top="#eceae4"):
    """Low mist, blue at its rim. It is never as white as snow."""
    curl = noise(p, 13, 3)
    return dict(colour=mix(linear(rim), linear(top), step(mask() + (curl - 0.5) * 0.5, 0.45, 0.95)), height=curl * 0.008, rough=1.0, edge=0.05, cavity=0.3, brush=0.03)


@material
def vellum_edge(p, seed):
    """The cut side of an uncharted tile: a stack of blank sheets on a pale board."""
    sheets = noise(stretch(p, 0.06, 0.06, 1), 95, 2)
    board = step(axis(p, 2), -0.052, -0.060)
    c = mix(shade("#cbbd9f", 0.55), linear("#e8dfca"), step(sheets, 0.3, 0.62))
    return dict(colour=mix(c, mix(shade("#a98d68", 0.6), linear("#c0a47c"), step(noise(stretch(p, 0.1, 0.1, 1), 40, 2), 0.3, 0.7)), board), height=sheets * 0.007, rough=0.9, edge=0.4)


def all_paints():
    ours = {
        # the player
        "player": player_tone(0.90), "player_roof": player_tone(0.90, 0.050), "player_wall": player_tone(0.74, 0.044), "player_hull": player_tone(0.80, 0.036), "player_deck": player_tone(0.36, 0.034),
        "player_dark": player_tone(0.16), "player_beam": player_tone(0.94),
        # cargo and people
        "box_wood": wood("#d9a862", worn=0.6), "rope": painted("#f0dcae", 0.9), "skin": painted("#c98f63", 0.7), "skin2": painted("#8a5a3c", 0.7), "linen": painted("#f6eedb", 0.9),
        "teal": painted("#1f8f94", 0.85), "rust": painted("#c2452a", 0.85), "ochre": painted("#e8a72c", 0.85), "indigo": painted("#2f4a94", 0.85), "coral": painted("#f0673f", 0.8),
        "madder": painted("#a8323a", 0.85), "plum": painted("#74427c", 0.85), "pot": painted("#28587c", 0.45), "brass": painted("#f2b437", 0.35), "petal": petal(), "heart": painted("#f7d66a", 0.8),
        # raiders
        "tar": wood("#4a3a3c", worn=1.4), "tar_deck": wood("#64504a"), "rag": sailcloth(), "rag2": sailcloth("#7d3a34", "#3a2024"), "iron": iron(), "lamp": painted("#ffbf4a", 0.6),
        "crag": stone("#7b7672", "#2f2c2e"), "crag2": stone("#948a80", "#453f3d"), "scrub": foliage("#1c2a26", "#3f5746", "#7f8c5a"),
        # roofs and walls
        "roof_teal": shingles("#2f8d96"), "roof_blue": shingles("#6d93b8"), "roof_saffron": shingles("#dc9a2c"), "roof_slate": shingles("#5a6076"), "white_wall": painted("#f3ecdc", 0.92), "wash": painted("#e6ddcb", 0.95),
        "pale_stone": masonry("#d8ccb8", "#94897c"), "boards": wood("#b98552"), "boards_pale": wood("#ddb987", worn=0.5), "beam": wood("#6e4a2e"), "cream_stone": stone("#e3d8c4", "#a3988a"),
        "cloth_oskani": stripes("#b23a34", "#f0d9a4", "#e09a2f", "#f0d9a4", every=0.034), "cloth_blue": stripes("#2f5c8f", "#f3e3bd", every=0.036), "cloth_gold": stripes("#e2a22f", "#b5412f", "#f3e3bd", every=0.030),
        "mat_roof": stripes("#a9402f", "#d99a45", "#a9402f", "#f0d5a0", every=0.030),
        # gardens and waters
        "sea_water": water("#2f8fa3", "#a5e2da"), "deep_water": water("#1c4a5c", "#4f94a0"), "moon_water": water("#26507a", "#dcefff"), "willow": foliage("#3d7078", "#8fc2b4", "#e6f4dc"), "pale_bark": wood("#d8d6cc", worn=0.4),
        "turf": foliage("#6f8a2c", "#9dbb3f", "#cbd860"), "orchard": foliage("#274c1e", "#4f8a34", "#a9cc55"), "bed": soil("#7d5635"), "cabbage": foliage("#2c6a56", "#6fb58a", "#cdeac0"), "squash": painted("#ee7f22", 0.6),
        "herb": foliage("#3a5a3a", "#6d9a5f", "#b9cf8f"), "lavender": blades("#5a6f4a", "#a58ad8"), "heather": foliage("#46344c", "#7d4f7c", "#b07fae"), "night_grass": blades("#1d4a4c", "#7fb9a8"),
        "straw_hive": thatch("#d9b062"), "mist": mist(), "mist_low": mist("#8695a1", "#c3cbcf"),
        # the cut sides of the tiles
        "side_uncharted": vellum_edge(), "side_den": side("#332d2c", "#4a4542"), "side_grove": side("#33353f", "#2f6a63"), "side_infirmary": side("#a08e70", "#3f9fae"),
        "side_nerevi": side("#a58a62", "#e3cd9d"), "side_oskani": side("#7a4028", "#c98a4e"), "side_veluma": side("#5d3f28", "#7fae3c"), "side_tirrun": side("#56505c", "#8f7f96"),
    }
    return land_paints() | ours
