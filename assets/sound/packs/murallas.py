"""The sounds of Murallas y Estandartes. Their limits are in murallas.toml.

Three families, so that an ear knows where it is: the raid is skins and stone from outside, the
banners are ash wood, cloth and steel, and the guilds are gut strings and parchment.
"""

import numpy as np

import synth as s


# ---- The raid ----


def event_die():
    """A third die, bigger than the other two and slower: it falls, and rolls onto its face."""

    def touch(seed, pitch, hard):
        bone = s.modes(0.2, [(pitch, 0.02, 1.0), (pitch * 1.57, 0.014, 0.7), (pitch * 2.5, 0.008, 0.35)], seed, 0.0003, 0.12)
        return bone * 0.4 + s.wood(0.2, seed + 5, pitch=390, body=160, hard=hard, boom=0.9, dry=0.034) * 0.8

    return s.in_hall(
        s.mix(0.38, (0, 1.0, touch(501, 1120, 0.5)), (0.11, 0.5, touch(511, 1240, 0.35)), (0.175, 0.24, touch(521, 1060, 0.25))),
        21,
        0.08,
    )


def far(signal, seed):
    """From behind the hills: the high tones stay on the way, and the valley answers."""
    return s.in_hall(s.band(signal, 90, 1300, 1.5), seed, 0.42, 0.5)


def war_drum(length, seed, pitch):
    """A big drum with ropes round it, struck with a stick: the skin booms, and the ropes answer.

    A phone plays only the stick and the ropes, so they must tell the beat too.
    """
    stick = s.wood(length, seed + 1, pitch=560, body=230, hard=0.3, boom=0.5, dry=0.045)
    ropes = s.tap(length, seed, 380, 1500, 0.05)
    return s.drum(length, seed, pitch) * 0.36 + stick * 0.8 + ropes * 0.55


def raid_day():
    """A march drum, a long way off: one beat, and two that follow."""
    beats = [(0.0, 1.0, 118), (0.27, 0.5, 132), (0.4, 0.8, 118)]
    drums = [(at, size, war_drum(0.38, 531 + i * 3, pitch)) for i, (at, size, pitch) in enumerate(beats)]
    return far(s.mix(0.79, *drums), 22)


def raid_attack():
    """The same drum, now before the gate and faster, and the ram that ends it."""
    beats = [(0.0, 0.55), (0.12, 0.65), (0.235, 0.75), (0.34, 0.85)]
    drums = [(at, size, war_drum(0.4, 541 + i * 3, 112)) for i, (at, size) in enumerate(beats)]
    ram = s.wood(0.34, 556, pitch=390, body=104, hard=0.6, boom=0.9, dry=0.07)
    gate = s.stone(0.34, 561, pitch=330, boom=0.6)
    chains = s.steel(0.3, 565, pitch=840, decay=0.05)
    return s.in_hall(s.mix(0.79, *drums, (0.445, 1.25, ram), (0.45, 0.7, gate), (0.465, 0.22, chains)), 23, 0.16)


def shield(seed, pitch):
    """A round shield of lime wood with a rim of steel, and somebody behind it."""
    board = s.wood(0.3, seed, pitch=pitch, body=135, hard=0.35, boom=1.0, dry=0.05)
    return board + s.steel(0.3, seed + 3, pitch=pitch * 2.7, decay=0.06) * 0.24


def defence_holds():
    """Shields close, one, two, three. A blow falls on them, and they stand."""
    wall = [(i * 0.075, 0.5 + 0.1 * i, shield(561 + i * 7, 430 + 25 * i)) for i in range(3)]
    blow = s.wood(0.4, 583, pitch=340, body=116, hard=0.5, boom=1.2, dry=0.06)
    rim = s.steel(0.45, 586, pitch=980, decay=0.13)
    return s.in_hall(s.mix(0.78, *wall, (0.31, 1.2, blow), (0.312, 0.5, rim)), 24, 0.14)


def sack():
    """A wall gives way: the crack of a beam, and then stones, each smaller than the last."""
    beam = s.wood(0.25, 591, pitch=520, body=130, hard=0.9, boom=0.8, dry=0.03)
    stones = [
        (at, size, s.stone(0.36, 600 + i * 5, pitch=pitch, boom=0.9))
        for i, (at, size, pitch) in enumerate(
            [(0.07, 1.0, 250), (0.17, 0.8, 300), (0.25, 0.7, 275), (0.35, 0.5, 345), (0.42, 0.42, 390), (0.53, 0.26, 430), (0.6, 0.18, 480)]
        )
    ]
    dust = s.grains(0.7, 641, 1900, 260, 2200, 0.003)
    dust = dust / s.rms(dust) * s.rises(0.7, 0.18, 0.8) * 0.13
    return s.in_hall(s.mix(0.79, (0, 0.8, beam), *stones, (0.06, 1.0, dust)), 25, 0.16)


