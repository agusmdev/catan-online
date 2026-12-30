"""Tiny wrapper to write node materials as expressions."""
import bpy

from .kit import lin


class Nodes:
    def __init__(self, name=None, tree=None):
        if tree is None:
            self.mat = bpy.data.materials.new(name)
            self.mat.use_nodes = True
            tree = self.mat.node_tree
        self.t = tree
        tree.nodes.clear()

    def node(self, kind, inputs=None, **props):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.put(n.inputs[k], v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = (*lin(v), 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        return self.node("Math", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]

    def ramp(self, x, lo, hi, a=0.0, b=1.0):
        return self.node("MapRange", {0: x, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP").outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        return self.node("Mix", {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=mode).outputs[2]

    def coords(self, scale=(1, 1, 1), space="Object", per_object=True):
        c = self.node("TexCoord").outputs[space]
        if per_object:  # shift the pattern, so copies never share the same grain
            r = self.node("ObjectInfo").outputs["Random"]
            c = self.node("VectorMath", {0: c, 1: self.node("CombineXYZ", {0: self.math("MULTIPLY", r, 37.0), 1: self.math("MULTIPLY", r, 91.0), 2: 0.0}).outputs[0]}, operation="ADD").outputs[0]
        return self.node("Mapping", {"Vector": c, "Scale": scale}).outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, distort=0.0):
        return self.node("TexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distort}).outputs[0]

    def cells(self, vec, scale, feature="F1", out="Distance"):
        return self.node("TexVoronoi", {"Vector": vec, "Scale": scale}, feature=feature).outputs[out]

    def attr(self):
        return self.node("Attribute", attribute_name="Col").outputs["Color"]

    def edges(self, radius, gain=5.0):
        """1 on edges narrower than radius."""
        bev = self.node("Bevel", {"Radius": radius}, samples=2).outputs[0]
        nor = self.node("NewGeometry").outputs["Normal"]
        dot = self.node("VectorMath", {0: bev, 1: nor}, operation="DOT_PRODUCT").outputs["Value"]
        return self.math("MULTIPLY", self.math("SUBTRACT", 1.0, dot), gain, clamp=True)

    def hollow(self, dist):
        """1 in open places, 0 in deep corners."""
        return self.node("AmbientOcclusion", {"Distance": dist}, samples=2).outputs["AO"]

    def bump(self, height, strength=0.3, dist=0.02, normal=None):
        i = {"Height": height, "Strength": strength, "Distance": dist}
        if normal is not None:
            i["Normal"] = normal
        return self.node("Bump", i).outputs[0]

    def surface(self, base, rough=0.5, metal=0.0, normal=None, **extra):
        i = {"Base Color": base, "Roughness": rough, "Metallic": metal}
        if normal is not None:
            i["Normal"] = normal
        i.update({k.replace("_", " "): v for k, v in extra.items()})
        self.out(self.node("BsdfPrincipled", i).outputs[0])
        return self.mat

    def out(self, shader):
        self.node("OutputMaterial", {"Surface": shader})
        return self.mat


def world(top, horizon, strength=1.0):
    """Soft vertical gradient. It is also what gold and glaze reflect."""
    w = bpy.data.worlds.new("light")
    bpy.context.scene.world = w
    w.use_nodes = True
    g = Nodes(tree=w.node_tree)
    z = g.node("SeparateXYZ", {0: g.node("TexCoord").outputs["Generated"]}).outputs[2]
    col = g.mix(g.ramp(z, -0.1, 0.9), horizon, top)
    g.node("OutputWorld", {"Surface": g.node("Background", {"Color": col, "Strength": strength}).outputs[0]})


def light(kind, name, loc, energy, color, size=1.0, target=(0, 0, 0), **kw):
    from mathutils import Vector

    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, lin(color)
    if kind == "SUN":
        d.angle = size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    for k, v in kw.items():
        setattr(d, k, v)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o
