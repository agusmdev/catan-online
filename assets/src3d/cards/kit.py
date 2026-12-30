"""What every scene of the cards is made with, inside Blender: meshes from arrays, materials, lights, camera."""
import json
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

CACHE = Path(os.environ.get("COMARCA_CC0", Path.home() / ".cache/comarca-cc0"))


def rng(seed):
    return np.random.default_rng(seed)


def lin(colour):
    """#rrggbb to linear RGBA."""
    c = np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).tolist(), 1.0)


def noise(shape, cells, seed, octaves=4, wrap=False):
    """Smooth noise from -1 to 1. `cells` are the waves along each axis; `wrap` closes the first axis."""
    r, out, amp, total = rng(seed), np.zeros(shape), 1.0, 0.0
    ys, xs = np.linspace(0, 1, shape[0]), np.linspace(0, 1, shape[1])
    for o in range(octaves):
        cy, cx = max(1, round(cells[0] * 2**o)), max(1, round(cells[1] * 2**o))
        g = r.uniform(-1, 1, (cy + 1, cx + 1))
        if wrap:
            g[-1] = g[0]
        y, x = ys * cy, xs * cx
        y0, x0 = np.minimum(y.astype(int), cy - 1), np.minimum(x.astype(int), cx - 1)
        fy, fx = y - y0, x - x0
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
        out += amp * ((g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx) * fy)
        total += amp
        amp *= 0.5
    return out / total


# --- meshes

def mesh(name, verts, faces, uvs=None, mats=(), face_mat=None, smooth=True):
    """`uvs`: one for each vertex."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts, float).tolist(), [], [tuple(map(int, f)) for f in faces])
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        loops = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", loops)
        layer.data.foreach_set("uv", np.asarray(uvs, np.float32)[loops].ravel())
    for m in mats:
        me.materials.append(m)
    if face_mat is not None:
        me.polygons.foreach_set("material_index", np.asarray(face_mat, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid_faces(rows, cols, wrap_rows=False, start=0):
    r = np.arange(rows if wrap_rows else rows - 1)
    a = (r[:, None] * cols + np.arange(cols - 1)[None]).ravel()
    b = (((r + 1) % rows)[:, None] * cols + np.arange(cols - 1)[None]).ravel()
    return np.stack([a, a + 1, b + 1, b], 1) + start


def surface(name, points, uv_scale=(1, 1), wrap=False, mats=(), smooth=True):
    """A mesh from an array of points (rows, columns, 3). `wrap` closes the rows (repeat no row yourself)."""
    rows, cols = points.shape[:2]
    if wrap:  # a seam for the UVs
        points = np.concatenate([points, points[:1]])
        rows += 1
    v, u = np.meshgrid(np.linspace(0, uv_scale[1], rows), np.linspace(0, uv_scale[0], cols), indexing="ij")
    return mesh(name, points.reshape(-1, 3), grid_faces(rows, cols), np.stack([u, v], -1).reshape(-1, 2), mats, smooth=smooth)


def tube(name, path, radius, sides=10, mats=(), uv=(1, 1), cap=True):
    """A tube along points. `radius` is one number or one for each point."""
    p = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), len(p))
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    up = np.array([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0])
    n = np.cross(t[0], up)
    ns = []
    for k in range(len(p)):  # the frame is carried along, so the tube does not twist
        n = n - t[k] * np.dot(n, t[k])
        n /= np.linalg.norm(n) + 1e-9
        ns.append(n)
    ns = np.array(ns)
    bs = np.cross(t, ns)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    pts = p[None] + r[None, :, None] * (np.cos(a)[:, None, None] * ns[None] + np.sin(a)[:, None, None] * bs[None])
    if cap:
        pts = np.concatenate([np.broadcast_to(p[:1], (sides, 1, 3)), pts, np.broadcast_to(p[-1:], (sides, 1, 3))], 1)
    return surface(name, pts, uv, True, mats)


def lathe(name, profile, sides=64, mats=(), uv=(1, 1), wobble=0.0, seed=0):
    """Turns (radius, height) points around Z."""
    p = np.asarray(profile, float)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    k = 1 + wobble * noise((sides, len(p)), (5, 3), seed, 2, True)
    pts = np.stack([np.cos(a)[:, None] * p[None, :, 0] * k, np.sin(a)[:, None] * p[None, :, 0] * k, np.broadcast_to(p[None, :, 1], k.shape)], -1)
    return surface(name, pts, uv, True, mats)


def smooth_path(points, n=40):
    """A Catmull-Rom curve through points."""
    p = np.asarray(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for t in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(t)
        u = t - i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3))
    return np.array(out)


def join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = name
    return objects[0]


def put(ob, at=(0, 0, 0), turn=(0, 0, 0), scale=1.0):
    """Turns are in degrees."""
    ob.location = at
    ob.rotation_euler = [math.radians(t) for t in turn]
    ob.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return ob


def aim(ob, y, z, here, there, scale=1.0):
    """Turns `ob` so that its own Y and Z look along `y` and `z`, and its own point `here` lies at `there`."""
    z = Vector(z).normalized()
    y = Vector(y)
    y = (y - z * y.dot(z)).normalized()
    turn = Matrix((y.cross(z), y, z)).transposed().to_4x4() @ Matrix.Scale(scale, 4)
    ob.matrix_world = Matrix.Translation(Vector(there) - turn @ Vector(here)) @ turn
    return ob


def copy(ob, at=(0, 0, 0), turn=(0, 0, 0), scale=1.0):
    new = ob.copy()  # shares the mesh
    bpy.context.scene.collection.objects.link(new)
    return put(new, at, turn, scale)


def instances(ob, matrices, name="many"):
    """Copies of one mesh, as light as one."""
    out = []
    for m in matrices:
        new = ob.copy()
        bpy.context.scene.collection.objects.link(new)
        new.matrix_world = m
        out.append(new)
    return out


def model(name):
    """A CC0 model, as one object with its origin at 0."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(CACHE / name / f"{name}.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    out = []
    for o in new:
        if o.type == "MESH":
            m = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = m
            out.append(o)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return out


