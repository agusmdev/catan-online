"""The three backs. Leather in the colour of the branch with a gilded emblem: a mallet and a chisel under a set square for the
works, a balance in a ring of coins for the fair, a bell in a shield for the watch. Three outlines, so that nobody needs the colour:
a square on its point, a circle, a shield."""
import back
from back import F, boxed
import numpy as np


class Relief:
    """Heights and materials that are laid over each other: 1 gold, 2 enamel, 3 stones."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.h, self.kind = np.full(x.shape, 0.004), np.full(x.shape, 2)

    def add(self, height, k=1, over=0.10, most=0.018):
        on = height > over
        self.h = np.where(on, np.maximum(self.h, 0.004 + height * most), self.h)
        self.kind = np.where(on, k, self.kind)

    def clear(self, mask):
        """Down to the leather again."""
        self.h, self.kind = np.where(mask, 0.004, self.h), np.where(mask, 2, self.kind)

    def leaf(self, cx, cy, angle, length, width, most=0.016):
        u, w = F.turned(self.x, self.y, cx, cy, angle)
        self.add(F.leaf(u, w, length, width, 5), most=most)

    def stone(self, cx, cy, r, most=0.028, k=3):
        q = np.hypot(self.x - cx, self.y - cy) / r
        self.add(np.where(q < 1, np.sqrt(np.clip(1 - q * q, 0, 1)), 0), k, 0.02, most)


def rounded(d, w):
    """A cushion: 1 deep inside a shape, 0 at its edge. `d` is the distance to the edge, positive inside."""
    return np.sqrt(np.clip(1 - np.clip(1 - d / w, 0, 1) ** 2, 0, 1)) * (d > 0)


def bar(x, y, x0, y0, x1, y1, w0, w1=None):
    """Distance into a tapered bar from one point to the other."""
    w1 = w0 if w1 is None else w1
    dx, dy = x1 - x0, y1 - y0
    l = np.hypot(dx, dy)
    t = ((x - x0) * dx + (y - y0) * dy) / l
    s = np.abs(-(x - x0) * dy + (y - y0) * dx) / l
    return np.minimum(w0 + (w1 - w0) * np.clip(t / l, 0, 1) - s, np.minimum(t, l - t))


def border(p):
    """What the three backs share: a thin line, and a spray in each corner."""
    ax, ay = np.abs(p.x), np.abs(p.y)
    p.add(F.bump(np.maximum(ax - 0.405, ay - 0.655), 0.006), most=0.010)


def corner(p, turns):
    ax, ay = np.abs(p.x), np.abs(p.y)
    for turn, l, w in turns:
        u, w_ = F.turned(0.395 - ax, 0.645 - ay, 0, 0, turn)
        p.add(F.leaf(u, w_, l, w, 5), most=0.016)


def works(x, y):
    p = Relief(x, y)
    # blind tooling: courses of stones
    row = np.floor(y / 0.052)
    joint = np.minimum(np.abs(y / 0.052 - row - 0.5) * 0.052, 0.026)
    side = np.abs(((x / 0.104 + 0.5 * (row % 2)) % 1) - 0.5) * 0.104
    d = np.minimum(0.026 - joint, 0.052 - side)
    p.h = 0.0012 + 0.0030 * np.clip(d / 0.006, 0, 1)
    border(p)
    corner(p, ((45, 0.19, 0.036), (12, 0.17, 0.026), (78, 0.17, 0.026)))
    m = np.abs(x) + np.abs(y)  # a square on its point
    p.clear(m < 0.405)
    p.add(rounded(0.400 - m, 0.02) * (m > 0.345), most=0.020)
    p.add(F.bump(m - 0.3725, 0.012) * (0.6 + 0.4 * np.abs(np.sin((x - y) * 62)) * np.abs(np.sin((x + y) * 62)) ** 0.2), most=0.026)
    p.add(F.bump(m - 0.325, 0.006), most=0.012)
    for cx, cy in ((0.372, 0), (-0.372, 0), (0, 0.372), (0, -0.372)):
        p.stone(cx, cy, 0.030, 0.026, 1)
        p.stone(cx, cy, 0.021, 0.036)
    whole = x, y
    x, y = p.x, p.y = x / 1.25, (y - 0.022) / 1.25  # the tools fill their square
    # the set square behind: two arms with marks
    top = 0.185
    for s in (-1, 1):
        d = bar(x, y, s * -0.004, top + 0.004, s * 0.196, top - 0.196, 0.021)
        p.add(rounded(d, 0.006), most=0.012)
        for k in range(7):
            q = 0.030 + k * 0.023
            u, w = F.turned(x, y, s * q, top - q, -45 * s)
            p.h = np.where((np.abs(u if s > 0 else -u) < 0.0022) & (np.abs(w) < 0.0125) & (d > 0), 0.007, p.h)
    # a mallet and a chisel crossed
    q = bar(x, y, 0.106, -0.160, -0.060, 0.030, 0.0135, 0.0115)
    p.clear(q > -0.007)
    p.add(rounded(q, 0.011), most=0.022)
    u, w = F.turned(x, y, -0.074, 0.046, 130.5)
    head = np.minimum(0.050 - np.abs(u), 0.082 + 0.12 * u - np.abs(w))
    p.clear(head > -0.007)
    p.add(rounded(head, 0.016), most=0.030)
    p.add(F.bump(np.abs(w) - 0.056, 0.005) * (head > 0.003), most=0.034)
    p.stone(-0.074, 0.046, 0.017, 0.040)
    c = bar(x, y, -0.104, -0.164, 0.056, 0.014, 0.0230, 0.0100)
    p.clear(c > -0.010)
    p.add(rounded(c, 0.010), most=0.026)
    c = bar(x, y, 0.050, 0.007, 0.112, 0.079, 0.0185, 0.0215)
    p.clear(c > -0.006)
    p.add(rounded(c, 0.017) * (0.86 + 0.14 * np.abs(np.sin((x + y) * 160))), most=0.032)
    c = bar(x, y, 0.108, 0.074, 0.120, 0.088, 0.027)
    p.add(rounded(c, 0.010), most=0.036)
    x, y = p.x, p.y = whole
    for s in (-1, 1):  # above and below
        for turn, l, w in ((90, 0.15, 0.034), (35, 0.15, 0.026), (145, 0.15, 0.026)):
            p.leaf(0, s * 0.445, turn * s, l, w)
        p.stone(0, s * 0.450, 0.022)
    return p.h, p.kind


def fair(x, y):
    p = Relief(x, y)
    # blind tooling: lozenges with a point, as on woven cloth
    u, w = (x + y) / 0.056, (x - y) / 0.056
    d = np.minimum(0.5 - np.abs(u % 1 - 0.5), 0.5 - np.abs(w % 1 - 0.5))
    p.h = 0.0042 - 0.0026 * np.clip(1 - d / 0.09, 0, 1) + 0.0020 * F.bump(np.hypot(u % 1 - 0.5, w % 1 - 0.5), 0.13)
    border(p)
    corner(p, ((52, 0.20, 0.038), (16, 0.15, 0.028), (88, 0.15, 0.028)))
    r, a = np.hypot(x, y), np.arctan2(y, x)
    p.clear(r < 0.325)
    p.add(F.bump(r - 0.232, 0.008), most=0.013)
    p.add(F.bump(r - 0.328, 0.008) * (0.6 + 0.4 * np.abs(np.sin(a * 40))), most=0.016)
    n = 14
    for k in range(n):  # a ring of coins
        t = 2 * np.pi * k / n + np.pi / 2
        cx, cy = 0.279 * np.cos(t), 0.279 * np.sin(t)
        q = np.hypot(x - cx, y - cy)
        p.add(rounded(0.041 - q, 0.006), most=0.014)
        p.add(F.bump(q - 0.034, 0.006), most=0.021)
        if k % 2:
            p.stone(cx, cy, 0.016, 0.026)
        else:
            b = np.arctan2(y - cy, x - cx)
            p.add(rounded(0.020 * (0.55 + 0.45 * np.abs(np.cos(2 * b))) - q, 0.010), most=0.022)
    # the balance
    p.add(rounded(bar(x, y, 0, -0.150, 0, 0.118, 0.0125, 0.0085), 0.010), most=0.024)
    for cy, rr in ((-0.080, 0.021), (0.030, 0.017)):
        p.stone(0, cy, rr, 0.028, 1)
    foot = np.minimum(0.026 - np.abs(y + 0.158) , 0.070 - np.abs(x) - 1.1 * np.clip(y + 0.158, 0, 1))
    p.add(rounded(foot, 0.012), most=0.026)
    arch = 0.122 - 1.15 * x * x - 0.02 * np.abs(np.sin(x * 21))
    p.add(rounded(np.minimum(0.0125 * (1.25 - 2.6 * np.abs(x)) - np.abs(y - arch), 0.166 - np.abs(x)), 0.009), most=0.026)
    p.stone(0, 0.126, 0.030, 0.026, 1)
    p.stone(0, 0.126, 0.020, 0.038)
    p.leaf(0, 0.150, 90, 0.060, 0.020, 0.022)
    for s in (-1, 1):
        px, py = s * 0.152, 0.092
        p.stone(px, py, 0.013, 0.026, 1)
        for e in (-1, 1):  # the chains
            q = bar(x, y, px, py - 0.006, px + e * 0.050, -0.055, 0.0042)
            p.add(rounded(q, 0.004) * (0.6 + 0.4 * np.abs(np.sin(y * 210))), most=0.013)
        v = (y + 0.058)
        bowl = np.minimum(np.where(v < 0, 0.060 - np.hypot(x - px, v * 1.45), -1), -v + 0.001)
        p.add(rounded(bowl, 0.022), most=0.026)
        p.add(rounded(np.minimum(0.0065 - np.abs(y + 0.056), 0.066 - np.abs(x - px)), 0.006), most=0.030)
        if s < 0:
            for cx, cy in ((-0.024, -0.041), (0.002, -0.040), (0.026, -0.041), (-0.011, -0.022), (0.014, -0.021)):
                p.stone(px + cx, cy, 0.0155, 0.020, 1)
        else:
            p.stone(px, -0.030, 0.024, 0.030)
    for s in (-1, 1):
        for turn, l, w in ((90, 0.17, 0.042), (40, 0.14, 0.028), (140, 0.14, 0.028), (8, 0.12, 0.020), (172, 0.12, 0.020)):
            p.leaf(0, s * 0.415, turn * s, l, w, 0.018)
        p.stone(0, s * 0.415, 0.024)
    return p.h, p.kind


def shield(x, y, k=1.0):
    """Distance into a shield, about."""
    ax = np.abs(x)
    top = 0.255 * k - y
    low = 0.295 * k * np.sqrt(np.clip(1 - (np.clip(0.04 * k - y, 0, 1) / (0.40 * k)) ** 1.9, 0, 1)) - ax
    return np.minimum(np.minimum(top, low * 0.9), y + 0.362 * k)


def watch(x, y):
    p = Relief(x, y)
    # blind tooling: scales, as on a coat of plates
    s = 0.054
    best = np.zeros(x.shape)
    for k in range(-20, 21):
        cy = k * s * 0.72
        cx = (np.round(x / s - 0.5 * (k % 2)) + 0.5 * (k % 2)) * s
        q = np.hypot(x - cx, (y - cy) * 0.95) / (s * 0.60)
        best = np.where(q < 1, np.maximum(best, 0.0022 + 0.0022 * q ** 5 - 0.0009 * (y - cy) / s), best)
    p.h = 0.0012 + best
    border(p)
    corner(p, ((45, 0.20, 0.034), (20, 0.18, 0.024), (70, 0.18, 0.024)))
    d = shield(x, y + 0.02)
    # two spears crossed behind the shield
    for e in (-1, 1):
        q = bar(x, y, e * 0.300, -0.440, -e * 0.262, 0.385, 0.0105)
        p.add(rounded(q, 0.009), most=0.016)
        q = bar(x, y, -e * 0.244, 0.358, -e * 0.318, 0.468, 0.036, 0.0)
        p.add(rounded(q, 0.022), most=0.026)
        q = bar(x, y, -e * 0.232, 0.341, -e * 0.250, 0.367, 0.024)
        p.add(rounded(q, 0.010), most=0.024)
    p.clear(d > -0.010)
    p.add(rounded(d, 0.012) * (d < 0.046), most=0.024)
    p.add(F.bump(d - 0.023, 0.009), most=0.032)
    p.add(F.bump(d - 0.062, 0.005), most=0.012)
    # rays behind the bell
    a = np.arctan2(y - 0.02, x)
    r = np.hypot(x, y - 0.02)
    p.add(np.clip(np.cos(a * 22) * 2.2, 0, 1) * (d > 0.074) * (r > 0.02) * (0.4 + 0.6 * np.clip(r / 0.2, 0, 1)), most=0.0065)
    # the bell
    t = np.clip((0.112 - y) / 0.200, 0, 1)
    half = 0.052 + 0.040 * t + 0.052 * t ** 5 + 0.004 * np.cos(t * 9)
    dome = np.where(y > 0.112, np.sqrt(np.clip(1 - ((y - 0.112) / 0.036) ** 2, 0, 1)) * 0.052, half)
    bell = np.minimum(np.minimum(dome - np.abs(x), y + 0.090), 0.148 - y)
    p.clear(bell > -0.012)
    p.stone(0, -0.112, 0.029, 0.026, 1)
    p.add(np.sqrt(np.clip(1 - (x / (dome + 1e-4)) ** 2, 0, 1)) * (bell > 0), most=0.036, over=0.02)
    for cy, w in ((0.080, 0.005), (0.064, 0.004), (-0.046, 0.005), (-0.080, 0.008)):
        p.h += 0.006 * F.bump(y - cy, w) * (bell > 0.002)
    crown = np.abs(np.hypot(x, (y - 0.158) * 0.95) - 0.020) - 0.0085
    p.add(rounded(-crown, 0.007) * (y > 0.140), most=0.026)
    p.stone(0, 0.014, 0.021, 0.046)
    for e in (-1, 1):  # the sound of it
        for rr in (0.168, 0.200):
            q = np.hypot(x, y - 0.0)
            arc = (np.abs(np.degrees(np.arctan2(y, e * x))) < 24) & (d > 0.078)
            p.clear(arc & (np.abs(q - rr) < 0.012))
            p.add(F.bump(q - rr, 0.0065) * arc, most=0.018)
    for turn, l, w in ((90, 0.13, 0.034), (38, 0.12, 0.024), (142, 0.12, 0.024)):
        p.leaf(0, 0.445, turn, l, w)
    p.stone(0, 0.445, 0.022)
    for turn, l, w in ((-90, 0.10, 0.030), (-30, 0.12, 0.022), (-150, 0.12, 0.022)):
        p.leaf(0, -0.505, turn, l, w)
    p.stone(0, -0.505, 0.020)
    return p.h, p.kind


def build(part):
    F.cover = {"back-works": works, "back-fair": fair, "back-watch": watch}[part]
    return F.build(False, back=True)
