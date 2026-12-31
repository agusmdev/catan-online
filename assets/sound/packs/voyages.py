"""The sounds of Aguas sin nombre: rope, sail, water, parchment, crates and flowers. Their limits are in voyages.toml."""

import numpy as np

import synth as s


def water(length, seed, up=0.3, down=0.6, low=300, high=1500):
    """A wave along the planks: noise that swells, and small drops in it."""
    wash = s.band(s.noise(length, seed), low, high, 1.2)
    lap = s.band(s.noise(length, seed + 1), 4, 11, 1)
    lap = 0.7 + 0.3 * lap / np.max(np.abs(lap))
    drops = s.grains(length, seed + 2, 120, low * 1.6, high * 1.8, 0.004)
    return (wash / s.rms(wash) * lap + drops / s.rms(drops) * 0.35) * s.rises(length, up, down) * 0.12


def creak(length, seed, pitch=300, rate=46):
    """A rope or a plank under load: many small slips, faster and then slower."""
    t = s.seconds(length)
    turns = np.cumsum(rate * (0.7 + 0.6 * np.sin(np.pi * t / length))) / s.RATE
    slips = np.diff(np.floor(turns), prepend=0.0)
    slips *= 0.6 + 0.4 * np.random.default_rng(seed).random(len(t))
    body = s.modes(0.05, [(pitch, 0.007, 1.0), (pitch * 2.3, 0.005, 0.8), (pitch * 4.1, 0.003, 0.5)], seed, uneven=0.25)
    out = np.convolve(slips, body)[: len(t)]
    return out / s.rms(out) * s.rises(length, 0.3, 0.4) * 0.09


def flap(length, seed):
    """Heavy cloth that fills with wind at once."""
    return s.tap(length, seed, 220, 1500, 0.045) * 0.7 + s.tap(length, seed + 1, 700, 3400, 0.012) * 0.35


def ship_sails():
    """The sail fills, a rope takes the load, and the water runs along the hull."""
    return s.in_hall(s.mix(0.76, (0, 0.55, flap(0.3, 401)), (0.07, 0.7, creak(0.3, 404)), (0.06, 1.0, water(0.69, 407, 0.35, 0.6))), 21, 0.08)


def hex_charted():
    """Parchment is unrolled and held flat with the hand. Stiffer and deeper than a card."""
    roll = s.paper(0.48, 411, 0.55, 0.2, 480, 3000)
    crackle = s.grains(0.48, 413, 150, 900, 4200, 0.0024)
    crackle = crackle / s.rms(crackle) * s.rises(0.48, 0.6, 0.25) * 0.07
    return s.in_hall(s.mix(0.7, (0, 1.0, roll), (0, 1.0, crackle), (0.45, 0.6, s.slap(0.22, 416, 0.7))), 22, 0.08)


def cargo_loaded():
    """Down into the hold: a rope runs, the crate lands low, and a neighbour answers."""
    crate = s.wood(0.34, 424, pitch=330, body=112, hard=0.3, boom=1.0, dry=0.05)
    beside = s.wood(0.2, 427, pitch=450, body=150, hard=0.3, boom=0.5)
    return s.in_hall(s.mix(0.62, (0, 0.8, creak(0.2, 421, 380, 70)), (0.19, 1.0, crate), (0.285, 0.3, beside)), 23, 0.1)


def den_stormed():
    """The palisade gives way: a blow, stakes that tumble, and the dust after it."""
    blow = s.mix(0.4, (0, 1.0, s.drum(0.4, 451, 104)), (0, 0.8, s.wood(0.3, 452, pitch=290, body=105, hard=0.4, boom=1.0)))
    stakes = [(0.10 + i * 0.075 + 0.012 * (i % 2), 0.75 - i * 0.09, s.wood(0.22, 455 + i * 3, pitch=560 - i * 45, body=170 - i * 8, hard=0.45, boom=0.5)) for i in range(5)]
    dust = s.grains(0.5, 471, 800, 260, 1500, 0.003)
    dust = dust / s.rms(dust) * s.rises(0.5, 0.15, 0.8) * 0.06
    return s.in_hall(s.mix(0.73, (0, 0.8, blow), *stakes, (0.12, 1.0, dust)), 26, 0.14)


