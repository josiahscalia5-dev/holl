# VR_S1 owner item A03 (P0) - DRUM RINGS V4 (lead brief 2026-12-02): telescoping lit gold bulb rings inside the drum, replacing drum v3's
# VRD3_BulbRings / VRD3_RingLips / VRD3_RingBulbs (drum_v3.py and its FBX stay unchanged; Unity hides those three objects).
#  a. BAND: each ring is a ~3 m long gold funnel swept along the exact bent track axis (s_ring - 2.02 .. + 1.22): neon chamfer off the wall,
#     a camera-facing STEP (2.04 -> 1.937 m) that carries the bulbs, then a long gently sloped band (1.937 -> 1.975 m) back to the rear lip.
#     From the locked compare camera ring 1 reads ~92-114 px at the top (approved: magenta 92-94 / band 95-109 / magenta 110-114).
#  b. LIPS: magenta neon tubes on BOTH edges (outer in front of the step, inner at the band's rear edge), thick enough for 2-4 px at ring 1.
#  c. BULBS: fewer + bigger lens bulbs standing on the camera-facing step (18 per 360 deg at ring 1, 24 / 28 / 30 / 32 deeper) so they read
#     round from the incoming camera (a bulb lying on a band seen at a grazing angle reads as a 1-2 px sliver).
#  d. RIBS: thin glowing violet-pink concentric ribs (camera-facing bead, new VRM_R4_Rib) every ~2.8 m for s > 60 between rings / seams.
# Everything >= 1.915 m from the exact bending axis (checked per vertex); arcs end above the rails (-12 .. 192 deg) like drum v3.
# Ring stations = drum v3 fit_final.json ring_s (29.84 / 45.0 / 60.16 / 75.32 / 90.48), kept: see NOTES.md for the measurement.
# Coordinates are UNITY WORLD metres converted with B(); place the FBX at pos 0 / rot 0 / scale 1.
# Run (headless, heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/drum_rings_v4.py drum_rings_v4
#   env R4_TAG=<name> preview names (default final), R4_EXPORT=0 preview only, R4_VIEW2=0 no inside view.
import bpy, bmesh, math, json, os, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
FBX_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumRingsV4"
CAP = ROOT + "/Captures/vr_s1/drum_rings_v4"
LAYOUT = ROOT + "/Captures/step1_1130/layout/v5/layout.json"
EXPORT = os.environ.get("R4_EXPORT", "1") == "1"
TAG = os.environ.get("R4_TAG", "final")
VIEW2 = os.environ.get("R4_VIEW2", "1") == "1"
os.makedirs(CAP, exist_ok=True)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


# ================================================================== locked compare camera (Unity world) - identical to v2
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


def ray_dir(u, v):
    return (FWD + RIGHT * ((u - 0.5) / FX) + UPV * ((CY - v) / FY)).normalized()


def back(u, v, zc):
    return CAM_C + FWD * zc + RIGHT * ((u - 0.5) / FX * zc) + UPV * ((CY - v) / FY * zc)


