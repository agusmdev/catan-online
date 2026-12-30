"""Makes every sound of the game. Run it with `assets/packsound`, which starts Blender for its
numpy and its MP3 encoder. README.md explains it."""

import hashlib
import json
import sys
from pathlib import Path

import aud
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import measure  # noqa: E402
import synth as s  # noqa: E402
from check import EFFECTS, HALL, OUT, REPORT, source_hash  # noqa: E402

RATE = s.RATE
# Silence between two sounds of the one file, so that none reaches into the next.
GAP = 0.08
# The bed goes round in this time. The file has a bit more of the circle at both ends, because
# an MP3 cannot begin and end exactly.
ROUND = 24.0
MARGIN = 0.4


# ---- The effects: a recipe for each. The name is what the code asks for. ----


def die(seed, pitch, hard):
    """Bone on oak: small, light and hard, so it is bright, but the board answers."""
    length = 0.17
    bone = s.modes(
        length,
        [(pitch, 0.014, 1.0), (pitch * 1.62, 0.01, 0.7), (pitch * 2.6, 0.006, 0.4)],
        seed,
        strike=0.0002,
        uneven=0.12,
    )
    board = s.wood(length, seed + 5, pitch=470, body=190, hard=hard, boom=0.75, dry=0.026)
    return s.in_hall(bone * 0.45 + board * 0.8, seed, 0.07)


def road():
    """A stick of wood: one end touches, then the other."""
    first = s.wood(0.24, 11, pitch=610, body=172, hard=0.55, boom=0.5)
    second = s.wood(0.24, 14, pitch=540, body=150, hard=0.45, boom=0.7)
    return s.in_hall(s.mix(0.36, (0, 0.6, first), (0.062, 1.0, second)), 1)


def plank():
    """One of the planks of a road."""
    return s.in_hall(s.wood(0.17, 17, pitch=690, body=196, hard=0.5, boom=0.4, dry=0.026), 1, 0.07)


def settlement():
    """A small house: one round knock, and it settles."""
    knock = s.wood(0.32, 21, pitch=395, body=128, hard=0.35, boom=0.95, dry=0.045)
    rest = s.wood(0.2, 24, pitch=520, body=150, hard=0.3, boom=0.4)
    return s.in_hall(s.mix(0.4, (0, 1.0, knock), (0.085, 0.22, rest)), 2)


def city():
    """Walls of stone, then the roof of wood on them."""
    walls = s.stone(0.45, 31, pitch=330, boom=0.75)
    again = s.stone(0.4, 34, pitch=330, boom=0.6)
    roof = s.wood(0.35, 37, pitch=410, body=122, hard=0.4, boom=0.75, dry=0.05)
    return s.in_hall(s.mix(0.66, (0, 0.8, walls), (0.12, 0.5, again), (0.235, 1.0, roof)), 3, 0.12)


def deal(seed):
    """One card comes down on the others."""
    return s.mix(0.24, (0, 0.8, s.paper(0.11, seed, 0.6, 0.3)), (0.085, 0.9, s.slap(0.14, seed + 3, 0.35)))


def take():
    """A card is drawn out of a hand, against a sleeve."""
    return s.mix(
        0.36,
        (0, 1.0, s.paper(0.26, 51, 0.55, 0.35, 700, 3300)),
        (0.05, 0.7, s.cloth(0.3, 53)),
    )


def discard():
    """A few cards are laid down in a heap."""
    return s.mix(
        0.46,
        (0, 0.6, s.paper(0.16, 61, 0.5, 0.4, 700, 4200)),
        (0.12, 0.8, s.slap(0.2, 63, 0.5)),
        (0.2, 0.55, s.slap(0.2, 66, 0.4)),
        (0.265, 0.4, s.slap(0.19, 69, 0.35)),
    )


def trade():
    """A pouch is put down, and the silver in it moves."""
    bag = s.mix(0.6, (0, 1.0, s.cloth(0.34, 71)), (0.17, 0.5, s.slap(0.3, 73, 0.8)))
    coins = [
        (0.185, 0.36, s.coin(0.3, 74, 2550)),
        (0.225, 0.24, s.coin(0.3, 76, 3120)),
        (0.29, 0.28, s.coin(0.28, 78, 2790)),
        (0.36, 0.15, s.coin(0.24, 80, 3380, 0.07)),
    ]
    return s.in_hall(s.mix(0.62, (0, 1.0, bag), *coins), 4, 0.07)


def drag():
    """Something heavy is pulled over the land."""
    grit = s.grains(0.46, 81, 1500, 260, 1700, 0.003)
    grit = grit / s.rms(grit) * s.rises(0.46, 0.5, 0.3) * 0.13
    low = s.band(s.noise(0.46, 82), 110, 420)
    low = low / s.rms(low) * s.rises(0.46, 0.6, 0.25) * 0.09
    return s.in_hall(s.mix(0.5, (0, 1.0, grit), (0, 1.0, low)), 5, 0.1)


