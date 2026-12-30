"""People for the cards: Blender Studio's CC0 body, our own skeleton, clothes that fall by simulation, armour.

`Figure(pose, hands, ...)` poses the body. The left side of the body is +X, and it looks towards -Y.
"""
import collections
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from kit import CACHE, ball, flat, lathe, link, mesh, mod, pieces, rng, scan, tube

JOINTS = {  # head and tail of each bone, left side
    "hips": ((0, 0.02, 0.88), (0, 0.02, 1.02), None),
    "belly": ((0, 0.02, 1.02), (0, 0.02, 1.18), "hips"),
    "chest": ((0, 0.02, 1.18), (0, 0.03, 1.40), "belly"),
    "neck": ((0, 0.03, 1.40), (0, 0.0, 1.50), "chest"),
    "head": ((0, 0.0, 1.50), (0, -0.02, 1.70), "neck"),
    "collar.L": ((0.03, 0.01, 1.38), (0.18, 0.04, 1.37), "chest"),
    "arm.L": ((0.18, 0.04, 1.37), (0.292, 0.045, 1.115), "collar.L"),
    "fore.L": ((0.292, 0.045, 1.115), (0.372, -0.03, 0.875), "arm.L"),
    "hand.L": ((0.372, -0.03, 0.875), (0.405, -0.075, 0.80), "fore.L"),
    "thigh.L": ((0.095, 0.02, 0.88), (0.135, 0.0, 0.48), "hips"),
    "shin.L": ((0.135, 0.0, 0.48), (0.175, 0.045, 0.085), "thigh.L"),
    "foot.L": ((0.175, 0.045, 0.085), (0.205, -0.09, 0.02), "shin.L"),
}


def load_body(kind="male", realistic=True):
    name = f"GEO-body_{kind}_realistic"
    path = str(next((CACHE / "human").glob("*/human_base_meshes_bundle.blend")))
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n == name]
    o = dst.objects[0]
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    o.matrix_world = Matrix()
    return link(o)


def fingers(me):
    """The five chains of the left hand, from how far each vertex lies from the wrist along the skin."""
    near = collections.defaultdict(list)
    for e in me.edges:
        a, b = e.vertices
        near[a].append(b)
        near[b].append(a)
    co = [v.co.copy() for v in me.vertices]
    wrist = Vector(JOINTS["hand.L"][0])
    along = (Vector(JOINTS["hand.L"][1]) - wrist).normalized()
    hand = {i for i, p in enumerate(co) if p.x > 0.25 and (p - wrist).dot(along) > -0.005}
    import heapq
    dist = {i: 0.0 for i in hand if (co[i] - wrist).dot(along) < 0.008}
    heap = [(0.0, i) for i in dist]
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for j in near[i]:
            if j in hand and d + (co[i] - co[j]).length < dist.get(j, 1e9):
                dist[j] = d + (co[i] - co[j]).length
                heapq.heappush(heap, (dist[j], j))
    tips = []
    for i in sorted(dist, key=dist.get, reverse=True):
        if dist[i] > 0.075 and all((co[i] - co[t]).length > 0.017 for t in tips) and all(dist[j] <= dist[i] + 1e-9 for j in near[i]):
            tips.append(i)
    tips = tips[:5]
    chains = []
    for t in tips:
        seen, level, line = {t}, dist[t], [co[t].copy()]
        step = 0.008
        cur = {t}
        while level > 0.02:
            level -= step
            grow, stack = set(), list(cur)
            while stack:
                i = stack.pop()
                for j in near[i]:
                    if j in dist and j not in seen and dist[j] >= level:
                        seen.add(j)
                        grow.add(j)
                        stack.append(j)
            if any(o in seen for o in tips if o != t):
                break
            if grow:
                ring = [i for i in seen if dist[i] < level + step * 1.6]
                line.append(sum((co[i] for i in ring), Vector()) / len(ring))
                cur = grow
        chains.append(line)
    thumb = max(chains, key=lambda c: min(p.z for p in c))
    rest = sorted((c for c in chains if c is not thumb), key=lambda c: c[0].y)
    out = {}
    for name, line in zip(("thumb", "index", "middle", "ring", "little"), [thumb] + rest):
        line = line[::-1]
        root = line[0] - (line[-1] - line[0]).normalized() * (0.018 if name != "thumb" else 0.02)
        pts = [root] + line
        run = [0]
        for a, b in zip(pts, pts[1:]):
            run.append(run[-1] + (b - a).length)

        def at(f):
            d = f * run[-1]
            for k in range(1, len(run)):
                if run[k] >= d:
                    u = (d - run[k - 1]) / max(run[k] - run[k - 1], 1e-9)
                    return pts[k - 1].lerp(pts[k], u)
            return pts[-1]
        out[name] = [at(f) for f in (0, 0.46, 0.75, 1.0)]
    return out


