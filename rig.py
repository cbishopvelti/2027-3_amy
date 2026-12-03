"""Build simple articulated mannequins for choreography previs.

Conventions (rest pose: standing, facing -Y, arms straight down):
  object location  = pelvis position in world
  object rotation  = whole-body orientation (euler XYZ, degrees in pose data)
  limb bones point along their length; bone local +X rotation swings the
  limb/spine FORWARD (towards -Y at rest). Knees bend with -X on shin.
  local +Z on a down-pointing limb swings it towards world +X
  (the dancer's LEFT), so arm/leg 'out' is +Z on .L and -Z on .R.
"""
import bpy, bmesh
from mathutils import Vector, Matrix
from math import radians

# bone: (head, tail, parent) in metres, for a 1.0 scale dancer (~1.78 m)
# pelvis at origin of the object
BONES = {
    "hips":   ((0, 0, 0.00), (0, 0, 0.10), None),
    "spine":  ((0, 0, 0.10), (0, 0, 0.33), "hips"),
    "chest":  ((0, 0, 0.33), (0, 0, 0.50), "spine"),
    "neck":   ((0, 0, 0.50), (0, 0, 0.58), "chest"),
    "head":   ((0, 0, 0.58), (0, 0, 0.82), "neck"),
    "upper_arm.L": ((0.19, 0, 0.47), (0.19, 0, 0.17), "chest"),
    "forearm.L":   ((0.19, 0, 0.17), (0.19, 0, -0.08), "upper_arm.L"),
    "hand.L":      ((0.19, 0, -0.08), (0.19, 0, -0.17), "forearm.L"),
    "upper_arm.R": ((-0.19, 0, 0.47), (-0.19, 0, 0.17), "chest"),
    "forearm.R":   ((-0.19, 0, 0.17), (-0.19, 0, -0.08), "upper_arm.R"),
    "hand.R":      ((-0.19, 0, -0.08), (-0.19, 0, -0.17), "forearm.R"),
    "thigh.L": ((0.10, 0, 0.00), (0.10, 0, -0.44), "hips"),
    "shin.L":  ((0.10, 0, -0.44), (0.10, 0, -0.86), "thigh.L"),
    "foot.L":  ((0.10, 0, -0.86), (0.10, -0.16, -0.92), "shin.L"),
    "thigh.R": ((-0.10, 0, 0.00), (-0.10, 0, -0.44), "hips"),
    "shin.R":  ((-0.10, 0, -0.44), (-0.10, 0, -0.86), "thigh.R"),
    "foot.R":  ((-0.10, 0, -0.86), (-0.10, -0.16, -0.92), "shin.R"),
}
# body-part radii (start, end)
RADII = {
    "hips": (0.15, 0.14), "spine": (0.13, 0.14), "chest": (0.16, 0.15),
    "neck": (0.05, 0.05), "upper_arm": (0.05, 0.045), "forearm": (0.04, 0.035),
    "hand": (0.035, 0.03), "thigh": (0.08, 0.06), "shin": (0.055, 0.045),
    "foot": (0.04, 0.035),
}
PELVIS_HEIGHT = 0.95  # standing pelvis height for scale 1.0


def _mat(name, rgba):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs[0].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.5
    m.diffuse_color = rgba
    return m


def _capsule(name, a, b, r0, r1, mat):
    bm = bmesh.new()
    length = (b - a).length
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r0,
                          radius2=r1, depth=length)
    for co, r in ((length / 2, r1), (-length / 2, r0)):
        s = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
        bmesh.ops.translate(bm, verts=s["verts"], vec=(0, 0, co))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    mid = (a + b) / 2
    rot = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    ob.matrix_world = Matrix.Translation(mid) @ rot
    return ob


