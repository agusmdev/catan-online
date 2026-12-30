"""Colour maths without Blender: contrast, distance and simulated colour blindness."""
import numpy as np

SIM = {  # Machado, Oliveira and Fernandes 2009, full severity, linear RGB
    "normal": np.eye(3),
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
    "tritan": np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]),
}


def to_linear(c):
    c = np.asarray(c, float)
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def simulate(rgb, kind):
    return to_srgb(to_linear(rgb) @ SIM[kind].T)


def parse(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) / 255


def luminance(rgb):
    return to_linear(rgb) @ np.array([0.2126, 0.7152, 0.0722])


def contrast(a, b):
    hi, lo = sorted((float(luminance(a)), float(luminance(b))), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def lab(rgb):
    xyz = to_linear(rgb) @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def distance(a, b):
    return float(np.linalg.norm(lab(a) - lab(b)))
