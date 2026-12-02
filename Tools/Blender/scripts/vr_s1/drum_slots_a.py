# Bubble Wash Kingdom - drum section A (door -> first seam) deep violet slotted left wall (lead brief 2026-12-02, owner priority 1).
# Adds to drum v3 (VR_DrumV3_Shell, unchanged): (a) VRDA_Backing = a deep violet panel 6.8 cm inside the drum wall over section A
#   (s 15.83-19.55, theta 104-205 deg = upper-left + left wall), so the lilac / magenta drum v3 field A + violet wall there reads deep violet
#   (it also covers the 3 sparse drum v3 louvre rows of section A on that arc); it steps back to the wall around the yellow star;
#   (b) dense dark elongated slot dashes standing on the panel, mouths facing the incoming camera (like the drum v3 louvres, which stay
#   readable at grazing angles): 5 vertical columns on the near-left wall below the yellow star + a 3-line band across the top
#   (upper-left above the star), sized / spaced to the approved frame (measured dash 13-16 px x 5 px, 4.5-5 deg pitch, columns 15.95 /
#   16.65 / 17.2 -> here pitch 0.43 m). VRDA_SlotMouths (VRM_DV2_Slot), VRDA_SlotRims (raised violet rim, VRM_DV2_WallViolet).
# Run (headless, heavy lock): bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/drum_slots_a.py drum_slots_a
# env DSA_TAG (preview names, default final), DSA_EXPORT=0 (no FBX / patch), DSA_VIEW2=0 (no 3/4 view), DSA_BEFORE=0 (no before render).
import bpy, bmesh, math, json, os, time
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
FBX_DIR = ART + "/DrumSlotsA"
CAP = ROOT + "/Captures/vr_s1/drum_slots_a"
LAYOUT = ROOT + "/Captures/step1_1130/layout/v5/layout.json"
TAG = os.environ.get("DSA_TAG", "final")
EXPORT = os.environ.get("DSA_EXPORT", "1") == "1"
VIEW2 = os.environ.get("DSA_VIEW2", "1") == "1"
BEFORE = os.environ.get("DSA_BEFORE", "1") == "1"
os.makedirs(CAP + "/work", exist_ok=True)
FIT3 = json.load(open(ROOT + "/Captures/vr_s1/drum_v3/fit_final.json", encoding="utf-8"))


def B(u):
    return Vector((-u[0], -u[2], u[1]))


def U_v(b):
    return Vector((-b[0], b[2], -b[1]))


# ================================================================== locked compare camera (Unity world) - identical to drum v2 / v3
CAM_C = Vector((2.2306, 1.0332, 7.8895))
CAM_L = Vector((-2.0254, 1.0332, 16.9385))
FWD = (CAM_L - CAM_C).normalized()
RIGHT = Vector((FWD.z, 0.0, -FWD.x)).normalized()
UPV = Vector((0.0, 1.0, 0.0))
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
FPX = 1536 * FX


def proj(P):
    d = Vector(P) - CAM_C
    zc = d.dot(FWD)
    return (0.5 + FX * d.dot(RIGHT) / zc, CY - FY * d.dot(UPV) / zc, zc)


