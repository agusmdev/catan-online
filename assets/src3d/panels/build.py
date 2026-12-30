#!/usr/bin/env python3
"""The boards of oak and the sheets of vellum that panels of the game are made of.

Writes frontend/public/assets3d/art/panel-<material>-<hour>.svg. CSS stretches them as a border with
nine parts (features/game/table3d/table3d.css), so the middle is one flat colour, the ground of the
text, and must be the --background of tokens.css. Wear, light and thickness are only at the edges.
No filter does this in the browser: it would be worked out again for every frame.

    python3 assets/src3d/panels/build.py
"""

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "frontend/public/assets3d/art"
SIZE = 200


def outline(box, corner, wear, seed, step=7.0):
    """A rounded rectangle cut by hand: a smooth closed path that strays by up to `wear`."""
    left, top, right, bottom = box
    rand = random.Random(seed)
    points = []
    sides = [
        ((left + corner, top), (right - corner, top), (0, -1)),
        ((right, top + corner), (right, bottom - corner), (1, 0)),
        ((right - corner, bottom), (left + corner, bottom), (0, 1)),
        ((left, bottom - corner), (left, top + corner), (-1, 0)),
    ]
    for (x0, y0), (x1, y1), (nx, ny) in sides:
        count = max(2, round(math.hypot(x1 - x0, y1 - y0) / step))
        stray = 0.0
        for i in range(count + 1):
            stray = 0.45 * stray + rand.uniform(-1, 1) * wear
            # Quiet where the nine parts meet, so that a stretched side joins its corner.
            at = i / count
            calm = min(1.0, 6 * min(at, 1 - at) + 0.35)
            along = rand.uniform(-0.25, 0.25) * step if 0 < i < count else 0
            x = x0 + (x1 - x0) * at + abs(ny) * along + nx * stray * calm
            y = y0 + (y1 - y0) * at + abs(nx) * along + ny * stray * calm
            points.append((x, y))
    middle = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    start = middle(points[-1], points[0])
    path = [f"M{start[0]:.1f} {start[1]:.1f}"]
    for i, point in enumerate(points):
        end = middle(point, points[(i + 1) % len(points)])
        path.append(f"Q{point[0]:.1f} {point[1]:.1f} {end[0]:.1f} {end[1]:.1f}")
    return "".join(path) + "Z"


def svg(body, defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" '
        f'viewBox="0 0 {SIZE} {SIZE}">{f"<defs>{defs}</defs>" if defs else ""}{body}</svg>\n'
    )


def nicks(rand, count, colour, opacity):
    """Short lines of the grain and small knocks, only on the edge."""
    lines = []
    for _ in range(count):
        length = rand.uniform(6, 26)
        at = rand.uniform(26, SIZE - 30 - length)
        if rand.random() < 0.7:
            y = rand.choice([5.6, 7.0, SIZE - 14.5, SIZE - 13.2]) + rand.uniform(-0.6, 0.6)
            lines.append(f"M{at:.1f} {y:.1f}h{length:.1f}")
        else:
            x = rand.choice([5.8, SIZE - 5.8]) + rand.uniform(-0.7, 0.7)
            lines.append(f"M{x:.1f} {at:.1f}v{length:.1f}")
    return (
        f'<path d="{"".join(lines)}" stroke="{colour}" stroke-width=".8" '
        f'stroke-linecap="round" opacity="{opacity}"/>'
    )


def oak(face, light, edge, dark, side, foot):
    """A hewn board. Its side, 7 px, is seen below because we look from above and in front."""
    rand = random.Random(5)
    shape = outline((3.5, 3.5, SIZE - 3.5, SIZE - 11.5), 9, 0.9, 11)
    inner = outline((8, 8, SIZE - 8, SIZE - 16), 6, 0.75, 23)
    defs = (
        f'<linearGradient id="e" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{light}"/>'
        f'<stop offset=".05" stop-color="{edge}"/><stop offset=".9" stop-color="{edge}"/>'
        f'<stop offset="1" stop-color="{dark}"/></linearGradient>'
    )
    return svg(
        f'<path d="{shape}" transform="translate(0 7.5)" fill="{foot}"/>'
        f'<path d="{shape}" transform="translate(0 6)" fill="{side}"/>'
        f'<path d="{shape}" transform="translate(0 2.5)" fill="{dark}"/>'
        f'<path d="{shape}" fill="url(#e)"/>'
        + nicks(rand, 16, foot, 0.55)
        + nicks(rand, 9, light, 0.5)
        + f'<path d="{inner}" fill="{dark}"/>'
        f'<path d="{inner}" transform="translate(0 1.1)" fill="{face}"/>',
        defs,
    )


def vellum(face, light, brown, leaf, line):
    """Three leaves of thick vellum. The lower ones look out where the upper one is worn."""
    box = (4, 3.5, SIZE - 4, SIZE - 10)
    under = "".join(
        f'<path d="{outline(box, 5, 1.5, seed)}" transform="translate({dx} {dy})" fill="{colour}"/>'
        for seed, dx, dy, colour in [(41, 0.6, 6, line), (41, 0.6, 5, leaf), (42, -0.6, 3.2, line), (42, -0.6, 2.4, leaf)]
    )
    shape = outline(box, 5, 1.35, 43)
    inner = outline((6.4, 5.8, SIZE - 6.4, SIZE - 12.6), 4, 1.0, 44)
    core = outline((10.5, 9.5, SIZE - 10.5, SIZE - 16.5), 5, 1.2, 45)
    return svg(
        under
        + f'<path d="{shape}" transform="translate(0 .9)" fill="{line}"/>'
        f'<path d="{shape}" fill="{light}"/>'
        f'<path d="{inner}" fill="{brown}"/>'
        f'<path d="{core}" fill="{face}"/>'
        f'<path d="{inner}" fill="none" stroke="{face}" stroke-width="3.4" opacity=".45"/>'
    )


PANELS = {
    "oak-day": oak("#2a1c15", "#c4946a", "#7d583b", "#46301f", "#3a2417", "#1c100a"),
    "oak-night": oak("#120c0a", "#9a6d47", "#533a26", "#2b1c12", "#22140c", "#0c0705"),
    "gold-day": oak("#2a1c15", "#ffe7a6", "#dca035", "#8a5f1c", "#7a5216", "#3a260a"),
    "gold-night": oak("#120c0a", "#ffd98a", "#c08e36", "#6e4b17", "#543a12", "#231707"),
    "vellum-day": vellum("#f7edd2", "#fffaea", "#e9d7a9", "#dcc694", "#8f7241"),
    "vellum-night": vellum("#3c2a1d", "#6d5139", "#4b3625", "#523c2a", "#140c07"),
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, picture in PANELS.items():
        (OUT / f"panel-{name}.svg").write_text(picture)
        print(f"panel-{name}.svg {len(picture)} bytes")
