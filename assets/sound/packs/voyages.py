"""The sounds of Aguas sin nombre: rope, sail, water, parchment, crates and silver. Their limits are in voyages.toml."""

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


def cargo_unloaded():
    """Up and out on the pier: a knock on stone, then the crate slides to its place. The other way round."""
    knock = s.wood(0.3, 431, pitch=520, body=165, hard=0.4, boom=0.6, dry=0.04)
    drag = s.grains(0.26, 434, 1300, 300, 1900, 0.003)
    drag = drag / s.rms(drag) * s.rises(0.26, 0.25, 0.6) * 0.10
    return s.in_hall(s.mix(0.58, (0, 0.9, knock), (0.11, 1.0, drag), (0.33, 0.5, s.wood(0.2, 437, pitch=590, body=180, hard=0.3, boom=0.4))), 24, 0.1)


def silver():
    """Four coins, one after the other, into a hand that has some."""
    falls = ((0.0, 0.7, 2480, 0.09), (0.075, 0.9, 2960, 0.1), (0.135, 0.6, 2240, 0.07), (0.235, 0.45, 3260, 0.06))
    coins = [(at, size, s.coin(0.3, 441 + i * 2, pitch, decay)) for i, (at, size, pitch, decay) in enumerate(falls)]
    return s.in_hall(s.mix(0.5, (0, 0.5, s.slap(0.2, 450, 0.6)), *coins), 25, 0.07)


def den_falls():
    """The palisade gives way: a blow, stakes that tumble, and the dust after it."""
    blow = s.mix(0.4, (0, 1.0, s.drum(0.4, 451, 104)), (0, 0.8, s.wood(0.3, 452, pitch=290, body=105, hard=0.4, boom=1.0)))
    stakes = [(0.10 + i * 0.075 + 0.012 * (i % 2), 0.75 - i * 0.09, s.wood(0.22, 455 + i * 3, pitch=560 - i * 45, body=170 - i * 8, hard=0.45, boom=0.5)) for i in range(5)]
    dust = s.grains(0.5, 471, 800, 260, 1500, 0.003)
    dust = dust / s.rms(dust) * s.rises(0.5, 0.15, 0.8) * 0.06
    return s.in_hall(s.mix(0.77, (0, 0.8, blow), *stakes, (0.12, 1.0, dust)), 26, 0.14)


def village_befriended():
    """A door is opened from inside, and two strings of a lute greet: a fifth, going up."""
    latch = s.wood(0.2, 481, pitch=480, body=150, hard=0.25, boom=0.6)
    return s.in_hall(s.mix(0.79, (0, 0.6, latch), (0.10, 0.75, s.string(0.66, 483, 293.7)), (0.25, 0.85, s.string(0.54, 485, 440.0))), 27, 0.14)


def bloom_picked():
    """A stem gives way, and a leaf brushes the sleeve."""
    snap = s.tap(0.08, 491, 700, 3200, 0.006)
    stem = s.modes(0.1, [(720, 0.012, 1.0), (1290, 0.008, 0.7), (2300, 0.005, 0.4)], 493, uneven=0.2)
    return s.in_hall(s.mix(0.42, (0.04, 0.7, snap), (0.04, 0.6, stem), (0, 0.8, s.cloth(0.4, 495, 0.45, 0.5)), (0.09, 0.4, s.paper(0.22, 497, 0.3, 0.6, 800, 3600))), 28, 0.1)


def bloom_delivered():
    """It is laid in a bowl of water, and the bowl sings for a moment."""
    bowl = s.modes(0.75, [(494, 0.22, 0.9), (1130, 0.16, 0.5), (1960, 0.09, 0.25), (247, 0.2, 0.5)], 501, strike=0.0016)
    return s.in_hall(s.mix(0.78, (0, 0.8, water(0.3, 503, 0.2, 0.7, 420, 1900)), (0.09, 0.55, bowl)), 29, 0.14)


def raider_appears():
    """Oars that dip together, twice, and a hull that groans. Low and near, never a scare."""
    dip = lambda seed: s.mix(
        0.34,
        (0, 0.22, s.drum(0.3, seed, 118)),
        (0, 0.55, s.wood(0.25, seed + 1, pitch=380, body=140, hard=0.2, boom=0.7, dry=0.04)),
        (0.015, 1.0, water(0.31, seed + 4, 0.12, 0.8, 320, 1300)),
    )
    return s.in_hall(s.mix(0.78, (0, 0.8, dip(511)), (0.10, 0.9, creak(0.28, 517, 235, 34)), (0.37, 1.0, dip(521))), 30, 0.14)


def chase_won():
    """Three blows on a drum that get faster, and a plucked fifth over the last one."""
    beats = [(at, size, s.drum(0.4, 531 + i, 108)) for i, (at, size) in enumerate(((0, 0.6), (0.17, 0.75), (0.29, 1.0)))]
    return s.in_hall(s.mix(0.79, *beats, (0.29, 0.6, s.string(0.5, 541, 293.7)), (0.31, 0.6, s.string(0.48, 543, 440.0))), 31, 0.14)


def chase_lost():
    """The wind goes out of the sail: it falls in on itself, and the water is calm."""
    fall = s.cloth(0.42, 551, 0.2, 0.7)
    down = s.mix(0.5, (0, 1.0, s.string(0.4, 553, 220.0, 0.8, 0.985)), (0.13, 1.0, s.string(0.37, 555, 174.6, 0.8, 0.985)))
    return s.in_hall(s.mix(0.74, (0, 0.9, fall), (0.05, 0.5, down), (0.25, 0.7, water(0.48, 557, 0.3, 0.65))), 32, 0.12)


def banner_taken():
    """The pole is set into its foot, the cloth opens, and a bell far away says it."""
    pole = s.wood(0.3, 561, pitch=400, body=128, hard=0.35, boom=0.9, dry=0.045)
    high = s.bell(1.0, 567, 587.3, 0.36)
    return s.in_hall(s.mix(1.2, (0, 0.8, pole), (0.13, 0.55, flap(0.35, 563)), (0.16, 0.7, s.cloth(0.35, 565)), (0.21, 0.5, high)), 33, 0.16)


RECIPES = {
    "ship-sails": ship_sails,
    "hex-charted": hex_charted,
    "cargo-loaded": cargo_loaded,
    "cargo-unloaded": cargo_unloaded,
    "silver": silver,
    "den-falls": den_falls,
    "village-befriended": village_befriended,
    "bloom-picked": bloom_picked,
    "bloom-delivered": bloom_delivered,
    "raider-appears": raider_appears,
    "chase-won": chase_won,
    "chase-lost": chase_lost,
    "banner-taken": banner_taken,
}