def yaw(v, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return Vector((v.x * c + v.z * s, v.y, -v.x * s + v.z * c))


# ================================================================== gameplay track = Unity spline (AutoSmooth knots) - identical to v2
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
HAX = 1.0            # drum axis height above the centreline (= gameplay keep-out axis)
R_D = 2.10           # drum wall radius (unchanged: 0.5 m clear of the 1.6 m keep-out circle)
NT = 160             # cells around the drum
THETA = [2 * math.pi * j / NT for j in range(NT + 1)]
_AX = {}


def axis(s):
    key = round(s, 5)
    v = _AX.get(key)
    if v is None:
        p, t, r = TR.frame(s)
        v = (p + UPV * HAX, t, r)
        _AX[key] = v
    return (v[0].copy(), v[1].copy(), v[2].copy())


def s_of_zc(zc_target):
    s = 8.0
    while s < 130:
        if proj(axis(s)[0])[2] >= zc_target:
            return s
        s += 0.02
    return s


def wpt(s, th, d=0.0):
    """Unity point on the drum wall (radius R_D + d) at track distance s, angle th (0 = right wall, 90 deg = ceiling)."""
    A, t, r = axis(s)
    return A + (r * math.cos(th) + UPV * math.sin(th)) * (R_D + d)


# exact drum coordinates of a point (s along the axis, radial distance, angle) - used for clearances and placements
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




# ================================================================== preview materials (Unity names; = drum slots A preview values + VRM_R4_Rib)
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
    # NEW: thin glowing violet-pink concentric ribs deep in the drum (approved core: lilac-violet rings with pink glints)
    "VRM_R4_Rib": ((0.85, 0.5, 1.0), 0.0, 0.3, (0.85, 0.48, 1.0), 2.6),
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


# ================================================================== mesh builder (Unity-space input, per-face material + UV) - v2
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

    def grid(self, rows, m, closed_u=False, expect_fn=None, uv_scale=(1.0, 1.0), smooth=True):
        V = [[self.v(p) for p in row] for row in rows]
        nr, nc = len(V), len(V[0])
        cols = nc if closed_u else nc - 1
        for i in range(nr - 1):
            for j in range(cols):
                j2 = (j + 1) % nc
                q = (V[i][j], V[i][j2], V[i + 1][j2], V[i + 1][j])
                uvs = [(j / cols * uv_scale[0], i / max(1, nr - 1) * uv_scale[1]),
                       ((j + 1) / cols * uv_scale[0], i / max(1, nr - 1) * uv_scale[1]),
                       ((j + 1) / cols * uv_scale[0], (i + 1) / max(1, nr - 1) * uv_scale[1]),
                       (j / cols * uv_scale[0], (i + 1) / max(1, nr - 1) * uv_scale[1])]
                self.face(q, m, uvs, expect_fn(i, j) if expect_fn else None, smooth)
        return V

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



def basis_from_normal(n):
    n = n.normalized()
    ref = UPV if abs(n.y) < 0.9 else Vector((1, 0, 0))
    e1 = ref.cross(n).normalized()
    e2 = n.cross(e1).normalized()
    return e1, e2



def sphere(mb, c, r, m, scale=(1, 1, 1), basis=None, nu=16, nv=10):
    e1, e2, n = basis if basis else (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    rows = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rows.append([c + e1 * (r * scale[0] * math.sin(th) * math.cos(2 * math.pi * k / nu))
                     + e2 * (r * scale[1] * math.sin(th) * math.sin(2 * math.pi * k / nu))
                     + n * (r * scale[2] * math.cos(th)) for k in range(nu)])
    V = mb.grid(rows, m, closed_u=True, expect_fn=lambda i, j: (rows[i][j] - c))
    top, bot = mb.v(c + n * r * scale[2]), mb.v(c - n * r * scale[2])
    for k in range(nu):
        k2 = (k + 1) % nu
        mb.face((top, V[0][k], V[0][k2]), m, None, n, True)
        mb.face((bot, V[-1][k2], V[-1][k]), m, None, -n, True)



def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def U_v(bv):
    return Vector((-bv.x, bv.z, -bv.y))



# ================================================================== scene reset + read-only context imports (preview only, never exported)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
make_materials()
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"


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
for p in ("DrumV3/VR_DrumV3_Shell.fbx", "DrumSlotsA/VR_DrumSlotsA.fbx", "DoorV3/VR_DoorV3.fbx", "DoorV3/VR_DoorV3_StarFix.fbx",
          "DrumV2/VR_DrumV2_Door.fbx", "DrumV2/VR_DrumV2_RightMachine.fbx"):
    if os.path.exists(ART + "/" + p):
        ctx += import_fbx(ART + "/" + p)
# hidden = what Unity it108 hides (vr2_config) + the three drum v3 ring objects this asset replaces
HIDE = ["VRD2_DoorRim", "VRD2_DoorBulbs", "VRD2_DoorLip", "VRD3_Throat", "VRD3_Stars", "VRD3_BulbRings", "VRD3_RingLips", "VRD3_RingBulbs"]
for o in ctx:
    if o.type != "MESH" or any(o.name.split(".")[0] == h for h in HIDE):
        o.hide_render = True
print("CHECK context imported:", sorted(o.name for o in ctx if o.type == "MESH" and not o.hide_render))

# ================================================================== ring stations (drum v3, kept) + geometry
FIT3 = json.load(open(ROOT + "/Captures/vr_s1/drum_v3/fit_final.json", encoding="utf-8"))
RING_S = FIT3["ring_s"]
SEAMS = FIT3["seams"]
S_END = 95.0
ARC = (-12.0, 192.0)                 # arcs stop above the rails (drum v3)
GOLD, NEON, AMBER, RIBM = "VRM_Gold", "VRM_DV2_SeamNeon", "VRM_DV2_BulbAmber", "VRM_R4_Rib"
# band profile (rho m from the axis, z m along s from the ring station; front = negative z = toward the incoming camera), one material per edge.
BAND = [(2.13, -2.04), (2.10, -2.02), (2.085, -1.985), (2.06, -1.965), (2.035, -1.955),         # wall-buried, neon chamfer (outer lip)
        (2.0, -1.945), (1.97, -1.935), (1.95, -1.92), (1.94, -1.90), (1.937, -1.85),            # camera-facing step (carries the bulbs)
        (1.938, -1.4), (1.941, -1.0), (1.946, -0.5), (1.953, 0.0), (1.961, 0.4), (1.969, 0.7),   # long gently sloped band
        (1.975, 0.85), (1.979, 0.98), (1.995, 1.1), (2.04, 1.16), (2.10, 1.2), (2.13, 1.22)]     # rear, back to the wall
# r2: the front (chamfer + step + bulbs) sits at z -2.02..-1.85, in FRONT of drum v3's louvre mouths at ring -1.87 / -1.70 (r1: they hid
# the outer lip and most of each bulb)
BAND_M = [GOLD, NEON, NEON, NEON] + [GOLD] * (len(BAND) - 5)
LIP_OUT = (2.068, -1.995, 0.028)       # magenta neon tube on the outer chamfer (rho, z, tube radius)
LIP_IN = (1.962, 1.04, 0.030)        # magenta neon tube at the band's rear (inner) edge, surface 1.932 m
BULB_C = (1.997, -1.985)             # bulb centre (rho, z) just in front of the step
BULB_AX = (0.11, 0.065, 0.045)       # semi-axes: around the ring, radial, toward the camera
BULBS_PER_360 = [18, 24, 28, 30, 32]
BULB_MIN = 1.93
RIB = [(2.13, -0.09), (2.10, -0.08), (2.06, -0.068), (2.02, -0.055), (1.998, -0.035), (1.99, 0.0), (1.995, 0.04), (2.02, 0.1),
       (2.06, 0.17), (2.10, 0.21), (2.13, 0.22)]
# ribs: s > 60, greedy every >= 2.2 m, >= 2.0 m from the seam flanges, outside the ring funnels, before the far end
RING_ZONE = (BAND[0][1] - 0.15, BAND[-1][1] + 0.18)
RIB_S = []
s_ = 60.0
while s_ < S_END - 0.9:
    if (all(not (r_ + RING_ZONE[0] <= s_ <= r_ + RING_ZONE[1]) for r_ in RING_S) and all(abs(s_ - x) >= 2.0 for x in SEAMS)
            and all(abs(s_ - x) >= 2.2 for x in RIB_S)):
        RIB_S.append(round(s_, 2))
    s_ += 0.1
print("CHECK rings", RING_S, "seams", SEAMS, "ribs", RIB_S)


def sweep(mb, sc, prof, mats, arc, nseg, closed=False, cap=True, smooth=True):
    """profile [(rho, z)] swept around the exact bent drum axis at station sc (z = offset along s); open profiles run front -> back
    with the visible side toward the axis; closed profiles = tubes. Arc ends are capped (triangulated: the band section is concave)."""
    a0, a1 = arc
    ths = [math.radians(a0 + (a1 - a0) * k / nseg) for k in range(nseg + 1)]
    npf = len(prof)
    V = [[mb.v(wpt(sc + z, th, rho - R_D)) for th in ths] for (rho, z) in prof]
    rc, zc0 = sum(p[0] for p in prof) / npf, sum(p[1] for p in prof) / npf
    for j in range(npf if closed else npf - 1):
        j2 = (j + 1) % npf
        m = mats[j] if isinstance(mats, list) else mats
        (r1, z1), (r2, z2) = prof[j], prof[j2]
        nr_, nz_ = ((0.5 * (r1 + r2) - rc, 0.5 * (z1 + z2) - zc0) if closed else (-(z2 - z1), r2 - r1))
        A, t, r = axis(sc + 0.5 * (z1 + z2))
        for k in range(nseg):
            thm = 0.5 * (ths[k] + ths[k + 1])
            out = (r * math.cos(thm) + UPV * math.sin(thm)) * nr_ + t * nz_
            uvs = [(k / nseg * 6, j / npf), ((k + 1) / nseg * 6, j / npf), ((k + 1) / nseg * 6, (j + 1) / npf), (k / nseg * 6, (j + 1) / npf)]
            mb.face((V[j][k], V[j][k + 1], V[j2][k + 1], V[j2][k]), m, uvs, out, smooth)
    if cap:
        caps = []
        for k, sg in ((0, -1.0), (nseg, 1.0)):
            A, t, r = axis(sc + zc0)
            tang = (r * -math.sin(ths[k]) + UPV * math.cos(ths[k])) * sg
            caps.append(mb.face([V[j][k] for j in range(npf)], mats[-1] if isinstance(mats, list) else mats, None, tang, False))
        bmesh.ops.triangulate(mb.bm, faces=caps)


def circle_prof(rho, z, a, n=8):
    return [(rho + a * math.cos(2 * math.pi * i / n), z + a * math.sin(2 * math.pi * i / n)) for i in range(n)]


mb_b, mb_l, mb_u, mb_r = MB("VRR4_Bands"), MB("VRR4_Lips"), MB("VRR4_Bulbs"), MB("VRR4_Ribs")
bulb_pushed, ring_report = [], []
for ri, sk in enumerate(RING_S):
    nseg = 144 if ri < 2 else 104
    sweep(mb_b, sk, BAND, BAND_M, ARC, nseg)
    for (lr, lz, la) in (LIP_OUT, LIP_IN):
        sweep(mb_l, sk, circle_prof(lr, lz, la), NEON, ARC, nseg)
    n360 = BULBS_PER_360[ri]
    step = 360.0 / n360
    nb = 0
    for q in range(-n360, n360):
        thd = 90.0 + step * (q + (0.5 if ri % 2 else 0.0))
        if not (ARC[0] + 4.0 <= thd <= ARC[1] - 4.0):
            continue
        th = math.radians(thd)
        A, t, r = axis(sk + BULB_C[1])
        er = r * math.cos(th) + UPV * math.sin(th)
        eth = r * -math.sin(th) + UPV * math.cos(th)
        c = A + er * BULB_C[0]
        for _ in range(3):           # exact curved-axis clearance of the bulb's innermost point
            short = (BULB_MIN + BULB_AX[1]) - axis_coords(c)[1]
            if short <= 0.0:
                break
            c = c + er * (short + 0.002)
            bulb_pushed.append(round(short, 4))
        sphere(mb_u, c, 1.0, AMBER, scale=BULB_AX, basis=(eth, er, -t), nu=14, nv=8)
        nb += 1
    # analytic apparent radii at the top (theta 90) from the compare camera, px from the projected ring centre
    A0 = axis(sk)[0]
    pc = proj(A0)

    def rpx(rho, z, th=90.0):
        P = wpt(sk + z, math.radians(th), rho - R_D)
        pp = proj(P)
        return round(math.hypot((pp[0] - pc[0]) * 1536, (pp[1] - pc[1]) * 864), 1)
    ring_report.append({"s": sk, "centre_uv": [round(pc[0], 4), round(pc[1], 4)], "bulbs": nb, "bulbs_per_360": n360,
                        "top_px": {"outer_chamfer": [rpx(2.035, -1.955), rpx(2.10, -2.02)],
                                   "lip_out": [rpx(LIP_OUT[0] - LIP_OUT[2], LIP_OUT[1]), rpx(LIP_OUT[0] + LIP_OUT[2], LIP_OUT[1])],
                                   "step": [rpx(1.937, -1.85), rpx(2.035, -1.955)], "band": [rpx(1.975, 0.85), rpx(1.937, -1.85)],
                                   "lip_in": [rpx(LIP_IN[0] - LIP_IN[2], LIP_IN[1]), rpx(LIP_IN[0] + LIP_IN[2], LIP_IN[1])],
                                   "bulb": [rpx(BULB_C[0] - BULB_AX[1], BULB_C[1]), rpx(BULB_C[0] + BULB_AX[1], BULB_C[1])],
                                   "bulb_width_px": round(2 * BULB_AX[0] * FPX / pc[2], 1)}})
for sk in RIB_S:
    sweep(mb_r, sk, RIB, RIBM, ARC, 104)
objs = [mb_b.finish(), mb_l.finish(), mb_u.finish(), mb_r.finish()]
for rr in ring_report:
    print("CHECK ring", rr)
print("CHECK bulbs pushed outward for the exact-axis clearance: %d (max %.3f m)" % (len(bulb_pushed), max(bulb_pushed) if bulb_pushed else 0.0))

# ================================================================== checks: exact radial clearance per vertex, arc, triangles
clear = {}
for ob in objs:
    rr, th_out = [], 0
    for v in ob.data.vertices:
        s_, d_, thd_ = axis_coords(U_v(v.co))
        rr.append(d_)
        if not (ARC[0] - 0.5 <= (thd_ if thd_ < 270 else thd_ - 360) <= ARC[1] + 0.5):
            th_out += 1
    clear[ob.name] = {"min_r": round(min(rr), 4), "verts_outside_arc": th_out}
print("CHECK clearances (exact axis distance, m; requirement >= 1.915)", clear)
report = {"tag": TAG, "ring_s": RING_S, "seams": SEAMS, "rib_s": RIB_S, "rings": ring_report, "clearances": clear,
          "band_profile": BAND, "lip_out": LIP_OUT, "lip_in": LIP_IN, "bulb_centre": BULB_C, "bulb_semi_axes": BULB_AX,
          "bulbs_per_360": BULBS_PER_360, "rib_profile": RIB, "arc_deg": ARC,
          "bulbs_pushed": {"count": len(bulb_pushed), "max_m": max(bulb_pushed) if bulb_pushed else 0.0},
          "tris": {ob.name: tris(ob) for ob in objs}}
report["tris_total"] = sum(report["tris"].values())
print("CHECK tris", report["tris_total"], report["tris"])
assert all(c["min_r"] >= 1.915 for c in clear.values()), clear

# ================================================================== matched-camera EEVEE preview (same lights as drum v3 / slots A) + inside view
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
world = bpy.data.worlds.new("R4_World")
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
for sk in RING_S:
    A, t, r = axis(sk)
    add_light("L_ring_%.0f" % sk, A - t * 1.2, 90.0, (1.0, 0.7, 0.4), 0.5)
for sk in SEAMS:
    A, t, r = axis(sk)
    add_light("L_seam_%.0f" % sk, A - t * 0.6, 35.0, (0.75, 0.4, 1.0), 0.5)

camd = bpy.data.cameras.new("R4_Cam")
camd.sensor_fit = "HORIZONTAL"
camd.sensor_width = 36.0
camd.sensor_height = 20.25
camd.lens = 25.0
camd.shift_y = -0.13 * 20.25 / 36.0
camd.clip_start, camd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("R4_Cam", camd)
scene.collection.objects.link(cam)
cam.location = B(CAM_C)
cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 864, 100
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
P_chk = axis(RING_S[0])[0]
wc = world_to_camera_view(scene, cam, B(P_chk))
report["camera_verify"] = [round(wc.x, 4), round(1 - wc.y, 4), round(proj(P_chk)[0], 4), round(proj(P_chk)[1], 4)]
print("VERIFY camera (blender u, v | formula u, v):", report["camera_verify"])
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = CAP + "/preview_%s.png" % TAG
tr0 = time.time()
bpy.ops.render.render(write_still=True)
print("PREVIEW", scene.render.filepath, "%.0f s" % (time.time() - tr0))
if VIEW2:
    cam2d = bpy.data.cameras.new("R4_Cam2")
    cam2d.lens = 16.0
    cam2d.clip_start, cam2d.clip_end = 0.05, 300.0
    cam2 = bpy.data.objects.new("R4_Cam2", cam2d)
    scene.collection.objects.link(cam2)
    Ae, te, re_ = axis(22.0)
    Al, tl, rl = axis(31.5)
    eye = Ae + re_ * 0.9 - UPV * 0.3
    look = Al - rl * 0.9 + UPV * 0.8
    cam2.location = B(eye)
    cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam2
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = CAP + "/view34_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    scene.camera = cam
    report["view34_camera"] = {"eye": [round(c, 3) for c in eye], "look": [round(c, 3) for c in look], "lens_mm": 16}


# ================================================================== FBX export (drum v3 settings) + unity_patch.json
def export(objs_, fname):
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs_:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs_[0]
    path = FBX_DIR + "/" + fname
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(objs_), "tris", sum(tris(o) for o in objs_))


if EXPORT:
    export(objs, "VR_DrumRingsV4.fbx")
    used = sorted({m.name for ob in objs for m in ob.data.materials})
    patch = {
        "assets": [{"name": "VR_DrumRingsV4", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumRingsV4/VR_DrumRingsV4.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": {"VRM_R4_Rib": {"shader": "BWK/Emissive", "colors": {"_Color": [0.85, 0.48, 1.0, 1]},
                                     "floats": {"_Intensity": 1.8, "_CoreWhite": 0.0, "_PulseAmount": 0.0, "_HaloBoost": 1.0}}},
        "materials_kept_from_unity": [m for m in used if m != "VRM_R4_Rib"],
        "hide_exact": ["VRD3_BulbRings", "VRD3_RingLips", "VRD3_RingBulbs"],
        "hide_reasons": {
            "VRD3_BulbRings": "replaced by VRR4_Bands (same ring stations; the 3 m funnel band would intersect the old 1.3 m band)",
            "VRD3_RingLips": "replaced by VRR4_Lips (magenta tubes moved to the new band's outer chamfer and rear edge)",
            "VRD3_RingBulbs": "replaced by VRR4_Bulbs (fewer, bigger camera-facing bulbs; the old ones would sit inside the new band)"},
        "notes": ("Drum rings v4 (owner item A03): VRR4_Bands (VRM_Gold + VRM_DV2_SeamNeon chamfer), VRR4_Lips (VRM_DV2_SeamNeon), "
                  "VRR4_Bulbs (VRM_DV2_BulbAmber), VRR4_Ribs (NEW VRM_R4_Rib). Unity world metres, pos 0 / rot 0 / scale 1, %d tris. "
                  "Only VRM_R4_Rib is defined (merge() overwrites by name, the other materials keep Unity's values). Same ring "
                  "stations as drum v3; follows Captures/step1_1130/layout/v5/layout.json. Numbers: Captures/vr_s1/drum_rings_v4/NOTES.md."
                  % report["tris_total"])}
    with open(CAP + "/unity_patch.json", "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
    print("EXPORTED", CAP + "/unity_patch.json")
with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=1)
print("DONE drum_rings_v4 %s in %.0f s" % (TAG, time.time() - T0))
