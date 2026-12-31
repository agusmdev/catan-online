"""What the sounds are made of: wood, stone, paper, cloth and metal, from arithmetic alone.

Every function returns samples between about -1 and 1 at RATE. Nothing is recorded or downloaded,
and the same seed gives the same sound.
"""

import numpy as np

RATE = 44100


def seconds(length):
    """The time of each sample."""
    return np.arange(int(length * RATE)) / RATE


def noise(length, seed):
    return np.random.default_rng(seed).standard_normal(int(length * RATE))


def band(signal, low, high, slope=2.0):
    """Keeps what lies between two frequencies, with soft edges and no ringing."""
    size = len(signal)
    room = 2 ** int(np.ceil(np.log2(size * 2)))
    f = np.maximum(np.fft.rfftfreq(room, 1 / RATE), 1e-3)
    shape = 1 / np.sqrt(1 + (low / f) ** (2 * slope)) / np.sqrt(1 + (f / high) ** (2 * slope))
    return np.fft.irfft(np.fft.rfft(signal, room) * shape, room)[:size]


def modes(length, partials, seed, strike=0.0015, uneven=0.0):
    """A thing that was struck: `partials` are (frequency, decay in s, strength).

    `strike` is how long the touch lasts. A soft thing touches for longer and wakes fewer high tones.
    `uneven`: wood and stone are not the same all through, so each tone of theirs is several that lie
    close by. One alone would sing like a xylophone, or like a computer.
    """
    random = np.random.default_rng(seed)
    t = seconds(length)
    out = np.zeros_like(t)
    for frequency, decay, strength in partials:
        for part in np.linspace(-1, 1, 7) if uneven else [0.0]:
            f = frequency * (1 + part * uneven) * random.uniform(0.985, 1.015)
            soft = 1 / (1 + (f * strike * 1.6) ** 2)
            size = random.uniform(0.25, 0.6) if uneven else 1.0
            start = random.uniform(-0.9, 0.9) if uneven else 0.0
            fade = np.exp(-t / (decay * (random.uniform(0.6, 1.2) if uneven else 1.0)))
            out += strength * soft * size * fade * np.sin(2 * np.pi * f * t + start)
    return out


def tap(length, seed, low, high, decay):
    """The noise of the touch itself."""
    t = seconds(length)
    return band(noise(length, seed), low, high) * np.exp(-t / decay)


def wood(length, seed, pitch=420, body=130, hard=0.5, boom=0.6, dry=0.035):
    """Wood on the oak table: a short clack of the thing, and the board under it."""
    clack = modes(
        length,
        [
            (pitch, dry, 1.0),
            (pitch * 2.14, dry * 0.7, 0.62),
            (pitch * 3.47, dry * 0.5, 0.42),
            (pitch * 5.2, dry * 0.35, 0.25),
            (pitch * 7.9, dry * 0.22, 0.14),
        ],
        seed,
        strike=0.0011 - 0.0008 * hard,
        uneven=0.24,
    )
    table = modes(
        length,
        [(body, 0.075, 1.0), (body * 1.72, 0.055, 0.7), (body * 2.63, 0.04, 0.45)],
        seed + 1,
        strike=0.002,
        uneven=0.2,
    )
    touch = tap(length, seed + 2, 700, 2600 + 3400 * hard, 0.004 + 0.003 * (1 - hard))
    # The board carries the weight, but a phone plays nothing below 300 Hz: the clack must tell it too.
    return clack * 0.95 + table * boom * 0.3 + touch * 0.3 * (0.4 + hard)


def stone(length, seed, pitch=310, boom=1.0):
    """Stone or a full weight of it: dull, with hardly a tone."""
    block = modes(
        length,
        [(pitch, 0.05, 0.8), (pitch * 1.83, 0.036, 0.8), (pitch * 3.9, 0.02, 0.45)],
        seed,
        uneven=0.3,
    )
    table = modes(length, [(78, 0.13, 1.0), (117, 0.1, 0.8), (196, 0.06, 0.5)], seed + 1, 0.003, 0.2)
    grit = tap(length, seed + 2, 500, 3200, 0.011)
    return block * 0.9 + table * boom * 0.4 + grit * 0.45