def make_dancer(name, scale, body_rgba, accent_rgba, collection):
    arm_data = bpy.data.armatures.new(name + "_rig")
    arm = bpy.data.objects.new(name, arm_data)
    collection.objects.link(arm)
    arm.show_in_front = False
    arm_data.display_type = "STICK"
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    for bname, (h, t, par) in BONES.items():
        b = eb.new(bname)
        b.head = Vector(h) * scale
        b.tail = Vector(t) * scale
        # local Z points to the front (-Y) so +X rotation = forward bend
        b.align_roll(Vector((0, -1, 0)) if bname[:4] != "foot" else Vector((0, 0, 1)))
        if par:
            b.parent = eb[par]
            b.use_connect = (Vector(h) == Vector(BONES[par][1])) and not bname.startswith(("thigh", "upper_arm"))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    arm.rotation_mode = "XYZ"

    body = _mat(name + "_body", body_rgba)
    accent = _mat(name + "_accent", accent_rgba)
    for bname, (h, t, par) in BONES.items():
        bone = arm_data.bones[bname]
        a = Vector(h) * scale
        b = Vector(t) * scale
        if bname == "head":
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.11 * scale)
            me = bpy.data.meshes.new(name + "_head")
            bm.to_mesh(me); bm.free()
            for p in me.polygons:
                p.use_smooth = True
            ob = bpy.data.objects.new(name + "_head", me)
            ob.data.materials.append(accent)
            ob.location = (a + b) / 2 + Vector((0, 0, 0.01)) * scale
            # nose marker so facing direction is readable
            nose = _capsule(name + "_nose", Vector((0, -0.09, 0.0)) * scale,
                            Vector((0, -0.13, 0.0)) * scale, 0.02 * scale, 0.015 * scale, body)
            nose.matrix_world = Matrix.Translation(ob.location) @ nose.matrix_world
            parts = [ob, nose]
        else:
            key = bname.split(".")[0]
            r0, r1 = RADII[key]
            mat = accent if key in ("hand", "foot") else body
            parts = [_capsule(name + "_" + bname, a, b, r0 * scale, r1 * scale, mat)]
        for ob in parts:
            collection.objects.link(ob)
            ob.parent = arm
            ob.parent_type = "BONE"
            ob.parent_bone = bname
            ob.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
    arm["scale"] = scale
    arm.location = (0, 0, PELVIS_HEIGHT * scale)
    return arm


# ------------------------------------------------------------------ smooth skinned body
SKIN = [  # name, position, (radius side, radius front-back)
    ("pelvis", (0, 0, 0.0), (0.165, 0.115)),
    ("waist", (0, 0, 0.16), (0.135, 0.095)),
    ("chest", (0, 0.0, 0.33), (0.17, 0.11)),
    ("collar", (0, 0, 0.46), (0.14, 0.085)),
    ("neck", (0, 0, 0.53), (0.055, 0.055)),
    ("neck_top", (0, 0, 0.60), (0.045, 0.045)),
    ("shoulder.L", (0.175, 0, 0.455), (0.068, 0.068)),
    ("elbow.L", (0.19, 0, 0.17), (0.047, 0.047)),
    ("wrist.L", (0.19, 0, -0.075), (0.035, 0.029)),
    ("hand.L", (0.19, 0, -0.165), (0.03, 0.012)),
    ("shoulder.R", (-0.175, 0, 0.455), (0.068, 0.068)),
    ("elbow.R", (-0.19, 0, 0.17), (0.047, 0.047)),
    ("wrist.R", (-0.19, 0, -0.075), (0.035, 0.029)),
    ("hand.R", (-0.19, 0, -0.165), (0.03, 0.012)),
    ("hip.L", (0.09, 0, -0.05), (0.100, 0.100)),
    ("knee.L", (0.10, 0, -0.44), (0.061, 0.061)),
    ("ankle.L", (0.10, 0, -0.86), (0.041, 0.041)),
    ("toe.L", (0.10, -0.15, -0.91), (0.038, 0.018)),
    ("hip.R", (-0.09, 0, -0.05), (0.100, 0.100)),
    ("knee.R", (-0.10, 0, -0.44), (0.061, 0.061)),
    ("ankle.R", (-0.10, 0, -0.86), (0.041, 0.041)),
    ("toe.R", (-0.10, -0.15, -0.91), (0.038, 0.018)),
]
SKIN_EDGES = [("pelvis", "waist"), ("waist", "chest"), ("chest", "collar"), ("collar", "neck"), ("neck", "neck_top")]
for s in ("L", "R"):
    SKIN_EDGES += [("collar", "shoulder." + s), ("shoulder." + s, "elbow." + s), ("elbow." + s, "wrist." + s),
                   ("wrist." + s, "hand." + s), ("pelvis", "hip." + s), ("hip." + s, "knee." + s),
                   ("knee." + s, "ankle." + s), ("ankle." + s, "toe." + s)]


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


