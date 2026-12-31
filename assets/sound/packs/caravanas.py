"""The sounds of Caravanas y Fronteras. Their limits are in caravanas.toml.

The way is earth, leather and small bells; what is built is stone and wood; and what comes over the
sea is far and low.
"""

import numpy as np

import synth as s


def level(signal, strength):
    return signal / s.rms(signal) * strength


# ---- The fair and the workshops ----


def coins():
    """A small pouch is weighed in the hand and put down. Smaller and nearer than a trade."""
    leather = s.cloth(0.2, 701, 0.25, 0.5)
    ring = [
        (0.03, 0.22, s.coin(0.22, 703, 2380, 0.05)),
        (0.10, 0.42, s.coin(0.26, 705, 2710, 0.07)),
        (0.135, 0.30, s.coin(0.26, 707, 3190, 0.06)),
        (0.19, 0.20, s.coin(0.22, 709, 2940, 0.05)),
    ]
    return s.in_hall(s.mix(0.46, (0, 0.8, leather), (0.11, 0.5, s.slap(0.24, 711, 0.6)), *ring), 41, 0.07)


def workshop():
    """Goods are set down before a workshop: a crate, a sack against it, and the rope let go."""
    crate = s.wood(0.32, 721, pitch=350, body=118, hard=0.4, boom=0.9, dry=0.045)
    slats = s.wood(0.2, 724, pitch=610, body=170, hard=0.4, boom=0.3, dry=0.024)
    sack = s.cloth(0.3, 727, 0.1, 0.8)
    rope = s.paper(0.16, 729, 0.3, 0.6, 500, 2400)
    return s.in_hall(
        s.mix(0.66, (0, 1.0, crate), (0.045, 0.4, slats), (0.2, 1.4, sack), (0.215, 0.55, s.slap(0.24, 731, 1.0)), (0.42, 0.6, rope)),
        42,
        0.1,
    )


# ---- What is built ----


def bridge():
    """One block of stone is slid onto another, and drops into its place."""
    grit = level(s.grains(0.24, 741, 1300, 300, 2100, 0.0028), 1) * s.rises(0.24, 0.5, 0.25) * 0.075
    down = s.stone(0.42, 743, pitch=372, boom=0.8)
    key = s.stone(0.3, 746, pitch=520, boom=0.35)
    return s.in_hall(s.mix(0.7, (0, 1.0, grit), (0.2, 1.0, down), (0.345, 0.42, key)), 43, 0.15)


def mill():
    """The gate is lifted, water takes the wheel, and its cogs begin: slow, then a little faster."""
    length = 0.78
    t = s.seconds(length)
    water = level(s.band(s.noise(length, 751), 330, 1900, 1.1), 1) * s.rises(length, 0.45, 0.3, 1.1)
    paddles = 0.6 + 0.4 * np.sin(2 * np.pi * (3.0 * t + 3.2 * t**2))
    parts = [(0, 0.075, water * paddles)]
    for i, (at, size) in enumerate(((0.02, 0.8), (0.27, 0.6), (0.46, 0.75), (0.61, 0.65))):
        parts.append((at, size, s.wood(0.17, 753 + i * 3, pitch=(455, 520)[i % 2], body=150, hard=0.25, boom=0.7, dry=0.036)))
    return s.in_hall(s.mix(length, *parts), 44, 0.1)


def settlers():
    """Somebody else builds: two strokes of an axe far away, and the log gives."""
    axe = s.wood(0.24, 771, pitch=570, body=165, hard=0.6, boom=0.4, dry=0.03)
    again = s.wood(0.24, 774, pitch=540, body=160, hard=0.6, boom=0.4, dry=0.03)
    log = s.wood(0.32, 777, pitch=330, body=122, hard=0.2, boom=0.9, dry=0.06)
    signal = s.mix(0.76, (0, 0.75, axe), (0.2, 0.85, again), (0.43, 1.0, log))
    return s.in_hall(s.band(signal, 90, 2600, 1.4), 45, 0.3, 0.4)


# ---- On the way ----


def hoof(seed, pitch, weight=1.0):
    """A hoof on hard earth: hollow, short, with a little dust."""
    horn = s.wood(0.15, seed, pitch=pitch, body=148, hard=0.12, boom=0.9, dry=0.024)
    return horn * weight + s.tap(0.15, seed + 2, 260, 1500, 0.016) * 0.35 * weight