# ================================================================== gameplay track = Unity spline (AutoSmooth knots) - identical to v2 / v3
class Track:
    def __init__(self, path, extend_to=140.0, sub=48):
        pts = [Vector((p["x"], p["y"], p["z"])) for p in json.load(open(path, encoding="utf-8"))["track"]["centerline"]]
        L = sum((pts[i] - pts[i - 1]).length for i in range(1, len(pts)))
        d = (pts[-1] - pts[-2]).normalized()
        while L < extend_to:
            pts.append(pts[-1] + d * 4.0)
            L += 4.0
        n = len(pts)
        tan = []
        for i in range(n):
            prev = pts[i - 1] if i > 0 else pts[i]
            nxt = pts[i + 1] if i < n - 1 else pts[i]
            tan.append(self.auto_tangent(prev, pts[i], nxt))
        self.P, self.S = [pts[0].copy()], [0.0]
        for i in range(n - 1):
            p0, p3 = pts[i], pts[i + 1]
            p1, p2 = p0 + tan[i], p3 - tan[i + 1]
            for k in range(1, sub + 1):
                t = k / sub
                q = p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3
                self.S.append(self.S[-1] + (q - self.P[-1]).length)
                self.P.append(q)
        self.length = self.S[-1]

    @staticmethod
    def auto_tangent(prev, cur, nxt, tension=1.0 / 3.0):
        d1, d2 = (cur - prev).length, (nxt - cur).length
        if d1 < 1e-6:
            return (nxt - cur) * 0.1
        if d2 < 1e-6:
            return (cur - prev) * 0.1
        a = tension
        d1a, d2a, d12, d22 = d1 ** a, d2 ** a, d1 ** (2 * a), d2 ** (2 * a)
        return (nxt * d12 - prev * d22 + cur * (d22 - d12)) / (3.0 * d1a * (d1a + d2a))

    def _idx(self, s):
        lo, hi = 0, len(self.S) - 1
        s = max(0.0, min(self.length, s))
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.S[m] <= s:
                lo = m
            else:
                hi = m
        return lo, s

    def point(self, s):
        i, s = self._idx(s)
        t = (s - self.S[i]) / max(1e-9, self.S[i + 1] - self.S[i])
        return self.P[i].lerp(self.P[i + 1], t)

    def frame(self, s):
        p = self.point(s)
        a, b = self.point(s - 0.25), self.point(s + 0.25)
        t = b - a
        t.y = 0.0
        t.normalize()
        return p, t, Vector((t.z, 0.0, -t.x)).normalized()


TR = Track(LAYOUT)
HAX = 1.0
R_D = 2.10
_AX = {}


def axis(s):
    key = round(s, 5)
    v = _AX.get(key)
    if v is None:
        p, t, r = TR.frame(s)
        v = (p + UPV * HAX, t, r)
        _AX[key] = v
    return (v[0].copy(), v[1].copy(), v[2].copy())


def wpt(s, th, d=0.0):
    """Unity point at radius R_D + d around the drum axis at track distance s, angle th (rad; 0 = right wall, 90 deg = ceiling)."""
    A, t, r = axis(s)
    return A + (r * math.cos(th) + UPV * math.sin(th)) * (R_D + d)


AXP = [p + UPV * HAX for p in TR.P]
KDA = KDTree(len(AXP))
for _i, _p in enumerate(AXP):
    KDA.insert(_p, _i)
KDA.balance()


def axis_coords(P):
    _, idx, _ = KDA.find(P)
    s = TR.S[idx]
    for _ in range(5):
        A, t, r = TR.frame(s)
        A = A + UPV * HAX
        s += (P - A).dot(t)
    A, t, r = TR.frame(s)
    A = A + UPV * HAX
    d = P - A
    d = d - t * d.dot(t)
    return s, d.length, math.degrees(math.atan2(d.dot(UPV), d.dot(r))) % 360.0


