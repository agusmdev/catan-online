"""The app's emblem: a tower on its hill inside one tile of the board. No letter, because the name may change."""
import math

from kit import GOLD, INK, VELLUM, VERMILION, WALL, WALL_SHADE, arc, art, curve, rect

BOX = (-0.5, -0.5, 0.5, 0.5)


def hexa(r):
    return [(-r * math.sin(math.pi * i / 3), r * math.cos(math.pi * i / 3)) for i in range(6)]


def emblem(p, k=1.0, edge=True):
    at = lambda pts: [(x * k, y * k) for x, y in pts]
    if edge:
        p.fill(at(hexa(0.500)), VELLUM, 0)
    p.fill(at(hexa(0.482)), INK, 0)
    p.raised(at(hexa(0.450)), 0.022 * k, GOLD, 0.024 * k)
    inner = at(hexa(0.375))
    p.clip(inner)
    p.fill(at(rect(-0.4, -0.4, 0.4, 0.4)), "#2b437f", 0)
    p.fill(at(curve([(-0.45, -0.5), (-0.36, -0.170), (0.0, -0.105), (0.36, -0.170), (0.45, -0.5)], 8)), "#6fa35a", 0.030 * k)
    wall = [(-0.235, -0.215), (0.235, -0.215), (0.235, 0.005), (0.175, 0.005), (0.175, -0.045), (-0.175, -0.045), (-0.175, 0.005), (-0.235, 0.005)]
    p.fill(at(wall), WALL_SHADE, 0.030 * k)
    p.fill(at([(-0.115, -0.215), (0.115, -0.215), (0.105, 0.130), (-0.105, 0.130)]), WALL, 0.030 * k)
    p.fill(at([(0.040, -0.200), (0.100, -0.200), (0.091, 0.125), (0.040, 0.125)]), WALL_SHADE, 0)
    p.fill(at([(0.048, -0.215)] + arc(0, -0.110, 0.048, 0, 180, 10) + [(-0.048, -0.215)]), INK, 0)
    p.fill(at([(-0.165, 0.110), (0.165, 0.110), (0, 0.330)]), VERMILION, 0.030 * k)
    p.fill(at([(0.0, 0.125), (0.135, 0.125), (0, 0.302)]), "#96241a", 0)
    p.end()
    p.line(inner, 0.034 * k, INK, True)


art("emblem/emblem", BOX, "icon")(emblem)


@art("emblem/app-icon", BOX, "icon")
def app_icon(p):
    """Full square for phones, which cut their own corners. The emblem stays inside the safe circle."""
    p.fill(rect(-0.5, -0.5, 0.5, 0.5), "#a8322a", 0)
    for i in range(24):
        a = 2 * math.pi * i / 24
        p.fill([(0, 0), (0.75 * math.sin(a), 0.75 * math.cos(a)), (0.75 * math.sin(a + math.pi / 24), 0.75 * math.cos(a + math.pi / 24))], "#c0402f", 0)
    emblem(p, 0.80)
