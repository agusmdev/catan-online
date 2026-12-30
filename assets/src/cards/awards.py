"""The two award tiles: square, with the gilded frame and corner rosettes of the board's page."""

from development import helmet, paved, tree
from kit import CREAM, GOLD, INK, STEEL_LIT, TEAL, VELLUM, VERMILION, WALL, art, bands, curve, rect, rounded, straps

BOX, IN = (-0.5, -0.5, 0.5, 0.5), (-0.405, -0.405, 0.405, 0.405)


def tile(p, stripes, picture):
    p.fill(rounded(-0.488, -0.488, 0.488, 0.488, 0.045), INK, 0.022, VELLUM)
    p.raised(rounded(-0.462, -0.462, 0.462, 0.462, 0.030), 0.018, GOLD, 0.020)
    p.clip(rect(*IN))
    bands(p, IN, stripes)
    picture(p)
    p.end()
    p.line(rect(*IN), 0.026, INK, True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.408, sy * 0.408
            p.disc(x, y, 0.066, GOLD, 0.020)
            p.disc(x, y, 0.036, "#2b437f", 0.012)
            p.disc(x, y, 0.014, CREAM, 0)


def house(p, x, y, s):
    p.fill(rect(x - 0.075 * s, y, x + 0.075 * s, y + 0.10 * s), WALL)
    p.fill(rect(x - 0.022 * s, y, x + 0.022 * s, y + 0.060 * s), INK, 0)
    p.fill([(x - 0.115 * s, y + 0.09 * s), (x + 0.115 * s, y + 0.09 * s), (x, y + 0.225 * s)], VERMILION)


def longest_road(p):
    tree(p, 0.02, 0.165, 0.85, VERMILION)
    tree(p, 0.19, 0.175, 0.65, TEAL)
    path = curve([(-0.24, 0.17), (-0.10, 0.115), (0.24, 0.10), (0.27, -0.03), (0.0, -0.055), (-0.27, -0.08), (-0.25, -0.215), (0.0, -0.215), (0.24, -0.27)], 12, closed=False)
    paved(p, path, 0.098)
    house(p, -0.255, 0.150, 1.05)
    house(p, 0.265, -0.330, 1.25)


def largest_army(p):
    for x, lean, flag in ((-0.275, -0.05, 1), (-0.095, -0.02, 1), (0.095, 0.02, -1), (0.275, 0.05, -1)):
        top = (x + lean * 0.4, 0.27)
        straps(p, [[(x, -0.5), top]], 0.024, "#d99a55", 0.017)
        if abs(x) > 0.2:
            y = top[1] - 0.045
            p.fill([(top[0], y), (top[0] + flag * 0.175, y - 0.050), (top[0], y - 0.115)], "#f3c64a" if x < 0 else CREAM, 0.018)
        p.fill([(top[0], 0.370), (top[0] + 0.036, 0.295), (top[0], 0.250), (top[0] - 0.036, 0.295)], STEEL_LIT, 0.018)
    for x, y, s in ((-0.245, -0.120, 0.40), (0.245, -0.120, 0.40), (0.0, -0.185, 0.52)):
        w = 0.30 * s
        p.fill(curve([(x - w * 1.45, y - 0.50), (x - w * 1.35, y - 0.30), (x - w * 0.9, y - 0.10), (x - w, y + 0.03), (x + w, y + 0.03), (x + w * 0.9, y - 0.10), (x + w * 1.35, y - 0.30), (x + w * 1.45, y - 0.50)], 6), "#8d97b5")
        p.fill(curve([(x - w * 0.62, y + 0.02), (x - w * 0.60, y - 0.09), (x, y - 0.20 * s - 0.06), (x + w * 0.60, y - 0.09), (x + w * 0.62, y + 0.02)], 6), "#f0cf9c", 0.017)
        for k in (-1, 1):
            p.dot(x + k * w * 0.32, y - 0.052 * s * 1.6, 0.034 * s)
        helmet(p, x, y, s)
        p.fill(rect(x - w * 1.10, y - 0.010, x + w * 1.10, y + 0.062 * s), GOLD, 0.018)
        p.fill(rect(x - 0.034 * s, y - 0.165 * s, x + 0.034 * s, y + 0.02), GOLD, 0.015)


art("awards/longest-road", BOX)(lambda p: tile(p, [("#a9d3c8", 0.405), ("#8fb457", 0.165), ("#5c9a62", -0.135)], longest_road))
art("awards/largest-army", BOX)(lambda p: tile(p, [("#d8573c", 0.405), ("#b3352a", 0.10)], largest_army))