# ================================================================== preview materials (Unity names; door v3 preview values + the new backing)
PV = {
    "VRM_Gold": ((1.0, 0.74, 0.27), 0.65, 0.3, (1.0, 0.62, 0.18), 0.85),
    "VRM_DR3_GoldDeep": ((0.95, 0.5, 0.16), 0.7, 0.28, (0.92, 0.36, 0.08), 0.75),
    "VRM_Bulb": ((1.0, 0.9, 0.7), 0.0, 0.3, (1.0, 0.86, 0.62), 9.0),
    "VRM_DR3_RibViolet": ((0.12, 0.04, 0.2), 0.2, 0.35, (0.58, 0.2, 0.9), 1.0),
    "VRM_DR3_RibBlueViolet": ((0.08, 0.05, 0.2), 0.2, 0.35, (0.42, 0.26, 0.92), 1.0),
    "VRM_DR3_RibCobalt": ((0.05, 0.06, 0.2), 0.2, 0.35, (0.24, 0.3, 0.9), 1.0),
    "VRM_DR3_ThroatWall": ((0.06, 0.02, 0.1), 0.2, 0.45, (0.36, 0.06, 0.5), 0.85),
    "VRM_DR3_RibGlow": ((1.0, 0.3, 0.82), 0.0, 0.3, (1.0, 0.3, 0.82), 3.0),
    "VRM_DV2_Slot": ((0.05, 0.02, 0.14), 0.0, 0.6, (0.18, 0.06, 0.47), 1.0),
    "VRM_DV2_Casing": ((0.72, 0.5, 0.84), 0.0, 0.35, (0.5, 0.3, 0.65), 0.35),
    "VRM_DV2_BulbAmber": ((1.0, 0.62, 0.22), 0.0, 0.3, (1.0, 0.6, 0.2), 7.0),
    "VRM_DV2_Gasket": ((0.72, 0.52, 0.92), 0.0, 0.25, (0.55, 0.35, 0.8), 0.5),
    "VRM_DV2_Step": ((0.32, 0.1, 0.58), 0.2, 0.35, (0.3, 0.08, 0.6), 0.9),
    "VRM_DV2_WallViolet": ((0.11, 0.05, 0.15), 0.2, 0.45, (0.561, 0.244, 0.749), 0.95),
    "VRM_DV2_WallPurple": ((0.06, 0.06, 0.15), 0.2, 0.45, (0.317, 0.298, 0.762), 0.95),
    "VRM_DV2_WallIndigo": ((0.05, 0.06, 0.16), 0.2, 0.45, (0.231, 0.317, 0.781), 0.95),
    "VRM_DV2_WallCobalt": ((0.03, 0.07, 0.16), 0.2, 0.45, (0.169, 0.351, 0.805), 0.95),
    "VRM_DV3_WallBlueViolet": ((0.08, 0.06, 0.16), 0.2, 0.45, (0.408, 0.314, 0.784), 0.95),
    "VRM_DV3_FieldPink": ((0.17, 0.05, 0.18), 0.2, 0.45, (0.85, 0.24, 0.88), 1.0),
    "VRM_DV3_FieldBlue": ((0.07, 0.09, 0.19), 0.2, 0.45, (0.35, 0.46, 0.94), 1.0),
    "VRM_DV2_Flange": ((0.25, 0.06, 0.45), 0.2, 0.35, (0.762, 0.317, 0.696), 0.8),
    "VRM_DV2_SeamNeon": ((1.0, 0.25, 0.75), 0.0, 0.3, (1.0, 0.25, 0.75), 2.5),
    "VRM_DV2_SlotGlowPink": ((1.0, 0.35, 0.85), 0.0, 0.4, (1.0, 0.35, 0.85), 2.2),
    "VRM_DV2_SlotGlowBlue": ((0.3, 0.55, 1.0), 0.0, 0.4, (0.3, 0.55, 1.0), 2.2),
    "VRM_NeonStarY": ((1.0, 0.8, 0.15), 0.0, 0.3, (1.0, 0.76, 0.08), 12.0),
    "VRM_NeonStarC": ((0.15, 0.75, 1.0), 0.0, 0.3, (0.05, 0.7, 1.0), 12.0),
    "VRM_DV2_StarOrange": ((1.0, 0.6, 0.1), 0.0, 0.3, (1.0, 0.55, 0.06), 12.0),
    "VRM_DV2_FarGlow": ((1.0, 0.9, 0.98), 0.0, 0.3, (1.0, 0.9, 0.98), 5.0),
    "VRM_DV2_FarHalo": ((0.95, 0.75, 1.0), 0.0, 0.3, (0.95, 0.72, 1.0), 2.0),
    "VRM_DV2_FarSpill": ((0.5, 0.55, 1.0), 0.0, 0.3, (0.45, 0.52, 1.0), 1.1),
    "VRM_DV2_EndCap": ((0.25, 0.2, 0.6), 0.0, 0.5, (0.36, 0.3, 0.85), 1.6),
    # NEW deep violet backing (approved section A wall: lower-left median (142, 57, 210) hue 274, upper-left (141, 49, 186) hue 279)
    "VRM_DA_Backing": ((0.06, 0.02, 0.13), 0.0, 0.45, (0.43, 0.10, 0.70), 1.1),
}


