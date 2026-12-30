"""Two dice of carved bone, and the discs that carry the numbers. numbers.py draws the numbers."""

from common import *
from common.nodes import V, attribute, axis, noise, node, put, step, stretch, mix
from common.paint import material, shade

SIDE = 0.30
ROUND = 0.027  # radius of the edges: 0.09 of the side, as in physics.ts
PIP = 0.031
SPREAD = 0.072
# Where each number is, in the axes of the game: roll.ts has the same table. Opposite faces add up to 7.
FACES = {1: (0, 1, 0), 2: (0, 0, 1), 3: (1, 0, 0), 4: (-1, 0, 0), 5: (0, 0, -1), 6: (0, -1, 0)}
PIPS = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)]}
PIPS[5] = PIPS[4] + [(0, 0)]
PIPS[6] = PIPS[4] + [(-1, 0), (1, 0)]

TOKEN, HEIGHT = 0.27, 0.06


def pips():
    """[(place, radius), ...] of all 21, in the axes of Blender, each a little off, as a hand drills."""
    rng, out = random.Random(11), []
    for value, face in FACES.items():
        normal = Vector((face[0], -face[2], face[1]))
        u = Vector((normal.y, normal.z, normal.x))
        v = normal.cross(u)
        for a, b in PIPS[value]:
            off = [rng.uniform(-0.0022, 0.0022) for _ in range(2)]
            at = normal * SIDE / 2 + u * (a * SPREAD + off[0]) + v * (b * SPREAD + off[1])
            size = PIP * (1.42 if value == 1 else 1.0) * rng.uniform(0.96, 1.05)
            out.append((at, size))
    return out


def nearest_pip(p):
    """Distance to the nearest pip, in radii of it."""
    near = None
    for at, size in pips():
        n = V.tree.nodes.new("ShaderNodeVectorMath")
        n.operation = "DISTANCE"
        put(n.inputs[0], p)
        n.inputs[1].default_value = at
        far = V(n.outputs["Value"]) / size
        near = far if near is None else near.min(far)
    return near


@material
def die_bone(p, seed, pale=True):
    """Bone with long veins and small pores, yellow where fingers do not polish it. Pips drilled and inked."""
    own = attribute("die_co")
    near = nearest_pip(own) + (noise(own, 60, 2) - 0.5) * 0.16
    inside = step(near, 1.06, 0.92)
    veins = noise(stretch(own, 1, 0.3, 1), 58, 3, 0.55)  # short and fine: long ones look like wood
    pores = step(noise(stretch(own, 1, 0.3, 1), 95, 2), 0.62, 0.72)
    stain = step(noise(own, 9, 3), 0.42, 0.7)
    hands = step(border(own) + (noise(own, 26, 3) - 0.5) * 0.03, 0.100, 0.124)  # near the edges
    rubbed = step(border(own) + (noise(own, 34, 3) - 0.5) * 0.03, 0.127, 0.138)  # on the edges
    if pale:
        c = mix(linear("#d2b382"), linear("#efe2c4"), step(veins, 0.3, 0.52))
        c = mix(c, linear("#d6b987"), stain * 0.5)
        c = mix(c, linear("#6f4a26"), pores * 0.6)
        c = mix(c, linear("#93693c"), hands * 0.62)
        c = mix(c, linear("#fbf2dc"), rubbed * 0.9)
        ink = linear("#1c1218")
    else:
        c = mix(linear("#560f0d"), linear("#98251b"), step(veins, 0.28, 0.54))
        c = mix(c, linear("#6d1511"), stain * 0.55)
        c = mix(c, linear("#350a0a"), pores * 0.6)
        c = mix(c, linear("#460c0b"), hands * 0.6)
        c = mix(c, linear("#d8a273"), rubbed * 0.75)  # the bone shows through the dye
        ink = linear("#f6e8c6")
    bowl = step(near, 1.0, 0.0)
    rough = inside * 0.15 + stain * 0.12 + rubbed * -0.1 + 0.44
    return dict(colour=mix(c, ink, inside), height=bowl * -0.012 + veins * 0.002 - pores * 0.0016, rough=rough, edge=0.5, cavity=1.0, brush=0.05)


def border(p):
    """How near an edge of the cube is: the second largest of |x|, |y| and |z|. 0.15 is the edge."""
    x, y, z = (axis(p, i).abs() for i in range(3))
    return x.max(y).min(x.max(z)).min(y.max(z))


def rounded_cube(mat, segments):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=SIDE)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=ROUND, segments=segments, affect="EDGES", profile=0.5)
    o = from_bmesh(bm, "cube", mat, 180)
    mesh = o.data
    # The faces stay flat: only the edges are round.
    for f in mesh.polygons:
        f.use_smooth = True
    mesh.normals_split_custom_set_from_vertices([_normal(v.co) for v in mesh.vertices])
    co = [c for v in mesh.vertices for c in v.co]
    mesh.attributes.new("die_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co)
    return o


def _normal(co):
    inner = SIDE / 2 - ROUND
    return (co - Vector([max(-inner, min(inner, c)) for c in co])).normalized()


def die(pale, segments):
    return lambda: rounded_cube(die_bone(pale=pale), segments)


# ---- tokens ----


@material
def token_face(p, seed, kind="ivory"):
    """The plate under the number: calm in the middle, so that the number stays the strongest thing."""
    if kind == "wood":
        grain = noise(stretch(p, 1, 1, 0.07), 42, 4, 0.6, 0.5)
        c = mix(linear("#dcbc86"), linear("#f3e2b9"), step(grain, 0.36, 0.56))
        return dict(colour=c, height=grain * 0.002, rough=0.62, edge=0.3, brush=0.05)
    veins = noise(stretch(p, 1, 1, 0.13), 26, 4, 0.6)
    c = mix(linear("#e0c48e"), linear("#f8edd2"), step(veins, 0.25, 0.48))
    return dict(colour=c, height=veins * 0.001, rough=0.42, edge=0.3, brush=0.04)


def token(kind, sides):
    """A turned disc in a gold ring, open below, where nobody looks. The code puts the number on its flat top (Y = HEIGHT)."""

    def make():
        body = wood("oak_dark") if kind == "wood" else wood("oak")
        lathe([(0.25, 0), (0.262, 0.03)], body, sides)
        lathe([(0.262, 0.026), (TOKEN, 0.036), (TOKEN, 0.05), (0.253, HEIGHT), (0.238, 0.054)], gold(), sides, 60)
        detail(lathe([(0.241, 0.0545), (0, 0.0545)], token_face(kind), sides), 1.6)

    return make


family(
    "dice",
    {
        "die": die(True, 3),
        "die_red": die(False, 3),
        "die_low": die(True, 1),
        "die_red_low": die(False, 1),
        "token": token("ivory", 26),
        "token_b": token("wood", 26),
        "token_low": token("ivory", 16),
        "token_b_low": token("wood", 16),
    },
    size=1024,
)