def crate_given():
    """The crate is set down at a door, and two strings of a lute thank for it: a fifth, going up."""
    crate = s.wood(0.26, 481, pitch=430, body=135, hard=0.28, boom=0.8, dry=0.045)
    return s.in_hall(s.mix(0.72, (0, 0.75, crate), (0.12, 0.75, s.string(0.64, 483, 293.7)), (0.27, 0.85, s.string(0.50, 485, 440.0))), 27, 0.14)


def bloom_picked():
    """A stem gives way, and a leaf brushes the sleeve."""
    snap = s.tap(0.08, 491, 700, 3200, 0.006)
    stem = s.modes(0.1, [(720, 0.012, 1.0), (1290, 0.008, 0.7), (2300, 0.005, 0.4)], 493, uneven=0.2)
    return s.in_hall(s.mix(0.42, (0.04, 0.7, snap), (0.04, 0.6, stem), (0, 0.8, s.cloth(0.4, 495, 0.45, 0.5)), (0.09, 0.4, s.paper(0.22, 497, 0.3, 0.6, 800, 3600))), 28, 0.1)


def raider_moves():
    """Oars that dip together, twice, and a hull that groans. Low and near, never a scare."""
    dip = lambda seed: s.mix(
        0.34,
        (0, 0.22, s.drum(0.3, seed, 118)),
        (0, 0.55, s.wood(0.25, seed + 1, pitch=380, body=140, hard=0.2, boom=0.7, dry=0.04)),
        (0.015, 1.0, water(0.31, seed + 4, 0.12, 0.8, 320, 1300)),
    )
    return s.in_hall(s.mix(0.70, (0, 0.8, dip(511)), (0.10, 0.9, creak(0.28, 517, 235, 34)), (0.37, 1.0, dip(521))), 30, 0.14)


def raider_chased():
    """Three blows on a drum that get faster, and a plucked fifth over the last one."""
    beats = [(at, size, s.drum(0.4, 531 + i, 108)) for i, (at, size) in enumerate(((0, 0.6), (0.17, 0.75), (0.29, 1.0)))]
    return s.in_hall(s.mix(0.79, *beats, (0.29, 0.6, s.string(0.5, 541, 293.7)), (0.31, 0.6, s.string(0.48, 543, 440.0))), 31, 0.14)


def ship_launched():
    """The hull runs down over two rollers, and the water takes it."""
    roll = [(at, size, s.wood(0.2, 561 + k * 3, pitch=pitch, body=125, hard=0.25, boom=0.8)) for k, (at, size, pitch) in enumerate(((0, 0.55, 360), (0.13, 0.75, 330)))]
    return s.in_hall(s.mix(0.64, *roll, (0.02, 0.55, creak(0.26, 571, 270, 60)), (0.20, 1.1, water(0.48, 573, 0.16, 0.78, 280, 1400))), 34, 0.1)


def wharf_raised():
    """A mallet drives a pile, twice, a plank is laid on it, and the water laps."""
    blow = lambda seed: s.wood(0.24, seed, pitch=455, body=150, hard=0.45, boom=0.8, dry=0.04)
    plank = s.wood(0.24, 587, pitch=560, body=175, hard=0.35, boom=0.5)
    return s.in_hall(s.mix(0.62, (0, 0.8, blow(581)), (0.15, 1.0, blow(584)), (0.33, 0.6, plank), (0.14, 0.5, water(0.46, 590, 0.3, 0.6))), 35, 0.1)


def coast_founded():
    """A keel runs up on the sand, and the first beam of a house is set."""
    sand = s.grains(0.34, 601, 1500, 350, 2400, 0.003)
    sand = sand / s.rms(sand) * s.rises(0.34, 0.2, 0.7) * 0.11
    beam = s.wood(0.3, 604, pitch=390, body=120, hard=0.35, boom=1.0, dry=0.045)
    return s.in_hall(s.mix(0.64, (0, 1.0, sand), (0.25, 1.0, beam), (0.40, 0.4, s.wood(0.2, 607, pitch=510, body=155, hard=0.3, boom=0.5))), 36, 0.11)