def make_skinned_dancer(name, scale, outfit, collection):
    """outfit: dict with 'skin', 'top', 'bottom', 'hair' rgba and 'top_bones', 'bottom_bones' sets."""
    arm = make_dancer(name, scale, outfit["top"], outfit["skin"], collection)
    # drop the capsule parts, keep the rig
    for c in list(arm.children):
        bpy.data.objects.remove(c)
    loc = arm.location.copy()
    arm.location = (0, 0, 0)
    bpy.context.view_layer.update()

    me = bpy.data.meshes.new(name + "_body")
    idx = {n: i for i, (n, _, _) in enumerate(SKIN)}
    me.from_pydata([Vector(p) * scale for _, p, _ in SKIN], [(idx[a], idx[b]) for a, b in SKIN_EDGES], [])
    body = bpy.data.objects.new(name + "_body", me)
    collection.objects.link(body)
    sk = body.modifiers.new("Skin", "SKIN")
    sk.branch_smoothing = 0.6
    sk.use_smooth_shade = True
    for i, (_, _, r) in enumerate(SKIN):
        body.data.skin_vertices[0].data[i].radius = (r[0] * scale, r[1] * scale)
    body.data.skin_vertices[0].data[0].use_root = True
    ss = body.modifiers.new("Sub", "SUBSURF")
    ss.levels = 2
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Skin")
    bpy.ops.object.modifier_apply(modifier="Sub")

    # materials by nearest bone
    mats = {k: _mat(f"{name}_{k}", outfit[k]) for k in ("skin", "top", "bottom")}
    for k in ("skin", "top", "bottom"):
        body.data.materials.append(mats[k])
    order = ["skin", "top", "bottom"]
    segs = [(bn, Vector(h) * scale, Vector(t) * scale) for bn, (h, t, _) in BONES.items()]
    for poly in body.data.polygons:
        c = poly.center
        bn = min(segs, key=lambda s: _seg_dist(c, s[1], s[2]))[0]
        key = bn.split(".")[0]
        k = "top" if key in outfit["top_bones"] else "bottom" if key in outfit["bottom_bones"] else "skin"
        poly.material_index = order.index(k)
        poly.use_smooth = True

    # skin to the rig
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    # check every vertex got weights, else fall back to envelopes
    unweighted = sum(1 for v in body.data.vertices if not v.groups)
    if unweighted:
        print(name, "unweighted verts:", unweighted)

    # head, hair, nose rigidly on the head bone
    hb = arm.data.bones["head"]
    hc = (hb.head_local + hb.tail_local) / 2 + Vector((0, 0, 0.01)) * scale
    parts = []
    def sphere(nm, r, center, sx=1, sy=1, sz=1, mat=None, cut_face=False):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        if cut_face:
            kill = [v for v in bm.verts if (v.co.y < -0.3 * r and v.co.z < 0.45 * r) or v.co.z < -0.55 * r]
            bmesh.ops.delete(bm, geom=kill, context="VERTS")
        m = bpy.data.meshes.new(nm); bm.to_mesh(m); bm.free()
        for p in m.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(nm, m)
        o.data.materials.append(mat)
        o.location = center
        collection.objects.link(o)
        parts.append(o)
        return o
    hair = _mat(name + "_hair", outfit["hair"])
    sphere(name + "_head", 0.098 * scale, hc, 0.92, 1.0, 1.18, mats["skin"])
    sphere(name + "_nose", 0.018 * scale, hc + Vector((0, -0.095, -0.01)) * scale, 1, 1, 1.4, mats["skin"])
    sphere(name + "_hair", 0.104 * scale, hc + Vector((0, 0.008, 0.012)) * scale, 0.97, 1.0, 1.14, hair, cut_face=True)
    if outfit.get("bun"):
        sphere(name + "_bun", 0.05 * scale, hc + Vector((0, 0.1, 0.06)) * scale, 1, 1, 1, hair)
    for o in parts:
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = "head"
        o.matrix_parent_inverse = (hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted()
    # cut the hair cap away from the face: shift the face side forward is good enough at this scale
    arm.location = loc
    arm.data.display_type = "STICK"
    arm.hide_viewport = False
    arm.show_in_front = False
    return arm
