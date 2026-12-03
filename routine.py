"""Two-person acro dance routine for "Salt (Syn Cole Remix)", keyframed in Blender.

Run inside Blender:
    import sys; sys.path.insert(0, "/home/chris/playground/amy_acro")
    import routine; routine.build()

Timing is driven by BPM / FIRST_BEAT; change them and rebuild to resync.
"""
import bpy, math
from math import radians, sin, cos, pi
from mathutils import Vector, Euler
import importlib, sys

sys.path.insert(0, "/home/chris/playground/amy_acro")
import rig
importlib.reload(rig)

BPM = 129.217        # measured from the audio (librosa beat track + linear fit)
FIRST_BEAT = 0.107   # seconds into the track of count "1" of the first 8
FPS = 24
TRACK_SECONDS = 191.27
AUDIO = "/home/chris/playground/amy_acro/audio/salt_syn_cole_remix.mp3"


def frame_of(beat):
    return 1 + round((FIRST_BEAT + beat * 60.0 / BPM) * FPS)


# ---------------------------------------------------------------- pose helpers
def P(rot=(0, 0, 0), at=None, ground=True, attach=None, **bones):
    """rot: body euler degrees (lean x, -, facing z). at: (x, y[, z]).
    attach: (my_point, partner_point, offset) where points are (bone, 'head'|'tail'|'mid')
    or lists of them (averaged)."""
    return {"rot": rot, "at": at, "ground": ground, "attach": attach, "b": bones}


def arms(lf=0, lo=10, le=0, rf=None, ro=None, re=None):
    rf = lf if rf is None else rf
    ro = lo if ro is None else ro
    re = le if re is None else re
    return {"upper_arm.L": (lf, 0, lo), "upper_arm.R": (rf, 0, -ro),
            "forearm.L": (le, 0, 0), "forearm.R": (re, 0, 0)}


def legs(lf=0, lo=0, lk=0, rf=None, ro=None, rk=None, feet=0):
    rf = lf if rf is None else rf
    ro = lo if ro is None else ro
    rk = lk if rk is None else rk
    return {"thigh.L": (lf, 0, lo), "thigh.R": (rf, 0, -ro),
            "shin.L": (-lk, 0, 0), "shin.R": (-rk, 0, 0),
            "foot.L": (feet, 0, 0), "foot.R": (feet, 0, 0)}


def spine(s=0, c=None, n=0, h=0, twist=0):
    c = s if c is None else c
    return {"spine": (s, twist, 0), "chest": (c, twist, 0), "neck": (n, 0, 0), "head": (h, 0, 0)}


def pose(rot=(0, 0, 0), at=None, ground=True, attach=None, *parts):
    b = {}
    for p in parts:
        b.update(p)
    return {"rot": rot, "at": at, "ground": ground, "attach": attach, "b": b}


FACE_AUD, FACE_R, FACE_L, FACE_BACK = 0, 90, -90, 180   # audience is -Y

# --- standing vocabulary (both dancers)
def stand(face=FACE_AUD, at=None, a=None, lean=0, sp=None, lg=None):
    return pose((lean, 0, face), at, True, None, a or arms(0, 8), sp or spine(), lg or legs())

def groove(face, at, phase):
    """Bouncy step-touch: phase 0/1 alternates sides, elbows pump."""
    if phase == 0:
        return pose((0, 0, face), at, True, None, arms(45, 15, 95, -10, 15, 40),
                    spine(5, 0, 0, 10, twist=10), legs(10, 12, 25, 0, 4, 8, feet=-20))
    return pose((0, 0, face), at, True, None, arms(-10, 15, 40, 45, 15, 95),
                spine(5, 0, 0, -10, twist=-10), legs(0, 4, 8, 10, 12, 25, feet=-20))

def clap(face, at):
    return pose((0, 0, face), at, True, None, arms(165, 0, 15), spine(-8, -5, -10), legs(0, 5, 5))

def v_arms(face, at, lean=0):
    return pose((lean, 0, face), at, True, None, arms(0, 145), spine(-5, -5, -15), legs(0, 6))

def hands_joined(face, at, lean=0, reach=75):
    return pose((lean, 0, face), at, True, None, arms(reach, 10, 0), spine(-lean * 0.3), legs(5, 4, 8))

def turn_arm_up(face, at):
    return pose((0, 0, face), at, True, None, arms(170, 15, 20, 20, 25, 0), spine(-5), legs(0, 0, 0, 15, 0, 25, feet=20))

def crouch(face, at):
    return pose((10, 0, face), at, True, None, arms(40, 10, 30), spine(25, 10), legs(95, 10, 120))

def sit_floor(face, at):
    return pose((0, 0, face), at, True, None, arms(-35, 15, 0), spine(-10, 0, 0), legs(90, 5, 10))

def back_to_back_sit(face, at, wave=0):
    return pose((-12, 0, face), at, True, None, arms(30 + wave, 60 - wave, 20), spine(5, 0, -5), legs(65, 22, 120))

# --- base vocabulary
def b_lunge(face, at, arm_up=False):
    a = arms(170, 15, 10) if arm_up else arms(10, 35, 90)
    return pose((0, 0, face), at, True, None, a, spine(5), legs(85, 8, 85, -35, 5, 20))

def b_horse(face, at, hold=True):
    a = arms(55, 15, 50) if hold else arms(20, 40, 40)
    return pose((5, 0, face), at, True, None, a, spine(10, 0, -10), legs(70, 40, 75))

def b_squat(face, at):
    return pose((15, 0, face), at, True, None, arms(70, 15, 60), spine(15, 0, -15), legs(100, 30, 115))

def b_shoulder_hold(face, at, walk=0):
    lg = legs(25, 3, 25, -10, 3, 5) if walk == 1 else legs(-10, 3, 5, 25, 3, 25) if walk == 2 else legs(0, 6)
    return pose((0, 0, face), at, True, None, arms(55, 15, 85), spine(0), lg)

def b_press(face, at, bend=0):
    # bend 0 = arms locked overhead, 1 = arms at chest (loading)
    a = arms(175, 8, 5) if bend == 0 else arms(90, 10, 120)
    return pose((0, 0, face), at, True, None, a, spine(-5, -5, -15), legs(10 * bend, 15, 20 * bend))

def b_dip(face, at):
    return pose((0, 0, face), at, True, None, arms(70, 50, 10, 75, 25, 40), spine(10, 0, 10), legs(70, 10, 70, -30, 5, 15))

LB_AT = (-0.2, 0.0)   # base pelvis when lying, head points +X

def b_lie(knees=True, arms_up=False, legs_up=0):
    # supine, head towards +X
    a = arms(90, 15, 0) if arms_up else arms(10, 25, 0)
    if legs_up == 0:
        lg = legs(45, 8, 90) if knees else legs(0, 5, 0)
    elif legs_up == 1:            # loaded: knees to chest, feet flexed, ready to take flyer
        lg = legs(110, 10, 95, feet=0)
    else:                         # straight L
        lg = legs(90, 9, 0)
    return pose((-90, 0, -90), LB_AT, True, None, a, spine(0, 0, -15), lg)