def grains(length, seed, rate, low, high, grain=0.0016):
    """Many small touches: paper that slides, grit under stone. `rate` is how many in a second."""
    random = np.random.default_rng(seed)
    size = int(length * RATE)
    spikes = np.zeros(size)
    count = max(1, int(rate * length))
    spikes[random.integers(0, size, count)] += random.standard_normal(count) * random.random(count)
    t = seconds(grain * 6)
    shape = np.exp(-t / grain) * random.standard_normal(len(t))
    rough = np.convolve(spikes, shape)[:size]
    return band(rough, low, high)


def rises(length, up, down, power=1.6):
    """How loud a slide is over its time: `up` and `down` are parts of the whole."""
    x = np.linspace(0, 1, int(length * RATE))
    ramp = np.clip(x / up, 0, 1) * np.clip((1 - x) / down, 0, 1)
    return (0.5 - 0.5 * np.cos(np.pi * ramp)) ** power


def paper(length, seed, up=0.35, down=0.5, low=900, high=5200):
    """A card that slides over another or over the wood."""
    air = band(noise(length, seed), low, high * 0.8, 1.5)
    rough = grains(length, seed + 1, 2600, low * 1.2, high)
    level = rises(length, up, down)
    return (air / rms(air) * 0.5 + rough / rms(rough) * 0.6) * level * 0.16


def slap(length, seed, weight=0.5):
    """A card that lies down flat: air, then a little of the table."""
    snap = tap(length, seed, 900, 4800, 0.009)
    puff = tap(length, seed + 1, 180, 900, 0.022)
    table = modes(length, [(150, 0.05, 1.0), (247, 0.035, 0.6)], seed + 2, strike=0.003)
    return snap * 0.42 + puff * 0.7 + table * weight * 0.35


def cloth(length, seed, up=0.3, down=0.6):
    """A pouch or a sleeve."""
    rub = band(noise(length, seed), 260, 1700, 1.3)
    folds = band(noise(length, seed + 1), 3, 14, 1)
    folds = 0.65 + 0.35 * folds / np.max(np.abs(folds))
    return rub / rms(rub) * folds * rises(length, up, down) * 0.13


def coin(length, seed, pitch=2700, decay=0.1):
    """A small silver coin that falls on others. Thin metal, damped by its neighbours."""
    ring = modes(
        length,
        [
            (pitch, decay, 0.8),
            (pitch * 1.41, decay * 0.8, 0.6),
            (pitch * 2.09, decay * 0.55, 0.34),
            (pitch * 2.87, decay * 0.35, 0.16),
        ],
        seed,
        strike=0.00012,
    )
    return ring * 0.5 + tap(length, seed + 1, 1500, 6000, 0.003) * 0.5


def steel(length, seed, pitch=1150, decay=0.09, strike=0.00035):
    """A blade or the rim of a shield: a long bar, whose tones lie far apart and fit no chord.

    Each tone is two that beat against each other, because no blade is the same on both sides.
    """
    partials = []
    for ratio, fade, strength in ((0.36, 0.8, 0.5), (1, 1, 0.8), (1.93, 0.8, 0.7), (3.16, 0.55, 0.45), (4.4, 0.35, 0.2)):
        partials += [(pitch * ratio, decay * fade, strength), (pitch * ratio * 1.035, decay * fade * 0.8, strength * 0.7)]
    return modes(length, partials, seed, strike) * 0.4 + tap(length, seed + 1, 900, 5000, 0.004) * 0.5