def s2l(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def make_materials():
    for name, (base, met, rough, em, es) in PV.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
        bsdf.inputs["Base Color"].default_value = (*s2l(base), 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Emission Color"].default_value = (*s2l(em), 1.0)
        bsdf.inputs["Emission Strength"].default_value = es
        m.diffuse_color = (*base, 1.0)


class MB:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def v(self, pu):
        return self.bm.verts.new(B(pu))

    def face(self, verts, m, uvs=None, expect=None, smooth=True):
        f = self.bm.faces.new(verts)
        f.material_index = self.mi(m)
        f.smooth = smooth
        if uvs is not None:
            for l, uv in zip(f.loops, uvs):
                l[self.uv].uv = uv
        if expect is not None:
            f.normal_update()
            if f.normal.dot(B(expect)) < 0:
                f.normal_flip()
        return f

    def finish(self):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(bpy.data.materials[mn])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ================================================================== scene reset + context imports (read-only, never exported)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
make_materials()


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.type == "MESH":
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
            for slot in o.material_slots:
                if slot.material:
                    base = slot.material.name.split(".")[0]
                    if base in PV:
                        slot.material = bpy.data.materials[base]
    return objs


ctx = []
for p in ("DrumV3/VR_DrumV3_Shell.fbx", "DoorV3/VR_DoorV3.fbx", "DoorV3/VR_DoorV3_StarFix.fbx", "DrumV2/VR_DrumV2_Door.fbx",
          "DrumV2/VR_DrumV2_RightMachine.fbx"):
    ctx += import_fbx(ART + "/" + p)
IMP = {o.name: o for o in ctx}
HIDE = ["VRD2_DoorRim", "VRD2_DoorBulbs", "VRD2_DoorLip", "VRD3_Throat", "VRD3_Stars"]   # = what Unity it107 hides (vr2_config)
for o in ctx:
    if o.type != "MESH" or any(o.name.split(".")[0] == h for h in HIDE):
        o.hide_render = True
print("CHECK context imported:", sorted(o.name for o in ctx if o.type == "MESH" and not o.hide_render))

# ================================================================== yellow star (VRDR3_StarsYC) footprint: image disc + 3D recess set
S0 = 15.81                                  # drum v3 shell start ring (door v3 throat joins here)
SEAM1 = FIT3["seams"][0]                    # 19.733 first seam flange (24 cm wide, 4.8 cm proud)
stars = IMP.get("VRDR3_StarsYC")
ys_pts = []
if stars is not None:
    for v in stars.data.vertices:
        P = U_v(v.co)
        s_, r_, th_ = axis_coords(P)
        if s_ < SEAM1 - 0.1:
            ys_pts.append((P, s_, r_, th_))
if not ys_pts:                               # fallback: drum v3 notes (yellow star centroid projects to (0.6804, 0.2764))
    print("CHECK WARNING: VRDR3_StarsYC not found - using the noted yellow star centroid")
    ys_pts = [(Vector((0.319, 1.794, 18.081)), 17.0, 1.9, 157.0)]
img_all = [proj(p[0]) for p in ys_pts]
# image footprint of the YELLOW star only (VRDR3_StarsYC also holds the cyan star; r1 merged both -> 72.7 px radius)
img = [q for q in img_all if math.hypot((q[0] - 0.6804) * 1536, (q[1] - 0.2764) * 864) < 60.0] or img_all
YS_U = sum(q[0] for q in img) / max(1, len(img))
YS_V = sum(q[1] for q in img) / max(1, len(img))
YS_RPX = max(math.hypot((q[0] - YS_U) * 1536, (q[1] - YS_V) * 864) for q in img) if img else 0.0
deep = [p for p in ys_pts if p[2] > 2.02]
KDS = KDTree(max(1, len(deep)))
for i, p in enumerate(deep):
    KDS.insert(p[0], i)
KDS.balance()
print("CHECK yellow star verts %d, image centre (%.4f, %.4f) radius %.1f px, s %.2f-%.2f, theta %.0f-%.0f, r %.3f-%.3f, verts r>2.02: %d"
      % (len(ys_pts), YS_U, YS_V, YS_RPX, min(p[1] for p in ys_pts), max(p[1] for p in ys_pts), min(p[3] for p in ys_pts),
         max(p[3] for p in ys_pts), min(p[2] for p in ys_pts), max(p[2] for p in ys_pts), len(deep)))

# ================================================================== (a) deep violet backing panel
D_IN = -0.068        # panel 6.8 cm inside the wall (r 2.032): in front of the drum v3 louvre hoods (tips >= r 2.038 in section A)
D_BACK = -0.004      # at its edges / around the star the panel returns to 4 mm in front of the wall
PS0, PS1 = S0 + 0.02, SEAM1 - 0.12 - 0.06       # 15.83 .. 19.553 (stops in front of the seam flange)
PT0, PT1 = 104.0, 205.0                          # deg: upper-left (below the ceiling) .. left wall above the foam / waterway
RAMP_S, RAMP_T = 0.06, 3.0


def sstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def panel_f(s_, thd):
    f = sstep(min((s_ - PS0) / RAMP_S, (PS1 - s_) / RAMP_S)) * sstep(min((thd - PT0) / RAMP_T, (PT1 - thd) / RAMP_T))
    if deep and f > 0:
        dist = KDS.find(wpt(s_, math.radians(thd), D_IN))[2]
        f *= sstep((dist - 0.07) / 0.10)
    return f


def panel_d(s_, thd):
    return D_BACK + (D_IN - D_BACK) * panel_f(s_, thd)


def seq(a, b, step, ramp, rstep):
    xs = [a + rstep * k for k in range(int(round(ramp / rstep)) + 1)]
    n = max(1, int(math.ceil((b - a - 2 * ramp) / step)))
    xs += [a + ramp + (b - a - 2 * ramp) * k / n for k in range(1, n)]
    xs += [b - ramp + rstep * k for k in range(int(round(ramp / rstep)) + 1)]
    return sorted(set(round(x, 5) for x in xs))


S_ROWS = seq(PS0, PS1, 0.05, RAMP_S, 0.02)
T_COLS = seq(PT0, PT1, 1.0, RAMP_T, 1.0)
mbP = MB("VRDA_Backing")
GV = [[mbP.v(wpt(s_, math.radians(t_), panel_d(s_, t_))) for t_ in T_COLS] for s_ in S_ROWS]
for i in range(len(S_ROWS) - 1):
    A_ = axis(0.5 * (S_ROWS[i] + S_ROWS[i + 1]))[0]
    for j in range(len(T_COLS) - 1):
        q = (GV[i][j], GV[i][j + 1], GV[i + 1][j + 1], GV[i + 1][j])
        c = wpt(0.5 * (S_ROWS[i] + S_ROWS[i + 1]), math.radians(0.5 * (T_COLS[j] + T_COLS[j + 1])), D_IN)
        uvs = [(T_COLS[jj] / 360.0 * 16.0, S_ROWS[ii] / 2.0) for ii, jj in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
        mbP.face(q, "VRM_DA_Backing", uvs, A_ - c, True)
print("CHECK panel rows %d x cols %d (s %.3f-%.3f, theta %.0f-%.0f deg, inset %.3f m)" % (len(S_ROWS), len(T_COLS), PS0, PS1, PT0, PT1, -D_IN))

# ================================================================== (b) slot dashes standing on the panel, mouths facing the incoming camera
R_P = R_D + D_IN                     # 2.032
SL_L = 0.14                          # dash length along theta (approved left-column dashes 13-16 px at 10.2-11.4 m)
SL_H = 0.050                         # mouth height off the panel (approved dash width ~5 px incl. the rim)
RIM = 0.009                          # raised violet rim around the mouth
HOOD = 0.16                          # hood length along s (back to the panel)
PITCH_T = math.degrees(0.18 / R_P)   # 5.08 deg along theta (approved 4.5-5 deg)
SL_P = 2.4                           # superellipse exponent of the mouth outline (rounded dash ends)
XS = (-1.0, -0.96, -0.85, -0.65, -0.35, 0.0, 0.35, 0.65, 0.85, 0.96, 1.0)
COLS_LOW = [15.95, 16.38, 16.81, 17.24, 17.67]       # 5 vertical columns on the near-left wall (approved 15.95 / 16.65 / 17.2)
LOW_T = (160.0, 199.0)
TOP_S = [15.95 + 0.43 * k for k in range(9)]           # band across the top (approved dashes at s 16.1-18.0, theta 127-141)
TOP_T = (124.0, 131.5, 139.0)
TOP_L = 0.15


def slot_ok(s_m, thc, L):
    half = math.degrees(0.5 * L / R_P)
    for x in (-1.0, 0.0, 1.0):
        th = thc + x * half
        if panel_f(s_m, th) < 0.999 or panel_f(s_m + HOOD, th) < 0.999:
            return "edge"
        u, v, _ = proj(wpt(s_m, math.radians(th), D_IN - SL_H))
        if math.hypot((u - YS_U) * 1536, (v - YS_V) * 864) < YS_RPX + 9.0:
            return "star"
    return "ok"


slots, skipped = [], {"edge": 0, "star": 0}
for ci, s_m in enumerate(COLS_LOW):
    th = LOW_T[1] - (0.5 * PITCH_T if ci % 2 else 0.0)
    while th >= LOW_T[0]:
        k = slot_ok(s_m, th, SL_L)
        if k == "ok":
            slots.append((s_m, th, SL_L, "col%d" % ci))
        else:
            skipped[k] += 1
        th -= PITCH_T
for k_, s_m in enumerate(TOP_S):
    for li, th in enumerate(TOP_T):
        sm = s_m + (0.215 if li == 1 else 0.0)
        k = slot_ok(sm, th, TOP_L)
        if k == "ok":
            slots.append((sm, th, TOP_L, "top%d" % li))
        else:
            skipped[k] += 1
print("CHECK slots %d (columns %d, top band %d), skipped %s" % (len(slots), sum(1 for x in slots if x[3].startswith("col")),
                                                               sum(1 for x in slots if x[3].startswith("top")), skipped))

mbM = MB("VRDA_SlotMouths")
mbR = MB("VRDA_SlotRims")


def arch(x, h):
    return h * (1.0 - abs(x) ** SL_P) ** (1.0 / SL_P) if abs(x) < 1.0 else 0.0


def slot(s_m, thc, L):
    A_, t_, r_ = axis(s_m)
    half = 0.5 * L / R_P
    thr = math.radians(thc)
    ths = [thr + x * half for x in XS]
    hs = [arch(x, SL_H) for x in XS]
    d0 = D_IN - 0.0015
    base = [mbM.v(wpt(s_m, th, d0)) for th in ths]
    near = [mbM.v(wpt(s_m, th, d0 - h)) for th, h in zip(ths, hs)]
    n = len(XS)
    for k in range(n - 1):                                     # dark mouth, faces the incoming camera (-t)
        if k == 0:
            mbM.face((base[0], base[1], near[1]), "VRM_DV2_Slot", None, -t_, False)
        elif k == n - 2:
            mbM.face((base[k], base[k + 1], near[k]), "VRM_DV2_Slot", None, -t_, False)
        else:
            mbM.face((base[k], base[k + 1], near[k + 1], near[k]), "VRM_DV2_Slot", None, -t_, False)
    # hood (backing material) from the mouth arch back to the panel - part of VRDA_Backing
    hn = [mbP.v(wpt(s_m, th, d0 - h)) for th, h in zip(ths, hs)]
    hf = [mbP.v(wpt(s_m + HOOD, th, d0)) for th in ths]
    Ac = axis(s_m + 0.5 * HOOD)[0]
    for k in range(n - 1):
        pc = (wpt(s_m, ths[k], d0 - hs[k]) + wpt(s_m + HOOD, ths[k + 1], d0)) * 0.5
        mbP.face((hn[k], hn[k + 1], hf[k + 1], hf[k]), "VRM_DA_Backing", None, Ac - pc, True)
    # raised violet rim: crescent band around the mouth, 4 mm in front of it (toward the camera)
    s_r = s_m - 0.004
    half_o = half + RIM / R_P
    ti = [wpt(s_r, th, d0 - h) for th, h in zip(ths, hs)]
    to = [wpt(s_r, thr + x * half_o, d0 - arch(x, SL_H + RIM)) for x in XS]
    vi = [mbR.v(p) for p in ti]
    vo = [mbR.v(p) for p in to]
    for k in range(n - 1):
        mbR.face((vi[k], vi[k + 1], vo[k + 1], vo[k]), "VRM_DV2_WallViolet", None, -t_, True)


for (s_m, th, L, tag) in slots:
    slot(s_m, th, L)
new_objs = [mbP.finish(), mbM.finish(), mbR.finish()]
print("CHECK new objects", [(o.name, tris(o)) for o in new_objs], "%.0f s" % (time.time() - T0))

# ================================================================== gameplay clearance (exact curved axis) + image placement report
rep = {"tag": TAG, "s0": S0, "seam1": SEAM1, "panel": {"s": [PS0, PS1], "theta_deg": [PT0, PT1], "inset_m": -D_IN, "rows": len(S_ROWS),
                                                         "cols": len(T_COLS)},
       "slots": {"count": len(slots), "skipped": skipped, "len_m": SL_L, "top_len_m": TOP_L, "mouth_h_m": SL_H, "rim_m": RIM,
                 "hood_m": HOOD, "pitch_theta_deg": round(PITCH_T, 3), "cols_low_s": COLS_LOW, "low_theta": LOW_T, "top_s": TOP_S,
                 "top_theta": TOP_T},
       "yellow_star": {"img_centre": [round(YS_U, 4), round(YS_V, 4)], "img_radius_px": round(YS_RPX, 1), "verts_r_gt_2.02": len(deep)}}
clr = {}
for o in new_objs:
    rmin, rmax = 9.0, 0.0
    for v in o.data.vertices:
        s_, r_, th_ = axis_coords(U_v(v.co))
        rmin, rmax = min(rmin, r_), max(rmax, r_)
    clr[o.name] = [round(rmin, 4), round(rmax, 4), tris(o)]
rep["clearance_r_min_max_tris"] = clr
print("CHECK clearance (min / max r from the exact keep-out axis, tris):", clr, "keep-out 1.6 m:",
      "OK" if min(c[0] for c in clr.values()) > 1.6 else "FAIL")
pj = [proj(wpt(s_m + 0.0, math.radians(th), D_IN - 0.5 * SL_H)) for (s_m, th, L, tg) in slots]
rep["slot_img_uv_range"] = [round(min(p[0] for p in pj), 4), round(max(p[0] for p in pj), 4), round(min(p[1] for p in pj), 4),
                            round(max(p[1] for p in pj), 4)] if pj else []
for cs in COLS_LOW:
    print("CHECK column s %.2f -> image u %.4f (v 0.40)" % (cs, proj(wpt(cs, math.radians(185.0), D_IN))[0]))

# ================================================================== preview: compare camera (before / after) + 3/4 view inside the drum
scene = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
try:
    scene.eevee.taa_render_samples = 16
except Exception:
    pass
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("DA_World")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wnt = world.node_tree
bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None) or wnt.nodes.new("ShaderNodeBackground")
wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None) or wnt.nodes.new("ShaderNodeOutputWorld")
wnt.links.new(bg.outputs[0], wout.inputs[0])
bg.inputs[0].default_value = (0.05, 0.025, 0.1, 1.0)
bg.inputs[1].default_value = 1.0


def add_light(name, pu, energy, color, radius=0.3):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    try:
        ld.use_shadow = False
    except Exception:
        pass
    lo = bpy.data.objects.new(name, ld)
    lo.location = B(pu)
    scene.collection.objects.link(lo)


PD = Vector((1.478, 1.1087, 15.6027))
ND = Vector((-0.2006, 0.0, 0.9797))
E1 = Vector((ND.z, 0.0, -ND.x))
cc = PD + E1 * 2.42 + ND * 0.3
cc.y = 0.0
add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.2 + RIGHT * 0.6, 260.0, (1.0, 0.85, 0.75), 1.5)
add_light("L_door", PD - ND * 1.2 + UPV * 0.5, 160.0, (1.0, 0.8, 0.6), 1.0)
add_light("L_mach", cc - E1 * 0.2 - ND * 2.5 + UPV * 2.0, 160.0, (1.0, 0.9, 0.95), 1.0)
for sk in FIT3["ring_s"]:
    A, t, r = axis(sk)
    add_light("L_ring_%.0f" % sk, A - t * 1.2, 90.0, (1.0, 0.7, 0.4), 0.5)
