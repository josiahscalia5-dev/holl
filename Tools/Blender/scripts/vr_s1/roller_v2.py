# VR_S1 opening screen - ROLLER V2: the giant striped fluffy roller + polished gold support arm + gold hub + lavender connector
# (asset helper for lead 09a3e935, owner P0-C of OWNER_BRIEF_2150; 2026-12-01).
# Run:  RV2_TAG=it1 bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v2.py roller_v2
#       env: RV2_TAG (preview tag), RV2_EXPORT=1 (write the FBX), RV2_K (depth scale about the compare camera, default 1.07),
#            RV2_FIBRES=0 (solid envelope only, fast blocking), RV2_LABEL=0 (skip the flat class render), RV2_3Q=0 (skip 3/4 view),
#            RV2_BANDS (5 band fractions), RV2_BSCALE (5 per-band radius scales, fitted: fit_band_radii.py -> band_radii.json),
#            RV2_UNDER (undercoat radius / band radius), RV2_ROOT (side-fibre root radius / band radius), RV2_PER_RING,
#            RV2_RING_DT, RV2_FACE, RV2_FAR (fibre counts)
# it3 (resume 2026-12-01): it2's fibres smeared the stripes (view rays slipped between sparse strands into the neighbouring
# bands). Now: a band-coloured UNDERCOAT shell under the fibre tips (crisp stripe edges, dark gaps between the strands),
# side fibres rooted per band and clamped so no tip crosses into the next band, each fibre coloured by its root band with the
# measured approved colours (near pink / white / cyan / white / far pink), per-band radius scales fitted to the approved
# silhouette. Export merges the three label materials into ONE fibre material (vertex colour) = one draw call per chunk.
#
# Placement is MEASURED, not eyeballed: Captures/vr_s1/roller_v2/fit_roller.py ray-casts a bowl-ended cylinder brush + hub +
# connector through the LOCKED compare camera and fits it to the colour classes of the owner's scenery-only approved frame
# (silhouette IoU 0.86). Result: fit_result_v2.json (fit space = brush end-face centre at 3.6 m depth). Because a uniform scale
# about the camera centre leaves the compare image unchanged, the depth is chosen separately (RV2_K, see NOTES.md).
#
# Coordinates are authored in UNITY WORLD metres (x right, y up, z forward) and converted with B(u) = (-x, -z, y) exactly like
# vr_entrance_v1.py; the lead places the FBX at pos 0 / rot 0 / scale 1. Hierarchy: top-level empty VR_RollerV2 at the hub
# point (children VR_RollerV2_Brush_* spin, VR_RollerV2_Mount_* stay fixed; every child's origin = the hub point) plus a second
# top-level empty VR_RollerV2_AxisMarker one metre along the spin axis (two top-level nodes keep Unity from collapsing the root
# into the prefab root, whose transform the assembler overwrites).
import bpy, bmesh, math, json, os, random, time
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
CAP = ROOT + "/Captures/vr_s1/roller_v2"
OUT_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV2"
FBX_NAME = "VR_RollerV2.fbx"
TAG = os.environ.get("RV2_TAG", "it1")
DO_EXPORT = os.environ.get("RV2_EXPORT", "0") == "1"
FIBRES = os.environ.get("RV2_FIBRES", "1") == "1"
DO_LABEL = os.environ.get("RV2_LABEL", "1") == "1"
DO_3Q = os.environ.get("RV2_3Q", "1") == "1"
K = float(os.environ.get("RV2_K", "1.07"))
rng = random.Random(1201)
nrng = np.random.default_rng(1201)
os.makedirs(CAP, exist_ok=True)

# ------------------------------------------------------------------ locked compare camera (Unity world)
C = np.array([2.2306, 1.0332, 7.8895])
LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37


def proj(P):
    d = np.asarray(P, float) - C
    z = float(d @ FWD)
    return (0.5 + FX * float(d @ RIGHT) / z, CY - FY * float(d @ UP) / z, z)


def on_ray(u, v, depth):
    return C + depth * (FWD + (u - 0.5) / FX * RIGHT + (CY - v) / FY * UP)


def B(u):
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def srgb2lin(c):
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


# ------------------------------------------------------------------ measured fit (fit space) -> world with depth scale K
fit = json.load(open(CAP + "/fit_result_v2.json"))
A = nrm(fit["axis"])                                   # spin axis (hub -> far end), Unity world
E0 = np.array(fit["E"])                                # fit space: brush end-face centre (bristle root plane, t = 0)
SC = lambda P: C + K * (np.asarray(P, float) - C)      # scale about the camera centre
E = SC(E0)
R = K * fit["params"]["R"]                             # bristle tip envelope radius
L = K * fit["params"]["L"]                             # t = 0 .. L : body
DL = K * fit["params"]["dl"]                           # near tips splay forward to t = -DL (open bowl around the connector)
F = K                                                  # every other length below is in fit units x F

# basis around the axis: e1 horizontal, e2 ~ up (perpendicular to the axis)
E1 = nrm(np.cross(UP, A))
E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2


def ring_pt(t, r, ang):
    return E + A * t + r * (math.cos(ang) * E1 + math.sin(ang) * E2)


# band layout over s in [-DL, L] (fractions; fit A3: .320 .019 .243 .063 .356; it1 review: both white bands read ~3x
# wider on the approved top / bottom silhouette than the fit's white class (white tips classify badly), cyan start kept)
BAND_FR = json.loads(os.environ.get("RV2_BANDS", "[0.29, 0.055, 0.24, 0.09, 0.325]"))
BAND_CLS = ["P", "W", "C", "W", "P"]
_tot = L + DL
BAND_EDGES = [-DL]
for f in BAND_FR:
    BAND_EDGES.append(BAND_EDGES[-1] + f * _tot)