# ---- Walls ----


def wall():
    """Three blocks of stone on each other, and mortar between them."""
    blocks = [(at, size, s.stone(0.34, 651 + i * 5, pitch=pitch, boom=0.45)) for i, (at, size, pitch) in enumerate([(0.0, 0.7, 410), (0.19, 0.8, 380), (0.4, 1.0, 350)])]
    mortar = s.grains(0.15, 671, 1700, 500, 2900, 0.002)
    mortar = mortar / s.rms(mortar) * s.rises(0.15, 0.4, 0.5) * 0.06
    return s.in_hall(s.mix(0.7, *blocks, (0.07, 1.0, mortar), (0.27, 1.0, mortar)), 26, 0.12)


def repair():
    """A hammer on a peg: twice to drive it in, once more when it sits."""
    head = [(at, size, s.steel(0.2, 681 + i * 3, pitch=1500, decay=0.028)) for i, (at, size) in enumerate([(0.0, 0.32), (0.16, 0.36), (0.36, 0.26)])]
    peg = [(at, size, s.wood(0.26, 691 + i * 4, pitch=pitch, body=150, hard=0.6, boom=0.8, dry=0.036)) for i, (at, size, pitch) in enumerate([(0.0, 0.8, 480), (0.16, 0.9, 530), (0.36, 1.0, 590)])]
    return s.in_hall(s.mix(0.62, *head, *peg), 27, 0.1)


# ---- Banners ----


def flag(length, seed, up=0.25, down=0.6):
    """Heavy cloth that the wind opens: a rub that beats a few times."""
    x = np.linspace(0, 1, int(length * s.RATE))
    beat = 0.45 + 0.55 * np.abs(np.sin(np.pi * (2.6 * x + 0.6 * x**2)))
    return s.cloth(length, seed, up, down) * beat * 1.5


def pole(seed, pitch=360):
    """The foot of a pole of ash on hard earth."""
    return s.wood(0.3, seed, pitch=pitch, body=118, hard=0.3, boom=1.0, dry=0.05) + s.tap(0.3, seed + 4, 250, 1300, 0.018) * 0.3


def recruit():
    """A banner is planted, and the wind opens its cloth."""
    return s.in_hall(s.mix(0.74, (0, 0.8, pole(701)), (0.15, 1.6, flag(0.56, 706, 0.35, 0.45))), 28, 0.1)


def promote():
    """The cloth is pulled straight, and two clasps of steel close on it, the second one higher."""
    clasps = [(0.2, 0.6, s.steel(0.3, 717, pitch=1080, decay=0.05)), (0.34, 0.75, s.steel(0.3, 723, pitch=1420, decay=0.08))]
    return s.in_hall(s.mix(0.68, (0, 1.4, flag(0.3, 719, 0.5, 0.35)), *clasps, (0.34, 0.4, pole(711, 430))), 29, 0.12)


def rally():
    """To arms: a hand on a shield, short, short, long, and a blade leaves its sheath a little."""
    hits = [(0.0, 0.6, shield(721, 500)), (0.105, 0.65, shield(728, 500)), (0.25, 1.0, shield(735, 450))]
    draw = s.band(s.grains(0.26, 742, 3200, 900, 4600), 900, 4600)
    draw = draw / s.rms(draw) * s.rises(0.26, 0.75, 0.2) * 0.05
    return s.in_hall(s.mix(0.62, *hits, (0.29, 1.0, draw)), 30, 0.1)


def muster():
    """Every company stands up at once: cloth all round, and four shafts set down almost together."""
    shafts = [
        (at, size, pole(871 + i * 7, pitch))
        for i, (at, size, pitch) in enumerate([(0.27, 0.65, 340), (0.315, 0.8, 410), (0.355, 0.7, 370), (0.42, 0.9, 320)])
    ]
    cloths = [(0, 1.3, flag(0.4, 901, 0.5, 0.35)), (0.09, 1.1, flag(0.42, 905, 0.45, 0.4))]
    return s.in_hall(s.mix(0.76, *cloths, *shafts), 38, 0.14)


def march():
    """Four steps of a company on gravel, and what hangs on its belts."""
    parts = []
    for i in range(4):
        at = i * 0.165
        grit = s.grains(0.13, 751 + i, 2300, 350, 2600, 0.0024)
        grit = grit / s.rms(grit) * s.rises(0.13, 0.12, 0.85) * 0.12
        foot = s.tap(0.16, 756 + i, 160, 900, 0.028) * 0.55
        size = 1.0 if i % 2 == 0 else 0.75
        parts += [(at, size, grit), (at, size, foot), (at + 0.05, 0.05, s.steel(0.12, 761 + i * 2, 1650 + 130 * i, 0.03))]
    return s.in_hall(s.mix(0.74, *parts), 31, 0.1)