def b_lbase(arms_mode="shoulders", leg_tilt=0):
    a = {"shoulders": arms(80, 18, 0), "shins": arms(110, 18, 0), "hands": arms(72, 12, 0),
         "free": arms(10, 50, 0)}[arms_mode]
    return pose((-90, 0, -90), LB_AT, True, None, a, spine(0, 0, -15), legs(90 + leg_tilt, 9, 0))

def b_sit_up(face, at):
    return pose((0, 0, face), at, True, None, arms(40, 20, 20), spine(25, 10, -10), legs(90, 8, 40))

# --- flyer vocabulary (attach points refer to the base)
BASE_FEET = ([("shin.L", "tail"), ("shin.R", "tail")])
MY_PELVIS = [("hips", "head")]

def f_bird(arms_mode="wings"):
    a = {"wings": arms(0, 90, 0), "superman": arms(180, 0, 0), "down": arms(95, 8, 0)}[arms_mode]
    return pose((90, 0, 90), None, False, (MY_PELVIS, BASE_FEET, (0, 0, 0.16)),
                a, spine(-8, -12, -25), legs(0, 2, 0, feet=-40))

def f_plank():
    # hands reach down to base hands, body straight
    return pose((90, 0, 90), None, False, (MY_PELVIS, BASE_FEET, (0.0, 0, 0.16)),
                arms(85, 10, 0), spine(0, 0, -20), legs(0, 0, 0, feet=-40))

def f_throne(v=False):
    a = arms(0, 145) if v else arms(30, 40, 60)
    return pose((0, 0, 90), None, False, (MY_PELVIS, BASE_FEET, (0.03, 0, 0.13)),
                a, spine(-5, -5, -10), legs(95, 12, 95, feet=-30))

def f_backbird(arms_mode="over"):
    a = arms(175, 10, 0) if arms_mode == "over" else arms(0, 90, 0)
    return pose((-90, 0, 90), None, False, (MY_PELVIS, BASE_FEET, (0.05, 0, 0.17)),
                a, spine(-18, -20, -25), legs(-8, 2, 0, 15, 2, 70, feet=-40))

def f_leaf():
    return pose((90, 0, 90), None, False, (MY_PELVIS, BASE_FEET, (-0.04, 0, 0.12)),
                arms(110, 5, 10), spine(55, 35, 10), legs(70, 3, 5, feet=-30))

def f_lean_on_feet(at):
    # standing at base's feet, leaning onto them before take-off
    return pose((35, 0, 90), at, True, None, arms(0, 70, 0), spine(0), legs(-5, 3, 0, feet=10))

def f_shoulder_sit(v=False, wave=0):
    a = arms(0, 145) if v else arms(40 + wave, 70 - wave, 30)
    return pose((0, 0, 0), None, False, (MY_PELVIS, [("neck", "head")], (0, 0.05, 0.15)),
                a, spine(0), legs(80, 28, 85, feet=-20))

def f_thigh_stand(mode="out"):
    a = {"out": arms(15, 85, 0), "v": arms(0, 150), "flag": arms(0, 95, 0, 0, 30, 0)}[mode]
    lean = 18 if mode != "flag" else 10
    lg = legs(0, 4, 0) if mode != "flag" else legs(0, 4, 0, -5, 40, 0)
    return pose((lean, 0, 0), None, False,
                ([("foot.L", "head"), ("foot.R", "head")], [("thigh.L", "mid"), ("thigh.R", "mid")], (0, 0.02, 0.1)),
                a, spine(-5, -5, -20), lg)

def f_press(arch=True):
    return pose((90, 0, 90), None, False, (MY_PELVIS, [("hand.L", "tail"), ("hand.R", "tail")], (0, 0, 0.12)),
                arms(0, 95, 0) if arch else arms(180, 0, 0), spine(-12, -15, -25) if arch else spine(0, 0, -15),
                legs(-10, 3, 0, 5, 3, 60, feet=-40))

def f_on_press_load():
    # flyer standing in front of base, base hands on her waist, she jumps
    return pose((0, 0, 0), None, False, (MY_PELVIS, [("hand.L", "tail"), ("hand.R", "tail")], (0, -0.08, 0.0)),
                arms(0, 40, 20), spine(0), legs(30, 5, 50, feet=-30))

def f_dip():
    return pose((-55, 0, -90), None, False, ([("chest", "head")], [("forearm.R", "tail")], (0, 0, 0.1)),
                arms(0, 90, 0, 150, 20, 10), spine(-15, -20, -30), legs(70, 3, 10, 0, 3, 0, feet=-30))


# ---------------------------------------------------------------- physics helpers
SEG_MASS = {"head": 0.081, "neck": 0.0, "hips": 0.142, "spine": 0.139, "chest": 0.216, "upper_arm": 0.028,
            "forearm": 0.016, "hand": 0.006, "thigh": 0.100, "shin": 0.0465, "foot": 0.0145}
BODY_KG = {"Base": 75.0, "Flyer": 50.0}


def com(ob):
    """Whole-body centre of mass (Dempster segment fractions at segment midpoints)."""
    acc, m = Vector(), 0.0
    for pb in ob.pose.bones:
        w = SEG_MASS[pb.name.split(".")[0]]
        acc += (ob.matrix_world @ ((pb.head + pb.tail) / 2)) * w
        m += w
    return acc / m


def feet_centre(ob):
    pts = [ob.matrix_world @ ob.pose.bones[b].tail for b in ("foot.L", "foot.R")] + \
          [ob.matrix_world @ ob.pose.bones[b].head for b in ("foot.L", "foot.R")]
    return sum(pts, Vector()) / len(pts)


def base_standing(ob):
    return all((ob.matrix_world @ ob.pose.bones[b].head).z < 0.12 for b in ("foot.L", "foot.R"))


# ---------------------------------------------------------------- keyframing
def _point(ob, spec):
    pts = spec if isinstance(spec, list) else [spec]
    acc = Vector()
    for bname, where in pts:
        pb = ob.pose.bones[bname]
        h, t = pb.head, pb.tail
        p = h if where == "head" else t if where == "tail" else (h + t) / 2
        acc += ob.matrix_world @ p
    return acc / len(pts)


BONE_R = {"hips": 0.15, "spine": 0.12, "chest": 0.14, "neck": 0.05, "head": 0.11, "upper_arm": 0.05,
          "forearm": 0.04, "hand": 0.03, "thigh": 0.08, "shin": 0.05, "foot": 0.03}


def _lowest(ob):
    sc = ob.get("scale", 1.0)
    z = 1e9
    for pb in ob.pose.bones:
        r = BONE_R[pb.name.split(".")[0]] * sc
        for p in (pb.head, pb.tail):
            z = min(z, (ob.matrix_world @ p).z - r)
    return z