BAND_EDGES[-1] = L
# it3 measured that a fibre coat shows every stripe ~0.065 m (u -0.008..-0.013) nearer the hub than the solid envelope the
# band fractions were fitted on (view rays stop inside the coat, deeper along the axis) -> shift the four inner edges back
BAND_SHIFT = float(os.environ.get("RV2_BAND_SHIFT", "0.065"))
for _i in range(1, 5):
    BAND_EDGES[_i] += BAND_SHIFT


def band_of(t):
    for i in range(5):
        if t < BAND_EDGES[i + 1]:
            return i
    return 4


# per-band radius scales (fit_band_radii.py on the cleaned approved silhouette: the cylinder is already the best fit, the
# near white band reads 2 % slimmer and the far pink puff 2 % fatter); short linear blend across each band edge
BSCALE = json.loads(os.environ.get("RV2_BSCALE", "[1.0, 0.98, 1.0, 1.0, 1.02]"))


def scale_at(t, blend=0.012):
    out = BSCALE[0]
    for i in range(1, 5):
        e = BAND_EDGES[i]
        w = min(1.0, max(0.0, (t - (e - blend)) / (2 * blend)))
        out += (BSCALE[i] - BSCALE[i - 1]) * w
    return out


# hub / connector / core (fit units x F); measured: hub cap centre ~(0.349, 0.152), hub height 0.105-0.215, lavender disc
# visible extent v 0.10-0.25 around (0.41, 0.18)
R_CORE = 0.215 * F
T_CAP = -0.42 * F                                      # front face of the gold hub cap
R_HUB = 0.140 * F
T_BEAR0, T_BEAR1, R_BEAR = -0.118 * F, -0.086 * F, 0.162 * F
T_CON0, T_CON1, R_CON = -0.086 * F, -0.012 * F, 0.222 * F
H = E + A * T_CAP                                      # HUB POINT (root empty) = centre of the gold cap face

# colours per BAND (sRGB; m3_colours.json = p10 / mid / p90 of each band on the approved frame (with mascot, final authority)
# and on the scenery-only frame; cyan nudged toward the brief's clear cyan) -> linear vertex colours.
# root = shadowed strand base, mid = strand body, tip = lit tip, under = undercoat seen between the strands
BCOL = [
    {"root": (0.60, 0.12, 0.42), "mid": (0.93, 0.45, 0.73), "tip": (0.95, 0.58, 0.81), "under": (0.50, 0.12, 0.37)},    # near pink
    {"root": (0.74, 0.66, 0.78), "mid": (0.97, 0.89, 0.98), "tip": (0.985, 0.94, 0.99), "under": (0.70, 0.62, 0.75)},    # near white
    {"root": (0.14, 0.43, 0.60), "mid": (0.36, 0.75, 0.90), "tip": (0.50, 0.84, 0.95), "under": (0.12, 0.40, 0.57)},     # cyan
    {"root": (0.72, 0.65, 0.77), "mid": (0.95, 0.89, 0.97), "tip": (0.98, 0.95, 0.985), "under": (0.68, 0.61, 0.73)},    # far white
    {"root": (0.62, 0.25, 0.50), "mid": (0.93, 0.53, 0.79), "tip": (0.96, 0.66, 0.87), "under": (0.55, 0.22, 0.45)},     # far pink
]
BAND_MAT = {"P": "VRM_RollerV2Pink", "W": "VRM_RollerV2White", "C": "VRM_RollerV2Cyan"}
GOLD, LAV = "VRM_Gold", "VRM_RollerV2Lavender"

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