def displace():
    """Steel on steel: two blades meet, slide along each other, and one is thrown aside."""
    first = s.steel(0.4, 771, pitch=1060, decay=0.09)
    second = s.steel(0.4, 775, pitch=1290, decay=0.1)
    slide = s.grains(0.2, 779, 4200, 1300, 4300)
    slide = slide / s.rms(slide) * s.rises(0.2, 0.3, 0.6) * 0.09
    arm = s.wood(0.3, 783, pitch=380, body=130, hard=0.3, boom=0.9)
    return s.in_hall(
        s.mix(0.7, (0, 1.0, first), (0.0, 0.2, arm), (0.05, 1.0, slide), (0.21, 0.9, second), (0.215, 0.35, arm)), 32, 0.12
    )


# ---- Guilds, landmarks and laurels ----


def branch():
    """The guild goes up a step: a chest is put down, and a lute has two notes for it."""
    chest = s.wood(0.3, 791, pitch=420, body=140, hard=0.35, boom=0.9, dry=0.045)
    notes = [(0.07, 0.42, s.string(0.6, 794, 293.7)), (0.2, 0.5, s.string(0.55, 797, 440.0))]
    return s.in_hall(s.mix(0.75, (0, 0.85, chest), *notes), 33, 0.12)


def landmark():
    """The last stone of a tower, and its bell for the first time: twice, the second time higher."""
    last = s.stone(0.4, 801, pitch=330, boom=0.8)
    low = s.bell(1.15, 804, 392, 0.4)
    high = s.bell(1.0, 807, 587.3, 0.38)
    return s.in_hall(s.mix(1.27, (0, 0.8, last), (0.16, 0.4, low), (0.42, 0.46, high)), 34, 0.18)


def laurel():
    """Leaves are laid on a head, and a lute runs up three strings."""
    leaves = s.paper(0.34, 811, 0.35, 0.5, 900, 3800)
    notes = [(0.13 + i * 0.085, 0.42 + 0.05 * i, s.string(0.6, 814 + i * 3, pitch, 0.45)) for i, pitch in enumerate((370.0, 440.0, 587.3))]
    return s.in_hall(s.mix(0.79, (0, 0.9, leaves), *notes), 35, 0.16)


# ---- Action cards: parchment, heavier than the cards of the hand ----


def parchment(length, seed, up=0.35, down=0.5):
    """Stiff skin: lower than paper, and it cracks where it bends."""
    folds = s.grains(length, seed + 7, 70, 500, 2600, 0.004)
    folds = folds / s.rms(folds) * s.rises(length, up, down) * 0.07
    return s.paper(length, seed, up, down, 480, 2600) + folds


def action_draw():
    """A roll is pulled out from among others. Every one sounds alike, whatever it says."""
    return s.mix(0.44, (0, 1.0, parchment(0.36, 821, 0.6, 0.25)), (0.3, 0.45, s.slap(0.14, 829, 0.5)))


def action_play():
    """It is opened with one pull, and a seal is pressed on it."""
    seal = s.wood(0.3, 841, pitch=330, body=120, hard=0.15, boom=1.0, dry=0.05)
    return s.in_hall(
        s.mix(0.62, (0, 1.0, parchment(0.28, 831, 0.3, 0.4)), (0.28, 0.7, s.slap(0.3, 845, 0.9)), (0.282, 0.9, seal)), 36, 0.1
    )


def action_sell():
    """It is pushed over the table, and one thing comes back: a small crate, with metal on it."""
    crate = s.wood(0.28, 867, pitch=460, body=140, hard=0.4, boom=0.8, dry=0.04)
    clasp = s.coin(0.26, 861, 2150, 0.06)
    return s.in_hall(s.mix(0.6, (0, 1.0, parchment(0.28, 851, 0.4, 0.4)), (0.29, 0.9, crate), (0.295, 0.26, clasp)), 37, 0.08)


RECIPES = {
    "event-die": event_die,
    "raid-day": raid_day,
    "raid-attack": raid_attack,
    "defence-holds": defence_holds,
    "sack": sack,
    "wall": wall,
    "repair": repair,
    "recruit": recruit,
    "promote": promote,
    "rally": rally,
    "muster": muster,
    "march": march,
    "displace": displace,
    "branch": branch,
    "landmark": landmark,
    "laurel": laurel,
    "action-draw": action_draw,
    "action-play": action_play,
    "action-sell": action_sell,
}