def apply_pose(ob, p, partner=None):
    ob.rotation_euler = Euler([radians(v) for v in p["rot"]], "XYZ")
    for pb in ob.pose.bones:
        pb.rotation_euler = Euler([radians(v) for v in p["b"].get(pb.name, (0, 0, 0))], "XYZ")
    if p["at"] is not None:
        ob.location.x, ob.location.y = p["at"][0], p["at"][1]
        if len(p["at"]) > 2:
            ob.location.z = p["at"][2]
    bpy.context.view_layer.update()
    if p["attach"] and partner is not None:
        mine, theirs, off = p["attach"]
        target = _point(partner, theirs) + Vector(off)
        if mine == "COM":
            # balance: flyer's centre of mass straight above the support, hip resting on it
            c = com(ob)
            pel = ob.matrix_world @ ob.pose.bones["hips"].head
            ob.location.x += target.x - c.x
            ob.location.y += target.y - c.y
            ob.location.z += target.z - pel.z
        else:
            ob.location += target - _point(ob, mine)
    elif p["ground"]:
        bpy.context.view_layer.update()
        ob.location.z -= _lowest(ob)
    bpy.context.view_layer.update()
    if p.get("reach") and partner is not None:
        _reach(ob, p["reach"][0], _point(partner, p["reach"][1]))


def _reach(ob, side, target):
    """Aim a straight arm at target (coarse-to-fine search over shoulder angles)."""
    ua = ob.pose.bones["upper_arm." + side]
    ob.pose.bones["forearm." + side].rotation_euler = Euler((0, 0, 0))
    tip = ob.pose.bones["hand." + side]
    sgn = 1 if side == "L" else -1
    best = None
    centre, span = (90.0, 90.0), 90.0
    for _ in range(4):
        for i in range(-4, 5):
            for j in range(-4, 5):
                fw, out = centre[0] + i * span / 4, centre[1] + j * span / 4
                ua.rotation_euler = Euler((radians(fw), 0, radians(sgn * out)))
                bpy.context.view_layer.update()
                d = ((ob.matrix_world @ tip.tail) - target).length
                if best is None or d < best[0]:
                    best = (d, fw, out)
        centre, span = (best[1], best[2]), span / 3
    ua.rotation_euler = Euler((radians(best[1]), 0, radians(sgn * best[2])))
    bpy.context.view_layer.update()
    ob["reach_gap"] = best[0]


def balance_pair(base, flyer, fpose, iters=3):
    """Lean the base (pivoting at the feet) until base+flyer centre of mass is over the feet,
    then re-seat the flyer on the contact point."""
    from mathutils import Matrix
    mb, mf = BODY_KG["Base"], BODY_KG["Flyer"]
    for _ in range(iters):
        c = (com(base) * mb + com(flyer) * mf) / (mb + mf)
        f = feet_centre(base)
        e = Vector((c.x - f.x, c.y - f.y, 0))
        h = c.z - f.z
        if e.length < 0.005 or h <= 0.1:
            break
        ang = math.atan2(e.length, h)
        axis = Vector((0, 0, 1)).cross(e).normalized()
        R = Matrix.Translation(f) @ Matrix.Rotation(-ang, 4, axis) @ Matrix.Translation(-f)
        mw = R @ base.matrix_world
        base.rotation_euler = mw.to_euler("XYZ", base.rotation_euler)
        base.location = mw.translation
        bpy.context.view_layer.update()
        apply_pose(flyer, fpose, base)


def key(ob, frame):
    ob.keyframe_insert("location", frame=frame)
    ob.keyframe_insert("rotation_euler", frame=frame)
    for pb in ob.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=frame)


class Routine:
    def __init__(self, base, flyer):
        self.base, self.flyer = base, flyer
        self.keys = []      # (beat, base_pose, flyer_pose)
        self.markers = []   # (beat, name)
        self.sections = []  # (start_beat, eights, name, notes)
        self.cursor = 0

    def section(self, name, eights, notes):
        self.sections.append((self.cursor, eights, name, notes))
        self.markers.append((self.cursor, name))
        start = self.cursor
        self.cursor += eights * 8
        return start

    def at(self, beat, b, f, label=None):
        self.keys.append((beat, b, f))
        if label:
            self.markers.append((beat, label))

    def bake(self):
        for ob in (self.base, self.flyer):
            ob.animation_data_clear()
        prev_z = {}
        # flyer frames: base must be posed first so attachments read the right base pose
        for beat, b, f in sorted(self.keys, key=lambda k: k[0]):
            fr = frame_of(beat)
            # take the shortest way round on every axis, so no accidental full-turn spins
            for who, p in (("b", b), ("f", f)):
                rot = list(p["rot"])
                if who in prev_z:
                    prev = prev_z[who]
                    best = None
                    # (x, y, z) and (x+180, 180-y, z+180) are the same orientation; use whichever is closer
                    for cand in (rot, [rot[0] + 180, 180 - rot[1], rot[2] + 180]):
                        c = [v + 360 * round((prev[i] - v) / 360) for i, v in enumerate(cand)]
                        d = sum(abs(c[i] - prev[i]) for i in range(3))
                        if best is None or d < best[0]:
                            best = (d, c)
                    rot = best[1]
                p["rot"] = tuple(rot)
                prev_z[who] = rot
            apply_pose(self.base, b)
            apply_pose(self.flyer, f, self.base)
            if f["attach"] and base_standing(self.base):
                balance_pair(self.base, self.flyer, f)
            key(self.base, fr)
            key(self.flyer, fr)
        self.settle()
        sc = bpy.context.scene
        sc.timeline_markers.clear()
        for beat, name in self.markers:
            sc.timeline_markers.new(name, frame=frame_of(beat))


    def settle(self, step=3):
        """Between keys: keep grounded dancers on the floor and attached flyers on their contact point."""
        sc = bpy.context.scene
        ks = sorted(self.keys, key=lambda k: k[0])
        for (b0, bp0, fp0), (b1, bp1, fp1) in zip(ks, ks[1:]):
            f0, f1 = frame_of(b0), frame_of(b1)
            same_attach = fp0["attach"] and fp1["attach"] and fp0["attach"][:2] == fp1["attach"][:2]
            f_grounded = (not fp0["attach"]) and (not fp1["attach"]) and fp0["ground"] and fp1["ground"]
            for fr in range(f0 + step, f1 - 1, step):
                sc.frame_set(fr)
                low = _lowest(self.base)
                if abs(low) > 0.005:
                    self.base.location.z -= low
                    self.base.keyframe_insert("location", frame=fr)
                    bpy.context.view_layer.update()
                if same_attach:
                    t = (fr - f0) / max(f1 - f0, 1)
                    mine, theirs, _ = fp0["attach"]
                    off = Vector(fp0["attach"][2]).lerp(Vector(fp1["attach"][2]), t)
                    tgt = _point(self.base, theirs) + off
                    if mine == "COM":
                        c = com(self.flyer)
                        pel = self.flyer.matrix_world @ self.flyer.pose.bones["hips"].head
                        self.flyer.location += Vector((tgt.x - c.x, tgt.y - c.y, tgt.z - pel.z))
                    else:
                        self.flyer.location += tgt - _point(self.flyer, mine)
                    self.flyer.keyframe_insert("location", frame=fr)
                elif f_grounded:
                    low = _lowest(self.flyer)
                    if abs(low) > 0.005:
                        self.flyer.location.z -= low
                        self.flyer.keyframe_insert("location", frame=fr)