GRIP = {"index": (75, 85, 45), "middle": (78, 88, 45), "ring": (80, 90, 45), "little": (82, 90, 45), "thumb": (20, 25, 25)}
RELAX = {"index": (18, 25, 12), "middle": (24, 30, 15), "ring": (30, 32, 15), "little": (34, 34, 15), "thumb": (6, 10, 8)}
FLAT = {"index": (4, 6, 3), "middle": (4, 6, 3), "ring": (5, 6, 3), "little": (6, 6, 3), "thumb": (0, 4, 4)}
PINCH = {"index": (48, 45, 20), "middle": (54, 50, 22), "ring": (62, 58, 26), "little": (66, 60, 26), "thumb": (28, 16, 10)}


class Figure:
    """pose: bone -> (forward bend, twist, sideways) in degrees, about world axes X, Z, Y of the rest body.
    reach: "L"/"R" -> (point of the wrist, point the elbow turns to). hand: side -> finger table. palm: side -> (direction of the
    hand, direction the palm faces)."""

    def __init__(self, pose=None, reach=None, step=None, hand=None, palm=None, at=(0, 0, 0), turn=0, skin="#b98262", kind="male", size=1.0, carved=0.0):
        # `carved` makes a broader and shorter figure with a larger head and larger hands: it reads better on a small card
        self.body = o = load_body(kind)
        self.world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Diagonal((1 + 0.12 * carved, 1 + 0.12 * carved, 1 - 0.06 * carved, 1))
        self.carved = carved
        self.tips = fingers(o.data)
        arm = bpy.data.armatures.new("rig")
        self.rig = rig = link(bpy.data.objects.new("rig", arm))
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        flip = lambda p: (-p[0], p[1], p[2])
        for n, (h, t, par) in JOINTS.items():
            for side in ("L", "R") if n.endswith(".L") else ("",):
                b = arm.edit_bones.new(n[:-1] + side if side else n)
                b.head, b.tail = (flip(h), flip(t)) if side == "R" else (h, t)
                if par:
                    b.parent = arm.edit_bones[par[:-1] + side if par.endswith(".L") else par]
        for f, pts in self.tips.items():
            for side in "LR":
                last = arm.edit_bones[f"hand.{side}"]
                for k in range(3):
                    b = arm.edit_bones.new(f"{f}{k}.{side}")
                    b.head, b.tail = (flip(pts[k]), flip(pts[k + 1])) if side == "R" else (pts[k], pts[k + 1])
                    b.parent, last = last, b
        bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        for q in (o, rig):
            q.select_set(False)
        self._pose(pose or {}, reach or {}, step or {}, hand or {}, palm or {})
        o.data.materials.clear()
        o.data.materials.append(skin if not isinstance(skin, str) else flat(skin, 0.5, bump=0.15, bump_scale=60, sheen=0.1))
        self.bake()

    # ---- posing: every turn is about axes of the whole body, applied from the root outwards ----
    def _turn(self, name, rot):
        pb = self.rig.pose.bones[name]
        bpy.context.view_layer.update()
        head = pb.head.copy()
        pb.matrix = Matrix.Translation(head) @ rot.to_4x4() @ Matrix.Translation(-head) @ pb.matrix
        bpy.context.view_layer.update()

    def _aim(self, name, to, spin=None):
        pb = self.rig.pose.bones[name]
        bpy.context.view_layer.update()
        self._turn(name, (pb.tail - pb.head).rotation_difference(Vector(to) - pb.head).to_matrix())

    def _limb(self, up, low, target, pole):
        bpy.context.view_layer.update()
        a, b = self.rig.pose.bones[up], self.rig.pose.bones[low]
        l1, l2 = (a.tail - a.head).length, (b.tail - b.head).length
        t, p, s = Vector(target), Vector(pole), a.head.copy()
        d = min((t - s).length, (l1 + l2) * 0.998)
        n = (t - s).normalized()
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        side = (p - s) - n * (p - s).dot(n)
        e = s + n * x + side.normalized() * math.sqrt(max(l1 * l1 - x * x, 0))
        self._aim(up, e)
        self._aim(low, s + n * d)

    def _pose(self, pose, reach, step, hand, palm):
        for n, s in (("head", 1 + 0.20 * self.carved), ("hand.L", 1 + 0.28 * self.carved), ("hand.R", 1 + 0.28 * self.carved)):
            if self.carved:
                self.rig.pose.bones[n].scale = (s, s, s)
        for n in ("hips", "belly", "chest", "neck", "head", "collar.L", "collar.R", "arm.L", "arm.R", "fore.L", "fore.R", "thigh.L", "thigh.R", "shin.L", "shin.R", "foot.L", "foot.R"):
            if n in pose:
                x, z, y = pose[n]
                self._turn(n, Euler([math.radians(a) for a in (x, y, z)], "XYZ").to_matrix())
        for s, (t, p) in step.items():
            self._limb(f"thigh.{s}", f"shin.{s}", t, p)
        for s, (t, p) in reach.items():
            self._limb(f"arm.{s}", f"fore.{s}", t, p)
        for s in "LR":
            if s in palm:
                way, face = Vector(palm[s][0]).normalized(), Vector(palm[s][1]).normalized()
                b = self.rig.pose.bones[f"hand.{s}"]
                self._aim(f"hand.{s}", b.head + way)
                now = self.palm(s)
                want = (face - way * face.dot(way)).normalized()
                now = (now - way * now.dot(way)).normalized()
                self._turn(f"hand.{s}", Matrix.Rotation(math.atan2(now.cross(want).dot(way), now.dot(want)), 3, way))
            for f, bends in (hand.get(s) or RELAX).items():
                for k, deg in enumerate(bends):
                    b = self.rig.pose.bones[f"{f}{k}.{s}"]
                    bpy.context.view_layer.update()
                    if f == "thumb":
                        ax = self.palm(s).cross(b.tail - b.head)
                    else:
                        ax = (b.tail - b.head).cross(self.palm(s))
                    if ax.length > 1e-6:
                        self._turn(f"{f}{k}.{s}", Matrix.Rotation(math.radians(deg if f != "thumb" else -deg), 3, ax.normalized()))

    def palm(self, s):
        """The way the palm faces."""
        bpy.context.view_layer.update()
        p = self.rig.pose.bones
        w = p[f"hand.{s}"].head
        a, b = p[f"index0.{s}"].head - w, p[f"little0.{s}"].head - w
        n = a.cross(b).normalized()
        return -n if s == "L" else n

    def bone(self, name):
        """World matrix with Z along the bone, at its head, and the bone's length."""
        b = self.rig_state[name]
        z = (b[1] - b[0]).normalized()
        x = b[2]
        x = (x - z * x.dot(z)).normalized()
        m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        m.translation = b[0]
        return m, (b[1] - b[0]).length

    def bake(self):
        bpy.context.view_layer.update()
        o, rig = self.body, self.rig
        w = self.world
        self.rig_state = {}
        for b in rig.pose.bones:
            self.rig_state[b.name] = (w @ b.head, w @ b.tail, (w.to_3x3() @ b.x_axis).normalized())
        for s in "LR":
            self.rig_state[f"palm.{s}"] = (w.to_3x3() @ self.palm(s)).normalized()
        self.groups = {g.index: g.name for g in o.vertex_groups}
        self.owner = []
        for v in o.data.vertices:
            g = max(v.groups, key=lambda g: g.weight, default=None)
            self.owner.append(self.groups[g.group] if g else "hips")
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        me.transform(w)
        new = link(bpy.data.objects.new("skin", me))
        bpy.data.objects.remove(o)
        bpy.data.objects.remove(rig)
        self.body = new
        me.shade_smooth()
        mod(new, "SUBSURF", levels=1, render_levels=2)

    def region(self, bones, grow=0.0, mat=None, sub=1, cut=None):
        """A close layer over some bones: mail, hose, gloves. `cut(p)` drops vertices."""
        src = self.body.data
        bm = bmesh.new()
        bm.from_mesh(src)
        bm.verts.ensure_lookup_table()
        bm.normal_update()
        drop = [v for v in bm.verts if not any(self.owner[v.index].startswith(b) for b in bones) or (cut and cut(v.co))]
        for v in bm.verts:
            v.co += v.normal * grow
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
        me = bpy.data.meshes.new("layer")
        bm.to_mesh(me)
        bm.free()
        o = link(bpy.data.objects.new("layer", me))
        me.materials.clear()
        if mat:
            me.materials.append(mat)
        me.shade_smooth()
        if sub:
            mod(o, "SUBSURF", levels=sub, render_levels=sub)
        return o

    def hide_skin(self, bones):
        """Take the skin away under closed armour or clothes, so that it cannot poke through."""
        bm = bmesh.new()
        bm.from_mesh(self.body.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if any(self.owner[v.index].startswith(b) for b in bones)], context="VERTS")
        bm.to_mesh(self.body.data)
        bm.free()


