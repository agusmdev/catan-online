"""The sounds of Mareas. Their limits are in mareas.toml.

Everything here is wet: wood that knocks on water, rope that creaks, drops that fall back. The corsair is the same
sea from a dark place, and what is won has gut strings, as in the base game.
"""

import numpy as np

import synth as s


# ---- What the sea is made of ----


def drop(seed, pitch):
    """A bubble that closes under a drop: its tone climbs while it dies."""
    t = s.seconds(0.1)
    climb = pitch * (1 + 7.0 * t)
    return np.sin(2 * np.pi * np.cumsum(climb) / s.RATE + seed) * np.exp(-t / 0.017) * (1 - np.exp(-t / 0.0015))


def splash(length, seed, deep=0.5):
    """Something heavy meets the water: a dull push, spray that opens and falls, and drops after it."""
    t = s.seconds(length)
    push = s.band(s.noise(length, seed), 190, 780, 1.6) * np.exp(-t / 0.075) * (1 - np.exp(-t / 0.006))
    spray = s.band(s.noise(length, seed + 1), 700, 3000, 1.3) * s.rises(length, 0.14, 0.8, 1.9)
    random = np.random.default_rng(seed + 2)
    drops = [(random.uniform(0.09, max(0.1, length - 0.1)), random.uniform(0.25, 0.6), drop(i, random.uniform(430, 1050))) for i in range(6)]
    return push / s.rms(push) * deep * 0.16 + spray / s.rms(spray) * 0.10 + s.mix(length, *drops) * 0.20


def wash(length, seed, up=0.4, down=0.5):
    """Water that runs along a hull."""
    water = s.band(s.noise(length, seed), 330, 1900, 1.2)
    ripple = 0.7 + 0.3 * np.sin(2 * np.pi * 7.5 * s.seconds(length) + seed)
    return water / s.rms(water) * ripple * s.rises(length, up, down) * 0.10


def creak(length, seed, pitch=520, first=26, last=58):
    """Rope that takes weight on a block of wood: it sticks and slips, faster and faster."""
    random = np.random.default_rng(seed)
    parts, at, i = [], 0.0, 0
    while at < length - 0.06:
        way = at / length
        parts.append((at, (0.35 + 0.65 * np.sin(np.pi * min(1, way + 0.12))) * random.uniform(0.7, 1.0), s.wood(0.06, seed + 5 + i, pitch=pitch * (1 + 0.28 * way), body=210, hard=0.35, boom=0.3, dry=0.012)))
        at += random.uniform(0.85, 1.15) / (first + (last - first) * way)
        i += 1
    return s.mix(length, *parts)


def canvas(length, seed, up=0.2, down=0.6):
    """A sail that fills: one deep clap of cloth, and what is left of the wind in it."""
    t = s.seconds(length)
    clap = s.band(s.noise(length, seed), 200, 1300, 1.5) * np.exp(-((t - length * up) ** 2) / 0.0009)
    return s.cloth(length, seed + 1, up, down) * 1.5 + clap / np.max(np.abs(clap)) * 0.34


# ---- Ships ----


def ship_build():
    """A hull knocks on the slip, slides, and lies on the water."""
    knock = s.wood(0.3, 1001, pitch=430, body=135, hard=0.45, boom=1.0, dry=0.045)
    slide = s.grains(0.2, 1005, 900, 350, 1900, 0.004)
    slide = slide / s.rms(slide) * s.rises(0.2, 0.4, 0.4) * 0.09
    afloat = s.wood(0.3, 1011, pitch=330, body=120, hard=0.1, boom=1.2, dry=0.05)
    return s.in_hall(s.mix(0.78, (0, 0.8, knock), (0.07, 1.0, slide), (0.24, 1.5, splash(0.5, 1021, 0.8)), (0.25, 0.55, afloat)), 61, 0.09)