# ---------------------------------------------------------------- the routine
def _ph1(R, s):
    # INTRO (2x8) - back to back, slow reveal
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    bb = 0.21
    R.at(s + 0, stand(Lt, (-bb, 0), sp=spine(5, 5, 35)), stand(Rt, (bb, 0), sp=spine(5, 5, 35)))
    R.at(s + 3, stand(Lt, (-bb, 0)), stand(Rt, (bb, 0)), "Heads up")
    R.at(s + 6, stand(Lt, (-bb, 0), a=arms(0, 90)), stand(Rt, (bb, 0), a=arms(0, 90)), "Arms sweep")
    R.at(s + 10, v_arms(Lt, (-bb, 0)), v_arms(Rt, (bb, 0)))
    R.at(s + 12, v_arms(Lt, (-bb, 0)), v_arms(Rt, (bb, 0)))
    R.at(s + 14, stand(A, (-0.7, -0.2)), stand(A, (0.7, -0.2)), "Step out, face front")
    R.at(s + 15.5, stand(A, (-0.8, -0.3)), stand(A, (0.8, -0.3)))

def _ph2(R, s):
    # GROOVE (2x8) - mirrored step-touch, claps
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    _groove(R, s, 2, -0.8, 0.8)

def _ph3(R, s):
    # VERSE 1 (4x8)
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, hands_joined(Rt, (-0.45, -0.2)), hands_joined(Lt, (0.45, -0.2)), "Take hands")
    R.at(s + 3, hands_joined(Rt, (-0.45, -0.2)), hands_joined(Lt, (0.45, -0.2)))
    R.at(s + 4, turn_arm_up(Rt, (-0.4, -0.2)), stand(Lt, (0.4, -0.2), a=arms(160, 15)), "Underarm turn")
    R.at(s + 5, turn_arm_up(Rt, (-0.4, -0.2)), turn_arm_up(Lt + 120, (0.4, -0.2)))
    R.at(s + 6, turn_arm_up(Rt, (-0.4, -0.2)), turn_arm_up(Lt + 240, (0.4, -0.2)))
    R.at(s + 7, hands_joined(Rt, (-0.45, -0.2)), hands_joined(Lt + 360, (0.45, -0.2)))
    R.at(s + 8, hands_joined(Rt, (-0.42, -0.2)), hands_joined(Lt + 360, (0.42, -0.2)))
    R.at(s + 10, hands_joined(Rt, (-0.5, -0.2), lean=-18), hands_joined(Lt + 360, (0.5, -0.2), lean=-22), "Counterbalance")
    R.at(s + 14, hands_joined(Rt, (-0.5, -0.2), lean=-18), hands_joined(Lt + 360, (0.5, -0.2), lean=-22))
    R.at(s + 16, b_horse(A, (0, 0), hold=False), stand(A, (0, 0.55), a=arms(30, 20, 30)), "Base horse stance")
    R.at(s + 18, b_horse(A, (0, 0)), pose((10, 0, 0), (0, 0.35), True, None, arms(40, 20, 30), spine(10), legs(60, 5, 80)), "Flyer climbs")
    R.at(s + 20, b_horse(A, (0, 0)), f_thigh_stand("out"), "THIGH STAND")
    R.at(s + 24, b_horse(A, (0, 0)), f_thigh_stand("out"))
    R.at(s + 26, b_horse(A, (0, 0)), f_thigh_stand("v"))
    R.at(s + 28, b_horse(A, (0, 0)), f_thigh_stand("v"))
    R.at(s + 29, b_squat(A, (0, 0)), pose((0, 0, 0), (0, -0.55), True, None, arms(150, 10, 20), spine(0), legs(30, 5, 60)), "Dismount forward")
    R.at(s + 30, stand(A, (-0.35, 0.1)), stand(A, (0.35, -0.6), a=arms(0, 60)))
    R.at(s + 31.5, stand(A, (-0.35, 0.1), a=arms(0, 60)), v_arms(A, (0.35, -0.6)))

def _ph4(R, s):
    # PRE-CHORUS 1 (2x8) - base goes to floor (L-base), flyer walks to the base's feet
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    _to_lbase(R, s, flyer_from=(0.35, -0.6))

def _ph5(R, s):
    # CHORUS 1 (4x8) - L-base flow
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_lbase("shoulders"), f_bird("wings"), "FRONT BIRD")
    R.at(s + 3, b_lbase("free"), f_bird("wings"))
    R.at(s + 4, b_lbase("free"), f_bird("superman"), "Superman arms")
    R.at(s + 7, b_lbase("shoulders"), f_bird("wings"))
    R.at(s + 9, b_lbase("shoulders", leg_tilt=-5), f_throne(False), "THRONE")
    R.at(s + 12, b_lbase("shins", leg_tilt=-5), f_throne(True))
    R.at(s + 15, b_lbase("shins", leg_tilt=-5), f_throne(True))
    R.at(s + 17, b_lbase("shoulders"), f_bird("wings"), "Back to bird")
    R.at(s + 19, b_lbase("free"), f_bird("wings"))
    R.at(s + 20, b_lbase("free", leg_tilt=8), f_leaf(), "FOLDED LEAF")
    R.at(s + 23, b_lbase("free", leg_tilt=8), f_leaf())
    R.at(s + 25, b_lbase("shoulders", leg_tilt=-5), f_bird("down"))
    R.at(s + 26, b_lbase("free", leg_tilt=-8), f_backbird("wings"), "BACK BIRD (flip)")
    R.at(s + 28, b_lbase("free", leg_tilt=-8), f_backbird("over"))
    R.at(s + 30, b_lie(knees=True, legs_up=1), pose((20, 0, -90), (-1.05, 0), True, None, arms(40, 30, 20), spine(20), legs(40, 5, 70)), "Dismount over feet")
    R.at(s + 31.5, b_lie(knees=True), stand(A, (-1.2, -0.2), a=arms(0, 60)))