for sk in FIT3["seams"]:
    A, t, r = axis(sk)
    add_light("L_seam_%.0f" % sk, A - t * 0.6, 35.0, (0.75, 0.4, 1.0), 0.5)

camd = bpy.data.cameras.new("DA_Cam")
camd.sensor_fit = "HORIZONTAL"
camd.sensor_width = 36.0
camd.sensor_height = 20.25
camd.lens = 25.0
camd.shift_y = -0.13 * 20.25 / 36.0
camd.clip_start, camd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("DA_Cam", camd)
scene.collection.objects.link(cam)
cam.location = B(CAM_C)
cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 864, 100
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
P_chk = wpt(16.81, math.radians(185.0), D_IN)
wc = world_to_camera_view(scene, cam, B(P_chk))
rep["camera_verify"] = [round(wc.x, 4), round(1 - wc.y, 4), round(proj(P_chk)[0], 4), round(proj(P_chk)[1], 4)]
print("VERIFY camera (blender u, v | formula u, v):", rep["camera_verify"])
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
if BEFORE:
    for o in new_objs:
        o.hide_render = True
    scene.render.filepath = CAP + "/work/before_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    for o in new_objs:
        o.hide_render = False
scene.render.filepath = CAP + "/preview_%s.png" % TAG
tr0 = time.time()
bpy.ops.render.render(write_still=True)
print("PREVIEW", scene.render.filepath, "%.0f s" % (time.time() - tr0))
if VIEW2:
    cam2d = bpy.data.cameras.new("DA_Cam2")
    cam2d.lens = 18.0
    cam2d.clip_start, cam2d.clip_end = 0.05, 300.0
    cam2 = bpy.data.objects.new("DA_Cam2", cam2d)
    scene.collection.objects.link(cam2)
    Ae, te, re_ = axis(19.4)
    eye = Ae + re_ * 0.9 - UPV * 0.2
    look = wpt(16.9, math.radians(165.0))
    cam2.location = B(eye)
    cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam2
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = CAP + "/view34_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    scene.camera = cam
    rep["view34_camera"] = {"eye": [round(c, 3) for c in eye], "look": [round(c, 3) for c in look], "lens_mm": 18,
                            "note": "inside the drum at s 19.4 right of the axis, looking back-left at section A's left wall"}