# --- materials

def image(name, array, colour=True):
    """An array (rows from the top, 3 values from 0 to 1) as an image."""
    a = np.asarray(array, np.float32)
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, 2)
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, float_buffer=False)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], 2).ravel())
    im.pack()
    return im


def height_of(texture, rows, cols):
    """The height map of a CC0 texture as an array from 0 to 1."""
    im = bpy.data.images.load(str(CACHE / texture / "disp.jpg"), check_existing=True)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., 0]
    a = (a - a.min()) / (np.ptp(a) + 1e-9)
    return a[(np.linspace(0, h, rows, endpoint=False)).astype(int)][:, (np.linspace(0, w, cols, endpoint=False)).astype(int)]


class Mat:
    """A principled material with short names for the nodes."""

    def __init__(self, name, colour="#808080", rough=0.7, metal=0.0, **more):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = next(n for n in self.t.nodes if n.type == "BSDF_PRINCIPLED")
        self.b.inputs["Base Color"].default_value = lin(colour)
        self.b.inputs["Roughness"].default_value = rough
        self.b.inputs["Metallic"].default_value = metal
        for k, v in more.items():
            self.b.inputs[k.replace("_", " ")].default_value = lin(v) if isinstance(v, str) else v

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)
        return self

    def to(self, socket, name="Base Color"):
        return self.link(socket, self.b.inputs[name])

    def coords(self, scale=(1, 1, 1), kind="UV", turn=0):
        c, m = self.node("ShaderNodeTexCoord"), self.node("ShaderNodeMapping")
        m.inputs["Scale"].default_value = scale
        m.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
        self.link(c.outputs[kind], m.inputs["Vector"])
        return m.outputs["Vector"]

    def picture(self, im, at=None, colour=True, box=False):
        n = self.node("ShaderNodeTexImage", image=im)
        if box:
            n.projection, n.projection_blend = "BOX", 0.3
        if not colour:
            im.colorspace_settings.name = "Non-Color"
        if at is not None:
            self.link(at, n.inputs["Vector"])
        return n.outputs["Color"]

    def texture(self, name, scale=(1, 1, 1), kind="UV", strength=1.0, tint=None, amount=0.5, gain=1.0, box=False, turn=0):
        """A CC0 texture: colour, roughness and normals."""
        at = self.coords(scale, kind, turn)
        load = lambda f: bpy.data.images.load(str(CACHE / name / f"{f}.jpg"), check_existing=True)
        c = self.picture(load("diff"), at, box=box)
        if gain != 1.0:
            c = self.adjust(c, value=gain)
        if tint:
            c = self.mix(amount, c, tint, "MULTIPLY" if amount == 1 else "MIX")
        self.colour = c
        self.to(c).to(self.picture(load("rough"), at, False, box), "Roughness")
        n = self.node("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = strength
        if box:  # a normal map has no tangents without UVs: use the height
            b = self.node("ShaderNodeBump")
            b.inputs["Strength"].default_value = min(1, strength)
            b.inputs["Distance"].default_value = 0.05
            self.link(self.picture(load("disp"), at, False, box), b.inputs["Height"])
            return self.to(b.outputs["Normal"], "Normal")
        self.link(self.picture(load("nor"), at, False), n.inputs["Color"])
        return self.to(n.outputs["Normal"], "Normal")

    def noise(self, scale=5, detail=4, rough=0.5, kind="Object", stretch=(1, 1, 1), distortion=0.0):
        n = self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, distortion
        self.link(self.coords(stretch, kind), n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(self, socket, *stops):
        """stops: (place, "#colour") ..."""
        n = self.node("ShaderNodeValToRGB")
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (at, c) in zip(e, stops):
            el.position = at
        for el, (at, c) in zip(e, stops):
            el.color = lin(c)
        self.link(socket, n.inputs["Fac"])
        return n.outputs["Color"]

    def mix(self, fac, a, b, kind="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=kind)
        sockets = [s for s in n.inputs if s.enabled]
        for s, v in zip(sockets, (fac, a, b)):
            if isinstance(v, str):
                s.default_value = lin(v)
            elif isinstance(v, (int, float)):
                s.default_value = v
            else:
                self.link(v, s)
        return next(s for s in n.outputs if s.enabled)

    def adjust(self, socket, hue=0.5, saturation=1.0, value=1.0):
        n = self.node("ShaderNodeHueSaturation")
        for k, v in (("Hue", hue), ("Saturation", saturation), ("Value", value)):
            n.inputs[k].default_value = v
        self.link(socket, n.inputs["Color"])
        return n.outputs["Color"]

    def upward(self, low=0.3, high=0.8):
        """1 where the surface looks up: for moss, snow and dust."""
        g, s, r = self.node("ShaderNodeNewGeometry"), self.node("ShaderNodeSeparateXYZ"), self.node("ShaderNodeMapRange")
        self.link(g.outputs["Normal"], s.inputs["Vector"]).link(s.outputs["Z"], r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = low, high
        return r.outputs["Result"]

    def edges(self, low=0.505, high=0.56):
        """1 on sharp edges that stick out, where things wear and catch the light. Needs a fine mesh."""
        g, r = self.node("ShaderNodeNewGeometry"), self.node("ShaderNodeMapRange")
        self.link(g.outputs["Pointiness"], r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = low, high
        return r.outputs["Result"]

    def finish(self, wash=0.9, edge=0.55, reach=0.35, width=0.045, uneven=0.5, grain=2.2):
        """What a painter of miniatures does last, as in assets/src3d/icons/kit.py: uneven pigment, a dark wash in
        the hollows, and a dry brush of light on the edges."""
        base = self.b.inputs["Base Color"]
        c = base.links[0].from_socket if base.links else None
        if c is None:
            n = self.node("ShaderNodeRGB")
            n.outputs[0].default_value = base.default_value
            c = n.outputs[0]

        def soft(value, lo, hi):
            r = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = lo, hi
            self.link(value, r.inputs["Value"])
            return r.outputs["Result"]

        broad = self.noise(grain, 4, 0.6, distortion=0.6)
        c = self.mix(self.times(soft(broad, 0.60, 0.32), 0.42 * uneven), c, "#201030")
        c = self.mix(self.times(soft(broad, 0.50, 0.75), 0.30 * uneven), c, "#fff2c8")
        ao = self.node("ShaderNodeAmbientOcclusion", samples=6)
        ao.inputs["Distance"].default_value = reach
        c = self.mix(self.times(soft(ao.outputs["AO"], 0.80, 0.25), 0.80 * wash), c, "#1a0b14")
        geo, bev, dot = self.node("ShaderNodeNewGeometry"), self.node("ShaderNodeBevel", samples=6), self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        bev.inputs["Radius"].default_value = width
        self.link(bev.outputs[0], dot.inputs[0]).link(geo.outputs["Normal"], dot.inputs[1])
        lit = self.times(soft(dot.outputs["Value"], 0.985, 0.88), soft(ao.outputs["AO"], 0.45, 0.85))
        self.to(self.mix(self.times(lit, 0.75 * edge), c, "#fff6dc"))
        return self

    def times(self, a, b, kind="MULTIPLY"):
        n = self.node("ShaderNodeMath", operation=kind, use_clamp=True)
        for s, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                self.link(v, s)
        return n.outputs[0]

    def bump(self, socket, strength=0.4, distance=0.05):
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
        self.link(socket, n.inputs["Height"])
        old = self.b.inputs["Normal"].links
        if old:
            self.link(old[0].from_socket, n.inputs["Normal"])
        return self.to(n.outputs["Normal"], "Normal")


def hall(centre=(0, 0, 1), s=1.4, key=1.0, fill=1.0, back=1.0, room=0.55):
    """The one light of all small painted things, as in assets/src3d/icons/kit.py: a high window on the left, the
    warm hall on the right, a cool edge from behind. `s`: half the size of the scene."""
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    bpy.context.scene.world = w
    t = w.node_tree
    bg = next(n for n in t.nodes if n.type == "BACKGROUND")
    c, x, m, r = (t.nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB"))
    m.inputs["From Min"].default_value = -1
    e = r.color_ramp.elements
    e[0].color, e[1].color = (0.10, 0.045, 0.025, 1), (0.80, 0.86, 1.0, 1)
    for p, k in ((0.42, (0.16, 0.08, 0.05, 1)), (0.55, (0.62, 0.50, 0.40, 1))):
        e.new(p).color = k
    for a, b in ((c.outputs["Generated"], x.inputs[0]), (x.outputs["Z"], m.inputs["Value"]), (m.outputs["Result"], r.inputs[0]), (r.outputs[0], bg.inputs[0])):
        t.links.new(a, b)
    bg.inputs[1].default_value = room
    centre = np.array(centre, float)
    for at, size, power, colour in (((-3.2, -4.0, 4.2), 1.8, 330 * key, "#fff7e7"), ((4.2, -3.2, 0.6), 2.6, 70 * fill, "#ffddb4"), ((2.6, 3.6, 3.0), 1.6, 260 * back, "#e7f3ff"), ((-3.6, 2.4, -0.4), 1.6, 120 * back, "#ffe7c4")):
        area(centre + np.array(at) * s, centre, power * s * s, colour, size * s)


def chamber(hero=(0, 0, 1.6), k=3.2, key=1.0, fill=1.0, rim=1.0, room=1.0, warm=(1.0, 0.80, 0.52)):
    """The light of all cards, from the approved Monopolio (assets/src3d/devcards): a warm lamp close on the upper
    left, a cool rim from behind on the right, hardly any fill, so the depth stays dark. `k`: the height of the
    hero. Distances grow with k and power with its square."""
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value, b.inputs[1].default_value = (0.16, 0.13, 0.14, 1), 0.35 * room
    bpy.context.scene.world = w
    hero = np.array(hero, float)
    for at, power, colour, size in (((-1.25, -0.95, 1.15), 34 * key, warm, 0.35), ((1.0, 1.25, 1.1), 15 * rim, (0.55, 0.66, 1.0), 0.6), ((0.5, -1.4, 0.5), 2.6 * fill, (1.0, 0.72, 0.50), 0.9)):
        area(hero + np.array(at) * k, hero, power * k * k, "#ffffff", size * k).data.color = colour


def carved_fir(name, seed, mats, tiers=6):
    """A little tree as a carver makes it: tiers of hanging boughs, 1 high. `mats`: bark, needles."""
    r = rng(seed)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    parts = [lathe("stem", [(0.030, 0), (0.026, 0.2), (0.02, 0.5)], 12, [mats[0]])]
    for k in range(tiers):
        q = k / tiers
        z0, z1 = 0.13 + 0.80 * q, 0.13 + 0.80 * q + 0.30 * (1 - 0.45 * q)
        wide = 0.255 * (1 - q) ** 0.85 + 0.035
        n = int(11 - 5 * q)
        turn = r.uniform(0, 6.3)
        t = np.linspace(0, 1, 14)
        lobe = np.abs(np.cos((a + turn) * n / 2))[:, None] ** 0.7
        rr = wide * t**0.80 * (1 - 0.30 * (1 - lobe) * t**2) * r.uniform(0.93, 1.07)
        z = z1 + (z0 - z1) * t - 0.045 * lobe * t**3 + 0.02 * (1 - q) * np.sin(3 * a + turn)[:, None] * t
        pts = np.stack([rr * np.cos(a)[:, None], rr * np.sin(a)[:, None], np.broadcast_to(z, rr.shape)], -1)
        under = np.stack([0 * rr[:, :1], 0 * rr[:, :1], np.full_like(rr[:, :1], z0 + 0.05)], -1)
        parts.append(surface("bough", np.concatenate([pts, under], 1), wrap=True, mats=[mats[1]]))
    return join(parts, name)


def glow(name, colour, strength):
    m = Mat(name, "#000000", 1.0)
    m.b.inputs["Emission Color"].default_value = lin(colour)
    m.b.inputs["Emission Strength"].default_value = strength
    return m.m


# --- light and camera

def area(at, target, power, colour="#ffffff", size=1.0):
    d = bpy.data.lights.new("area", "AREA")
    d.energy, d.color, d.size = power, lin(colour)[:3], size
    o = bpy.data.objects.new("area", d)
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def point(at, power, colour="#ffb060", size=0.05):
    d = bpy.data.lights.new("point", "POINT")
    d.energy, d.color, d.shadow_soft_size = power, lin(colour)[:3], size
    o = bpy.data.objects.new("point", d)
    o.location = at
    bpy.context.scene.collection.objects.link(o)
    return o


def world(colour, strength=1.0):
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value, b.inputs[1].default_value = lin(colour), strength
    bpy.context.scene.world = w


def camera(at, target, lens=50, shift=(0, 0), fstop=None, focus=None):
    d = bpy.data.cameras.new("camera")
    d.lens, d.sensor_fit, d.sensor_height, d.sensor_width = lens, "VERTICAL", 36, 24
    d.shift_x, d.shift_y = shift
    if fstop:
        d.dof.use_dof, d.dof.aperture_fstop = True, fstop
        d.dof.focus_distance = focus or (Vector(target) - Vector(at)).length
    o = bpy.data.objects.new("camera", d)
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o