def _ph6(R, s):
    # POST-CHORUS 1 (2x8) - base gets up, both groove
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_lie(knees=True), groove(A, (-1.2, -0.3), 0))
    R.at(s + 2, b_sit_up(A, (-0.2, 0.0)), groove(A, (-1.0, -0.3), 1), "Base rolls up")
    R.at(s + 4, crouch(A, (0.2, 0.0)), groove(A, (-0.9, -0.3), 0))
    R.at(s + 6, stand(A, (0.6, -0.2)), stand(A, (-0.8, -0.3)))
    _groove(R, s + 8, 1, -0.8, 0.8)

def _ph7(R, s):
    # VERSE 2 (4x8) - shoulder sit and walk
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, stand(A, (0, 0)), stand(A, (-0.7, 0.4)), "Flyer behind base")
    R.at(s + 3, stand(A, (0, 0)), stand(A, (0, 0.5), a=arms(40, 20)))
    R.at(s + 4, b_squat(A, (0, 0)), stand(A, (0, 0.45), a=arms(60, 20, 30)), "Base squats")
    R.at(s + 6, b_squat(A, (0, 0)), f_shoulder_sit(), "SHOULDER SIT")
    R.at(s + 8, b_shoulder_hold(A, (0, 0)), f_shoulder_sit(), "Base stands")
    R.at(s + 10, b_shoulder_hold(A, (0, 0)), f_shoulder_sit(v=True))
    # walk a circle (radius 0.6) over 12 beats
    for i in range(1, 7):
        ang = i * pi / 3
        x, y = 0.6 * sin(ang), -0.6 + 0.6 * cos(ang) + 0.0
        face = -i * 60
        R.at(s + 10 + i * 2, b_shoulder_hold(face, (x, y + 0.6 - 0.6), walk=1 + i % 2),
             f_shoulder_sit(wave=30 if i % 2 else -10), "Walk the circle" if i == 1 else None)
    R.at(s + 24, b_shoulder_hold(A, (0, 0)), f_shoulder_sit(v=True))
    R.at(s + 26, b_squat(A, (0, 0)), f_shoulder_sit())
    R.at(s + 27.5, b_squat(A, (0, 0)), pose((15, 0, 0), (0, -0.55), True, None, arms(90, 30, 10), spine(10), legs(40, 5, 60)), "Slide off front")
    R.at(s + 29, stand(A, (-0.4, 0.1)), stand(A, (0.4, -0.3)))
    R.at(s + 30, groove(A, (-0.6, 0.1), 0), groove(A, (0.6, -0.1), 1))
    R.at(s + 31.5, clap(A, (-0.6, 0.1)), clap(A, (0.6, -0.1)))

def _ph8(R, s):
    # PRE-CHORUS 2 (2x8) - dip, then base to floor
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, stand(Rt, (-0.35, 0)), stand(Lt, (0.35, 0)))
    R.at(s + 2, b_dip(Rt, (-0.35, 0)), f_dip(), "DIP")
    R.at(s + 5, b_dip(Rt, (-0.35, 0)), f_dip())
    R.at(s + 7, stand(Rt, (-0.3, 0)), stand(Lt, (0.3, 0)))
    _to_lbase(R, s + 8, flyer_from=(0.3, 0), short=True)

def _ph9(R, s):
    # CHORUS 2 (4x8) - L-base: bird, plank, throne, leaf, back bird
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_lbase("shoulders"), f_bird("wings"), "FRONT BIRD")
    R.at(s + 4, b_lbase("hands"), f_plank(), "FRONT PLANK")
    R.at(s + 7, b_lbase("hands"), f_plank())
    R.at(s + 9, b_lbase("shins", leg_tilt=-5), f_throne(False), "THRONE")
    R.at(s + 11, b_lbase("shins", leg_tilt=-5), f_throne(True))
    R.at(s + 14, b_lbase("shins", leg_tilt=-5), f_throne(True))
    R.at(s + 16, b_lbase("shoulders"), f_bird("wings"))
    R.at(s + 18, b_lbase("free", leg_tilt=8), f_leaf(), "FOLDED LEAF")
    R.at(s + 21, b_lbase("free", leg_tilt=8), f_leaf())
    R.at(s + 23, b_lbase("shoulders", leg_tilt=-5), f_bird("down"))
    R.at(s + 24, b_lbase("free", leg_tilt=-8), f_backbird("wings"), "BACK BIRD")
    R.at(s + 28, b_lbase("free", leg_tilt=-8), f_backbird("over"))
    R.at(s + 30, b_lie(knees=True, legs_up=1), pose((20, 0, -90), (-1.05, 0), True, None, arms(40, 30, 20), spine(20), legs(40, 5, 70)), "Dismount")
    R.at(s + 31.5, b_lie(knees=True), stand(A, (-1.2, -0.2), a=arms(0, 60)))

def _ph10(R, s):
    # POST-CHORUS 2 (2x8)
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_lie(knees=True), groove(A, (-1.2, -0.3), 0))
    R.at(s + 2, b_sit_up(A, (-0.2, 0.0)), groove(A, (-1.0, -0.3), 1))
    R.at(s + 4, crouch(A, (0.2, 0.0)), groove(A, (-0.9, -0.3), 0))
    R.at(s + 6, stand(A, (0.6, -0.2)), stand(A, (-0.8, -0.3)))
    _groove(R, s + 8, 1, -0.8, 0.8)

def _ph11(R, s):
    # BREAKDOWN (4x8) - slow, floor, back to back
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, stand(Lt, (-0.22, 0)), stand(Rt, (0.22, 0)))
    R.at(s + 4, back_to_back_sit(Lt, (-0.3, 0)), back_to_back_sit(Rt, (0.3, 0)), "Back-to-back sit")
    R.at(s + 8, back_to_back_sit(Lt, (-0.3, 0), wave=60), back_to_back_sit(Rt, (0.3, 0), wave=0), "Arm waves")
    R.at(s + 10, back_to_back_sit(Lt, (-0.3, 0), wave=0), back_to_back_sit(Rt, (0.3, 0), wave=60))
    R.at(s + 12, back_to_back_sit(Lt, (-0.3, 0), wave=60), back_to_back_sit(Rt, (0.3, 0), wave=0))
    R.at(s + 14, back_to_back_sit(Lt, (-0.3, 0), wave=0), back_to_back_sit(Rt, (0.3, 0), wave=60))
    R.at(s + 18, stand(Lt, (-0.22, 0)), stand(Rt, (0.22, 0)), "Rise together")
    R.at(s + 20, stand(Rt, (-0.45, 0)), stand(Lt, (0.45, 0)))
    R.at(s + 22, hands_joined(Rt, (-0.5, 0), lean=-20), hands_joined(Lt, (0.5, 0), lean=-24), "Counterbalance")
    R.at(s + 26, hands_joined(Rt, (-0.5, 0), lean=-20), hands_joined(Lt, (0.5, 0), lean=-24))
    R.at(s + 28, b_horse(A, (0, 0), hold=False), stand(A, (0, 0.55)))
    R.at(s + 30, b_horse(A, (0, 0)), pose((10, 0, 0), (0, 0.35), True, None, arms(40, 20, 30), spine(10), legs(60, 5, 80)))