def robber():
    """And there it stands: a block of stone, on earth."""
    down = s.stone(0.5, 84, pitch=345, boom=0.5)
    earth = s.grains(0.2, 87, 900, 250, 1500, 0.003)
    earth = earth / s.rms(earth) * s.rises(0.2, 0.05, 0.9) * 0.05
    return s.in_hall(s.mix(0.56, (0, 1.0, down), (0.01, 1.0, earth)), 5, 0.14)


def buy():
    """The top card slides from the deck over the table."""
    return s.mix(
        0.48,
        (0, 1.0, s.paper(0.34, 91, 0.45, 0.35, 650, 3300)),
        (0.3, 0.75, s.slap(0.18, 93, 0.4)),
    )


def play():
    """A card is turned over and laid in the middle, under the hand."""
    turn = s.paper(0.2, 101, 0.7, 0.25, 700, 5000)
    hand = s.wood(0.3, 103, pitch=300, body=118, hard=0.12, boom=0.9)
    return s.in_hall(
        s.mix(0.52, (0, 0.8, turn), (0.17, 0.9, s.slap(0.25, 105, 0.8)), (0.172, 0.5, hand)), 6, 0.08
    )


def award():
    """A medal of bronze is put down before its new owner, and rings a little."""
    touch = s.wood(0.3, 111, pitch=480, body=140, hard=0.4, boom=0.7)
    high = s.bell(1.15, 113, 784, 0.34)
    low = s.bell(1.15, 116, 523, 0.4)
    return s.in_hall(s.mix(1.25, (0, 0.55, touch), (0.012, 0.42, low), (0.15, 0.5, high)), 7, 0.16)


def victory():
    """A lute and a frame drum in the hall: a rising chord, then the whole of it with a bell."""
    d, a, d2, f, a2, high = 146.8, 220.0, 293.7, 370.0, 440.0, 587.3
    beats = [(0.0, 0.8), (0.42, 0.45), (0.63, 0.5), (0.84, 0.85), (1.47, 1.0)]
    notes = [(0.0, d2), (0.21, f), (0.42, a2), (0.63, f), (0.84, a2)]
    parts = [(at, 0.62 * strength, s.drum(0.6, 120 + i)) for i, (at, strength) in enumerate(beats)]
    parts += [(at, 0.5, s.string(1.1, 130 + i, pitch)) for i, (at, pitch) in enumerate(notes)]
    chord = (d, a, d2, f, a2, high)
    parts += [
        (1.47 + i * 0.022, 0.42, s.string(1.7, 140 + i, pitch, 0.45, 0.9975))
        for i, pitch in enumerate(chord)
    ]
    parts.append((1.47, 0.16, s.bell(1.6, 150, 587.3, 0.7)))
    return s.in_hall(s.mix(3.1, *parts), 8, 0.2, 0.5)


def turn():
    """Two knuckles on the table, and a small bell far away."""
    one = s.wood(0.3, 161, pitch=455, body=165, hard=0.15, boom=0.7, dry=0.04)
    two = s.wood(0.3, 164, pitch=490, body=172, hard=0.2, boom=0.7, dry=0.04)
    far = s.bell(0.9, 166, 659.3, 0.3)
    return s.in_hall(s.mix(1.1, (0, 0.8, one), (0.17, 1.0, two), (0.185, 0.26, far)), 9, 0.16)


def time():
    """Three drops of a wooden clock, each a little higher."""
    ticks = [
        (i * 0.24, 0.75 + i * 0.12, s.wood(0.2, 171 + i * 3, 700 + i * 60, 190, 0.3, 0.3, 0.024))
        for i in range(3)
    ]
    return s.in_hall(s.mix(0.75, *ticks), 10, 0.1)


def message():
    """A fingernail on a pewter tankard."""
    ting = s.modes(
        0.42,
        [(1180, 0.08, 0.62), (1905, 0.07, 0.62), (2960, 0.045, 0.4), (410, 0.05, 0.7)],
        181,
        strike=0.0004,
    )
    return s.in_hall(s.mix(0.42, (0, 0.7, ting), (0, 0.5, s.tap(0.1, 183, 600, 3000, 0.004))), 11, 0.1)


RECIPES = {
    "die-1": lambda: die(1, 1750, 0.6),
    "die-2": lambda: die(41, 2050, 0.5),
    "die-3": lambda: die(83, 1530, 0.4),
    "road": road,
    "plank": plank,
    "settlement": settlement,
    "city": city,
    "deal-1": lambda: deal(301),
    "deal-2": lambda: deal(317),
    "take": take,
    "discard": discard,
    "trade": trade,
    "drag": drag,
    "robber": robber,
    "buy": buy,
    "play": play,
    "award": award,
    "victory": victory,
    "turn": turn,
    "time": time,
    "message": message,
}


# ---- The bed of the hall ----


def circle_band(signal, low, high, slope=2.0):
    """As `band`, but the end goes on into the beginning."""
    f = np.maximum(np.fft.rfftfreq(len(signal), 1 / RATE), 1e-3)
    shape = 1 / np.sqrt(1 + (low / f) ** (2 * slope)) / np.sqrt(1 + (f / high) ** (2 * slope))
    out = np.fft.irfft(np.fft.rfft(signal) * shape, len(signal))
    return out / s.rms(out)


