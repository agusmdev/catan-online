"""Puts the islands of all parts into one square. Blender's own packer takes minutes for an exact margin."""

import math

import numpy as np


def islands(uv, corners, starts):
    """Label of the island of each corner. uv: (n, 2); corners: vertex of each corner; starts: first corner of each face."""
    n = len(uv)
    face = np.repeat(np.arange(len(starts)), np.diff(np.append(starts, n)))
    keys = np.concatenate([corners[:, None], np.round(uv * 1e5).astype(np.int64)], 1)
    _, point = np.unique(keys, axis=0, return_inverse=True)
    point = point.ravel()
    label = np.arange(point.max() + 1)
    while True:  # each face takes the lowest label of its points, and gives it back
        low = np.full(len(starts), n)
        np.minimum.at(low, face, label[point])
        new = label.copy()
        np.minimum.at(new, point, low[face])
        new = new[new]
        if (new == label).all():
            break
        label = new
    return np.unique(label[point], return_inverse=True)[1].ravel()


def upright(uv):
    """Turn an island so that its box is smallest, and lay it on its long side."""
    best = None
    for degrees in (0, 15, 30, 45, 60, 75, 5, 10, 20, 25, 35, 40, 50, 55, 65, 70, 80, 85):
        a = math.radians(degrees)
        turned = uv @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        size = np.ptp(turned, axis=0)
        if best is None or size[0] * size[1] < best[0] * 0.98:
            best = (size[0] * size[1], turned)
    turned = best[1] - best[1].min(axis=0)
    w, h = turned.max(axis=0)
    return turned if w >= h else np.stack([h - turned[:, 1], turned[:, 0]], 1)


def place(sizes, side):
    """Lower-left corners of boxes of whole pixels in a square, or None. Each goes to the lowest free spot."""
    sky = [(0, 0, side)]  # (x, y, width), from left to right
    out = []
    for w, h in sizes:
        best = None
        for i, (x, _, _) in enumerate(sky):
            if x + w > side:
                break
            y, left, j = 0, w, i
            while left > 0:
                y = max(y, sky[j][1])
                left -= sky[j][2]
                j += 1
            if y + h <= side and (best is None or (y, x) < best):
                best = (y, x)
        if best is None:
            return None
        y, x = best
        new = []
        for a, b, c in sky:
            if a < x:
                new.append((a, b, min(c, x - a)))
            if a + c > x + w:
                start = max(a, x + w)
                new.append((start, b, a + c - start))
        new.append((x, y + h, w))
        sky = sorted(new)
        out.append((x, y))
    return out


def pack(uv, label, side, margin):
    """New uv in 0..1. The islands keep their sizes to each other and are as large as fits."""
    order = np.argsort(label, kind="stable")
    groups = np.split(order, np.cumsum(np.bincount(label))[:-1])
    shapes = [upright(uv[g]) for g in groups]
    boxes = np.array([s.max(axis=0) for s in shapes])
    order = sorted(range(len(shapes)), key=lambda i: (-boxes[i][1], -boxes[i][0], i))
    gap = margin * 2

    def attempt(scale):
        sizes = np.ceil(boxes * scale).astype(int) + gap
        return place([tuple(sizes[i]) for i in order], side)

    low, high = 0.0, side / math.sqrt((boxes[:, 0] * boxes[:, 1]).sum())
    found = None
    for _ in range(11):
        middle = (low + high) / 2
        spots = attempt(middle)
        if spots:
            low, found = middle, spots
        else:
            high = middle
    assert found, "too many islands for this atlas: use copies(), or fewer and larger parts"
    out = np.empty_like(uv)
    for i, (x, y) in zip(order, found):
        out[groups[i]] = (shapes[i] * low + (x + margin, y + margin)) / side
    return out, float((boxes[:, 0] * boxes[:, 1]).sum() * low * low / side**2)