def _ph12(R, s):
    # BUILD (2x8) - thigh stand into press-lift prep
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_horse(A, (0, 0)), f_thigh_stand("out"), "THIGH STAND")
    R.at(s + 4, b_horse(A, (0, 0)), f_thigh_stand("flag"), "Flag")
    R.at(s + 7, b_horse(A, (0, 0)), f_thigh_stand("flag"))
    R.at(s + 8, b_squat(A, (0, 0)), pose((0, 0, 0), (0, -0.45), True, None, arms(0, 60), spine(0), legs(30, 5, 60)))
    R.at(s + 10, b_press(A, (0, 0.1), bend=1), stand(A, (0, -0.3), a=arms(0, 40)), "Load press")
    R.at(s + 13, b_press(A, (0, 0.1), bend=1), f_on_press_load())
    R.at(s + 15, b_press(A, (0, 0.1), bend=1), f_on_press_load())

def _ph13(R, s):
    # FINAL CHORUS A (4x8) - press lift and turn, dip
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_press(A, (0, 0.1), bend=0), f_press(True), "PRESS LIFT")
    R.at(s + 4, b_press(A, (0, 0.1), bend=0), f_press(True))
    for i, face in enumerate((-90, -180, -270, -360)):
        R.at(s + 6 + i * 2, b_press(face, (0, 0.1), bend=0), f_press(i % 2 == 0), "Turn" if i == 0 else None)
    R.at(s + 16, b_press(-360, (0, 0.1), bend=0), f_press(False))
    R.at(s + 18, b_press(-360, (0, 0.1), bend=1), f_on_press_load(), "Lower")
    R.at(s + 20, stand(-270, (-0.35, 0.1)), stand(-450, (0.35, 0.0)))
    R.at(s + 22, b_dip(-270, (-0.35, 0)), f_dip(), "DIP")
    R.at(s + 26, b_dip(-270, (-0.35, 0)), f_dip())
    R.at(s + 28, stand(-270, (-0.3, 0)), stand(-450, (0.3, 0)))
    R.at(s + 30, stand(-360, (-0.4, -0.2)), stand(-360, (0.4, -0.2), a=arms(0, 60)))

def _ph14(R, s):
    # FINAL CHORUS B (4x8) - fast L-base flow
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    # fold rotation counters back to 0 so the L-base keys don't spin
    R.at(s + 0, sit_floor(0, (-0.3, 0)), stand(0, (0.3, -0.3)))
    R.at(s + 1.5, b_lie(knees=True), stand(-90, (-0.75, -0.4)))
    R.at(s + 3, b_lie(legs_up=1, arms_up=True), f_lean_on_feet((-0.75, 0)))
    R.at(s + 4, b_lbase("shoulders"), f_bird("wings"), "FRONT BIRD")
    R.at(s + 7, b_lbase("free"), f_bird("superman"))
    R.at(s + 9, b_lbase("shins", leg_tilt=-5), f_throne(True), "THRONE")
    R.at(s + 13, b_lbase("shins", leg_tilt=-5), f_throne(True))
    R.at(s + 15, b_lbase("hands"), f_plank(), "PLANK")
    R.at(s + 18, b_lbase("hands"), f_plank())
    R.at(s + 20, b_lbase("free", leg_tilt=8), f_leaf(), "FOLDED LEAF")
    R.at(s + 22, b_lbase("free", leg_tilt=8), f_leaf())
    R.at(s + 23, b_lbase("shoulders", leg_tilt=-5), f_bird("down"))
    R.at(s + 24, b_lbase("free", leg_tilt=-8), f_backbird("wings"), "BACK BIRD")
    R.at(s + 28, b_lbase("free", leg_tilt=-8), f_backbird("over"))
    R.at(s + 30, b_lie(knees=True, legs_up=1), pose((20, 0, -90), (-1.05, 0), True, None, arms(40, 30, 20), spine(20), legs(40, 5, 70)), "Dismount")
    R.at(s + 31.5, b_lie(knees=True), stand(A, (-1.2, -0.2), a=arms(0, 60)))

def _ph15(R, s):
    # POST-CHORUS 3 (4x8)
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, b_lie(knees=True), groove(A, (-1.2, -0.3), 0))
    R.at(s + 2, b_sit_up(A, (-0.2, 0.0)), groove(A, (-1.0, -0.3), 1))
    R.at(s + 4, crouch(A, (0.2, 0.0)), groove(A, (-0.9, -0.3), 0))
    R.at(s + 6, stand(A, (0.6, -0.2)), stand(A, (-0.8, -0.3)))
    _groove(R, s + 8, 3, -0.8, 0.8, travel=-0.15)

def _ph16(R, s):
    # OUTRO (5x8) - thigh stand, shoulder sit finale
    A, Bk, Rt, Lt = FACE_AUD, FACE_BACK, FACE_R, FACE_L
    bb = 0.21
    R.at(s + 0, stand(A, (-0.4, -0.4)), stand(A, (0.4, -0.4)))
    R.at(s + 2, b_horse(A, (0, 0), hold=False), stand(A, (0, 0.55)))
    R.at(s + 4, b_horse(A, (0, 0)), pose((10, 0, 0), (0, 0.35), True, None, arms(40, 20, 30), spine(10), legs(60, 5, 80)))
    R.at(s + 6, b_horse(A, (0, 0)), f_thigh_stand("out"), "THIGH STAND")
    R.at(s + 10, b_horse(A, (0, 0)), f_thigh_stand("v"))
    R.at(s + 14, b_horse(A, (0, 0)), f_thigh_stand("flag"))
    R.at(s + 16, b_squat(A, (0, 0)), pose((0, 0, 0), (0, -0.5), True, None, arms(0, 60), spine(0), legs(30, 5, 60)))
    R.at(s + 18, stand(A, (0, 0)), stand(A, (-0.6, 0.4)))
    R.at(s + 20, stand(A, (0, 0)), stand(A, (0, 0.5), a=arms(40, 20)))
    R.at(s + 21, b_squat(A, (0, 0)), stand(A, (0, 0.45), a=arms(60, 20, 30)))
    R.at(s + 23, b_squat(A, (0, 0)), f_shoulder_sit(), "SHOULDER SIT")
    R.at(s + 25, b_shoulder_hold(A, (0, 0)), f_shoulder_sit())
    R.at(s + 28, b_shoulder_hold(A, (0, 0)), f_shoulder_sit(v=True), "FINAL POSE")
    R.at(s + 40, b_shoulder_hold(A, (0, 0)), f_shoulder_sit(v=True))