def hall():
    random = np.random.default_rng(900)
    t = s.seconds(ROUND)
    angle = 2 * np.pi * t / ROUND

    def swell(*waves):
        """Slow, and the same again after one round. (times in a round, strength, start)"""
        return 1 + sum(strength * np.sin(times * angle + start) for times, strength, start in waves)

    air = circle_band(s.noise(ROUND, 901), 45, 210) * swell((5, 0.22, 0), (11, 0.16, 1), (23, 0.12, 2))
    flames = circle_band(s.noise(ROUND, 902), 260, 1300, 1.2)
    flicker = circle_band(s.noise(ROUND, 903), 1.5, 9, 1)
    flames *= np.clip(0.8 + 0.3 * flicker, 0.15, 2)
    # Two or three waves that run up a beach far below the window.
    waves = circle_band(s.noise(ROUND, 904), 220, 900, 1)
    waves *= np.clip(0.5 + 0.5 * np.sin(3 * angle - 1.2 + 0.5 * np.sin(2 * angle)), 0, 1) ** 1.7
    wind = circle_band(s.noise(ROUND, 905), 330, 520, 3) * np.clip(swell((2, 0.55, 2), (5, 0.3, 0)) - 0.6, 0, 2)
    bed = air * 0.24 + flames * 0.26 + waves * 0.3 + wind * 0.09

    # The wood of the fire: single pops, and now and then a small run of them.
    pops = np.zeros_like(bed)
    moments = list(random.uniform(0, ROUND, 62))
    for start in random.uniform(0, ROUND, 7):
        moments += list(start + np.cumsum(random.exponential(0.055, random.integers(4, 9))))
    for number, moment in enumerate(moments):
        strength = 0.35 + 1.5 * random.random() ** 3
        length = 0.09
        pitch = random.uniform(700, 2300)
        pop = s.tap(length, 1000 + number, 500, 4200, 0.003 + 0.006 * random.random()) * 0.9
        pop += s.modes(length, [(pitch, 0.008, 0.8), (pitch * 0.42, 0.014, 0.7)], 2000 + number)
        pop[-200:] *= np.linspace(1, 0, 200)
        at = (int(moment * RATE) + np.arange(len(pop))) % len(pops)
        pops[at] += pop * strength
    return bed + pops * 1.5


# ---- Files ----


def write(samples, path, kilobits):
    data = samples.astype(np.float32).reshape(-1, 1)
    aud.Sound.buffer(data, RATE).write(
        str(path), RATE, aud.CHANNELS_MONO, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, kilobits * 1000
    )


def read(path):
    """The file as a browser hears it."""
    return np.asarray(aud.Sound.file(str(path)).data())[:, 0].astype(np.float64)


def levelled(samples, lufs, peak):
    gain = 10 ** ((lufs - measure.loudest(samples)) / 20)
    # The first instant of a knock is far over the rest. It is rounded off, as an ear does too.
    most = 10 ** (peak / 20)
    return most * np.tanh(samples * gain / most)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pieces, places, at = [], {}, GAP
    pieces.append(np.zeros(int(GAP * RATE)))
    for name, recipe in RECIPES.items():
        sound = recipe()
        ends = 0.4 if name in ("victory", "award", "turn") else 0.045
        sound = levelled(s.finish(sound, fade_out=ends), EFFECTS["lufs"][name], EFFECTS["peak_db"] - 0.5)
        places[name] = (at, len(sound))
        pieces += [sound, np.zeros(int(GAP * RATE))]
        at += len(sound) / RATE + int(GAP * RATE) / RATE
    write(np.concatenate(pieces), OUT / "effects.mp3", EFFECTS["kilobits"])
    heard = read(OUT / "effects.mp3")
    effects = {}
    for name, (start, size) in places.items():
        first = round(start * RATE)
        effects[name] = {"start": round(start, 4), **measure.report(heard[first : first + size])}

    bed = hall()
    margin = int(MARGIN * RATE)
    bed *= 10 ** ((HALL["lufs"] - measure.overall(bed)) / 20)
    write(np.concatenate([bed[-margin:], bed, bed[:margin]]), OUT / "hall.mp3", HALL["kilobits"])
    heard = read(OUT / "hall.mp3")
    circle = heard[margin : margin + len(bed)]
    middle, high = measure.spectrum(circle)
    steps = np.abs(np.diff(circle))
    report = {
        "source": source_hash(),
        "files": {
            path.name: {
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in (OUT / "effects.mp3", OUT / "hall.mp3")
        },
        "effects": effects,
        "hall": {
            "start": MARGIN,
            "seconds": ROUND,
            "lufs": measure.overall(circle),
            "phone_lufs": measure.on_a_phone(circle, measure.overall),
            "peak_db": measure.decibels(np.max(np.abs(circle))),
            "middle_hz": middle,
            "over_6khz_percent": high,
            # The step from the last sample to the first, against the usual step between two.
            "seam": round(float(abs(circle[0] - circle[-1]) / np.percentile(steps, 99)), 2),
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")


main()