def ship_move():
    """Rope runs, the sail fills, and the water starts to pass."""
    return s.in_hall(s.mix(0.79, (0, 1.0, creak(0.3, 1031)), (0.2, 1.2, canvas(0.42, 1101, 0.25)), (0.3, 1.0, wash(0.48, 1105, 0.35, 0.6))), 62, 0.08)


def corsair():
    """Out of the dark: two strokes of many oars, a drum under each, and the old wood complains."""
    parts = []
    for i, (at, size) in enumerate([(0.0, 0.85), (0.36, 1.0)]):
        beat = s.drum(0.4, 1111 + i, 104) * 0.35
        oars = sum(np.roll(s.wood(0.3, 1121 + i * 9 + k, pitch=300 + 45 * k, body=118, hard=0.2, boom=0.9, dry=0.045), int(0.013 * k * s.RATE)) for k in range(3))
        parts += [(at, size, beat), (at, size * 0.45, oars), (at + 0.05, size * 1.1, splash(0.32, 1141 + i * 7, 0.9))]
    dark = s.band(s.mix(0.79, *parts), 90, 1900, 1.4)
    return s.in_hall(dark + s.mix(0.79, (0.17, 0.55, creak(0.2, 1161, 340, 22, 34))), 63, 0.26, 0.4)


def ship_captured():
    """Two hooks bite into a gunwale, the rope between the hulls takes the weight, and they knock together."""
    hooks = [(at, size, s.steel(0.16, 1201 + i * 6, pitch=900 + 170 * i, decay=0.03) + s.wood(0.16, 1203 + i * 6, pitch=520, body=170, hard=0.8, boom=0.5, dry=0.02)) for i, (at, size) in enumerate([(0.0, 0.5), (0.1, 0.6)])]
    hulls = s.wood(0.34, 1217, pitch=340, body=112, hard=0.3, boom=1.2, dry=0.05)
    return s.in_hall(s.mix(0.79, *hooks, (0.16, 0.9, creak(0.26, 1221, 400, 24, 44)), (0.40, 1.0, hulls), (0.42, 1.0, splash(0.34, 1231, 0.7))), 64, 0.16)


# ---- Flags and fog ----


def flag():
    """A pole goes into the sand of a new shore, the wind opens the cloth, and a lute says that it counts."""
    sand = s.grains(0.12, 1221, 2200, 400, 2600, 0.0022)
    sand = sand / s.rms(sand) * s.rises(0.12, 0.15, 0.8) * 0.11
    pole = s.wood(0.3, 1225, pitch=370, body=124, hard=0.3, boom=1.0, dry=0.05)
    notes = [(0.27, 0.36, s.string(0.55, 1231, 329.6, 0.45)), (0.40, 0.44, s.string(0.5, 1235, 493.9, 0.45))]
    return s.in_hall(s.mix(0.79, (0, 0.85, pole), (0, 1.0, sand), (0.12, 1.0, canvas(0.4, 1241, 0.2)), *notes), 65, 0.13)


def fog_lifts():
    """A breath of air that opens from dark to clear, and land behind it: two soft strings."""
    length = 0.7
    x = np.linspace(0, 1, int(length * s.RATE))
    out = np.zeros_like(x)
    for i, (low, high) in enumerate(((230, 620), (520, 1300), (1100, 2900))):
        air = s.band(s.noise(length, 1251 + i), low, high, 1.4)
        out += air / s.rms(air) * np.exp(-(((x - 0.18 - 0.24 * i) / 0.20) ** 2)) * (1.0, 0.85, 0.6)[i]
    ends = np.clip(x / 0.08, 0, 1) * np.clip((1 - x) / 0.25, 0, 1)
    notes = [(0.30, 0.26, s.string(0.5, 1261, 293.7, 0.8)), (0.43, 0.30, s.string(0.4, 1265, 440.0, 0.8))]
    return s.in_hall(s.mix(0.79, (0, 0.10, out * ends), *notes), 66, 0.2, 0.35)


# ---- Out at sea ----


