"""The island on the table, from the models of the game."""

import json
import math
from pathlib import Path

import bpy
from set import MODELS, load, plain, put, rgb, turned

LAYOUT = Path(__file__).parent / "island.json"  # layout.ts writes it from the game's own places
PAINT = {"blue": "#1746bd", "red": "#b00a1b", "orange": "#f2860a", "white": "#f4efe6"}


def _digits(x, y, value):
    if not value:
        return
    put(turned([(0.27, 0), (0.27, 0.05), (0.25, 0.06)], plain("#ecdcb4", 0.55), 32), x, y, 0.01, tilt=(12, 0))
    text = bpy.data.curves.new("number", "FONT")
    text.body, text.align_x, text.align_y, text.size, text.extrude = str(value), "CENTER", "CENTER", 0.33, 0.004
    o = bpy.data.objects.new("number", text)
    bpy.context.scene.collection.objects.link(o)
    text.materials.append(plain("#a3201a" if value in (6, 8) else "#1d1420", 0.7))
    put(o, x, y - 0.012, 0.075, tilt=(12, 0))


class Kit:
    """Copies of the nodes of every landed file."""

    def __init__(self):
        self.nodes = {}
        for file in sorted(MODELS.glob("*.glb")) if MODELS.exists() else []:
            if file.stem.endswith(".low") or file.stem in ("hall", "sample", "dice"):
                continue
            for o in load(file.stem):
                self.nodes[o.name] = o
                o.hide_render = True

    def copy(self, name, x, y, z=0.0, turn=0.0, colour=None, scale=1, tilt=0):
        root = self.nodes.get(name)
        if root is None:
            return False

        def twin(o, parent):
            new = o.copy()
            new.hide_render = False
            bpy.context.scene.collection.objects.link(new)
            new.parent = parent
            if colour and o.type == "MESH":
                for slot in new.material_slots:
                    if slot.material and slot.material.name.split(".")[0] == "player":
                        slot.link, slot.material = "OBJECT", _dyed(slot.material, colour)
            for child in o.children:
                twin(child, new)
            return new

        new = twin(root, None)
        new.rotation_mode = "XYZ"
        put(new, x, y, z, turn, (tilt, 0), scale)
        return True


def _dyed(material, colour):
    name = f"player-{colour}"
    if name not in bpy.data.materials:
        m = material.copy()
        m.name = name
        out = m.node_tree.nodes["Principled BSDF"]
        socket, links = out.inputs["Base Color"], m.node_tree.links
        mix = m.node_tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        mix.inputs["B"].default_value = rgb(PAINT[colour])
        if socket.links:
            links.new(socket.links[0].from_socket, mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = (1, 1, 1, 1)
        links.new(mix.outputs["Result"], socket)
    return bpy.data.materials[name]


def island():
    """The position of the landing page: the same pieces in the same places as the live table."""
    kit, layout = Kit(), json.loads(LAYOUT.read_text())
    for name in ("sea", "coast"):
        kit.copy(name, 0, 0)
    for i in range(6):
        kit.copy(f"frame_{i}" if f"frame_{i}" in kit.nodes else "frame_0", 0, 0, 0, 60 * i)
    for item in layout["items"]:
        node, turn = item["node"], math.degrees(item.get("turn", 0))
        where = (item["x"], -item["z"], 0, turn, item.get("colour"), item.get("scale", 1))
        if not kit.copy(node, *where):
            raise SystemExit(f"island: no model for {node}: run unpack.ts")
        if node.startswith("port_"):
            kit.copy("port_sign", item["x"], -item["z"] - 0.15, 0.5, tilt=-28)
    for number in layout["numbers"]:
        _digits(number["x"], -number["z"], number["value"])