def bell(length, seed, pitch=620, decay=0.7, strike=0.0009):
    """A little bronze bell, struck with wood: hum, prime, tierce, quint, nominal."""
    return modes(
        length,
        [
            (pitch * 0.5, decay * 1.25, 0.34),
            (pitch, decay, 0.7),
            (pitch * 1.19, decay * 0.75, 0.42),
            (pitch * 1.5, decay * 0.5, 0.2),
            (pitch * 2.0, decay * 0.6, 0.5),
            (pitch * 2.74, decay * 0.3, 0.2),
            (pitch * 4.07, decay * 0.18, 0.1),
        ],
        seed,
        strike=strike,
    ) * 0.6 + tap(length, seed + 1, 900, 3600, 0.004) * 0.14


def string(length, seed, pitch, soft=0.5, decay=0.996):
    """A gut string of a lute, plucked with the finger (Karplus and Strong)."""
    period = RATE / pitch
    size = int(period)
    part = period - size
    random = np.random.default_rng(seed)
    pluck = random.uniform(-1, 1, size + 2)
    for _ in range(2 + int(soft * 5)):
        pluck = (pluck + np.roll(pluck, 1)) / 2
    pluck -= pluck.mean()
    total = int(length * RATE)
    out = np.zeros(total + size + 2)
    out[: size + 2] = pluck
    # One period at a time, so that numpy can do it: every sample needs only older ones.
    for start in range(size + 2, total, size - 1):
        end = min(start + size - 1, total)
        old = np.arange(start, end) - size
        between = out[old] * (1 - part) + out[old - 1] * part
        before = out[old - 1] * (1 - part) + out[old - 2] * part
        out[start:end] = decay * (0.5 * between + 0.5 * before)
    out = out[:total]
    body = modes(length, [(112, 0.06, 1.0), (218, 0.05, 0.6)], seed + 1, strike=0.002)
    return out / np.max(np.abs(out)) * 0.8 + body * 0.18


def drum(length, seed, pitch=92):
    """A frame drum with a skin, struck with the flat hand."""
    t = seconds(length)
    fall = pitch * (1 + 0.35 * np.exp(-t / 0.03))
    skin = np.sin(2 * np.pi * np.cumsum(fall) / RATE) * np.exp(-t / 0.16)
    return skin * 0.55 + tap(length, seed, 250, 1500, 0.022) * 0.9


# ---- Putting them together ----


def rms(signal):
    return float(np.sqrt(np.mean(np.square(signal)))) or 1e-9


def mix(length, *parts):
    """Lays (start in s, strength, samples) over each other."""
    out = np.zeros(int(length * RATE))
    for start, strength, samples in parts:
        at = int(start * RATE)
        end = min(len(out), at + len(samples))
        out[at:end] += strength * samples[: end - at]
    return out


def in_hall(signal, seed, wet=0.1, tail=0.28):
    """The room round the table: a short answer of stone walls, darker the later it comes."""
    t = seconds(tail)
    echo = np.zeros_like(t)
    for low, high, decay in ((160, 900, 0.09), (900, 2400, 0.06), (2400, 5000, 0.035)):
        echo += band(noise(tail, seed + int(low)), low, high) * np.exp(-t / decay)
    echo[: int(0.006 * RATE)] = 0
    echo /= np.sqrt(np.sum(echo**2))
    size = len(signal) + len(echo)
    room = 2 ** int(np.ceil(np.log2(size)))
    answer = np.fft.irfft(np.fft.rfft(signal, room) * np.fft.rfft(echo, room), room)[: len(signal)]
    return signal + wet * answer * rms(signal) / rms(answer) * 2


def finish(signal, fade_in=0.0012, fade_out=0.05, lead=0.003):
    """No click: no rumble and no hiss, and both ends come from silence and go to it."""
    out = band(signal, 55, 8000, 2)
    start, end = int(fade_in * RATE), min(int(fade_out * RATE), len(out) // 2)
    out[:start] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(start) / start)
    out[-end:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, end + 1) / end)
    return np.concatenate([np.zeros(int(lead * RATE)), out])