def dress(fig, mat, sleeves=1.0, length=0.45, flare=0.16, grow=0.03, frames=24, voxel=0.017, stiff=6, wind=(0, 0, 0), fold=0.04, thick=0.006, skirt=True, solids=None, cut_neck=0.75):
    """A tunic or a gown. The body and a skirt, both closed and a little larger than life, are melted into one volume. Its skin is
    opened at the neck, the cuffs and the hem, and then it falls on the body."""
    from kit import join
    size = fig.world.to_scale().x
    bones = ["hips", "belly", "chest", "collar", "neck"] + (["arm"] if sleeves > 0 else []) + (["fore"] if sleeves > 1 else [])
    lay = fig.region(bones, grow * size, None, 0)
    bm = bmesh.new()
    bm.from_mesh(lay.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(lay.data)
    bm.free()
    parts = [lay]
    hip, _ = fig.bone("hips")
    foot = hip.translation
    way = fig.world.to_3x3().normalized()
    if skirt:
        v, f, n, rows = [], [], 80, 10
        for k in range(rows):
            t = k / (rows - 1)
            for i in range(n):
                a = 2 * math.pi * i / n
                r = (0.165 + grow + flare * t) * (1 + fold * t * math.sin(a * 11 + 1.3 * math.sin(a * 3))) * size
                v.append(foot + way @ Vector((math.cos(a) * r, math.sin(a) * r * 0.82, (0.14 - t * (length + 0.14)) * size)))
        f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(rows - 1) for i in range(n)]
        f += [tuple(range(n)), tuple(reversed(range((rows - 1) * n, rows * n)))]
        parts.append(mesh("skirt", v, f))
    bpy.context.view_layer.update()
    for p in parts:
        bm = bmesh.new()
        bm.from_mesh(p.data)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(p.data)
        bm.free()
        if len(parts) > 1:  # closed volumes first, so that the union has no inner walls
            mod(p, "REMESH", mode="VOXEL", voxel_size=voxel * 0.8)
    j = join(parts)
    if len(parts) > 1:
        bm = bmesh.new()
        bm.from_mesh(j.data)
        bm.to_mesh(j.data)
        bm.free()
    mod(j, "REMESH", mode="VOXEL", voxel_size=voxel)
    me = bpy.data.meshes.new_from_object(j.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(j)
    bm = bmesh.new()
    bm.from_mesh(me)
    planes = [(fig.bone("neck")[0], cut_neck * 0.07 * size)]
    if sleeves > 0:
        last, share = ("fore", sleeves - 1) if sleeves > 1 else ("arm", sleeves)
        for s in "LR":
            m, ln = fig.bone(f"{last}.{s}")
            planes.append((m, ln * min(share, 0.97)))
    else:
        for s in "LR":
            m, ln = fig.bone(f"collar.{s}")
            planes.append((m, ln * 1.02))
    drop = set()
    for v in bm.verts:
        for m, far in planes:
            q = m.inverted() @ v.co
            if q.z > far and Vector((q.x, q.y)).length < 0.16 * size:
                drop.add(v)
        if skirt and (way.inverted() @ (v.co - foot)).z < (-length + 0.025) * size:
            drop.add(v)
    bmesh.ops.delete(bm, geom=list(drop), context="VERTS")
    left, best = set(bm.verts), []
    while left:
        st = [left.pop()]
        comp = list(st)
        while st:
            for e in st.pop().link_edges:
                for w in e.verts:
                    if w in left:
                        left.remove(w)
                        st.append(w)
                        comp.append(w)
        if len(comp) > len(best):
            best = comp
    keep = set(best)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    for _ in range(3):  # calm the ragged edge that the cut leaves
        rim = [v for v in bm.verts if v.is_boundary]
        new = {v: sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector()) / max(1, sum(e.is_boundary for e in v.link_edges)) for v in rim}
        for v, c in new.items():
            v.co = v.co.lerp(c, 0.7)
    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new("cloth", me))
    me.materials.clear()
    me.materials.append(mat)
    return drape(o, solids or [fig.body], frames, stiff, wind=wind, thick=thick)