def harness(length, seed, pitch=1980):
    """Two or three little bells on a strap: they shake and do not ring on."""
    rings = [
        (at, size, s.modes(0.16, [(pitch * k, 0.034, 0.7), (pitch * k * 1.52, 0.024, 0.45), (pitch * k * 2.3, 0.012, 0.2)], seed + i, 0.0003))
        for i, (at, size, k) in enumerate(((0.0, 1.0, 1.0), (0.034, 0.6, 1.17), (0.071, 0.45, 0.91)))
    ]
    return s.mix(length, *rings)


def caravan():
    """Slow steps of a mule, and at each second one the bells of its harness."""
    steps = [(0.0, 0.8, 392), (0.21, 0.6, 436), (0.42, 0.85, 392), (0.6, 0.45, 436)]
    parts = [(at, size, hoof(781 + i * 4, pitch)) for i, (at, size, pitch) in enumerate(steps)]
    parts += [(0.03, 0.24, harness(0.3, 801)), (0.45, 0.28, harness(0.3, 811))]
    parts.append((0.0, 0.5, s.cloth(0.7, 821, 0.4, 0.5)))
    return s.in_hall(s.mix(0.78, *parts), 46, 0.12)


def rider():
    """A canter: three beats that hurry, a breath, and three again."""
    beats = [(0.0, 0.6, 470), (0.095, 0.7, 420), (0.18, 1.0, 375), (0.4, 0.55, 470), (0.49, 0.65, 420), (0.57, 0.9, 375)]
    parts = [(at, size, hoof(831 + i * 4, pitch)) for i, (at, size, pitch) in enumerate(beats)]
    return s.in_hall(s.mix(0.75, *parts), 47, 0.1)


def wagon():
    """Iron-shod wheels on earth: gravel under them, an axle that gives, and one rut."""
    length = 0.76
    t = s.seconds(length)
    turn = 0.72 + 0.28 * np.sin(2 * np.pi * 5.2 * t)
    gravel = level(s.grains(length, 861, 1700, 280, 1900, 0.0026), 1) * turn * s.rises(length, 0.3, 0.4) * 0.08
    low = level(s.band(s.noise(length, 862), 150, 460), 1) * s.rises(length, 0.35, 0.4) * 0.06
    rut = s.wood(0.24, 863, pitch=310, body=120, hard=0.15, boom=0.9, dry=0.045)
    axle = s.wood(0.18, 866, pitch=480, body=160, hard=0.2, boom=0.4, dry=0.03)
    return s.in_hall(s.mix(length, (0, 1.0, gravel), (0, 1.0, low), (0.12, 0.2, axle), (0.37, 0.42, rut), (0.455, 0.2, axle)), 48, 0.08)


def lantern():
    """The little door of a lantern closes, and its glass answers."""
    latch = s.steel(0.16, 871, pitch=1480, decay=0.022)
    glass = s.modes(
        0.6,
        [(1318, 0.15, 0.62), (1977, 0.12, 0.5), (2637, 0.08, 0.3), (3420, 0.04, 0.16), (659, 0.1, 0.5)],
        873,
        strike=0.0005,
    )
    second = s.modes(0.5, [(1760, 0.13, 0.5), (2640, 0.09, 0.3), (880, 0.09, 0.4)], 875, strike=0.0006)
    return s.in_hall(s.mix(0.72, (0, 0.6, latch), (0.02, 0.42, glass), (0.135, 0.34, second)), 49, 0.14)


# ---- Paper ----


def bid():
    """A sheet is folded, and a seal is pressed on it."""
    fold = s.paper(0.2, 881, 0.3, 0.35, 700, 3700)
    crease = s.paper(0.13, 883, 0.2, 0.5, 900, 4200)
    seal = s.wood(0.26, 885, pitch=345, body=132, hard=0.08, boom=1.0, dry=0.05)
    wax = s.tap(0.18, 888, 260, 1300, 0.022)
    return s.in_hall(s.mix(0.6, (0, 0.9, fold), (0.17, 0.7, crease), (0.335, 0.62, seal), (0.337, 0.32, wax)), 50, 0.08)