# ---------------------------------------------------------------- Chris's tricks
def b_wide(face=0, at=(0, 0.3), hold="hips"):
    a = {"hips": arms(172, 12, 15), "brace": arms(20, 25, 20), "star": arms(0, 176, 0, 0, 100, 0), "star_assist": arms(0, 176, 0, 150, 30, 40),
         "free": arms(0, 120, 0)}[hold]
    return pose((0, 0, face), at, True, None, a, spine(0, 0, -10), legs(8, 22, 12))

SHOULDERS = [("upper_arm.L", "head"), ("upper_arm.R", "head")]
MY_HANDS = [("hand.L", "tail"), ("hand.R", "tail")]

def f_baby_handstand():
    # handstand on the base's shoulders, flyer's front towards the base's back
    return pose((180, 0, 180), None, False, (MY_HANDS, SHOULDERS, (0, -0.04, 0.04)),
                arms(180, 6, 0), spine(-5, 0, -20), legs(0, 3, 0, feet=-40))

def f_handstand_jump():
    # jumped from the front: hands on the shoulders, hips rising, legs piked
    return pose((125, 0, 180), None, False, (MY_HANDS, SHOULDERS, (0, -0.04, 0.04)),
                arms(170, 6, 0), spine(15, 0, -25), legs(70, 3, 20, feet=-40))

def f_jump_prep():
    # facing the base, hands on the base's shoulders, knees bent to jump
    return pose((15, 0, 180), (0, -0.12), True, None,
                arms(120, 6, 0), spine(10, 0, 0), legs(45, 3, 70, feet=0))

def f_side_star(hand_on_shoulder=True, settle=0):
    """High side star: base's left arm locked straight overhead under the flyer's hip. Flyer is
    side-on to the audience with their centre of mass directly over the base's hand (balanced),
    legs in a star. With a hand on, the flyer's left hand reaches for the base's left shoulder;
    'no hands' lifts it off into a full star."""
    p = pose((0, -95 + settle, 0), None, False, ("COM", [("hand.L", "tail")], (0, 0, 0.11)),
             arms(0, 110, 0, 0, 100, 0), spine(0, 0, -10), legs(0, 30, 0, feet=-40))
    if hand_on_shoulder:
        p["reach"] = ("L", [("upper_arm.L", "head")])
    return p

def f_cartwheel(step):
    """Cartwheel out of the side star, travelling to stage right (-X) in front of the base."""
    rot_y = {1: -170, 2: -220, 3: -280, 4: -360}[step]
    x = {1: 0.25, 2: -0.05, 3: -0.45, 4: -0.8}[step]
    lg = legs(0, 45, 0) if step in (1, 2, 3) else legs(0, 6, 0)
    a = arms(0, 170, 0) if step < 4 else arms(0, 150)
    return pose((0, rot_y, 0), (x, -0.35), True, None, a, spine(0), lg)


def _trick1(R, s):
    """Baby handstand -> drop to high side star -> no hands -> cartwheel out. Starts 4 counts early."""
    A = FACE_AUD
    R.at(s - 5, b_wide(A, (0, 0.3), "free"), stand(FACE_BACK, (0, -0.3), a=arms(60, 10)), "Set up: flyer faces base")
    R.at(s - 3, b_wide(A, (0, 0.3), "brace"), f_jump_prep(), "Hands on shoulders")
    R.at(s - 1.5, b_wide(A, (0, 0.3), "brace"), f_handstand_jump(), "Jump from the front")
    R.at(s + 0, b_wide(A, (0, 0.3), "hips"), f_baby_handstand(), "BABY HANDSTAND")
    R.at(s + 6, b_wide(A, (0, 0.3), "hips"), f_baby_handstand())
    R.at(s + 8, b_wide(A, (0, 0.3), "star_assist"), f_side_star(True, settle=-30), "Drop to HIGH SIDE STAR")
    R.at(s + 10, b_wide(A, (0, 0.3), "star_assist"), f_side_star(True))
    R.at(s + 14, b_wide(A, (0, 0.3), "star"), f_side_star(True))
    R.at(s + 16, b_wide(A, (0, 0.3), "star"), f_side_star(False), "NO HANDS (flyer lets go of the shoulder)")
    R.at(s + 22, b_wide(A, (0, 0.3), "star"), f_side_star(False))
    R.at(s + 23, b_wide(A, (0, 0.3), "star_assist"), f_side_star(True))
    R.at(s + 24, b_wide(A, (0, 0.45), "free"), f_cartwheel(1), "CARTWHEEL OUT")
    R.at(s + 25, b_wide(A, (0, 0.45), "free"), f_cartwheel(2))
    R.at(s + 26, stand(A, (0.1, 0.4), a=arms(0, 60)), f_cartwheel(3))
    R.at(s + 27, stand(A, (0.3, 0.1), a=arms(0, 90)), f_cartwheel(4))
    R.at(s + 28, v_arms(A, (0.6, -0.2)), v_arms(A, (-0.9, -0.2)))
    R.at(s + 31, v_arms(A, (0.6, -0.2)), v_arms(A, (-0.9, -0.2)))


def use(R, fn, at, frm=0, to=999):
    """Place phrase `fn` so its beat `frm` lands on routine beat `at`; keep beats in [frm, to)."""
    tmp = Routine(R.base, R.flyer)
    fn(tmp, at - frm)
    for beat, b, f in tmp.keys:
        if frm <= beat - (at - frm) < to:
            R.keys.append((beat, b, f))
    for beat, name in tmp.markers:
        if frm <= beat - (at - frm) < to:
            R.markers.append((beat, name))


def section(R, name, first_eight, eights, notes):
    s = (first_eight - 1) * 8
    R.sections.append((s, eights, name, notes))
    R.markers.append((s, name))
    R.cursor = max(R.cursor, s + eights * 8)
    return s