def drape(o, solids, frames=26, stiff=6, pin=None, wind=(0, 0, 0), thick=0.006, mass=0.35, gap=0.006, sub=1):
    s = bpy.context.scene
    for b in solids:
        if "COLLISION" not in [m.type for m in b.modifiers]:
            mod(b, "COLLISION")
            b.collision.thickness_outer, b.collision.cloth_friction = gap, 12
    if pin:
        g = o.vertex_groups.new(name="pin")
        for v in o.data.vertices:
            w = pin(v.co)
            if w > 0:
                g.add([v.index], w, "REPLACE")
    m = mod(o, "CLOTH")
    c = m.settings
    c.quality, c.mass, c.tension_stiffness, c.compression_stiffness, c.shear_stiffness, c.bending_stiffness = 6, mass, stiff * 2.5, stiff * 2.5, stiff, 0.4
    c.air_damping = 2
    if pin:
        c.vertex_group_mass = "pin"
    m.collision_settings.distance_min, m.collision_settings.collision_quality = gap, 3
    fields = []
    if any(wind):
        bpy.ops.object.effector_add(type="WIND")
        w = bpy.context.object
        w.rotation_euler = Vector(wind).to_track_quat("Z", "Y").to_euler()
        w.field.strength, w.field.noise = Vector(wind).length * 100, 2
        fields.append(w)
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        s.frame_set(f)
        o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    new = link(bpy.data.objects.new("draped", me))
    new.matrix_world = o.matrix_world
    bpy.data.objects.remove(o)
    for w in fields:
        bpy.data.objects.remove(w)
    s.frame_set(1)
    me.shade_smooth()
    if thick:
        mod(new, "SOLIDIFY", thickness=thick, offset=1)
    if sub:
        mod(new, "SUBSURF", levels=sub, render_levels=sub)
    return new


