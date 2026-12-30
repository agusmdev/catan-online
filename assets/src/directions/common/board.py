"""Puts the frozen position together from the parts a direction provides.

Every tile, token, road, building and port is one object with its own origin, so later tasks can render
them one by one. `mats` maps the material names used by the kit to Blender materials.
"""
import math

import numpy as np

from . import layout as L
from . import pieces, terrain
from .kit import Builder, relief


def sculpted_tiles(look, mats, **kw):
    for i, (t, kind, _) in enumerate(L.TILES):
        v = L.variant(i)
        height, props = terrain.land(kind, v, look)
        b = Builder()
        relief(b, height, **{k: x for k, x in kw.items() if k != "bevel"})
        props(b)
        b.build(f"tile.{kind}.{v}", mats, (*L.centre(t), 0))


def tokens(draw, mats, z=0.0, **kw):
    for t, _, n in L.TILES:
        if n:
            b = Builder()
            draw(b, n)
            x, y = L.centre(t)
            b.build(f"token.{n}.{t[0]}.{t[1]}", mats, (x + L.TOKEN[0], y + L.TOKEN[1], z), **kw)


def put_pieces(look, mats, z=0.0, **kw):
    for i, ((a, b), who) in enumerate(L.ROADS.items()):
        (ax, ay), (bx, by) = L.point(a), L.point(b)
        m = Builder()
        # Baked turn: the origin stays at the middle of the edge.
        ang = math.atan2(by - ay, bx - ax)
        pieces.road(m.at(rz=ang), who, look)
        m.build(f"road.{who}.{i}", mats, ((ax + bx) / 2, (ay + by) / 2, z), **kw)
    for spots, make, kind in ((L.SETTLEMENTS, pieces.settlement, "settlement"), (L.CITIES, pieces.city, "city")):
        for i, (k, who) in enumerate(spots.items()):
            m = Builder()
            make(m.at(s=look.get("piece_scale", 1.25)), who, look)
            m.build(f"{kind}.{who}.{i}", mats, (*L.point(k), z), **kw)
    m = Builder()
    pieces.robber(m.at(s=1.12), look)
    x, y = L.centre(L.ROBBER)
    m.build("robber", mats, (x + L.ROBBER_SPOT[0], y + L.ROBBER_SPOT[1], z), **kw)


def put_ports(draw, mats, reach=0.60, z=0.0, **kw):
    """draw(builder, kind, corners relative to the port origin, rng)."""
    for i, (kind, (mx, my), out, a, b) in enumerate(L.ports()):
        x, y = mx + reach * math.cos(out), my + reach * math.sin(out)
        m = Builder()
        draw(m, kind, [(a[0] - x, a[1] - y), (b[0] - x, b[1] - y)], np.random.default_rng(i))
        m.build(f"port.{kind}.{i}", mats, (x, y, z), **kw)
