"""Shader nodes written as sums: `noise(p, 20) * 0.5 + 0.2`. Used by paint.py."""

import bpy


class V:
    """A socket of the node tree that is being built, or a plain number."""

    tree = None

    def __init__(self, socket):
        self.s = socket

    def _op(self, op, other=0.0, third=None, clamp=False):
        n = V.tree.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((self, other) if third is None else (self, other, third)):
            put(n.inputs[i], v)
        return V(n.outputs[0])

    __add__ = lambda a, b: a._op("ADD", b)
    __radd__ = __add__
    __mul__ = lambda a, b: a._op("MULTIPLY", b)
    __rmul__ = __mul__
    __sub__ = lambda a, b: a._op("SUBTRACT", b)
    __rsub__ = lambda a, b: V(value(b))._op("SUBTRACT", a)
    __truediv__ = lambda a, b: a._op("DIVIDE", b)
    __pow__ = lambda a, b: a._op("POWER", b)
    sin = lambda a: a._op("SINE")
    abs = lambda a: a._op("ABSOLUTE")
    fract = lambda a: a._op("FRACT")
    floor = lambda a: a._op("FLOOR")
    max = lambda a, b: a._op("MAXIMUM", b)
    min = lambda a, b: a._op("MINIMUM", b)


def value(v):
    n = V.tree.nodes.new("ShaderNodeValue")
    n.outputs[0].default_value = v
    return n.outputs[0]


def put(socket, v):
    """Link or set. A colour is a tuple of 3."""
    if isinstance(v, V):
        V.tree.links.new(v.s, socket)
    elif isinstance(v, tuple) and socket.type == "RGBA":
        socket.default_value = (*v, 1)
    else:
        socket.default_value = v


def node(kind, out=0, props=None, **inputs):
    n = V.tree.nodes.new("ShaderNode" + kind)
    for k, v in (props or {}).items():
        setattr(n, k, v)
    for k, v in inputs.items():
        put(n.inputs[k], v)
    return V(n.outputs[out])


def attribute(name, out="Vector"):
    return node("Attribute", out, {"attribute_name": name})


def stretch(p, x, y, z):
    """Coordinates scaled by axis. Small numbers make long marks."""
    n = V.tree.nodes.new("ShaderNodeVectorMath")
    n.operation = "MULTIPLY"
    put(n.inputs[0], p)
    n.inputs[1].default_value = (x, y, z)
    return V(n.outputs[0])


def axis(p, i):
    return node("SeparateXYZ", i, Vector=p)


def noise(p, scale, detail=2.0, rough=0.55, distort=0.0):
    """0 to 1, about 0.5 in the middle."""
    return node("TexNoise", 0, Vector=p, Scale=scale, Detail=detail, Roughness=rough, Distortion=distort)


def cells(p, scale, feature="F1", out=0, randomness=1.0):
    """Distance to the nearest point (F1) or to the edge of the cell (DISTANCE_TO_EDGE)."""
    return node("TexVoronoi", out, {"feature": feature}, Vector=p, Scale=scale, Randomness=randomness)


def step(v, low, high, to_low=0.0, to_high=1.0):
    """Smooth step from `low` to `high`."""
    return node("MapRange", 0, {"interpolation_type": "SMOOTHSTEP"}, **{"Value": v, "From Min": low, "From Max": high, "To Min": to_low, "To Max": to_high})


def mix(a, b, t, blend="MIX"):
    """Colours a to b."""
    n = V.tree.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", blend
    put(n.inputs[0], t)
    put(n.inputs[6], a)
    put(n.inputs[7], b)
    return V(n.outputs[2])


def combine(r, g, b):
    return node("CombineColor", 0, Red=r, Green=g, Blue=b)


def new_tree(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.node_tree.nodes.clear()
    V.tree = m.node_tree
    return m
