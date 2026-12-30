"""The strip on top of the board of costs: a road, a village and a walled city in the evening sun, from left to right."""
from kit import *
from roads import tower
from buildings import timber_wall, window, turf, firs


def build():
    land = lambda x, y: 0.05 * max(0, y - 5) + 0.12 * math.sin(x * 0.35 + 0.5) * min(1, max(0, y) / 5) - 0.02
    grass = scan("leafy_grass", 3.0, tint="#7a8a2c", mix=0.45, bright=1.0)
    mark(5, ground((60, 50), grass, (0, 18, 0), 0.12, 0.6, 8, land))
    # the road runs along the whole strip and up to the gate
    stone = scan("medieval_wall_01", 1.4, tint="#8d8a80", mix=0.6, bright=0.92, vary=0.25)
    path = smooth_path([(-9, 0.4, 0), (-5, 0.9, 0), (-2, 1.7, 0), (1.2, 1.3, 0), (4.2, 1.8, 0), (6.1, 4.6, 0)], 40)
    items = []
    for i in range(0, len(path) - 1):
        p, d = path[i], (path[i + 1] - path[i]).normalized()
        s = Vector((-d.y, d.x, 0))
        for k in range(-3, 4):
            q = p + s * (k * 0.21 + rng.uniform(-0.02, 0.02)) + d * rng.uniform(-0.03, 0.03)
            items.append(((q.x, q.y, land(q.x, q.y) + 0.0), (0.095, 0.092, 0.055), Matrix.Rotation(math.atan2(d.y, d.x) + rng.uniform(-0.1, 0.1), 3, "Z")))
    mark(10, pieces("road", items, stone, 0.026, 0.008))
    pl, oak = scan("plastered_wall_04", 2.2, bright=1.3), scan("rough_wood", 0.9, tint="#7a4a24", mix=0.75, bright=0.75)
    straw, tile = scan("thatch_roof_angled", 1.4, tint="#d8a448", mix=0.85, bright=2.10), scan("clay_roof_tiles_02", 1.6, bright=0.9, sat=1.1)
    for x, y, w, h, t, r in ((-2.9, 4.2, 2.3, 1.6, 12, straw), (-0.2, 4.6, 2.5, 1.9, -8, tile), (-1.6, 7.6, 2.4, 1.8, 4, tile)):
        front = timber_wall(w, h, (-w / 2 + 0.08, 0.1, w / 2 - 0.08), (0.06, h - 0.08), pl, oak, ((-w / 2 + 0.1, 0.1, -0.1, h - 0.2),))
        parts = [front, box((0, 1.1, h / 2), (w - 0.05, 2.0, h), pl), window((w * 0.27, -0.03, h * 0.42), 0.5, 0.55, oak, 2.4), box((-w * 0.20, -0.02, 0.5), (0.52, 0.10, 1.0), oak)]
        e = 0.32
        for s in (-1, 1):
            y0, y1 = (-e, 1.05) if s < 0 else (2.1 + e, 1.05)
            q = [(-w / 2 - 0.25, y0, h - 0.18), (w / 2 + 0.25, y0, h - 0.18), (w / 2 + 0.25, y1, h + 1.25), (-w / 2 - 0.25, y1, h + 1.25)]
            q = q if s < 0 else [q[1], q[0], q[3], q[2]]
            parts.append(thatch(*q, r, 0.2) if r is straw else tiled(*q, r, 0.2, 0.28, 0.1))
        parts.append(box((w * 0.3, 1.3, h + 1.1), (0.34, 0.34, 1.0), scan("medieval_wall_01", 1.4)))
        mark(12, group(parts, (x, y, land(x, y)), (0, 0, t)))
    st = scan("medieval_wall_01", 3.0, bright=0.85, sat=0.9)
    objs = []
    for x, y, r, h in ((4.6, 6.0, 0.72, 3.5), (7.6, 6.0, 0.72, 3.5), (3.0, 8.4, 0.75, 3.2), (9.8, 7.6, 0.8, 3.7), (5.4, 10, 0.95, 5.6), (7.6, 10.5, 0.85, 4.8)):
        objs += tower((x, y, 0), r, h, st, tile)
    objs += [box((6.1, 6.1, 1.3), (3.0, 0.6, 2.8), st), box((3.8, 7.2, 1.2), (0.5, 3.0, 2.6), st, rot=(0, 0, 35)), box((8.8, 6.8, 1.2), (2.6, 0.5, 2.6), st, rot=(0, 0, 32))]
    objs += [box((4.9 + k * 0.40, 5.86, 2.85), (0.22, 0.2, 0.34), st, bev=0.02) for k in range(7)]
    c = [(-0.5, 0)] + arch_curve(0.5, 0.9, 0, 14) + [(0.5, 0)]
    objs.append(mesh("gate", [(6.1 + x, 5.77, z) for x, z in c], [tuple(range(len(c)))], flat("#1c0f08", 0.9)))
    mark(13, objs)
    firs([(-6.2, 6.5, 0.1, 0.24, "a"), (-7.6, 8.5, 0.2, 0.28, "a"), (-5.0, 9.5, 0.2, 0.26, "a"), (-9.4, 7.4, 0.2, 0.27, "a"), (1.9, 10.5, 0.2, 0.28, "a"), (0.6, 12, 0.3, 0.3, "a"), (12.0, 9, 0.2, 0.28, "a"), (-3.6, 12, 0.3, 0.3, "a"), (13.5, 11, 0.3, 0.3, "a")], 4)
    turf(240, (-9, 11, -1.2, 3.6), lambda x, y: min((Vector((x, y, 0)) - p).length for p in path[::8]) < 1.0, land)
    sky("belfast_sunset_puresky", 0.7, 150)
    light("SUN", (0, 0, 9), (5.0, 3.2, 6.4), 5.2, (1.0, 0.70, 0.40), size=1)
    light("AREA", (2, -9, 6), (0, 3, 1), 420, (0.66, 0.78, 1.0), 4)
    c = camera((0.9, -14.5, 4.4), (1.1, 5, 1.95), 40)
    c.data.sensor_fit, c.data.sensor_width = "HORIZONTAL", 36
    c.data.lens = 30
    return {"ratio": 0.42, "back": {"at": (0.30, 0.02), "reach": 1.2, "light": "#ffdc98", "dark": "#86a7bb"}, "mist": {"from": 17, "to": 44, "curve": 0.8, "most": 0.7}, "canvas": "#6a4a26", "darks": "#24202c"}