def choreograph(R):
    """Section map measured from the track: bass enters 0:07.5, first build 0:37,
    bass-less breakdown 0:52-1:07, DROP 1 at 1:07, verse 2 at 1:37, build 2:06,
    breakdown 2:21-2:36, DROP 2 at 2:36, outro 3:06."""
    s = section(R, "Intro", 1, 2, "Quiet opening. Back to back centre, heads down, slow arm sweep, turn to the audience.")
    use(R, _ph1, s)
    s = section(R, "Verse 1", 3, 8, "Bass comes in. Mirrored step-touch groove, then partnering: hand hold, underarm turn, counterbalance, thigh stand, groove.")
    use(R, _ph2, s)
    use(R, _ph3, s + 16)
    _groove(R, s + 48, 2, -0.8, 0.8)
    s = section(R, "Build 1", 11, 4, "Energy lifts. Flyer mounts from behind into shoulder sit, base walks a full circle, flyer slides off the front.")
    use(R, _ph7, s)
    s = section(R, "Breakdown 1", 15, 4, "Bass drops out. Back-to-back floor sit with arm waves, rise, counterbalance, then set up facing each other for the drop.")
    use(R, _ph11, s, 0, 28)
    s = section(R, "Drop 1", 19, 8, "Flyer kicks up into BABY HANDSTAND on the drop, drops to HIGH SIDE STAR, NO HANDS, CARTWHEEL OUT; then groove.")
    _trick1(R, s)
    _groove(R, s + 32, 4, 0.8, -0.8)
    s = section(R, "Verse 2", 27, 8, "Partnering again: underarm turn, counterbalance, thigh stand. Dip, groove, counterbalance.")
    use(R, _ph3, s)
    use(R, _ph8, s + 32, 0, 8)
    _groove(R, s + 40, 2, -0.8, 0.8)
    use(R, _ph11, s + 56, 22, 28)
    s = section(R, "Build 2", 35, 4, "Horse stance, thigh stand to V and side flag, dismount, base loads the press lift.")
    use(R, _ph16, s, 2, 18)
    use(R, _ph12, s + 16, 8, 16)
    R.at(s + 28, b_press(FACE_AUD, (0, 0.1), bend=1), f_on_press_load())
    s = section(R, "Breakdown 2", 39, 4, "Bass drops out. PRESS LIFT overhead, base turns a full circle, lowers into a dip. Base drops to the floor on the last counts.")
    use(R, _ph13, s, 0, 28)
    s = section(R, "Drop 2", 43, 8, "Flyer hits FRONT BIRD on the drop. Fast flow: superman, throne, plank, folded leaf, back bird, dismount, roll up and groove, then flyer mounts the shoulder sit.")
    use(R, _ph14, s - 4)
    use(R, _ph15, s + 28, 0, 26)
    use(R, _ph16, s + 54, 18, 28)   # mount so FINAL POSE lands on the outro
    s = section(R, "Outro", 51, 2, "FINAL POSE: shoulder sit, flyer arms V, held to the end.")
    use(R, _ph16, s, 28, 41)


def _groove(R, s, eights, bx, fx, travel=0.0):
    for i in range(eights * 4):
        beat = s + i * 2
        y = -0.3 + travel * (i / 4)
        side = 0.2 if i % 2 == 0 else -0.2
        if i % 4 == 3:
            R.at(beat, clap(FACE_AUD, (bx, y)), clap(FACE_AUD, (fx, y)), None)
        else:
            R.at(beat, groove(FACE_AUD, (bx + side, y), i % 2), groove(FACE_AUD, (fx - side, y), i % 2))


def _to_lbase(R, s, flyer_from, short=False):
    A = FACE_AUD
    if not short:
        R.at(s + 0, stand(A, (-0.35, 0.1)), stand(A, flyer_from))
        R.at(s + 2, sit_floor(FACE_R, (-0.45, 0)), stand(A, (flyer_from[0], flyer_from[1])), "Base to floor")
        R.at(s + 4, b_lie(knees=True), stand(-45, (0.0, -0.7)))
        R.at(s + 6, b_lie(knees=True), stand(-90, (-0.75, -0.6)), "Flyer to the feet")
        R.at(s + 8, b_lie(knees=True, arms_up=True), stand(-90, (-0.75, 0)))
        R.at(s + 12, b_lie(legs_up=1, arms_up=True), f_lean_on_feet((-0.75, 0)), "Feet on hips")
        R.at(s + 15, b_lie(legs_up=1, arms_up=True), f_lean_on_feet((-0.75, 0)))
    else:
        R.at(s + 0, sit_floor(FACE_R, (-0.45, 0)), stand(-90, (0.3, -0.4)), "Base to floor")
        R.at(s + 2, b_lie(knees=True), stand(-90, (-0.2, -0.6)))
        R.at(s + 4, b_lie(knees=True, arms_up=True), stand(-90, (-0.75, 0)))
        R.at(s + 6, b_lie(legs_up=1, arms_up=True), f_lean_on_feet((-0.75, 0)), "Feet on hips")
        R.at(s + 7, b_lie(legs_up=1, arms_up=True), f_lean_on_feet((-0.75, 0)))


# ---------------------------------------------------------------- scene
def setup_scene():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    col = sc.collection
    base = rig.make_skinned_dancer("Base", 1.0, dict(
        skin=(0.80, 0.58, 0.45, 1), top=(0.06, 0.14, 0.40, 1), bottom=(0.05, 0.05, 0.06, 1),
        hair=(0.10, 0.06, 0.04, 1), top_bones={"spine", "chest"}, bottom_bones={"hips", "thigh", "shin"}), col)
    flyer = rig.make_skinned_dancer("Flyer", 0.9, dict(
        skin=(0.85, 0.63, 0.50, 1), top=(0.70, 0.05, 0.22, 1), bottom=(0.70, 0.05, 0.22, 1),
        hair=(0.30, 0.12, 0.05, 1), bun=True, top_bones={"spine", "chest", "hips"}, bottom_bones=set()), col)

    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    fm = rig._mat("Floor", (0.09, 0.075, 0.065, 1))
    floor.data.materials.append(fm)
    # mark the front of the stage
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -2.0, 0.005))
    edge = bpy.context.active_object
    edge.name = "Stage_front"
    edge.scale = (4, 0.02, 0.005)
    edge.data.materials.append(rig._mat("Stage_front", (0.9, 0.8, 0.2, 1)))

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    col.objects.link(cam)
    cam.location = (0.0, -6.2, 1.6)
    cam.rotation_euler = Euler((radians(88), 0, 0), "XYZ")
    cam_data.lens = 42
    sc.camera = cam

    for name, loc, energy, col_ in (("Key", (3, -4, 5), 600, (1.0, 0.9, 0.8)), ("Fill", (-4, -3, 3), 180, (0.8, 0.85, 1.0)),
                                    ("Rim", (-1, 4, 4.5), 700, (0.7, 0.75, 1.0))):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.color = col_
        ld.size = 3
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        d = Vector((0, 0, 1)) - Vector(loc)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.color = (0.05, 0.05, 0.06)

    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = 1 + int(TRACK_SECONDS * FPS)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    r = sc.render
    r.use_stamp = True
    for attr in dir(r):
        if attr.startswith("use_stamp_") and attr not in ("use_stamp_note", "use_stamp_labels"):
            try:
                setattr(r, attr, attr in ("use_stamp_marker", "use_stamp_time", "use_stamp_frame"))
            except (AttributeError, TypeError):
                pass
    r.stamp_font_size = 20
    # music
    se = sc.sequence_editor_create()
    strips = se.strips if hasattr(se, "strips") else se.sequences
    for st in list(strips):
        strips.remove(st)
    snd = strips.new_sound("Salt (Syn Cole Remix)", AUDIO, channel=1, frame_start=1)
    sc.sync_mode = "AUDIO_SYNC"
    return base, flyer


def build():
    base, flyer = setup_scene()
    R = Routine(base, flyer)
    choreograph(R)
    R.bake()
    bpy.context.scene.frame_set(1)
    return R