class MB:
    """bmesh builder for the solid parts (closed shells; normals recalculated after the reflecting B())."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, mname):
        if mname not in self.mats:
            self.mats.append(mname)
        return self.mats.index(mname)

    def finish(self, origin_u, colfn=None):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = B(origin_u)
        for v in bm.verts:
            v.co -= o
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(mat(mn))
        set_col(me, colfn)
        try:
            me.shade_smooth()
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
        ob = bpy.data.objects.new(self.name, me)
        scene.collection.objects.link(ob)
        ob.location = o
        return ob


def set_col(me, colfn=None):
    attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    n = len(me.loops)
    if colfn is None:
        data = np.ones(n * 4, np.float32)
    else:
        data = colfn(me)
    attr.data.foreach_set("color", data)
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass


def revolve(mb, profile, segs, mname, t_off=0.0, closed=True):
    """revolve a profile [(r, t), ...] (t along the spin axis A from E) around the axis; closed=False for a profile that
    starts and ends on the axis (poles)."""
    bm = mb.bm
    idx = mb.mi(mname)
    rings = []
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        rings.append([bm.verts.new(B(ring_pt(t + t_off, r, ang))) for r, t in profile])
    n = len(profile)
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            f = bm.faces.new((a[j], a[k], b[k], b[j]))
            f.material_index = idx


def round_rect(r0, r1, t0, t1, rad, n=4):
    rad = min(rad, 0.45 * (r1 - r0), 0.45 * (t1 - t0))
    pts = []
    for cx, ct, a0 in [(r1 - rad, t1 - rad, 0), (r0 + rad, t1 - rad, 90), (r0 + rad, t0 + rad, 180), (r1 - rad, t0 + rad, 270)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + rad * math.cos(a), ct + rad * math.sin(a)))
    return pts


def sweep(mb, path, radii, mname, segs=20, caps=True):
    """tube along a Unity-space polyline with per-point radii (parallel transport frames)."""
    bm = mb.bm
    idx = mb.mi(mname)
    P = [np.asarray(p, float) for p in path]
    tans = []
    for i in range(len(P)):
        a = P[max(0, i - 1)]; b = P[min(len(P) - 1, i + 1)]
        tans.append(nrm(b - a))
    ref = np.array([1.0, 0, 0]) if abs(tans[0][0]) < 0.9 else np.array([0, 0, 1.0])
    n1 = nrm(np.cross(tans[0], ref))
    rings = []
    for i, p in enumerate(P):
        if i > 0:
            n1 = n1 - tans[i] * float(n1 @ tans[i]); n1 = nrm(n1)
        n2 = np.cross(tans[i], n1)
        rings.append([bm.verts.new(B(p + radii[i] * (math.cos(2 * math.pi * k / segs) * n1 + math.sin(2 * math.pi * k / segs) * n2)))
                      for k in range(segs)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(segs):
            f = bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
            f.material_index = idx
    if caps:
        for ring in (rings[0], rings[-1]):
            f = bm.faces.new(ring)
            f.material_index = idx


# ------------------------------------------------------------------ 1. MOUNT: gold hub (cap + boss + groove + body + bearing)
hub = MB("VR_RollerV2_Mount_Hub")
rh = R_HUB
hub_prof = [(0.0, T_CAP - 0.030 * F), (0.075 * F, T_CAP - 0.030 * F), (0.082 * F, T_CAP - 0.022 * F),     # raised boss
            (0.086 * F, T_CAP - 0.004 * F), (rh - 0.020 * F, T_CAP), (rh - 0.006 * F, T_CAP + 0.006 * F),   # cap face + edge roll
            (rh, T_CAP + 0.022 * F), (rh, T_CAP + 0.060 * F), (rh - 0.010 * F, T_CAP + 0.068 * F),          # groove ring
            (rh - 0.010 * F, T_CAP + 0.080 * F), (rh, T_CAP + 0.088 * F), (rh, T_BEAR0 - 0.004 * F),
            (0.0, T_BEAR0 - 0.004 * F)]
revolve(hub, [(r, t) for r, t in hub_prof], 48, GOLD, closed=False)
# small centre dome on the boss
revolve(hub, [(0.0, T_CAP - 0.046 * F), (0.026 * F, T_CAP - 0.042 * F), (0.036 * F, T_CAP - 0.030 * F), (0.0, T_CAP - 0.028 * F)], 24, GOLD, closed=False)
# bearing ring (gold) between hub and connector
revolve(hub, round_rect(0.6 * R_HUB, R_BEAR, T_BEAR0, T_BEAR1, 0.012 * F), 48, GOLD)

# ------------------------------------------------------------------ 2. MOUNT: lavender connector disc (bevelled rim)
con = MB("VR_RollerV2_Mount_Connector")
revolve(con, round_rect(0.55 * R_HUB, R_CON, T_CON0, T_CON1, 0.024 * F, n=5), 56, LAV)

# ------------------------------------------------------------------ 3. MOUNT: polished gold arm from above the frame into the hub
# stem enters the hub top where the measured stem centre projects (u ~ 0.378); the thick arm above the collar leans toward
# camera-right like the approved (u 0.381 at v 0.06 -> 0.389 at v 0.0); elbow above the frame top, then up-back to a mount.
best = None
for tt in np.linspace(T_CAP + 0.04 * F, T_BEAR0 - 0.02 * F, 60):
    top = E + A * tt + E2 * rh
    u, v, z = proj(top)
    if best is None or abs(u - 0.378) < best[0]:
        best = (abs(u - 0.378), tt, top)
T_ARM = best[1]
P_attach = E + A * T_ARM + E2 * (rh - 0.01 * F)
r_stem, r_arm = 0.064 * F, 0.094 * F
depth_attach = proj(P_attach)[2]
lam = 0.24                                               # lean toward camera-right (measured slope 0.105 u per v; it1 arm 0.005 u too far left)
d1 = nrm(UP + lam * RIGHT)
y_top_frame = C[1] + (CY / FY) * depth_attach            # world height of the frame top at the arm's depth
p_collar = P_attach + UP * (0.145 * F)                  # it1: collar at v .081 -> approved .060-.070
seg1_len = (y_top_frame + 0.35 * F - p_collar[1]) / d1[1]
p_elb0 = p_collar + d1 * seg1_len
back = nrm(np.array([-0.55, 0.0, 0.84]))                 # away from the track, toward the back wall
d2 = nrm(0.75 * UP + 0.66 * back)
path, radii = [], []
path += [P_attach - UP * 0.02 * F, P_attach + UP * 0.05 * F, p_collar]
radii += [r_stem, r_stem, r_stem]
# collar flare
path += [p_collar + UP * 0.005 * F, p_collar + UP * 0.03 * F]
radii += [r_arm * 1.18, r_arm * 1.18]
path += [p_collar + d1 * 0.06 * F]
radii += [r_arm]
for i in range(1, 9):
    path.append(p_collar + d1 * (0.06 * F + (seg1_len - 0.06 * F) * i / 8)); radii.append(r_arm)
# elbow: circular arc from d1 to d2 (bend radius 0.22)
rb = 0.22 * F
ax_b = nrm(np.cross(d1, d2)); ang_b = math.acos(max(-1.0, min(1.0, float(d1 @ d2))))
nb = nrm(np.cross(ax_b, d1))
cb = p_elb0 + nb * rb
for i in range(1, 11):
    a = ang_b * i / 10
    dirv = d1 * math.sin(a) - nb * math.cos(a)
    path.append(cb + rb * dirv); radii.append(r_arm)
p_e1 = path[-1]
for i in range(1, 7):
    path.append(p_e1 + d2 * (0.85 * F * i / 6)); radii.append(r_arm)
p_end = path[-1]
arm = MB("VR_RollerV2_Mount_Arm")
sweep(arm, path, radii, GOLD, segs=22)
# mount flange + plate at the top end (perpendicular to d2)
mfr = MB("_tmp")
for rr, t0, t1 in [(0.16 * F, 0.0, 0.035 * F), (0.24 * F, 0.035 * F, 0.065 * F)]:
    sweep(arm, [p_end + d2 * t0, p_end + d2 * t1], [rr, rr], GOLD, segs=28)
# collar ring
sweep(arm, [p_collar - UP * 0.012 * F, p_collar + UP * 0.012 * F], [r_arm * 1.28, r_arm * 1.28], GOLD, segs=28)
mfr.bm.free()

# ------------------------------------------------------------------ 4. BRUSH: undercoat (spins) - a closed band-coloured shell
# just under the fibre tips: the bowl behind the near-face fibres, the body cylinder (per-band radius) and the rounded far cap.
# View rays now stop here instead of slipping between the strands into the neighbouring band (it2 smear), and the dark band
# colour reads as the shadow between the strands. Faces never straddle a band edge (a profile vertex sits on every edge).
UND = float(os.environ.get("RV2_UNDER", "0.82"))
ROOT_FR = float(os.environ.get("RV2_ROOT", "0.72"))


def face_tip_t(rho):
    """axial position of the near-face fibre tips at radius rho (the open bowl around the connector)."""
    return -DL * min(1.0, max(0.0, (rho - R_CON) / (R - R_CON))) ** 1.4


und = MB("VR_RollerV2_Brush_Undercoat")
for nm in ("P", "W", "C"):
    und.mi(BAND_MAT[nm])
r_rim = UND * R * BSCALE[0]
und_prof = [(0.0, 0.03 * F), (0.80 * R_CON, 0.03 * F)]
for k in range(9):                                     # bowl, 3.5 cm behind the near-face fibre tips
    rr = R_CON + (r_rim - R_CON) * k / 8
    und_prof.append((rr, face_tip_t(rr) + 0.035 * F))
t_rim = und_prof[-1][1]
ts = set(float(x) for x in np.arange(t_rim, L, 0.02 * F)) | {float(e) for e in BAND_EDGES[1:5]} | {float(L)}
for e in BAND_EDGES[1:5]:                              # follow the radius blend across each edge
    ts |= {float(e - 0.012), float(e + 0.012)}
for t in sorted(x for x in ts if x > t_rim + 1e-4):
    und_prof.append((UND * R * scale_at(t), t))
r_far = UND * R * BSCALE[4]
for k in range(1, 7):                                  # rounded far cap
    f_ = k / 6
    und_prof.append((r_far * math.sqrt(max(0.0, 1 - f_ ** 2)), L + 0.06 * F * f_))
segs = 64
bm = und.bm
rings = []
for i in range(segs):
    ang = 2 * math.pi * i / segs
    rings.append([bm.verts.new(B(ring_pt(t, r, ang))) for r, t in und_prof])
n = len(und_prof)
for i in range(segs):
    a, b = rings[i], rings[(i + 1) % segs]
    for j in range(n - 1):
        k = j + 1
        if und_prof[j][0] < 1e-9 and und_prof[k][0] < 1e-9:
            continue
        f = bm.faces.new((a[j], a[k], b[k], b[j]))
        tm = 0.5 * (und_prof[j][1] + und_prof[k][1])
        f.material_index = und.mats.index(BAND_MAT[BAND_CLS[band_of(tm)]])


def under_cols(me):
    out = np.ones((len(me.loops), 4), np.float32)
    o = np.array(B(H))
    for p in me.polygons:
        c = np.array(p.center) + o
        uw = np.array([-c[0], c[2], -c[1]])
        col = srgb2lin(BCOL[band_of(float((uw - E) @ A))]["under"])
        for li in p.loop_indices:
            out[li, :3] = col
    return out.ravel()


# ------------------------------------------------------------------ 5. BRUSH: fibres (tapered 3-sided strands, numpy)
class Strands:
    def __init__(self):
        self.V, self.F, self.FM, self.VC, self.UV = [], [], [], [], []
        self.nv = 0
        self.count = 0

    def add(self, p0, d, length, w0, curl, band, jit):
        """p0 root, d unit dir, length, root half-width, curl (tip offset vector), band index 0-4 (colour + class of the
        band at the ROOT), brightness jitter."""
        cls = BAND_CLS[band]
        p0 = np.asarray(p0, float)
        p1 = p0 + d * length * 0.55 + curl * 0.28
        p2 = p0 + d * length + curl
        ref = E2 if abs(float(d @ E2)) < 0.9 else E1
        n1 = nrm(np.cross(d, ref)); n2 = np.cross(d, n1)
        ph = nrng.uniform(0, 2 * math.pi)
        d1v = nrm(p2 - p1)
        m1 = nrm(np.cross(d1v, ref)); m2 = np.cross(d1v, m1)
        base = self.nv
        for k in range(3):
            a = ph + 2 * math.pi * k / 3
            self.V.append(p0 + w0 * (math.cos(a) * n1 + math.sin(a) * n2))
        for k in range(3):
            a = ph + 2 * math.pi * k / 3
            self.V.append(p1 + 0.55 * w0 * (math.cos(a) * m1 + math.sin(a) * m2))
        self.V.append(p2)
        cl = BCOL[band]
        cr = [c * jit for c in cl["root"]]; cm = [min(1.0, c * jit) for c in cl["mid"]]; ct = [min(1.0, c * (0.5 + 0.5 * jit)) for c in cl["tip"]]
        self.VC += [cr, cr, cr, cm, cm, cm, ct]
        self.UV += [(0.0, 0.0), (0.33, 0.0), (0.67, 0.0), (0.0, 0.55), (0.33, 0.55), (0.67, 0.55), (0.5, 1.0)]
        # outward winding in Unity space, reversed for Blender (B is a reflection)
        r = [base, base + 1, base + 2]; m = [base + 3, base + 4, base + 5]; tp = base + 6
        for k in range(3):
            q = (r[k], r[(k + 1) % 3], m[(k + 1) % 3], m[k])
            self.F.append(tuple(reversed(q))); self.FM.append(cls)
        for k in range(3):
            tr = (m[k], m[(k + 1) % 3], tp)
            self.F.append(tuple(reversed(tr))); self.FM.append(cls)
        self.nv += 7
        self.count += 1

    def build(self, name):
        o = np.array(B(H))
        Vb = np.array([[-p[0], -p[2], p[1]] for p in self.V], np.float64) - o
        me = bpy.data.meshes.new(name)
        me.from_pydata(Vb.tolist(), [], self.F)
        mats = [BAND_MAT[c] for c in ("P", "W", "C")]
        for mn in mats:
            me.materials.append(mat(mn))
        mi = np.array([("P", "W", "C").index(c) for c in self.FM], np.int32)
        me.polygons.foreach_set("material_index", mi)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv)
        vc = np.array([srgb2lin(c) for c in self.VC], np.float32)
        col = np.ones((len(lv), 4), np.float32); col[:, :3] = vc[lv]
        set_col(me, lambda m_: col.ravel())
        uvl = me.uv_layers.new(name="UVMap")
        uv = np.array(self.UV, np.float32)[lv]
        uvl.data.foreach_set("uv", uv.ravel())
        try:
            me.shade_smooth()
        except Exception:
            pass
        me.update()
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.location = B(H)
        return ob


def fibre_dir_side(ang, t):
    radial = math.cos(ang) * E1 + math.sin(ang) * E2
    return radial


fib_objs = []
fib_count = 0
if FIBRES:
    W0 = 0.0085 * F
    # (a) side fibres, band by band: roots on rings inside the band (margin = strand half-width), tips clamped so that no
    # strand crosses into the next band; the far pink band splays backward at the far end to round it off
    S_side = Strands()
    ring_dt = float(os.environ.get("RV2_RING_DT", "0.0105")) * F
    per_ring = int(os.environ.get("RV2_PER_RING", "144"))
    for bi in range(5):
        # near pink band: the side coat starts at the bowl rim (it3 showed a dark groove between the rim and t = 0)
        lo = (-0.80 * DL) if bi == 0 else BAND_EDGES[bi] + 0.6 * W0
        hi = (L - 0.004 * F) if bi == 4 else BAND_EDGES[bi + 1] - 0.6 * W0
        nr = max(1, int(round((hi - lo) / ring_dt)))
        for i in range(nr + 1):
            t = min(hi, max(lo, lo + (hi - lo) * (i + nrng.uniform(-0.35, 0.35)) / nr))
            Rb = R * scale_at(t)
            for j in range(per_ring):
                ang = 2 * math.pi * (j + nrng.uniform(0, 1)) / per_ring
                radial = math.cos(ang) * E1 + math.sin(ang) * E2
                tang = -math.sin(ang) * E1 + math.cos(ang) * E2
                r0 = (ROOT_FR if t >= 0 else 0.80) * Rb      # in front of t = 0 the roots sit on the bowl rim
                p0 = E + A * t + radial * r0
                length = Rb * nrng.uniform(0.95, 1.08) - r0
                fe = max(0.0, (t - (L - 0.14 * F)) / (0.14 * F)) if bi == 4 else 0.0     # far-end splay
                ax_t = nrng.normal(0, 0.025) + 0.55 * fe * fe
                lo_ax = -1e9 if bi == 0 else (lo - t) / length
                hi_ax = 1e9 if bi == 4 else (hi - t) / length
                ax_t = min(hi_ax, max(lo_ax, ax_t))
                d = nrm(radial + A * ax_t + tang * nrng.normal(0, 0.05))
                curl = (tang * nrng.normal(0.05, 0.035)) * length
                S_side.add(p0, d, length * (1.0 - 0.12 * fe), W0 * nrng.uniform(0.75, 1.25), curl, bi, nrng.uniform(0.88, 1.06))
    # (b) near face: fibres rooted on the end annulus behind the connector, splaying out and forward to the bowl rim at -DL
    S_face = Strands()
    n_face = int(os.environ.get("RV2_FACE", "4400"))
    for j in range(n_face):
        ang = nrng.uniform(0, 2 * math.pi)
        radial = math.cos(ang) * E1 + math.sin(ang) * E2
        tang = -math.sin(ang) * E1 + math.cos(ang) * E2
        r0 = nrng.uniform(0.78 * R_CON, R_CORE * 0.98)
        t0 = nrng.uniform(0.004, 0.05) * F
        rho = R * min(1.04, 0.42 + 0.62 * nrng.uniform(0, 1) ** 0.55)      # tip radius (more tips near the rim)
        t_tip = -DL * min(1.0, max(0.0, (rho - R_CON) / (R - R_CON))) ** 1.4 + nrng.normal(0, 0.012 * F)
        tip = E + A * t_tip + radial * rho
        p0 = E + A * t0 + radial * r0
        vec = tip - p0
        length = float(np.linalg.norm(vec)); d = vec / length
        curl = (tang * nrng.normal(0.05, 0.04) + radial * nrng.normal(0, 0.01)) * length
        S_face.add(p0, d, length, W0 * nrng.uniform(0.75, 1.2), curl, 0, nrng.uniform(0.88, 1.06))
    # (c) far face: rounded far end (pink)
    S_far = Strands()
    n_far = int(os.environ.get("RV2_FAR", "1400"))
    for j in range(n_far):
        ang = nrng.uniform(0, 2 * math.pi)
        radial = math.cos(ang) * E1 + math.sin(ang) * E2
        tang = -math.sin(ang) * E1 + math.cos(ang) * E2
        r0 = nrng.uniform(0.0, R_CORE * 0.95)
        p0 = E + A * (L - 0.01 * F) + radial * r0
        Rf = R * BSCALE[4]
        rho = Rf * min(0.98, 0.15 + 0.85 * nrng.uniform(0, 1) ** 0.6)
        t_tip = L + 0.085 * F * (1.0 - (rho / Rf) ** 2.2) + nrng.normal(0, 0.01 * F)
        tip = E + A * t_tip + radial * rho
        vec = tip - p0
        length = float(np.linalg.norm(vec)); d = vec / length
        curl = tang * nrng.normal(0.04, 0.03) * length
        S_far.add(p0, d, length, W0 * nrng.uniform(0.75, 1.2), curl, 4, nrng.uniform(0.88, 1.05))
    for nm, S in (("VR_RollerV2_Brush_FibresBody", S_side), ("VR_RollerV2_Brush_FibresFace", S_face), ("VR_RollerV2_Brush_FibresFar", S_far)):
        # keep every mesh below 65k vertices (16-bit indices on mobile): split into chunks of 9000 strands
        per = 9000
        for c0 in range(0, S.count, per):
            Sc = Strands()
            Sc.V = S.V[c0 * 7:(c0 + per) * 7]; Sc.VC = S.VC[c0 * 7:(c0 + per) * 7]; Sc.UV = S.UV[c0 * 7:(c0 + per) * 7]
            Sc.F = [tuple(i - c0 * 7 for i in f) for f in S.F[c0 * 6:(c0 + per) * 6]]
            Sc.FM = S.FM[c0 * 6:(c0 + per) * 6]
            Sc.count = min(per, S.count - c0)
            fib_objs.append(Sc.build(nm + ("" if c0 == 0 else "_%d" % (c0 // per + 1))))
        fib_count += S.count
else:
    # blocking mode: solid envelope with band materials (bowl near end)
    env = MB("VR_RollerV2_Brush_Envelope")
    for nm in ("P", "W", "C"):
        env.mi(BAND_MAT[nm])
    prof = [(0.0, -0.005 * F), (R_CON, -0.005 * F), (R, -DL)] + [(R, BAND_EDGES[0] + (L + DL) * i / 60) for i in range(1, 61)] + [(R * 0.7, L + 0.07 * F), (0.0, L + 0.09 * F)]
    bm = env.bm
    rings = []
    for i in range(48):
        ang = 2 * math.pi * i / 48
        rings.append([bm.verts.new(B(ring_pt(t, r, ang))) for r, t in prof])
    for i in range(48):
        a, b = rings[i], rings[(i + 1) % 48]
        for j in range(len(prof) - 1):
            k = j + 1
            f = bm.faces.new((a[j], a[k], b[k], b[j]))
            tm = 0.5 * (prof[j][1] + prof[k][1])
            f.material_index = env.mi(BAND_MAT[BAND_CLS[band_of(tm)]])
    fib_objs.append(env.finish(H))

# ------------------------------------------------------------------ finish solids, hierarchy
o_hub = hub.finish(H)
o_con = con.finish(H)
o_arm = arm.finish(H)
o_und = und.finish(H, under_cols)
root = bpy.data.objects.new("VR_RollerV2", None)
root.empty_display_type = 'ARROWS'; root.empty_display_size = 0.3
scene.collection.objects.link(root)
root.location = B(H)
parts = [o_und] + fib_objs + [o_hub, o_con, o_arm]
bpy.context.view_layer.update()
for ob in parts:
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
marker = bpy.data.objects.new("VR_RollerV2_AxisMarker", None)
marker.empty_display_type = 'SINGLE_ARROW'; marker.empty_display_size = 0.25
scene.collection.objects.link(marker)
marker.location = B(H + A * 1.0)
bpy.context.view_layer.update()

tris = {}
for ob in parts:
    me = ob.data
    me.calc_loop_triangles()
    tris[ob.name] = len(me.loop_triangles)
TRI_TOTAL = sum(tris.values())
print("CHECK triangles", TRI_TOTAL, tris)
print("CHECK fibres", fib_count, "build s", round(time.time() - T0, 1))

# ------------------------------------------------------------------ numbers for the lead (Unity world)
far_c = E + A * L
centre = E + A * (0.5 * (L - DL))
info = {
    "tag": TAG, "K": K,
    "hub_point": [round(float(x), 4) for x in H], "axis": [round(float(x), 5) for x in A],
    "brush_end_face_centre_t0": [round(float(x), 4) for x in E], "brush_far_end_centre": [round(float(x), 4) for x in far_c],
    "brush_centre": [round(float(x), 4) for x in centre], "brush_length_tips": round(float(L + DL + 0.085 * F), 4),
    "brush_body_length_t0_to_far": round(float(L), 4), "near_splay_DL": round(float(DL), 4),
    "tip_radius": round(float(R), 4), "core_radius": round(float(R_CORE), 4),
    "band_radius_scales": BSCALE, "undercoat_radius_fraction": UND, "side_fibre_root_fraction": ROOT_FR,
    "band_shift_vs_envelope_fit": BAND_SHIFT,
    "max_tip_radius": round(float(R * max(BSCALE) * 1.08), 4),
    "hub_radius": round(float(R_HUB), 4), "connector_radius": round(float(R_CON), 4),
    "band_edges_t_from_E": [round(float(x), 4) for x in BAND_EDGES], "band_classes": BAND_CLS,
    "arm_attach": [round(float(x), 4) for x in P_attach], "arm_top_mount": [round(float(x), 4) for x in p_end],
    "triangles": TRI_TOTAL, "tris_by_object": tris, "fibres": fib_count,
}
# lowest bristle tip + clearance vs the track centreline (layout v5)
pts = [(p["x"], p["y"], p["z"]) for p in json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]]
def hdist(q):
    best = 1e9
    for i in range(1, len(pts)):
        a = np.array([pts[i - 1][0], pts[i - 1][2]]); b = np.array([pts[i][0], pts[i][2]])
        ab = b - a; t = max(0.0, min(1.0, float((np.array([q[0], q[2]]) - a) @ ab / (ab @ ab))))
        best = min(best, float(np.linalg.norm(np.array([q[0], q[2]]) - (a + t * ab))))
    return best
low = []
for t in np.linspace(-DL, L + 0.08 * F, 30):
    rr = R * 1.08 * scale_at(min(t, L)) if t >= 0 else R * 1.04       # side-fibre tips reach 1.08 x the band radius
    for ang in np.linspace(0, 2 * math.pi, 48, endpoint=False):
        q = ring_pt(t, rr, ang)
        low.append((q[1], hdist(q)))
low = np.array(low)
near = low[low[:, 1] < 1.2]
info["lowest_tip_y"] = round(float(low[:, 0].min()), 3)
info["lowest_tip_y_within_1p2m_of_centreline"] = round(float(near[:, 0].min()), 3) if len(near) else None
info["min_horizontal_distance_to_centreline"] = round(float(low[:, 1].min()), 3)
LIFT = 0.85                                            # vr2_config spin.lift (y) reached 0.35 s after the run starts
info["water_y"] = 0.034
info["lowest_tip_above_water_rest"] = round(info["lowest_tip_y"] - 0.034, 3)
info["lowest_tip_above_water_lifted_0p85"] = round(info["lowest_tip_y"] + LIFT - 0.034, 3)
print("CHECK clearance", info["lowest_tip_y"], info["lowest_tip_y_within_1p2m_of_centreline"], info["min_horizontal_distance_to_centreline"],
      "above water rest / lifted", info["lowest_tip_above_water_rest"], info["lowest_tip_above_water_lifted_0p85"])

# projected anchors (normalized u, v from the top-left)
anch = {"hub_cap": H, "end_face_centre": E, "near_rim_centre": E - A * DL, "far_end_centre": far_c,
        "arm_attach": P_attach, "collar": p_collar}
info["projected"] = {k: [round(proj(v)[0], 4), round(proj(v)[1], 4)] for k, v in anch.items()}

# ------------------------------------------------------------------ camera (verified both ways)
cd = bpy.data.cameras.new("PV_CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0
cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd)
scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 864, 100
bpy.context.view_layer.update()
ver = []
for nm, P in [("runner_s8.69", np.array([0.88, 0.034, 10.3])), ("hub", H), ("far", far_c), ("door_s14", np.array([1.67, 0.034, 15.66]))]:
    co = world_to_camera_view(scene, cam, B(P))
    u_f, v_f, _ = proj(P)
    ver.append((nm, round(co.x, 4), round(1 - co.y, 4), round(u_f, 4), round(v_f, 4)))
print("VERIFY camera (name, blender u, v, formula u, v)", ver)
info["camera_verify"] = ver

# ------------------------------------------------------------------ materials (preview) and render
def set_engine():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng
            return eng
        except TypeError:
            continue
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32
    return 'CYCLES'


ENG = set_engine()
try:
    scene.eevee.taa_render_samples = 48
except Exception:
    pass
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'


def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return nt


def pv_fibre(m, rim=0.16):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.62
    for k, v in (("Sheen Weight", 0.12), ("Sheen Roughness", 0.4), ("Specular IOR Level", 0.25)):
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    ms = nt.nodes.new("ShaderNodeMath"); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = rim; ms.inputs[2].default_value = 0.06
    nt.links.new(pw.outputs[0], ms.inputs[0])
    if "Emission Color" in bs.inputs:
        nt.links.new(at.outputs["Color"], bs.inputs["Emission Color"])
        nt.links.new(ms.outputs[0], bs.inputs["Emission Strength"])
    nt.links.new(bs.outputs[0], out.inputs[0])


def pv_simple(m, rgba, metal, rough, coat=0.0, emis=0.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = rgba
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
    if emis > 0 and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = rgba; bs.inputs["Emission Strength"].default_value = emis
    nt.links.new(bs.outputs[0], out.inputs[0])


def pv_flat(m, rgb):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1); em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])


def preview_look():
    for nm in BAND_MAT.values():
        pv_fibre(mat(nm))
    pv_simple(mat(GOLD), (*srgb2lin((0.98, 0.74, 0.34)), 1), 1.0, 0.22, coat=0.3, emis=0.06)
    pv_simple(mat(LAV), (*srgb2lin((0.74, 0.58, 0.92)), 1), 0.0, 0.28, coat=0.5, emis=0.05)


def label_look():
    flat = {"VRM_RollerV2Pink": (1, 0, 0), "VRM_RollerV2White": (0, 1, 0), "VRM_RollerV2Cyan": (0, 0, 1), GOLD: (1, 1, 0), LAV: (1, 0, 1)}
    for nm, c in flat.items():
        pv_flat(mat(nm), c)


world = bpy.data.worlds.new("PV_World")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")


def light(name, kind, loc_u, aim_u, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
    lo.location = B(loc_u)
    lo.rotation_euler = (B(aim_u) - B(loc_u)).to_track_quat('-Z', 'Y').to_euler()
    return lo


ctr = E + A * 0.3 * L
lights = [light("PV_Key", 'AREA', ctr + np.array([-1.6, 2.4, -2.2]) * F, ctr, 600 * F * F, 2.5 * F, (1.0, 0.93, 0.95)),
          light("PV_Fill", 'AREA', C + np.array([0.3, 0.6, 0.0]), ctr, 300 * F * F, 3.0, (0.85, 0.85, 1.0)),
          light("PV_Rim", 'AREA', ctr + np.array([1.8, 1.2, 2.6]) * F, ctr, 500 * F * F, 2.0 * F, (0.8, 0.7, 1.0))]


def render(path, w, h, cam_obj, samples=48):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y = w, h
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


marker.hide_render = True; root.hide_render = True
preview_look()
bg.inputs["Color"].default_value = (*srgb2lin((0.16, 0.10, 0.24)), 1)
bg.inputs["Strength"].default_value = 1.0
render(CAP + "/%s_preview.png" % TAG, 1536, 864, cam)

if DO_3Q:
    # second angle (3D proof): from the track side, front-right and a little above the roller
    side = nrm(np.array([-A[2], 0.0, A[0]]))
    if side @ (C - ctr) < 0:
        side = -side
    p3 = ctr + (2.9 * side + 0.8 * UP - 1.3 * A) * F
    cd3 = bpy.data.cameras.new("PV_3Q"); cd3.lens = 28.0; cd3.sensor_fit = 'HORIZONTAL'; cd3.sensor_width = 36.0
    c3 = bpy.data.objects.new("PV_3Q", cd3); scene.collection.objects.link(c3)
    c3.location = B(p3)
    look_at = ctr + UP * 0.25 * F
    c3.rotation_euler = (B(look_at) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(CAP + "/%s_3q.png" % TAG, 960, 540, c3, samples=32)

if DO_LABEL:
    for lo in lights:
        lo.hide_render = True
    label_look()
    bg.inputs["Color"].default_value = (0, 0, 0, 1)
    scene.render.filter_size = 0.01
    render(CAP + "/%s_label.png" % TAG, 1536, 864, cam, samples=1)
    scene.render.filter_size = 1.5
    for lo in lights:
        lo.hide_render = False

json.dump(info, open(CAP + "/%s_info.json" % TAG, "w"), indent=1)
print("CHECK info", json.dumps({k: info[k] for k in ("hub_point", "axis", "brush_centre", "tip_radius", "brush_length_tips", "projected")}))

# ------------------------------------------------------------------ FBX (only the roller group)
if DO_EXPORT:
    preview_look()
    # the three band materials only drive the label render; the colour lives in the vertex colours, so every spinning brush
    # mesh gets ONE fibre material (one draw call per mesh chunk in Unity)
    fib_mat = mat("VRM_RollerV2Fibre")
    pv_fibre(fib_mat)
    for ob in fib_objs + [o_und]:
        me = ob.data
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        me.materials.clear()
        me.materials.append(fib_mat)
        me.update()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root, marker] + parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    path = OUT_DIR + "/" + FBX_NAME
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
              apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
              bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='LINEAR')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    print("EXPORTED", path, "objects", len(parts) + 2, "tris", TRI_TOTAL)
    # round trip: re-import and compare world bounds (Blender space) per object
    ref = {ob.name: [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box] for ob in parts}
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    worst = 0.0
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name not in ref:
            continue
        bb = [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
        mn0 = np.min(np.array(ref[ob.name]), 0); mx0 = np.max(np.array(ref[ob.name]), 0)
        mn1 = np.min(np.array(bb), 0); mx1 = np.max(np.array(bb), 0)
        worst = max(worst, float(np.abs(mn0 - mn1).max()), float(np.abs(mx0 - mx1).max()))
    roots = [o.name for o in bpy.data.objects if o.parent is None]
    print("VERIFY fbx round trip: max world-bounds error", round(worst, 5), "m; top-level nodes", roots)
print("DONE", round(time.time() - T0, 1), "s")