def cape(points_top, length, mat, solids, wide=1.7, frames=34, back=(0, 1, 0), wind=(0, 0, 0), nx=46, folds=9, deep=0.05, stiff=5):
    """A cloak that hangs from a line over the shoulders. `points_top` runs from one shoulder round the back to the other."""
    from kit import smooth_path
    line = smooth_path(points_top, 12)
    n = len(line) - 1
    ny = max(8, int(length / 0.03))
    mid = sum((Vector(p) for p in points_top), Vector()) / len(points_top)
    v = []
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            u = i / nx
            p = line[min(int(u * n), n - 1)].lerp(line[min(int(u * n) + 1, n)], u * n - min(int(u * n), n - 1))
            out = Vector((p.x - mid.x, p.y - mid.y, 0))
            out = out.normalized() if out.length > 1e-4 else Vector(back)
            q = p + out * ((wide - 1) * 0.16 * min(1, t * 3) + 0.02 + deep * min(1, t * 2.5) * math.sin(u * folds * 2 * math.pi) * 0.5)
            q.z -= length * t
            v.append(q)
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    o = mesh("cape", v, f, mat, True)
    top = {i for i in range(nx + 1)}
    co = [Vector(v[i]) for i in top]
    return drape(o, solids, frames, stiff, pin=lambda p: 1.0 if min((p - c).length for c in co) < 0.004 else 0, wind=wind, thick=0.012, mass=0.5)