# ================================================================== FBX export (drum v3 settings) + unity_patch.json
def export(objs, fname):
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = FBX_DIR + "/" + fname
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(objs), "tris", sum(tris(o) for o in objs))
    return path


if EXPORT:
    export(new_objs, "VR_DrumSlotsA.fbx")
    used = sorted({m.name for ob in new_objs for m in ob.data.materials})
    patch = {
        "assets": [{"name": "VR_DrumSlotsA", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumSlotsA/VR_DrumSlotsA.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": {
            "VRM_DA_Backing": {"shader": "Universal Render Pipeline/Lit",
                               "colors": {"_BaseColor": [0.06, 0.004, 0.18, 1], "_EmissionColor": [0.24, 0.0, 0.70, 1]},
                               "floats": {"_Smoothness": 0.3, "_Metallic": 0.0, "_EnvironmentReflections": 0.0, "_SpecularHighlights": 0.0},
                               "keywords": ["_EMISSION", "_ENVIRONMENTREFLECTIONS_OFF", "_SPECULARHIGHLIGHTS_OFF"]}},
        "materials_kept_from_unity": [m for m in used if m != "VRM_DA_Backing"],
        "hide_prefixes": [],
        "hide_exact": [],
        "notes": ("Drum section A deep violet slotted wall, ADDED on top of VR_DrumV3_Shell (nothing hidden: the panel sits 6.8 cm inside "
                  "the wall over s %.2f-%.2f, theta %.0f-%.0f deg and covers field A + the 3 sparse drum v3 louvre rows on that arc). "
                  "Objects VRDA_Backing (panel + slot hoods, NEW VRM_DA_Backing), VRDA_SlotMouths (VRM_DV2_Slot), VRDA_SlotRims "
                  "(VRM_DV2_WallViolet); Unity world metres, pos 0 / rot 0 / scale 1. VRM_DA_Backing values were estimated from the "
                  "it107 render response of VRM_DV2_WallViolet / VRM_DV3_FieldPink toward the approved section A medians "
                  "(142, 57, 210) / (141, 49, 186) - tune _EmissionColor if Unity reads too dark / light. Numbers: "
                  "Captures/vr_s1/drum_slots_a/NOTES.md." % (PS0, PS1, PT0, PT1))}
    with open(CAP + "/unity_patch.json", "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
    print("EXPORTED", CAP + "/unity_patch.json")
with open(CAP + "/work/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(rep, f, indent=1)
print("DONE drum_slots_a %s in %.0f s" % (TAG, time.time() - T0))
