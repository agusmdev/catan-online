"""Caballero: a knight in a closed helm guards a gate in the rain. A torch burns on the left, a red plume says who it is."""
from arms import crested_shield, plume, sword
from kit import *
from people import *

STEEL = dict(rough=0.30, metal=1.0, bump=0.10, bump_scale=9)


def steel():
    return flat("#b9bfc9", **STEEL)


def mail():
    """Rings, small and in rows that shift by half: bright wires over dark holes."""
    m = bpy.data.materials.new("mail")
    m.use_nodes = True
    nt = m.node_tree
    n, l, b = nt.nodes, nt.links, nt.nodes["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    v = n.new("ShaderNodeTexVoronoi")
    v.feature, v.inputs["Scale"].default_value, v.inputs["Randomness"].default_value = "F1", 40, 0.30
    l.new(tc.outputs["Object"], v.inputs["Vector"])
    ring = n.new("ShaderNodeValToRGB")
    e = ring.color_ramp.elements
    e[0].position, e[0].color = 0.12, (0.004, 0.004, 0.005, 1)
    e[1].position, e[1].color = 0.42, (0.42, 0.44, 0.48, 1)
    e.new(0.85).color = (0.03, 0.03, 0.035, 1)
    l.new(v.outputs["Distance"], ring.inputs[0])
    l.new(ring.outputs[0], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.9, 0.38
    bm = n.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = 0.8, 0.006
    l.new(ring.outputs[0], bm.inputs["Height"])
    l.new(bm.outputs[0], b.inputs["Normal"])
    return m


def gold():
    return flat("#d9a23c", 0.26, 1.0, 0.12, 12)


def person():
    st, brass, leather = steel(), gold(), scan("brown_leather", 0.5, bright=0.6, wet=0.3)
    f = Figure(pose={"chest": (0, -4, 0), "head": (3, 0, 0), "neck": (0, 0, 0), "thigh.L": (0, 0, -3)},
               reach={"R": ((-0.36, -0.24, 1.15), (-0.8, 0.2, 0.7)), "L": ((0.13, -0.33, 1.08), (0.75, 0.05, 0.80))},
               hand={"R": GRIP, "L": GRIP}, carved=1.0, palm={"R": ((0.25, -1, 0.10), (1, 0.2, 0)), "L": ((-1, -0.25, 0.1), (0, 1, 0))})
    iron = mail()
    f.region(["hips", "belly", "chest", "collar", "neck", "arm", "fore"], 0.020, iron, 1)
    f.region(["thigh", "shin", "foot"], 0.018, iron, 1)
    coat = dress(f, flat("#245a68", 0.85, bump=0.25, bump_scale=45, sheen=0.15), sleeves=0.10, length=0.55, flare=0.15, grow=0.040, frames=14, fold=0.09, thick=0.014, stiff=12)
    f.hide_skin(["hips", "belly", "chest", "collar", "neck", "arm", "fore", "thigh", "shin", "foot", "head", "hand", "index", "middle", "ring", "little", "thumb"])
    neck = f.bone("neck")[0].translation
    lathe([(0.085, 0.13), (0.100, 0.06), (0.145, 0.015), (0.205, -0.030), (0.238, -0.080), (0.236, -0.100)], iron, neck + Vector((0, 0.005, 0.0)), 64, sy=0.80)
    for s in "LR":
        gauntlet(f, s, st, leather)
        for k, (a, r) in enumerate(((-0.12, 0.112), (0.12, 0.104))):  # two lames on each shoulder, a cup on each elbow
            plate_on(f, f"arm.{s}", [(r * 0.55, a - 0.10), (r * 0.92, a), (r, a + 0.14), (r * 1.03, a + 0.27)], st, 40, 0.95, thick=0.010)
            plate_on(f, f"arm.{s}", [(r * 1.02, a + 0.23), (r * 1.10, a + 0.25), (r * 1.02, a + 0.29)], brass, 40, 0.95, thick=0.008)
        plate_on(f, f"fore.{s}", [(0.070, -0.12), (0.084, 0.0), (0.072, 0.14), (0.060, 0.28)], st, 40, 0.95, thick=0.008)
    hip = f.bone("hips")[0].translation
    lathe([(0.205, 0.09), (0.222, 0.105), (0.222, 0.155), (0.205, 0.17)], leather, hip, 64, sy=0.82)
    box(hip + Vector((-0.03, -0.190, 0.13)), (0.075, 0.03, 0.085), brass, bev=0.010)
    head = f.bone("head")[0].translation
    h = helm(head + Vector((0, -0.020, 0.0)), st, brass, flat("#040404", 0.9), turn=-4, tilt=3, size=1.22)
    # a plume of carved feathers that falls to the back
    red = flat("#b0201c", 0.7, bump=0.5, bump_scale=60, sheen=0.15)
    top = head + Vector((0.0, 0.03, 0.355))
    plume(top, red)
    ball(top + Vector((0, 0, 0.0)), 0.030, brass, 18)
    sh = [f.rig_state["arm.L"][0] + Vector((-0.02, -0.095, 0.060)), f.rig_state["arm.L"][0] + Vector((0.05, 0.02, 0.075)), neck + Vector((0.10, 0.17, 0.02)),
          neck + Vector((-0.10, 0.17, 0.02)), f.rig_state["arm.R"][0] + Vector((-0.05, 0.02, 0.075)), f.rig_state["arm.R"][0] + Vector((0.02, -0.095, 0.060))]
    cape(sh, 1.12, flat("#8a1a18", 0.8, bump=0.3, bump_scale=40, sheen=0.15), [f.body, coat], wide=2.3, frames=20, wind=(0.3, 0.2, 0), folds=6, deep=0.10, stiff=9)
    for s in "LR":
        ball(f.rig_state[f"arm.{s}"][0] + Vector((-0.02 if s == "L" else 0.02, -0.112, 0.060)), 0.032, brass, 20, 0.6)
    for s in "LR":
        m, n = f.bone(f"hand.{s}")
        e = link(bpy.data.objects.new(f"grip.{s}", None))
        e.location = m.translation + (m.to_3x3() @ Vector((0, 0, 1))) * 0.108 + f.rig_state[f"palm.{s}"] * 0.040


def gate():
    stone, dressed = scan("medieval_blocks_05", 2.2, bright=0.62, sat=0.35, wet=0.45, bump=0.9, vary=0.25), scan("medieval_wall_01", 1.6, bright=0.72, sat=0.7, wet=0.45, bump=0.8, vary=0.2)
    iron = flat("#3a3634", 0.45, 0.8, 0.3, 14)
    y = 1.05
    hole = inside_arch(0.74, 1.52, 0.55, 0.26)
    w = wall(5, 4.0, stone, 0.26, 0.42, 0.4, hole=hole)
    w.location.y = y
    a = voussoirs(0.74, 1.52, dressed, 0.55, 0.30, 0.75, y=0, n=13)
    a.location.y = y - 0.14
    bars = []
    for i in range(-3, 4):
        x = i * 0.215
        bars.append(((x, y + 0.36, 2.45), (0.038, 0.030, 0.75), None))
        bars.append([Vector((x + sx * w0, y + 0.36 + sy * 0.030, z)) for z, w0 in ((1.50, 0.004), (1.70, 0.055)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for k in range(4):
        bars.append(((0, y + 0.33, 1.88 + k * 0.33), (0.75, 0.026, 0.036), None))
    pieces("portcullis", bars, iron, 0.010)
    items = []
    for j in range(20):
        for i in range(14):
            items.append((((i - 7 + 0.5 * (j % 2)) * 0.27 + rng.uniform(-0.02, 0.02), -1.4 + j * 0.20, -0.05 + rng.uniform(-0.015, 0.015)), (0.122, 0.090, 0.06), None))
    pieces("cobbles", items, scan("medieval_wall_01", 1.2, bright=0.42, sat=0.3, wet=0.8, vary=0.3), 0.045, 0.012)
    water((8, 8), (0, 0, -0.012), "#0c1218", 0.5, 22, 0.04)
    # the torch
    x = 0.71
    tube([(x, y - 0.12, 1.66), (x, y - 0.26, 1.70), (x, y - 0.28, 1.86)], 0.024, iron)
    lathe([(0.034, 0), (0.060, 0.10), (0.082, 0.17), (0.070, 0.17), (0.0005, 0.15)], iron, (x, y - 0.28, 1.80), 24)
    for k, (dx, h, r, c, p) in enumerate(((0, 0.36, 0.070, "#ff6410", 2.2), (0.012, 0.25, 0.046, "#ff8a1c", 4.5), (0.005, 0.15, 0.028, "#ffc060", 9))):
        f = lathe([(0.0005, 0), (r * 0.8, h * 0.12), (r, h * 0.28), (r * 0.72, h * 0.55), (r * 0.30, h * 0.82), (0.0005, h)], flat(c, 1, glow=p), (x + dx, y - 0.28 - 0.022 * k, 1.95), 20)
        f.name = "flame"
        for v in f.data.vertices:
            v.co.x += 0.05 * math.sin(v.co.z / h * 3.2) * v.co.z / h * (1 if k % 2 else -0.6)
    light("POINT", (x - 0.05, y - 0.50, 2.06), power=11, colour=(1, 0.50, 0.18), size=0.10)


def build():
    CHUNK[0] = 1.3
    people = kept("knight", person)
    mark(12, people)
    grips = {o.name.split(".")[1][0]: o.location.copy() for o in people if o.name.startswith("grip")}
    s = sword(steel(), gold(), scan("brown_leather", 0.4, bright=0.6), 1.40)
    s.scale = (0.66, 0.70, 0.74)
    s.rotation_euler = (math.radians(3), math.radians(-7), math.radians(8))
    s.location = grips["R"] + Vector((-0.012, 0.0, 0.10))
    mark(14, s)
    shield = crested_shield(flat("#8a1418", 0.30, bump=0.25, bump_scale=9, coat=0.4), flat("#dcc79a", 0.42, bump=0.3, bump_scale=9, coat=0.3), gold())
    shield.scale = (0.50,) * 3
    shield.location = grips["L"] + Vector((0.10, -0.08, -0.17))
    shield.rotation_euler = (math.radians(-6), math.radians(5), math.radians(-10))
    mark(16, shield)
    old = set(bpy.data.objects)
    gate()
    # the gate is read as well: each part has a number of its own from 5 up, so that the fine brush works there too
    part = {"wall": 5, "mortar": 5, "arch": 6, "cobbles": 7, "water": 7, "portcullis": 8, "flame": 9}
    for o in [o for o in bpy.data.objects if o not in old]:
        mark(next((k for n, k in part.items() if o.name.startswith(n)), 8), o)
    # cool light of the sky from behind and from the left, the warm torch from the right: the steel takes both
    sky(colour=(0.10, 0.16, 0.28), strength=0.6)
    hero = [o for o in bpy.context.scene.objects if o.pass_index >= 10 and o.type in ("MESH", "CURVE")]
    walls = [o for o in bpy.context.scene.objects if o.pass_index < 10 and o.type in ("MESH", "CURVE")]
    only(light("AREA", (-1.4, 3.9, 4.2), (0, 0.4, 1.3), 320, (0.45, 0.62, 1.0), 1.4), hero)
    only(light("AREA", (0.0, 4.4, 2.0), (0, 0, 1.2), 210, (0.46, 0.64, 1.0), 1.4), hero)
    only(light("AREA", (-2.5, -2.2, 2.6), (-0.1, 0, 1.3), 120, (0.62, 0.76, 1.0), 0.9), hero)
    only(light("AREA", (1.7, -1.9, 2.5), (0.05, 0, 1.25), 95, (1.0, 0.62, 0.30), 0.5), hero)
    # the gate stays in the dark: a little sky from the left, and what the torch gives
    only(light("AREA", (-2.6, -1.6, 3.4), (0, 1.2, 1.5), 26, (0.45, 0.60, 1.0), 1.2), walls)
    camera((-0.30, -4.60, 1.42), (0.0, 0, 1.255), 76)
    return {"back": {"at": (0.5, 0.36), "reach": 0.75, "light": "#6f93bf", "dark": "#101d33"},
            "mist": {"from": 5.8, "to": 9.0, "curve": 0.8, "most": 0.6}, "canvas": "#2a2018", "darks": "#0e1626", "exposure": 1.0, "rain": 0.6}
