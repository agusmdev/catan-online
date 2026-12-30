"""How loud, how long and how clean a sound is. For the build, which measures the finished files."""

import numpy as np

RATE = 44100
SILENT = -99.0


def decibels(value):
    return round(float(20 * np.log10(value)), 1) if value > 1e-5 else SILENT


def weighted(signal):
    """The K curve of ITU-R BS.1770, which hears as an ear does: less bass, more of the middle."""
    room = 2 ** int(np.ceil(np.log2(len(signal) * 2)))
    f = np.fft.rfftfreq(room, 1 / RATE)
    z = np.exp(-2j * np.pi * f / RATE)

    def section(b, a):
        return (b[0] + b[1] * z + b[2] * z**2) / (a[0] + a[1] * z + a[2] * z**2)

    # The two filters of the standard, made for this rate from their analogue form.
    def shelf(f0=1681.974450955533, gain=3.999843853973347, q=0.7071752369554196):
        k, v = np.tan(np.pi * f0 / RATE), 10 ** (gain / 20)
        vb = v**0.4996667741545416
        a0 = 1 + k / q + k * k
        b = [(v + vb * k / q + k * k) / a0, 2 * (k * k - v) / a0, (v - vb * k / q + k * k) / a0]
        return section(b, [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])

    def high_pass(f0=38.13547087602444, q=0.5003270373238773):
        k = np.tan(np.pi * f0 / RATE)
        a0 = 1 + k / q + k * k
        return section([1, -2, 1], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])

    curve = shelf() * high_pass()
    return np.fft.irfft(np.fft.rfft(signal, room) * curve, room)[: len(signal)]


def loudest(signal):
    """LUFS of the loudest 0.4 s, which is the "momentary" loudness of the standard.

    A shorter sound counts with silence around it, as the ear does.
    """
    size = int(0.4 * RATE)
    power = np.square(np.pad(weighted(signal), (0, max(0, size - len(signal)))))
    sums = np.concatenate([[0.0], np.cumsum(power)])
    mean = float(np.max(sums[size:] - sums[:-size])) / size
    return round(-0.691 + 10 * np.log10(max(mean, 1e-10)), 1)


def overall(signal):
    """LUFS of the whole, for a bed that never stops."""
    return round(-0.691 + 10 * np.log10(float(np.mean(np.square(weighted(signal))))), 1)


def on_a_phone(signal, how=loudest):
    """The loudest 0.4 s again, as a small speaker plays it: nothing below about 400 Hz."""
    room = 2 ** int(np.ceil(np.log2(len(signal) * 2)))
    f = np.maximum(np.fft.rfftfreq(room, 1 / RATE), 1e-3)
    small = 1 / np.sqrt(1 + (400 / f) ** 6)
    return how(np.fft.irfft(np.fft.rfft(signal, room) * small, room)[: len(signal)])


def spectrum(signal):
    """The middle of its energy in Hz, and which part of it lies over 6 kHz, in percent."""
    power = np.abs(np.fft.rfft(signal)) ** 2
    f = np.fft.rfftfreq(len(signal), 1 / RATE)
    total = np.cumsum(power)
    middle = f[np.searchsorted(total, total[-1] / 2)]
    return round(float(middle)), round(float(power[f > 6000].sum() / total[-1] * 100), 1)


def purest(signal):
    """How much of its energy lies within a semitone of its strongest tone, in percent."""
    size = 2 ** int(np.ceil(np.log2(max(len(signal), RATE // 2))))
    power = np.abs(np.fft.rfft(signal, size)) ** 2
    f = np.fft.rfftfreq(size, 1 / RATE)
    top = f[np.argmax(power)]
    near = (f > top / 1.03) & (f < top * 1.03)
    return round(float(power[near].sum() / power.sum() * 100))


def report(signal):
    middle, high = spectrum(signal)
    edge = int(0.001 * RATE)
    return {
        "seconds": round(len(signal) / RATE, 3),
        "lufs": loudest(signal),
        "phone_lufs": on_a_phone(signal),
        "peak_db": decibels(np.max(np.abs(signal))),
        "middle_hz": middle,
        "over_6khz_percent": high,
        "tone_percent": purest(signal),
        # The first and the last thousandth of a second: anything here would be a click.
        "start_db": decibels(np.max(np.abs(signal[:edge]))),
        "end_db": decibels(np.max(np.abs(signal[-edge:]))),
    }