# ---- armour ----
def plate_on(fig, bone, prof, mat, seg=40, squash=1.0, shift=(0, 0, 0), turn=0, half=None, thick=0.004):
    """A turned plate around a bone. `prof` is [(radius, share of the bone's length)]. `half` keeps an angle of it."""
    m, n = fig.bone(bone)
    size = fig.world.to_scale().x
    o = lathe([(r * size, z * n) for r, z in prof], mat, seg=seg, sy=squash)
    if half:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(math.degrees(math.atan2(f.calc_center_median().y, f.calc_center_median().x))) > half], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    o.modifiers.clear()
    mod(o, "SOLIDIFY", thickness=thick, offset=1)
    mod(o, "BEVEL", width=0.0015, segments=2, limit_method="ANGLE")
    mod(o, "SUBSURF", levels=1, render_levels=1)
    o.matrix_world = m @ Matrix.Translation(shift) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    return o


def helm(at, mat, trim, dark, turn=0, tilt=0, size=1.0):
    """A closed great helm of riveted plates: no face to draw, and a silhouette that everybody knows."""
    made = []
    n = 64

    def shell(r, z, seg=n):
        """Section of the helm at height z: an egg with a keel in front."""
        out = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            x, y = math.cos(a) * r * 0.84, math.sin(a) * r * 1.04
            front = max(0, -math.sin(a))
            y -= 0.020 * front ** 8 * (1 - max(0, z - 0.2) * 3)
            out.append(Vector((x, y, z)))
        return out

    def surface(rows, m, thick=0.004, cap=False):
        v = [p for row in rows for p in row]
        f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rows) - 1) for i in range(n)]
        if cap:
            f.append(tuple((len(rows) - 1) * n + i for i in range(n)))
        o = mesh("helm", v, f, m, True)
        mod(o, "SOLIDIFY", thickness=thick, offset=1)
        mod(o, "BEVEL", width=0.0018, segments=2, limit_method="ANGLE", angle_limit=math.radians(40))
        made.append(o)
        return o

    # lower plate reaches lower in front; upper plate laps over it; the top is a low dome
    low = []
    for z, r in ((-0.055, 0.128), (-0.02, 0.130), (0.04, 0.131), (0.11, 0.130), (0.135, 0.129)):
        row = shell(r, z)
        for p in row:
            if z < 0.05:
                p.z -= 0.05 * max(0, -p.y / 0.13) * (0.05 - z) / 0.1
        low.append(row)
    surface(low, mat)
    surface([shell(r, z) for z, r in ((0.150, 0.1325), (0.19, 0.131), (0.235, 0.124), (0.262, 0.114))], mat)
    surface([shell(r, z) for z, r in ((0.250, 0.121), (0.268, 0.108), (0.284, 0.080), (0.293, 0.045), (0.296, 0.012))], mat, cap=True)
    # the sight: a dark slot between the plates, with a raised brass lip above and below
    surface([shell(0.1275, 0.130), shell(0.1275, 0.155)], dark, 0.001)
    for z in (0.1335, 0.1515):
        pts = [p * 1.0 for p in shell(0.1345, z)]
        made.append(tube(pts, 0.0032, trim, closed=True))
    # a brass keel down the front with a flared foot, and rivets
    keel = [(0, -0.155 + 0.0, z) for z in (0.262, 0.24, 0.20, 0.155)] + [(0, -0.160, z) for z in (0.13, 0.08, 0.03, -0.02, -0.08)]
    keel = [(x, y + (0.026 if z > 0.25 else 0.012 if z > 0.22 else 0.004 if z > 0.17 else 0), z) for x, y, z in keel]
    items = []
    v, f = [], []
    for k, (x, y, z) in enumerate(keel):
        w = 0.011 + (0.008 if k in (0, len(keel) - 1) else 0) + (0.012 if k == 4 else 0)
        v += [(-w, y + 0.012, z), (-w * 0.55, y, z), (w * 0.55, y, z), (w, y + 0.012, z)]
        if k:
            b = (k - 1) * 4
            f += [(b + i, b + i + 1, b + i + 5, b + i + 4) for i in range(3)]
    o = mesh("keel", v, f, trim, False)
    mod(o, "SOLIDIFY", thickness=0.004, offset=0)
    mod(o, "BEVEL", width=0.0015, segments=2)
    made.append(o)
    from kit import CUBE_F
    for z, r, k in ((0.118, 0.1335, 22), (0.170, 0.1365, 22), (0.243, 0.1265, 18), (-0.045, 0.134, 20)):
        for i in range(k):
            a = 2 * math.pi * (i + 0.5) / k
            p = Vector((math.cos(a) * r * 0.84, math.sin(a) * r * 1.04, z - (0.045 * max(0, -math.sin(a)) if z < 0 else 0)))
            made.append(ball(p, 0.0042, trim if z > 0.1 else mat, 10))
    # breaths: rows of holes on both cheeks
    for s in (-1, 1):
        for j in range(4):
            for i in range(4 - j % 2):
                a = math.radians(-90 + s * (17 + i * 7 + (3.5 if j % 2 else 0)))
                r = 0.1345
                made.append(ball((math.cos(a) * r * 0.84, math.sin(a) * r * 1.04 - 0.003, 0.07 - j * 0.021), 0.0048, dark, 10))
    e = link(bpy.data.objects.new("helm", None))
    for q in made:
        q.parent = e
    e.location, e.scale = at, (size,) * 3
    e.rotation_euler = (math.radians(tilt), 0, math.radians(turn))
    return e