def crew_landed():
    """Two steps on a plank, and an oar is set down."""
    step = lambda seed, pitch: s.wood(0.18, seed, pitch=pitch, body=145, hard=0.15, boom=0.7, dry=0.03)
    return s.in_hall(s.mix(0.42, (0, 0.7, step(611, 400)), (0.12, 0.8, step(614, 430)), (0.23, 0.55, s.wood(0.18, 617, pitch=620, body=190, hard=0.35, boom=0.3))), 37, 0.1)


def favour_used():
    """A tally of wood is broken in two, and the lute answers with the fifth of the thanks, now going down."""
    snap = s.mix(0.14, (0, 0.8, s.tap(0.1, 621, 700, 3400, 0.008)), (0, 0.8, s.wood(0.14, 622, pitch=690, body=210, hard=0.5, boom=0.3, dry=0.02)))
    return s.in_hall(s.mix(0.60, (0, 0.8, snap), (0.09, 0.8, s.string(0.53, 625, 440.0)), (0.21, 0.8, s.string(0.42, 627, 293.7))), 38, 0.13)


def blooms_open():
    """Petals unfold one after the other, and a glass breath of the moon lies over them."""
    petals = [(k * 0.085, 0.5 + 0.1 * k, s.cloth(0.22, 631 + k * 2, 0.35, 0.6)) for k in range(4)]
    glow = s.mix(0.6, *[(k * 0.11, size, s.modes(0.5, [(pitch, 0.13, 0.8), (pitch * 2.01, 0.07, 0.25)], 641 + k, strike=0.003)) for k, (pitch, size) in enumerate(((587.3, 0.5), (740.0, 0.5), (880.0, 0.45)))])
    return s.in_hall(s.mix(0.66, *petals, (0.10, 0.34, glow)), 39, 0.14)


def fever_cured():
    """The flower is laid in water, the embers go out with a sigh, and the bowl sings clear."""
    sigh = s.band(s.noise(0.34, 651), 700, 2600, 1.2) * s.rises(0.34, 0.12, 0.85)
    bowl = s.modes(0.6, [(494, 0.18, 0.9), (740, 0.15, 0.5), (1130, 0.1, 0.3), (247, 0.16, 0.4)], 653, strike=0.0016)
    return s.in_hall(s.mix(0.70, (0, 0.8, water(0.28, 655, 0.2, 0.7, 420, 1900)), (0.05, 0.9, sigh / s.rms(sigh) * 0.07), (0.15, 0.5, bowl)), 40, 0.14)


def hoard_grows():
    """A card is drawn away and drops into a chest, whose lid falls."""
    lid = s.wood(0.24, 663, pitch=340, body=118, hard=0.2, boom=1.0, dry=0.05)
    return s.in_hall(s.mix(0.48, (0, 0.9, s.paper(0.2, 661, 0.3, 0.5, 800, 4200)), (0.19, 0.9, lid)), 41, 0.1)


def fever_comes():
    """Embers crackle low, and a breath goes over the field. Two dull tones lie too close together: uneasy, and quiet."""
    breath = s.band(s.noise(0.7, 671), 260, 1100, 1.4) * s.rises(0.7, 0.45, 0.5)
    embers = s.grains(0.7, 673, 34, 700, 3000, 0.003)
    embers = embers / s.rms(embers) * s.rises(0.7, 0.15, 0.6) * 0.05
    t = s.seconds(0.7)
    hum = (np.sin(2 * np.pi * 311 * t) + 0.9 * np.sin(2 * np.pi * 329.6 * t + 1)) * s.rises(0.7, 0.4, 0.55) * 0.035
    return s.in_hall(s.mix(0.68, (0, 1.0, breath / s.rms(breath) * 0.08), (0, 1.0, embers), (0, 1.0, hum)), 42, 0.14)


RECIPES = {
    "ship-launched": ship_launched,
    "wharf-raised": wharf_raised,
    "cargo-loaded": cargo_loaded,
    "ship-sails": ship_sails,
    "hex-charted": hex_charted,
    "coast-founded": coast_founded,
    "den-stormed": den_stormed,
    "crew-landed": crew_landed,
    "crate-given": crate_given,
    "favour-used": favour_used,
    "bloom-picked": bloom_picked,
    "blooms-open": blooms_open,
    "fever-cured": fever_cured,
    "raider-moves": raider_moves,
    "hoard-grows": hoard_grows,
    "raider-chased": raider_chased,
    "fever-comes": fever_comes,
}
