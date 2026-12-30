"""Number shields. The anchor is the centre of the tile."""
from shared.pen import curve, offset, rect
from shared.spec import CREAM, GOLD, INK
from shared.sprite import sprite

RED = "#b3231f"


def outline(w, top, bottom):
    """Short heater shield: flat top, blunt point."""
    side = curve([(w, top), (w, top - 0.10), (w * 0.94, bottom + 0.085), (w * 0.62, bottom + 0.025), (0, bottom)], 6, closed=False)
    return side + [(-x, y) for x, y in reversed(side[:-1])]


def shield(p, n):
    hot = n in (6, 8)
    dots = 6 - abs(7 - n)
    if hot:
        s = outline(0.172, 0.188, -0.142)
        p.raised(s, 0.012, GOLD)
        p.fill(offset(s, -0.024), RED, 0.010)
        p.text(str(n), 0, 0.061, 0.21, CREAM)
        y, col = -0.082, "#ffd873"
    else:
        s = outline(0.152, 0.152, -0.142)
        p.fill(s, CREAM, 0)
        p.text(str(n), 0, 0.036, 0.20, INK, width=0.248)
        y, col = -0.093, INK
    for i in range(dots):
        p.dot((i - (dots - 1) / 2) * 0.037, y, 0.0135, col)


for n in (2, 3, 4, 5, 6, 8, 9, 10, 11, 12):
    sprite(f"tokens/shield-{n}", layer="token", outline=True, shadow=True)(lambda p, n=n: shield(p, n))