def lighthouse():
    """Flint on steel, twice; the oil takes the flame; and a bell far up answers once."""
    sparks = [(at, size, s.steel(0.12, 1301 + i * 4, pitch=1500 + 120 * i, decay=0.02) + s.tap(0.12, 1311 + i, 900, 3800, 0.012) * 0.6) for i, (at, size) in enumerate([(0.0, 0.42), (0.12, 0.5)])]
    fire = s.band(s.noise(0.5, 1321), 240, 1500, 1.3)
    flicker = 0.75 + 0.25 * np.sin(2 * np.pi * 11 * s.seconds(0.5) + np.sin(2 * np.pi * 4 * s.seconds(0.5)))
    fire = fire / s.rms(fire) * flicker * s.rises(0.5, 0.16, 0.8) * 0.14
    return s.in_hall(s.mix(0.79, *sparks, (0.2, 1.0, fire), (0.3, 0.2, s.bell(0.5, 1331, 523.3, 0.22))), 67, 0.16)


def lair_strike():
    """The bow of a ship goes into the stakes of the den: a blow, splinters, and the water it threw up."""
    blow = s.wood(0.4, 1341, pitch=350, body=112, hard=0.65, boom=1.1, dry=0.06)
    rock = s.stone(0.36, 1345, pitch=300, boom=0.7)
    splinters = [(0.05 + 0.045 * i, 0.42 - 0.07 * i, s.wood(0.12, 1351 + i * 3, pitch=700 + 130 * i, body=220, hard=0.9, boom=0.3, dry=0.014)) for i in range(4)]
    return s.in_hall(s.mix(0.72, (0, 1.2, blow), (0.004, 0.8, rock), *splinters, (0.13, 1.2, splash(0.5, 1371, 0.8))), 68, 0.14)


def lair_falls():
    """The arch gives way: a crack, rocks on rocks, and then the sea closes over them."""
    crack = s.wood(0.25, 1401, pitch=480, body=126, hard=0.9, boom=0.8, dry=0.03)
    rocks = [
        (at, size, s.stone(0.4, 1411 + i * 5, pitch=pitch, boom=0.9))
        for i, (at, size, pitch) in enumerate([(0.08, 0.9, 280), (0.19, 1.0, 235), (0.29, 0.85, 310), (0.41, 0.6, 260), (0.52, 0.4, 350)])
    ]
    water = [(0.24, 1.4, splash(0.5, 1451, 1.0)), (0.40, 1.7, splash(0.6, 1461, 1.0)), (0.60, 1.0, wash(0.55, 1471, 0.2, 0.75))]
    return s.in_hall(s.mix(1.17, (0, 0.8, crack), *rocks, *water), 69, 0.17, 0.4)


def prize():
    """The goal of the voyage: a chest is set down on deck, a lute climbs four strings, and a ship's bell rings over it."""
    chest = s.wood(0.35, 1501, pitch=390, body=128, hard=0.35, boom=1.0, dry=0.05)
    coins = [(0.05 + 0.05 * i, 0.16, s.coin(0.2, 1505 + i * 2, 2050 + 170 * i, 0.05)) for i in range(3)]
    notes = [(0.14 + 0.105 * i, 0.40 + 0.04 * i, s.string(1.0, 1511 + i * 3, pitch, 0.4, 0.997)) for i, pitch in enumerate((293.7, 370.0, 440.0, 587.3))]
    return s.in_hall(s.mix(1.27, (0, 0.8, chest), *coins, *notes, (0.50, 0.30, s.bell(0.77, 1531, 440, 0.32))), 70, 0.18, 0.4)


RECIPES = {
    "ship-build": ship_build,
    "ship-move": ship_move,
    "corsair": corsair,
    "ship-captured": ship_captured,
    "flag": flag,
    "fog-lifts": fog_lifts,
    "lighthouse": lighthouse,
    "lair-strike": lair_strike,
    "lair-falls": lair_falls,
    "prize": prize,
}