def gauntlet(fig, side, mat, leather):
    """Plates over the back of the hand and each finger bone, on a leather glove."""
    out = [fig.region([f"hand.{side}"] + [f"{f}{k}.{side}" for f in GRIP for k in range(3)], 0.0025, leather, 1)]
    palm = fig.rig_state[f"palm.{side}"]
    size = fig.world.to_scale().x
    for f in GRIP:
        for k in range(3):
            m, n = fig.bone(f"{f}{k}.{side}")
            back = m.inverted().to_3x3() @ -palm
            turn = math.degrees(math.atan2(back.y, back.x))
            r = (0.0128, 0.0118, 0.0108)[k] * (1.12 if f == "thumb" else 0.9 if f == "little" else 1)
            lo = 0.38 if k == 0 else 0.0
            out.append(plate_on(fig, f"{f}{k}.{side}", [(r * 1.05, lo), (r * 1.12, lo + 0.12), (r * 1.02, 0.55), (r * 1.1, 0.9), (r * 0.9, 1.02)], mat, 20, turn=turn, half=105, thick=0.0016))
    a, n = fig.bone(f"hand.{side}")
    k = fig.rig_state
    knuckles = [k[f"{f}0.{side}"][0].lerp(k[f"{f}0.{side}"][1], 0.42) for f in ("index", "middle", "ring", "little")]
    w = k[f"hand.{side}"][0]
    across = (knuckles[0] - knuckles[3]).normalized()
    rows = []
    for t in (0.02, 0.25, 0.5, 0.75, 1.0):
        row = []
        for i in range(9):
            u = i / 8
            q = knuckles[0].lerp(knuckles[3], u)
            base = w + across * (0.030 * (1 - 2 * u)) * size
            p = base.lerp(q, t) - palm * (0.016 + 0.012 * math.sin(math.pi * u)) * size
            row.append(p)
        rows.append(row)
    v = [p for r in rows for p in r]
    fc = [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(4) for i in range(8)]
    o = mesh("back", v, fc, mat, True)
    mod(o, "SOLIDIFY", thickness=0.0025, offset=0)
    mod(o, "SUBSURF", levels=1, render_levels=1)
    out.append(o)
    out.append(plate_on(fig, f"fore.{side}", [(0.062, 0.52), (0.054, 0.62), (0.046, 0.78), (0.040, 0.93), (0.043, 1.02)], mat, 40, 0.9, thick=0.003))
    return out
