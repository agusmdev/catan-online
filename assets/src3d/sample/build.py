"""A barrel with a gold hoop: the example of ../README.md. The game does not use it."""

from common import *

STAVES = 12


def outline(z):
    """Radius of the barrel at a height."""
    return 0.105 + 0.03 * math.sin(math.pi * z / 0.34)


def barrel():
    rng = random.Random(4)
    turn = 360 / STAVES
    half = math.pi / STAVES
    for i in range(STAVES):
        lift = rng.uniform(0, 0.007)
        levels = [0, 0.05, 0.17, 0.29, 0.34 + lift]
        bm = bmesh.new()
        rows = []
        for z in levels:
            r = outline(min(z, 0.34)) + rng.uniform(-0.002, 0.002)
            w = half * 0.96
            rows.append([bm.verts.new((k * math.cos(a), k * math.sin(a), z)) for k, a in ((r - 0.018, -w), (r, -w), (r, 0), (r, w), (r - 0.018, w))])
        for a, b in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        bm.faces.new(rows[-1])
        move(from_bmesh(bm, "stave", wood("oak"), 30), turn=i * turn)
    # A dark body inside: without it light shines through the gaps between the staves.
    lathe([(0, 0.004), (0.094, 0.004), (0.122, 0.17), (0.099, 0.3)], wood("oak_dark"), sides=12)
    move(cylinder(0.1, 0.012, wood("pine"), sides=12), z=0.298)
    move(box(0.17, 0.03, 0.012, wood("oak")), z=0.308, turn=35)  # the bar across the lid
    for z, mat in ((0.045, iron()), (0.115, gold()), (0.225, gold()), (0.295, iron())):
        h = 0.03 if mat == gold() else 0.022
        a, b = outline(z - h / 2) + 0.001, outline(z + h / 2) + 0.001
        lathe([(a - 0.006, z - h / 2), (a + 0.005, z - h / 2), (b + 0.005, z + h / 2), (b - 0.006, z + h / 2)], mat, sides=24)


family("sample", {"sample_barrel": barrel}, size=1024)