def chronicle():
    """A stiff page of an old book is turned, and lies down."""
    page = s.paper(0.32, 891, 0.62, 0.22, 520, 3300)
    sail = level(s.band(s.noise(0.3, 893), 190, 700, 1.3), 1) * s.rises(0.3, 0.7, 0.2) * 0.045
    book = s.wood(0.26, 895, pitch=290, body=125, hard=0.1, boom=0.8, dry=0.05)
    return s.in_hall(s.mix(0.6, (0, 1.0, page), (0.02, 1.0, sail), (0.28, 0.95, s.slap(0.26, 897, 0.9)), (0.284, 0.3, book)), 51, 0.09)


# ---- The border ----


def ship():
    """A ship at the coast by night: a wave runs up the beach, the hull creaks, and its bell answers from far away."""
    length = 0.79
    t = s.seconds(length)
    # Surf: it comes, breaks, and runs back over the gravel.
    wave = level(s.band(s.noise(length, 901), 260, 1700, 1.1), 1) * s.rises(length, 0.42, 0.5, 1.2) * 0.085
    back = level(s.grains(length, 903, 1500, 500, 2600, 0.0022), 1) * s.rises(length, 0.75, 0.22, 1.4) * 0.028
    # Wood that rubs on wood: it catches and slips, slower and slower.
    slips = np.cumsum(34 - 16 * t / length) / s.RATE
    rub = np.exp(-(slips % 1.0) * 5.0)
    creak = level(s.band(s.noise(length, 905), 330, 900, 2.0) * rub, 1) * np.exp(-(((t - 0.27) / 0.10) ** 2)) * 0.10
    beam = s.wood(0.24, 907, pitch=350, body=126, hard=0.1, boom=0.8, dry=0.05)
    # Bronze over the water: hardly a stroke, and dull at the top.
    stroke = lambda seed: s.band(s.modes(0.5, [(622, 0.16, 0.7), (1244, 0.10, 0.34), (1490, 0.08, 0.26), (311, 0.18, 0.35), (1866, 0.05, 0.12)], seed, strike=0.0009, uneven=0.004), 250, 2000, 1.2)
    parts = [(0.0, 1.0, wave), (0.0, 1.0, back), (0.0, 1.0, creak), (0.17, 0.35, beam), (0.10, 0.16, stroke(911)), (0.36, 0.11, stroke(913))]
    return s.in_hall(s.mix(length, *parts), 52, 0.3, 0.45)


def beacon():
    """Steel on flint, and the fire in the basket catches: a breath of flame, and its first wood cracks."""
    length = 0.78
    flint = s.steel(0.12, 921, pitch=1650, decay=0.014) * 0.5 + s.tap(0.12, 923, 900, 4200, 0.006)
    t = s.seconds(0.6)
    flutter = s.band(s.noise(0.6, 925), 6, 26, 1)
    flutter = np.clip(1 + 0.45 * flutter / s.rms(flutter), 0.2, 2.2)
    flame = level(s.band(s.noise(0.6, 927), 210, 1250, 1.1), 1) * flutter * (1 - np.exp(-t / 0.06)) * np.exp(-t / 0.24) * 0.17
    parts = [(0.0, 0.5, flint), (0.13, 1.0, flame)]
    for i, (at, size) in enumerate(((0.25, 0.4), (0.33, 0.7), (0.43, 0.35), (0.47, 0.6), (0.61, 0.4))):
        parts.append((at, size, s.wood(0.12, 929 + i * 3, pitch=760 + 90 * (i % 3), body=230, hard=0.6, boom=0.2, dry=0.013)))
    return s.in_hall(s.mix(length, *parts), 53, 0.12)


def favour():
    """Two strings of a lute, a fourth apart, and a hand on the table: a small kindness."""
    hand = s.wood(0.22, 941, pitch=330, body=135, hard=0.1, boom=0.7, dry=0.04)
    return s.in_hall(
        s.mix(0.79, (0, 0.35, hand), (0.01, 0.6, s.string(0.75, 943, 329.6, 0.45)), (0.13, 0.7, s.string(0.66, 945, 440.0, 0.45))),
        54,
        0.16,
    )


RECIPES = {
    "coins": coins,
    "bridge": bridge,
    "mill": mill,
    "lantern": lantern,
    "caravan": caravan,
    "bid": bid,
    "ship": ship,
    "rider": rider,
    "beacon": beacon,
    "wagon": wagon,
    "workshop": workshop,
    "chronicle": chronicle,
    "favour": favour,
    "settlers": settlers,
}
