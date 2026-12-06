# ROLLER V8 DENSE (owner 12-05 18:50 crop 02, lead 61d50895): copy of roller_v3_b9_pastel.py (b9 = the in-game roller) with the
# brush body changed to read as his THICK CONTINUOUS banded cylinder: his band order P | thin W | C | W | P measured on crop 02
# (band_t.py), opaque undercoat raised so neighbouring bands touch, shallower notches, fatter tapered soft tufts, root-to-tip +
# crevice occlusion baked into the vertex colours (his roots V .73 vs b9 .94), pastel colours sampled from his crop. Same object
# names / hub / axis as b9 (the "spin" config keeps working); FBX -> RollerV8/VR_RollerV8.fbx, previews -> Captures/opening_1205/brush/work.
# Run: RV3_TAG=v8a RV3_LABEL=1 bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v8_dense.py <log>   (RV3_EXPORT=1 writes the FBX)
# ---- b9 header below ----
# VR_S1 opening screen - ROLLER V3: the giant fluffy striped washing roller as STACKED FLUFFY BRUSH DISCS made of clumped
# tufts + the gold support assembly (flat-faced gold hub cylinder with boss + ring groove, larger bevelled lavender disc,
# thick gold arm with a collar) - owner 12-02 05:51: "Correct the fluffy roller's orientation, proportions, denser pink fibers
# and gold support assembly." (builder for lead 8d97ec33; roller_v2.py stays untouched).
# Run:  RV3_TAG=b1 bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v3.py roller_v3
#   env: RV3_TAG (preview tag), RV3_EXPORT=1 (write the FBX), RV3_FIT (fit json, default Captures/vr_s1/roller_v3/tools/fit_p0.json),
#        RV3_FACE / RV3_SIDE / RV3_FAR (tuft counts), RV3_SPT (strands per tuft), RV3_LABEL=0, RV3_3Q=0, RV3_PROBE=1 (clearance
#        to the neighbour assets, read-only FBX imports), RV3_UND (undercoat radius / band radius), RV3_RC (side tuft root radius
#        / band radius), RV3_TIP (side tip radius scale), RV3_BSCALE (5 per-band radius scales on top of the fit)
#        b5: RV3_SW (strand ring radius), RV3_FM (widest ring position), RV3_CONV (tip/root offset range), RV3_SPLAY (stray strands)
#        b6: soft locks RV3_LW / RV3_LWW / RV3_LWF (lock radii side / white / face), RV3_FFLAT, RV3_LS / RV3_LR (ring positions / radii),
#            RV3_CURL, RV3_PNB (proxy-normal weight), RV3_VJ (per-lock value spread), RV3_ESPL (lean toward white rings), RV3_WMUL
#
# Placement is MEASURED: Captures/vr_s1/roller_v3/tools/fit_v3.py ray-marches a coaxial hub + disc + 5 rounded band discs + flat
# near fan through the LOCKED compare camera and fits axis / hub / disc / band lengths / band radii to the colour classes of the
# owner's scenery-only approved frame; the hub face centre stays at v2's hub depth (3.5947 m along the camera forward).
# Coordinates are authored in UNITY WORLD metres (x right, y up, z forward) and converted with B(u) = (-x, -z, y) exactly like
# roller_v2.py; the lead places the FBX at pos 0 / rot 0 / scale 1. Hierarchy: top-level empty VR_RollerV3 at the HUB POINT
# (children VR_RollerV3_Brush_* spin, VR_RollerV3_Mount_* stay fixed; every child's origin = the hub point) plus a second
# top-level empty VR_RollerV3_AxisMarker one metre along the spin axis.
import bpy, bmesh, math, json, os, time
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
CAP_IN = ROOT + "/Captures/vr_s1/roller_v3"          # v8: measured fit inputs (read-only)
CAP = ROOT + "/Captures/opening_1205/brush"          # v8: info json + previews
WORK = CAP + "/work"
OUT_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV8"
B9_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
FBX_NAME = os.environ.get("RV3_FBX", "VR_RollerV8.fbx")   # b8: NEW versioned file (VR_RollerV3.fbx = b7 untouched)
TAG = os.environ.get("RV3_TAG", "v8")
DO_EXPORT = os.environ.get("RV3_EXPORT", "0") == "1"
DO_LABEL = os.environ.get("RV3_LABEL", "0") == "1"
DO_3Q = os.environ.get("RV3_3Q", "0") == "1"
DO_PROBE = os.environ.get("RV3_PROBE", "0") == "1"
FIT_PATH = os.environ.get("RV3_FIT", CAP_IN + "/tools/fit_p0.json")
# b5 (Unity it108 read cotton-candy fuzz): fewer, THICKER strands per tuft (6 instead of 8) that keep their width to ~70 % of the
# length (blade, then a short defined taper) instead of a spindle that is thin over its outer half; near-parallel strands (no
# converging cones), no stray splay hairs, every tip inside the band envelope; opaque undercoat a little larger (0.90).
# b6 (owner 12-02 11:31 P3: "soft bristles", coherent locks, not shredded hair; Unity it111 too magenta + patchy): every tuft is ONE
# soft rounded lock (section 5), fewer + fuller (final: face 1100 / side 3900 / far 300 locks, 30 tris each), clean band colours.
# b7 (owner P3 after Unity it121: fat short locks read as hard dahlia petals with dark holes, pinks pale, cyan electric, jagged bands):
# LONG THIN STRAIGHT 3-sided bristle spikes (base r .008-.011, pointed tip, exposed length > 2 x b6) in clumps of 3-5 (+-6 deg tilt,
# length .88-1.0), undercoat pulled in to .60 (opaque behind), ALL normals = band-envelope proxy normals, colour fully BAKED in vertex
# colours (root -> body -> lighter tip x soft whole-brush light), exported sRGB for Unity BWK/VRBaked; band edges clamped straight.
# Defaults below = b7 (b6 = work_roller_v3_b6_backup.py).
# b9 (owner 20:57 PART 4 + audit it182 A01 / A02; agent blender:roller-b9): band order near -> far = pink face + PINK band, cyan .33 m,
# ONE thick creamy white .27 m, far pink (no near white band); shorter, wider, opaque bristles with ROUNDED tips (3 rings, last ring at
# .93 x .55 = blunt dome tip), tufts = clumps whose centre bristles are longest (dome, +-10 % length), undercoat raised to .80 so
# no dark gaps, per-ring longitudinal value streaks (fibre texture without extra strands), whites reachable at _Gain 1.8, hub +
# lavender collar radii x .75 (pink face fan shows from further in); clearance cut + it155 radius cap UNCHANGED.
# SW / FM / CONV / SPLAY / SPT below are b5 leftovers (unused by the b6 locks; b5 = work_roller_v3_b5_backup.py).
N_FACE = int(os.environ.get("RV3_FACE", "5000"))
N_SIDE = int(os.environ.get("RV3_SIDE", "15000"))
N_FAR = int(os.environ.get("RV3_FAR", "800"))
SPT = 1
SW = float(os.environ.get("RV3_SW", "0.0135"))            # strand ring radius (b4 0.0108-0.0112)
FM = float(os.environ.get("RV3_FM", "0.70"))              # widest ring at FM of the length (b4 0.40-0.42)
CONV = tuple(json.loads(os.environ.get("RV3_CONV", "[0.82, 1.0]")))   # tip offset / root offset (b4 0.60-0.90 = cones)
SPLAY = float(os.environ.get("RV3_SPLAY", "0.0"))          # stray splay strands (b4 0.06)
UND = float(os.environ.get("RV3_UND", "0.77"))   # v8: opaque undercoat up -> no see-through gaps between bands   # b9: opaque undercoat close under the tips
RC = float(os.environ.get("RV3_RC", "0.58"))     # b9: shorter bristles (roots further out)
TIPS = float(os.environ.get("RV3_TIP", "0.995"))   # b8: 1.025 -> .995 so no fibre reaches lower over the path than the it155 roller
nrng = np.random.default_rng(1202)
os.makedirs(WORK, exist_ok=True)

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


def Bn(a):
    """numpy (N,3) Unity -> Blender"""
    a = np.asarray(a, float)
    return np.stack([-a[:, 0], -a[:, 2], a[:, 1]], 1)


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------------ measured fit -> world
fit = json.load(open(FIT_PATH))
P_ = fit["params"]
A = nrm(fit["axis"])                       # spin axis (hub face -> far end), Unity world
H = np.array(fit["hub_point"])             # HUB POINT = centre of the gold cap face (root empty, spin pivot)
RH, LH, RD, DD, DL = P_["rh"], P_["lh"], P_["rd"], P_["dd"], P_["DL"]
HUBS = float(os.environ.get("RV3_HUBS", "0.75"))   # b9: hub + lavender collar radii (audit A02: ~1.6x too large on it182)
RH, RD = RH * HUBS, RD * HUBS
EDG = np.array(P_["edges"], float)        # band edges along the axis from the hub face (e0 = near fan rim, e5 = far end)
# b3: the approved cyan runs further toward the far end (top C>W at u .545 / bottom C>P at .504 vs b2 .526 / .490) -> cyan / far
# white edges moved +0.10 / +0.08 m (override RV3_EDGES = 6 values)
# b5: the approved shows NARROW white rings and a broad cyan band (b5a cyan top W>C .502 .. C>W .531 vs approved P>C .498 .. C>W
# .545, bottom .471 .. .494 vs .453 .. .504) -> near pink -0.02, near white 0.070 -> 0.045 m, cyan +0.115 m, far white 0.083 -> 0.063 m
# (b4 = fit + [0, 0, 0, .10, .08, 0]); whites less proud (1.17 / 1.16 -> 1.10 / 1.10), cyan a little fuller (1.03 -> 1.06)
EDG = np.array(json.loads(os.environ.get("RV3_EDGES", json.dumps([EDG[0], 0.505, 0.55, 0.93, 1.00, EDG[5]]))), float)   # b9: face pink .19 / pink .21 / cyan .30 / white .33 / far pink .36 m (approved centre line: cyan t ~.69-1.03, b9/band_probe.py)   # b8: near white .08 / cyan .50 / far white .125 m (b7 .046 / .596 / .063)
RK = np.array(P_["R"], float) * np.array(json.loads(os.environ.get("RV3_BSCALE", "[1.0, 1.10, 0.98, 1.18, 0.94]")), float)
MM, MF = P_["m"], P_["mf"]
MM = float(os.environ.get("RV3_MM", "0.955"))   # v8: shallow notches = bands touch   # b9: a little more notch = distinct rounded disc rings   # b8: shallower notches between the band discs (b7 fit .862) = fuller rounded cylinder
TB = LH + DD                               # brush end-face plane (fan roots, just behind the disc)
E1 = nrm(np.cross(UP, A))
E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2
BAND_CLS = ["P", "W", "C", "W", "P"]   # v8: his order (thin white ring after the face pink)   # b9: no near white band
BAND_MAT = {"P": "VRM_RollerV3Pink", "W": "VRM_RollerV3White", "C": "VRM_RollerV3Cyan"}
GOLD, GOLDF = "VRM_Gold", "VRM_GoldFace_label"
DISC, RING = "VRM_RollerV3Disc", "VRM_RollerV3DiscRing"


def ring_pt(t, r, ang):
    return H + A * t + r * (math.cos(ang) * E1 + math.sin(ang) * E2)


def profile(t):
    """outer (tip) radius of the brush at axial t (numpy) + band index - identical to fit_v3.py"""
    t = np.asarray(t, float)
    bi = (t >= EDG[1]).astype(int) + (t >= EDG[2]) + (t >= EDG[3]) + (t >= EDG[4])
    lo, hi = EDG[bi], EDG[bi + 1]
    x = np.clip((t - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    shape = 1 - (1 - MM) * (2 * x - 1) ** 2
    shape = np.where((bi == 0) & (x < 0.5), 1.0, shape)
    far = (bi == 4) & (x > 0.5)
    shape = np.where(far, np.sqrt(np.clip(1 - (1 - MF) * ((x - 0.5) / 0.5) ** 2, 0, 1)), shape)
    return RK[bi] * shape, bi


def band_of(t):
    return int((t >= EDG[1]) + (t >= EDG[2]) + (t >= EDG[3]) + (t >= EDG[4]))


def face_t(rho):
    """axial position of the near-face fan surface at radius rho (flat fan, rim slightly forward by DL)"""
    return TB - DL * np.clip((np.asarray(rho, float) - RD) / max(RK[0] - RD, 1e-3), 0, 1) ** 1.4


# colours per BAND (sRGB). Measured approved medians (m_v3.json): near pink face #EF73B9 (H325 S.52) on the approved WITH
# mascot / #F654B4 (H325 S.64) scenery-only, lit top tips #FBA5DD, cyan #79C5E6 (H197 S.47) / #45CFF6 (H192 S.71), whites
# #EACFF0 / #F7D5F7, far pink #F590CF / #F375B8. Unity it99 shifted the v2 pink by ~-12 deg hue (toward violet) and ~-0.07..0.1
# saturation under the hall light -> the albedo sits a little warmer / more saturated than the target.
# b4 (Unity it106 read muddy bands): NO dark roots / undercoat any more (mid-tone band colours show between the tufts), saturated
# sky-cyan (mid H197 S.87, tips S.58 instead of near-white), lavender-tinted whites (S ~.23, were ~.18 and rendered pure white).
# b5 (it108 still washed: tips (1, .66, .85) whitened the outer half of every pink / cyan strand): tips only a little lighter than
# the band colour (pink tip S~.55, cyan tip S~.64), hot pink mid H~335 S.75 (Unity pulls ~-10 deg toward violet), sky-cyan mid
# H200 S.83, BRIGHT white rings with only a light lavender tint (S .14 mid / .08 tip), undercoat = band colour x ~.85 (soft root).
# b6 (Unity it111 vs approved WITH mascot: near pink H319 S.73 vs H325 S.52, lit top tips S.70 vs .34, far pink S.49 vs .35,
# cyan H193 S.61 (approved .47 / scenery-only .71 = fine), whites S.11 vs .15): Unity keeps the albedo saturation (~x1.0 near,
# ~x0.7 far) and pulls pink hue ~-15 deg -> pink albedo H~340 S.56 near / S.50 far, roots darker + more saturated (value ~x.78),
# tips only a little lighter (S ~.40, never white); whites a touch more lavender (S .17); cyan unchanged from b5.
# b7: BAKED on-screen sRGB colours (owner targets, BWK/VRBaked displays the vertex colour directly): root ~45 % darker + more saturated
# -> body -> lighter tip; "under" = undercoat (= root, sits behind the bristles). Far pink = near pink.
def _c(*v):
    return tuple(x / 255.0 for x in v)


# b8 (batch A audit): the b7 FBX held LINEAR numbers (the Blender 5.3 FBX exporter writes the FLOAT_COLOR values raw despite
# colors_type 'SRGB'), BWK/VRBaked (_VCSRGB 1) linearised them a SECOND time, and the hall post (Neutral tonemap, exposure -.15,
# contrast 22, saturation 12) then made raspberry (213,22,98) + blue (0,150,215) (model Captures/vr_s1/roller_v3/b8/post_model.py
# reproduces both). b8: the palette below = the wanted SCREEN colours (approved medians), baked light applied in screen space, then
# enc() inverts the Unity chain (pow 2.2 x _Gain VC_GAIN -> URP post) per vertex and writes the sRGB-encoded number the FBX must
# hold; attribute "PV" = predicted Unity screen colour (linear) for the Blender preview only (removed before the export).
_PK = {"root": _c(*json.loads(os.environ.get("RV8_PR", "[200, 90, 156]"))), "mid": _c(240, 126, 192), "tip": _c(252, 188, 232), "under": _c(*json.loads(os.environ.get("RV8_PU", "[205, 96, 160]")))}   # v8: his crop 02 root (185,94,159) / mid (240,131,198) / tip (250,186,234)
_PK_b9 = {"root": _c(214, 92, 160), "mid": _c(244, 124, 190), "tip": _c(250, 164, 214), "under": _c(226, 104, 172)}   # b9 (approved 243,129,195)   # b8 final (b8a tips read pale on the face)
_WH = {"root": _c(222, 184, 220), "mid": _c(246, 222, 246), "tip": _c(254, 244, 254), "under": _c(206, 166, 206)}   # v8: his W root (230,193,225) mid (246,219,244) tip (252,241,253)   # b9 creamy (approved 249,223,248)
_CY = {"root": _c(64, 140, 190), "mid": _c(110, 182, 224), "tip": _c(170, 232, 250), "under": _c(56, 124, 176)}   # v8: his C root (88,159,199) mid (121,186,223) tip (174,235,249)   # b9 (approved 115,191,227 S .49)   # b8 final (b8a cyan median 137,190,225 = too pale)
BCOL = [_PK, _WH, _CY, _WH, _PK]
VC_GAIN = float(os.environ.get("RV3_GAIN", "1.8"))   # b9: whites cap 243 at 1.8 (236 at 1.5, b9/gain_cap.py)      # Unity VRM_RollerV3Fibre _Gain for b8 (Neutral tonemap caps 1.0 at 217/255)
POST = dict(exposure=-0.15, contrast=22.0, saturation=12.0)   # cfg['post'] it155


def _l2s(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _lin2logc(x):
    return np.where(x > 0.011361, 0.244161 * np.log10(5.555556 * x + 0.047996) + 0.386036, 5.301883 * x + 0.092819)


def _logc2lin(x):
    return np.where(x > 5.301883 * 0.011361 + 0.092819, (10 ** ((x - 0.386036) / 0.244161) - 0.047996) / 5.555556, (x - 0.092819) / 5.301883)


def _neutral(x):
    def cv(v, a=.2, b=.29, c=.24, d=.272, e=.02, f=.3):
        return ((v * (a * v + c * b) + d * e) / (v * (a * v + b) + d * f)) - e / f
    ws = 1.0 / cv(5.3)
    return cv(x * ws) * ws


def unity_screen_lin(fbx01):
    """FBX vertex value (sRGB-encoded 0..1) -> predicted LINEAR screen colour (VRBaked pow 2.2 x gain -> URP post)"""
    x = np.maximum(np.asarray(fbx01, float), 0) ** 2.2 * VC_GAIN * 2 ** POST["exposure"]
    x = np.maximum(_logc2lin((_lin2logc(x) - 0.4135884) * (1 + POST["contrast"] / 100) + 0.4135884), 0)
    lum = (x * np.array([0.2126, 0.7152, 0.0722])).sum(-1, keepdims=True)
    x = np.maximum(lum + (1 + POST["saturation"] / 100) * (x - lum), 0)
    return np.clip(_neutral(x), 0, 1)


def enc(screen01):
    """wanted sRGB screen colour (0..1, N x 3) -> FBX value (sRGB-encoded 0..1) by fixed-point inversion of unity_screen_lin"""
    t = np.clip(np.asarray(screen01, float), 0, 1); v = t.copy()
    for _ in range(45):
        v = np.clip(v + 0.7 * (t - _l2s(unity_screen_lin(v))), 0, 1)
    return v

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


def set_col(me, data=None):
    attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    n = len(me.loops)
    attr.data.foreach_set("color", np.ones(n * 4, np.float32) if data is None else data)
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    # b8: preview-only attribute = predicted Unity screen colour (linear); removed before the FBX export
    pv = me.color_attributes.new("PV", 'FLOAT_COLOR', 'CORNER')
    if data is None:
        pv.data.foreach_set("color", np.ones(n * 4, np.float32))
    else:
        d4 = np.asarray(data, np.float32).reshape(-1, 4).copy()
        d4[:, :3] = unity_screen_lin(_l2s(d4[:, :3]))            # attribute is linear; FBX / Unity get its sRGB encoding
        pv.data.foreach_set("color", d4.ravel())
    me.color_attributes.active_color = attr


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

    def finish(self, origin_u, colfn=None, recalc=True):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = B(origin_u)
        for v in bm.verts:
            v.co -= o
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(mat(mn))
        set_col(me, None if colfn is None else colfn(me))
        try:
            me.shade_smooth()
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
        ob = bpy.data.objects.new(self.name, me)
        scene.collection.objects.link(ob)
        ob.location = o
        return ob


def revolve(mb, profile_pts, segs, mname, closed=False, mat_fn=None):
    """revolve [(rho, t), ...] (t along A from the hub face) around the axis. closed=False: open profile (poles on the axis
    allowed). mat_fn(t_mid, rho_mid) -> material name per face (optional)."""
    bm = mb.bm
    idx = mb.mi(mname)
    rings = []
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        rings.append([bm.verts.new(B(ring_pt(t, r, ang))) for r, t in profile_pts])
    n = len(profile_pts)
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            if profile_pts[j][0] < 1e-9 and profile_pts[k][0] < 1e-9:
                continue
            if profile_pts[j][0] < 1e-9:
                f = bm.faces.new((a[j], a[k], b[k]))
            elif profile_pts[k][0] < 1e-9:
                f = bm.faces.new((a[j], a[k], b[j]))
            else:
                f = bm.faces.new((a[j], a[k], b[k], b[j]))
            if mat_fn is not None:
                f.material_index = mb.mi(mat_fn(0.5 * (profile_pts[j][1] + profile_pts[k][1]), 0.5 * (profile_pts[j][0] + profile_pts[k][0])))
            else:
                f.material_index = idx


def sweep(mb, path, radii, mname, segs=24, caps=True):
    """tube along a Unity-space polyline with per-point radii (parallel transport frames)."""
    bm = mb.bm
    idx = mb.mi(mname)
    Pp = [np.asarray(p, float) for p in path]
    tans = [nrm(Pp[min(len(Pp) - 1, i + 1)] - Pp[max(0, i - 1)]) for i in range(len(Pp))]
    ref = np.array([1.0, 0, 0]) if abs(tans[0][0]) < 0.9 else np.array([0, 0, 1.0])
    n1 = nrm(np.cross(tans[0], ref))
    rings = []
    for i, p in enumerate(Pp):
        if i > 0:
            n1 = nrm(n1 - tans[i] * float(n1 @ tans[i]))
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


# ------------------------------------------------------------------ 1. MOUNT: gold hub = short fat cylinder, flat cap face toward
# the camera-left with a raised central boss, a groove + raised ring, a chamfered outer lip; barrel back to the disc
r = RH
BH = 0.035                                   # boss height (fit: 0.035 m at 0.5 r_h; approved boss ~0.42 r_h)
RB = 0.44 * r
hub_prof = [(0.0, -BH), (RB - 0.014, -BH), (RB - 0.004, -BH + 0.005), (RB, -BH + 0.014), (RB, -0.006), (RB + 0.008, 0.0),
            (0.56 * r, 0.0), (0.575 * r, 0.006), (0.615 * r, 0.006), (0.63 * r, -0.008), (0.645 * r, -0.013), (0.715 * r, -0.013),
            (0.73 * r, -0.008), (0.745 * r, 0.0), (0.87 * r, 0.0), (0.91 * r, -0.007), (0.955 * r, -0.008), (0.985 * r, -0.002),
            (r, 0.012), (r, 0.030)]
for k in range(1, 9):
    hub_prof.append((r, 0.030 + (LH - 0.045) * k / 8))
hub_prof += [(0.985 * r, LH - 0.006), (0.94 * r, LH), (0.0, LH)]
hub = MB("VR_RollerV3_Mount_Hub")
hub.mi(GOLD); hub.mi(GOLDF)
revolve(hub, hub_prof, 72, GOLD, mat_fn=lambda tm, rm: GOLDF if tm < 0.006 else GOLD)

# ------------------------------------------------------------------ 2. MOUNT: lavender disc (bevelled rim) + violet inner ring
BEV = min(0.030, 0.4 * DD)
disc_prof = [(0.92 * r, LH + DD - 0.004), (0.92 * r, LH + 0.016), (1.02 * r, LH + 0.016), (1.05 * r, LH + 0.012),
             (1.17 * r, LH + 0.010), (1.20 * r, LH + 0.004), (1.23 * r, LH)]
for k in range(0, 7):                        # flat face out to the bevel
    disc_prof.append((1.23 * r + (RD - BEV - 1.23 * r) * (k + 1) / 7, LH))
for k in range(1, 7):                        # quarter-round bevel front edge
    a_ = 0.5 * math.pi * k / 6
    disc_prof.append((RD - BEV + BEV * math.sin(a_), LH + BEV - BEV * math.cos(a_)))
disc_prof += [(RD, LH + DD - 0.010), (RD - 0.008, LH + DD), (0.92 * r, LH + DD)]
disc = MB("VR_RollerV3_Mount_Disc")
disc.mi(DISC); disc.mi(RING)
revolve(disc, disc_prof, 72, DISC, closed=True, mat_fn=lambda tm, rm: RING if rm < 1.215 * r else DISC)

# ------------------------------------------------------------------ 3. MOUNT: thick gold arm from above the frame into the hub top
# measured on the approved (m_v3.json + grid crops): stem ~47 px (u .365-.396) into the barrel top at v ~.10, collar at v ~.045-.07
# (~70 px), thick upper pipe ~62 px whose centre leans right going up (u .380 at v .08 -> .386 at v 0)
E_UP = nrm(UP - A * float(UP @ A))
best = None
for tt in np.linspace(0.02, LH - 0.02, 80):
    top = H + A * tt + E_UP * r
    u, v, z = proj(top)
    if best is None or abs(u - 0.381) < best[0]:
        best = (abs(u - 0.381), tt, top)
T_ARM = best[1]
P_attach = H + A * T_ARM + E_UP * (r - 0.012)
z_att = proj(P_attach)[2]
PX = z_att / (1536 * FX)                     # metres per pixel at the arm's depth
r_stem, r_collar, r_up = 23.5 * PX, 35.0 * PX, 31.0 * PX
# collar centre where the projected v = 0.058 (straight up from the attach point)
y_col = P_attach[1]
for _ in range(60):
    vv = proj(np.array([P_attach[0], y_col, P_attach[2]]))[1]
    if abs(vv - 0.058) < 1e-4:
        break
    y_col += (vv - 0.058) * z_att / FY
p_collar = np.array([P_attach[0], y_col, P_attach[2]])
# upper pipe direction: lean so its centre at v = 0 projects at u ~0.386
best = None
for lam in np.linspace(-0.4, 0.6, 101):
    d1 = nrm(UP + lam * RIGHT)
    # point on the pipe at v = 0
    y0 = p_collar[1]
    q = p_collar.copy()
    for _ in range(40):
        q = p_collar + d1 * ((y0 - p_collar[1]) / d1[1])
        vv = proj(q)[1]
        if abs(vv) < 1e-4:
            break
        y0 += vv * z_att / FY
    uu = proj(q)[0]
    if best is None or abs(uu - 0.386) < best[0]:
        best = (abs(uu - 0.386), lam, d1)
LAM, d1 = best[1], best[2]
y_top_frame = C[1] + (CY / FY) * z_att
seg1_len = (y_top_frame + 0.45 - p_collar[1]) / d1[1]
p_elb0 = p_collar + d1 * seg1_len
back = nrm(np.array([-0.55, 0.0, 0.84]))
d2 = nrm(0.75 * UP + 0.66 * back)
path, radii = [], []
path += [P_attach - E_UP * 0.03, P_attach + UP * 0.03]
radii += [r_stem, r_stem]
for i in range(1, 5):
    path.append(P_attach + (p_collar - P_attach) * (i / 4.0) - UP * (0.018 if i == 4 else 0.0)); radii.append(r_stem)
path += [p_collar - UP * 0.012, p_collar + UP * 0.016]               # collar flare (sleeve end of the thick pipe)
radii += [r_collar, r_collar]
path += [p_collar + UP * 0.030 + d1 * 0.01]
radii += [r_up]
for i in range(1, 9):
    path.append(p_collar + d1 * (0.04 + (seg1_len - 0.04) * i / 8)); radii.append(r_up)
rb_ = 0.22
ax_b = nrm(np.cross(d1, d2)); ang_b = math.acos(max(-1.0, min(1.0, float(d1 @ d2))))
nb = nrm(np.cross(ax_b, d1))
cb = p_elb0 + nb * rb_
for i in range(1, 11):
    a_ = ang_b * i / 10
    path.append(cb + rb_ * (d1 * math.sin(a_) - nb * math.cos(a_))); radii.append(r_up)
p_e1 = path[-1]
for i in range(1, 7):
    path.append(p_e1 + d2 * (0.85 * i / 6)); radii.append(r_up)
p_end = path[-1]
arm = MB("VR_RollerV3_Mount_Arm")
sweep(arm, path, radii, GOLD, segs=28)
for rr_, t0_, t1_ in [(0.16, 0.0, 0.035), (0.24, 0.035, 0.065)]:
    sweep(arm, [p_end + d2 * t0_, p_end + d2 * t1_], [rr_, rr_], GOLD, segs=28)
sweep(arm, [p_collar - UP * 0.020, p_collar - UP * 0.004], [r_collar * 1.06, r_collar * 1.06], GOLD, segs=32)   # collar lip
sweep(arm, [P_attach - E_UP * 0.01, P_attach + UP * 0.022], [r_stem * 1.32, r_stem * 1.18], GOLD, segs=28)      # foot flange

# ------------------------------------------------------------------ 4. BRUSH: undercoat (spins) - band-coloured closed shell
# under the tuft tips: near-face plate behind the fan, scalloped band shell at UND x the band profile, rounded far cap.
und = MB("VR_RollerV3_Brush_Undercoat")
for nm in ("P", "W", "C"):
    und.mi(BAND_MAT[nm])
UPLATE = 0.034
und_prof = [(0.0, TB + UPLATE + 0.01), (0.90 * RD, TB + UPLATE)]
r_rim = float(os.environ.get("RV3_FPLATE", "0.74")) * RK[0]          # b8: plate stays inside the shortened face fan (b7 .92)
for k in range(1, 11):
    rr = 0.90 * RD + (r_rim - 0.90 * RD) * k / 10
    und_prof.append((rr, float(face_t(rr)) + UPLATE))
t_rim = und_prof[-1][1]
ts = set(float(x) for x in np.arange(t_rim + 0.01, EDG[5], 0.018)) | {float(e) for e in EDG[1:5]}
for e in EDG[1:5]:
    ts |= {float(e - 0.006), float(e + 0.006)}
for t in sorted(x for x in ts if x > t_rim + 1e-4 and x < EDG[5]):
    und_prof.append((UND * float(profile(t)[0]), t))
r_far = UND * float(profile(EDG[5] - 1e-4)[0])
for k in range(1, 7):
    f_ = k / 6
    und_prof.append((r_far * math.sqrt(max(0.0, 1 - f_ ** 2)), EDG[5] + 0.05 * f_))


def und_mat(tm, rm):
    return BAND_MAT[BAND_CLS[band_of(tm)]]


revolve(und, und_prof, 56, BAND_MAT["P"], mat_fn=und_mat)


def under_cols(me):
    out = np.ones((len(me.loops), 4), np.float32)
    o = np.array(B(H))
    for p in me.polygons:
        c = np.array(p.center) + o
        uw = np.array([-c[0], c[2], -c[1]])
        tt_ = float((uw - H) @ A)
        rel_ = uw - H - A * tt_
        nn_ = -A if tt_ < TB + UPLATE + 0.02 else (nrm(rel_) if np.linalg.norm(rel_) > 1e-4 else A)
        if tt_ < TB + UPLATE + 0.02:                                   # v8c: face plate = dark root at the hub -> mid at the rim (his face)
            _fr = float(_smooth(np.array([np.linalg.norm(rel_) / RK[0]]), 0.22, 0.72)[0])
            _uc0 = np.array(BCOL[0]["root"]) * 0.92 * (1 - _fr) + np.array(BCOL[0]["mid"]) * 0.90 * _fr
        else:
            _uc0 = np.array(BCOL[band_of(tt_)]["under"])
        col = srgb2lin(enc(bake_light(_uc0[None], np.array([nn_]))))[0]   # exporter (SRGB) re-encodes -> FBX holds enc()
        for li in p.loop_indices:
            out[li, :3] = col
    return out.ravel()


# ------------------------------------------------------------------ 5. BRUSH (b6, owner 12-02 11:31 P3 "SOFT BRISTLES ... coherent
# length, curled volume and rounded silhouette, not shredded pink/white hair"): each tuft = ONE COHERENT SOFT LOCK instead of b5's
# 6 thin blade strands - a rounded tapered 6-sided tube (root point, 4 rings, rounded tip point = 26 verts / 48 tris) with a slight
# curl + twist. ONE colour family per band: darker saturated root -> clean band colour -> slightly lighter tip (no white tips on
# pink / cyan), per-lock value spread <= +-VJ, no lighter per-tuft variants (b5 speckle). UVs are COHERENT over the brush (angle /
# axial position) so the Unity BWK/Soft fabric value noise varies smoothly (b5: random per strand = speckle). Normals: envelope proxy
# normal blended with the lock's own ring normal (soft volume, each lock still reads round).
# b6 final (b6a = LK 6, rings [.40 .72 .88 .96] x [.70 1 .78 .42], r .034 / .019 / .030, 800 / 2500 / 240 locks, UND .88, PNB .68 read as
# lumpy popcorn domes): thinner, longer-exposed 5-sided locks with 3 rings (17 verts / 30 tris) -> more of them for the same budget
LK = int(os.environ.get("RV3_LK", "3"))
LS = np.array(json.loads(os.environ.get("RV3_LS", "[0.40, 0.88]")), float)   # b9: 3 rings     # ring positions along the lock
LR = np.array(json.loads(os.environ.get("RV3_LR", "[1.00, 0.50]")), float)   # v8: softer tapered tips   # b9: blunt rounded dome tip     # ring radius factors (rounded tip)
LW = float(os.environ.get("RV3_LW", "0.0205"))            # side lock radius at the widest ring (m)
LWW = float(os.environ.get("RV3_LWW", "0.0175"))          # white-band lock radius (narrow rings stay clean)
LWF = float(os.environ.get("RV3_LWF", "0.0165"))          # near-face lock radius (flattened across the face, RV3_FFLAT)
FFLAT = float(os.environ.get("RV3_FFLAT", "0.75"))
CURL = tuple(json.loads(os.environ.get("RV3_CURL", "[0.0, 0.015]")))   # tip curl offset / lock length
PNB = float(os.environ.get("RV3_PNB", "1.0"))           # proxy-normal weight (rest = the lock's own ring normal)
VJ = float(os.environ.get("RV3_VJ", "0.05"))
CLUMP = (3, 5)                                           # b7 bristles per clump
CL_R = float(os.environ.get("RV3_CLR", "0.016"))
DOME = float(os.environ.get("RV3_DOME", "0.14"))   # b9: clump centre bristles longest -> rounded tuft heads         # clump root spread (m)
CL_TILT = math.radians(float(os.environ.get("RV3_CLT", "6.0")))                              # +- tilt per bristle
RING_MIX = float(os.environ.get("RV3_RMIX", "0.50"))     # widest-ring colour = root -> body mix
TIP_MIX = float(os.environ.get("RV3_TMIX", "0.45"))      # tip vertex = body -> tip mix (b7b: the dense outer layer = tips read pastel)
CLV = (0.92, 1.06)                                       # per-clump value (coherent clumps)             # per-lock value spread (+-)
EDGE_SPL = float(os.environ.get("RV3_ESPL", "0.04"))     # tilt of pink / cyan locks toward a white ring (b5 0.16)
STRK = float(os.environ.get("RV3_STRK", "0.07"))   # b9: +- value streak per ring vertex
UVS = 0.25                                               # coherent UV scale (BWK/Soft noise x40 -> ~10 cm cells)
NV_LOCK = 2 + len(LS) * LK


class LockSet:
    KEYS = ("root", "tip", "w", "flat", "fax", "band", "cr", "cm", "ct", "pn", "q", "curl")

    def __init__(self):
        self.d = {k: [] for k in self.KEYS}

    def add(self, **kw):
        n = len(kw["root"])
        for k in self.KEYS:
            v = np.asarray(kw[k], float)
            if v.ndim == 0:
                v = np.full(n, float(v))
            self.d[k].append(v)

    def cat(self):
        return {k: np.concatenate(self.d[k]) for k in self.KEYS}


def lock_params(Pr, Dd, Lt, w, q=None, lenf=None):
    n = len(Pr)
    lenf = nrng.uniform(0.88, 1.0, n) if lenf is None else lenf                       # b7 length jitter (tips stay inside the band envelope)
    tip = Pr + Dd * (Lt * lenf)[:, None]
    if q is None:
        rnd = nrng.normal(0, 1, (n, 3))
        q = rnd
    q = q - Dd * (q * Dd).sum(1)[:, None]
    q = nrm_rows(q)
    cu = nrng.uniform(CURL[0], CURL[1], n) * Lt * lenf
    wv = w * nrng.uniform(0.85, 1.15, n)
    return tip, q, cu, wv


def lock_colours(band_t, root_mix=0.0):
    cr = np.array([BCOL[b]["root"] for b in band_t], float); cm = np.array([BCOL[b]["mid"] for b in band_t], float)
    ct = np.array([BCOL[b]["tip"] for b in band_t], float)
    cr = cr + (cm - cr) * root_mix
    j = nrng.uniform(1 - VJ, 1 + VJ, (len(band_t), 1))
    return np.clip(cr * j, 0, 1), np.clip(cm * j, 0, 1), np.clip(ct * j, 0, 1)


def clumps(n_target):
    """b7: clump index per bristle (clumps of CLUMP[0]..CLUMP[1] bristles, ~n_target / 4 clumps)"""
    nc = int(math.ceil(n_target / 3.0)) + 4
    sz = nrng.integers(CLUMP[0], CLUMP[1] + 1, nc)
    idx = np.repeat(np.arange(nc), sz)[:n_target]
    assert len(idx) == n_target, (len(idx), n_target)
    return idx


def clump_shade(ci, cr, cm, ct):
    f = nrng.uniform(CLV[0], CLV[1], int(ci.max()) + 1)[ci][:, None]
    return np.clip(cr * f, 0, 1), np.clip(cm * f, 0, 1), np.clip(ct * f, 0, 1)


def clump_jitter(Pr, Dd, ci=None):
    """b7: spread the roots of a clump (CL_R) and tilt each bristle by up to CL_TILT"""
    n = len(Pr)
    r1 = nrng.normal(0, 1, (n, 3)); r1 = nrm_rows(r1 - Dd * (r1 * Dd).sum(1)[:, None] + 1e-9)
    r2 = nrng.normal(0, 1, (n, 3)); r2 = nrm_rows(r2 - Dd * (r2 * Dd).sum(1)[:, None] + 1e-9)
    fr = np.sqrt(nrng.uniform(0, 1, n))
    Pr2 = Pr + r1 * (CL_R * fr)[:, None]
    Dd2 = nrm_rows(Dd + r2 * np.tan(nrng.uniform(0, CL_TILT, n))[:, None])
    cf = nrng.uniform(0.93, 1.0, (int(ci.max()) + 1) if ci is not None else n)[ci if ci is not None else np.arange(n)]
    return Pr2, Dd2, cf * (1 - DOME * fr ** 2)          # b9: per-clump length x dome (centre longest) = rounded tuft head


# soft whole-brush BAKED light (Unity world): key from the upper left (camera space), deeper lower right, pink-violet bounce below
KEYL = nrm(-0.50 * RIGHT + 0.80 * UP - 0.45 * FWD)
BOUNCE = np.array([0.10, 0.02, 0.13])


def bake_light(cols, nrmls):
    d = np.clip(((nrmls @ KEYL) + 0.5) / 1.5, 0, 1)
    f = 0.84 + 0.34 * d                                       # b7c read ~7 % dark (V .87 vs approved .94)
    up = np.clip(-(nrmls @ UP), 0, 1)
    c = np.clip(cols * f[:, None] + BOUNCE[None] * up[:, None], 0, 1)
    sheen = 0.28 * np.clip(nrmls @ KEYL, 0, 1)[:, None] ** 2   # lit upper-left tips go pastel like the approved top (S .34)
    return np.clip(c + (1 - c) * sheen, 0, 1)


SS = {"Face": LockSet(), "Body": LockSet(), "Far": LockSet()}
# (a) NEAR FACE = flat radial fan around the disc: long soft locks rooted over the end annulus, lying in the face plane (flattened
# across it), tips on the fan rim (slightly forward = the measured DL), curl within the face plane
nf = N_FACE
_ci = clumps(nf)
_nc = int(_ci.max()) + 1
u_ = nrng.uniform(0, 1, _nc)[_ci]
rho0 = 0.96 * RD + (0.62 * RK[0] - 0.96 * RD) * u_ ** 1.6          # b7: most bristles start at the disc = full radial fan
ang = ((np.arange(_nc) * 2.39996323 + nrng.uniform(0, 0.4, _nc)) % (2 * math.pi))[_ci]       # golden-angle spread per clump
radial = np.cos(ang)[:, None] * E1[None] + np.sin(ang)[:, None] * E2[None]
tang = -np.sin(ang)[:, None] * E1[None] + np.cos(ang)[:, None] * E2[None]
rho_tip = RK[0] * nrng.uniform(0.94, 1.0, nf)
t_tip = face_t(rho_tip) - nrng.uniform(0.0, 0.02, nf)
t0 = TB + 0.018 + nrng.uniform(-0.006, 0.006, nf)
Pr = H[None] + A[None] * t0[:, None] + radial * rho0[:, None]
Tp = H[None] + A[None] * t_tip[:, None] + radial * rho_tip[:, None] + tang * (nrng.normal(0, 0.03, nf) * (rho_tip - rho0))[:, None]
vec = Tp - Pr
Lt = np.linalg.norm(vec, axis=1); Dd = vec / Lt[:, None]
Pr, Dd, lf_ = clump_jitter(Pr, Dd, _ci)
tip, q, cu, wv = lock_params(Pr, Dd, Lt, LWF, q=tang * nrng.choice([-1.0, 1.0], nf)[:, None], lenf=0.5 * (lf_ + nrng.uniform(0.88, 1.0, nf)))
band_t = np.zeros(nf, int)
cr, cm, ct = lock_colours(band_t, root_mix=0.25)
cr, cm, ct = clump_shade(_ci, cr, cm, ct)
pn = nrm_rows(-A[None] * 0.92 + radial * 0.22 + UP[None] * 0.12)    # face proxy normal (flatter + slightly up)
SS["Face"].add(root=Pr, tip=tip, w=wv, flat=FFLAT, fax=np.repeat(A[None], nf, 0), band=band_t, cr=cr, cm=cm, ct=ct, pn=pn, q=q, curl=cu)

# (b) BAND SIDES: locks rooted on a core inside each band disc, radial with an axial splay that rounds each disc; pink / cyan
# locks keep ~0.75 lock radius away from a white ring and barely lean over it (clean band edges); white rings = narrower locks
wband = np.diff(EDG)
t_lo = EDG[:5].copy(); t_lo[0] = float(face_t(RK[0]))          # the near band's side coat starts at the fan rim
area = (EDG[1:] - t_lo) * RK
WMUL = float(os.environ.get("RV3_WMUL", "1.2"))
wt_ = area * np.array([WMUL if c == "W" else 1.0 for c in BAND_CLS])
nb_ = np.maximum(40, np.round(N_SIDE * wt_ / wt_.sum()).astype(int))
for bi in range(5):
    n = int(nb_[bi])
    isW = BAND_CLS[bi] == "W"
    wb = LWW if isW else LW
    lo, hi = t_lo[bi] + 0.006, EDG[bi + 1] - 0.006
    if isW:
        lo, hi = EDG[bi] + 0.45 * wb, EDG[bi + 1] - 0.45 * wb
        if hi <= lo:
            lo = hi = 0.5 * (EDG[bi] + EDG[bi + 1])
    else:
        if bi + 1 < 5 and BAND_CLS[bi + 1] == "W":
            hi = EDG[bi + 1] - 0.75 * wb
        if bi - 1 >= 0 and BAND_CLS[bi - 1] == "W":
            lo = EDG[bi] + 0.75 * wb
    _ci = clumps(n)
    _nc = int(_ci.max()) + 1
    trc = lo + (hi - lo) * (np.arange(_nc) + nrng.uniform(0, 1, _nc)) / _nc   # stratified along the band (per clump)
    nrng.shuffle(trc)
    tr = trc[_ci]
    ang = nrng.uniform(0, 2 * math.pi, _nc)[_ci]
    radial = np.cos(ang)[:, None] * E1[None] + np.sin(ang)[:, None] * E2[None]
    tang = -np.sin(ang)[:, None] * E1[None] + np.cos(ang)[:, None] * E2[None]
    rb_prof, _ = profile(tr)
    rho_r = RC * rb_prof
    cen = 0.5 * (EDG[bi] + EDG[bi + 1]); half = 0.5 * (EDG[bi + 1] - EDG[bi])
    xc = np.clip((tr - cen) / half, -1, 1)
    spl = 0.0 if isW else 0.42
    toward_w = np.zeros(n, bool)
    if bi + 1 < 5 and BAND_CLS[bi + 1] == "W":
        toward_w |= xc > 0
    if bi - 1 >= 0 and BAND_CLS[bi - 1] == "W":
        toward_w |= xc < 0
    spl_v = np.where(toward_w, EDGE_SPL, spl)
    tilt = spl_v * xc ** 3 + nrng.normal(0, 0.008 if isW else 0.018, n)
    if bi == 0:
        tilt = np.where(xc < 0, -0.10 + 0.25 * xc + nrng.normal(0, 0.03, n), tilt)     # front of the near band leans toward the fan
    if bi == 4:
        tilt = np.where(xc > 0, 0.55 * xc ** 2 + nrng.normal(0, 0.03, n), tilt)        # far end rounds off
    Dd = nrm_rows(radial + A[None] * tilt[:, None] + tang * nrng.normal(0, 0.03, n)[:, None])
    r_tip = profile(np.clip(tr + tilt * 0.10, EDG[0], EDG[5] - 1e-4))[0] * TIPS   # b9: length variation = clump dome (lock_params lenf)
    Lt = (r_tip - rho_r) / np.maximum(np.sqrt(np.maximum(1 - (Dd @ A) ** 2, 0.3)), 0.55)
    Pr = H[None] + A[None] * tr[:, None] + radial * rho_r[:, None]
    qd = tang * nrng.choice([-1.0, 1.0], n)[:, None] + A[None] * nrng.normal(0, 0.25 if not isW else 0.0, n)[:, None]
    Pr, Dd, lf_ = clump_jitter(Pr, Dd, _ci)
    tip, q, cu, wv = lock_params(Pr, Dd, Lt, wb, q=qd, lenf=lf_)
    # b7 clean straight band edges: clamp roots + tips axially inside the band at every INTERNAL edge
    e_lo = EDG[bi] + (-1.0 * wb if bi > 0 else -9.0)        # b8: tips may cross an edge by half a lock radius (soft edge)
    e_hi = EDG[bi + 1] - (-1.0 * wb if bi < 4 else -9.0)   # b9: soft fibre edges (one lock radius)
    for _arr in (Pr, tip):
        _t = (_arr - H[None]) @ A
        _arr += A[None] * (np.clip(_t, e_lo, e_hi) - _t)[:, None]
    band_t = np.full(n, bi)
    cr, cm, ct = lock_colours(band_t)
    cr, cm, ct = clump_shade(_ci, cr, cm, ct)
    dt = 0.004                                                   # proxy normal = outward normal of the rounded band disc
    slope = (profile(np.clip(tr + dt, EDG[0], EDG[5] - 1e-5))[0] - profile(np.clip(tr - dt, EDG[0], EDG[5] - 1e-5))[0]) / (2 * dt)
    pnt = nrm_rows(radial - A[None] * np.clip(slope, -2.5, 2.5)[:, None] * 0.8)
    SS["Body"].add(root=Pr, tip=tip, w=wv, flat=1.0, fax=np.repeat(A[None], n, 0), band=band_t, cr=cr, cm=cm, ct=ct, pn=pnt, q=q, curl=cu)

# (c) FAR END: rounded pink cap of locks
n = N_FAR
r_end = float(profile(EDG[5] - 1e-4)[0])
_ci = clumps(n); _nc = int(_ci.max()) + 1
ang = nrng.uniform(0, 2 * math.pi, _nc)[_ci]
radial = np.cos(ang)[:, None] * E1[None] + np.sin(ang)[:, None] * E2[None]
rho0 = (r_end * 0.75 * np.sqrt(nrng.uniform(0, 1, _nc)))[_ci]
rho_t = np.minimum(RK[4] * 0.97, rho0 + RK[4] * nrng.uniform(0.15, 0.45, n))
t_t = EDG[5] + 0.085 * np.clip(1 - (rho_t / RK[4]) ** 2, 0, 1) ** 0.6 + nrng.normal(0, 0.008, n)
Pr = H[None] + A[None] * (EDG[5] - 0.03) + radial * rho0[:, None]
Tp = H[None] + A[None] * t_t[:, None] + radial * rho_t[:, None]
vec = Tp - Pr
Lt = np.linalg.norm(vec, axis=1); Dd = vec / Lt[:, None]
Pr, Dd, lf_ = clump_jitter(Pr, Dd, _ci)
tip, q, cu, wv = lock_params(Pr, Dd, Lt, LW, lenf=lf_)
band_t = np.full(n, 4)
cr, cm, ct = lock_colours(band_t)
cr, cm, ct = clump_shade(_ci, cr, cm, ct)
pn = nrm_rows(A[None] * 0.75 + radial * 0.55)
SS["Far"].add(root=Pr, tip=tip, w=wv, flat=1.0, fax=np.repeat(E1[None], n, 0), band=band_t, cr=cr, cm=cm, ct=ct, pn=pn, q=q, curl=cu)

# ------------------------------------------------------------------ b8: soft band transitions, pastel per-clump variation, clearance cut
SOFT_W = float(os.environ.get("RV3_SOFTW", "0.022"))   # v8: thin white rings stay white       # colour blend half-width at every internal band edge (m)
CUT_M = float(os.environ.get("RV3_CUT", "0.10"))           # lower fibres near the hub end this much shorter (new mascot pom / hat)
T_CUT0, T_CUT1 = EDG[0] + 0.12, EDG[2] + 0.04              # full cut over the face fan + first 12 cm of the near band (contact within 0.15 m of the disc), 0 by the start of the cyan
_lay = json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]
_cl = np.array([(p["x"], p["y"], p["z"]) for p in _lay])
_cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_cl, axis=0), axis=1))])
POM_PT = np.array([np.interp(9.2, _cs, _cl[:, 0]), np.interp(9.2, _cs, _cl[:, 1]) + 0.95, np.interp(9.2, _cs, _cl[:, 2])])  # path s 9.2, ~pom height
POM_DIR = nrm(POM_PT - (H + A * 0.30))
CUT_LOG = {}


def _soft_and_vary(d):
    t = (d["root"] - H[None]) @ A
    band = d["band"].astype(int)
    for e_i in range(1, 5):
        w = 0.5 * np.clip(1 - np.abs(t - EDG[e_i]) / SOFT_W, 0, 1) ** 1.5
        m = ((band == e_i - 1) | (band == e_i)) & (w > 0)
        if not m.any():
            continue
        nb = np.where(band[m] == e_i - 1, e_i, e_i - 1)
        for key, k2 in (("cr", "root"), ("cm", "mid"), ("ct", "tip")):
            other = np.array([BCOL[b][k2] for b in nb])
            d[key][m] = d[key][m] + (other - d[key][m]) * w[m][:, None]
    lift = nrng.uniform(0.0, 0.28, len(t)) ** 1.5 / 0.28 ** 0.5           # natural fibre variation: some fibres lighter / pastel
    lift = lift * np.where(np.array([BAND_CLS[b] for b in band]) == "C", 0.4, 1.0)   # b9: cyan keeps its saturation
    d["cm"] = d["cm"] + (d["ct"] - d["cm"]) * lift[:, None]


# max fibre radius per 0.1 m of t of the roller in it155 (= VR_RollerV3.fbx, b6 geometry; measured by this script's cl_stats on the
# imported FBX): b8 never reaches further out (the brush spins, so radius = reach toward the slide at every angle); margin 8 mm
_IT155_MAXR = [0.55, 0.549, 0.547, 0.563, 0.569, 0.586, 0.601, 0.605, 0.597, 0.574, 0.575, 0.636, 0.651, 0.645, 0.605, 0.599]


def _cap_it155(t):
    i = np.clip(np.floor((np.asarray(t, float) - 0.2) / 0.1).astype(int), 0, len(_IT155_MAXR) - 1)
    tb = np.asarray(t, float); cb = lambda x: np.array(_IT155_MAXR)[np.clip(np.floor((x - 0.2) / 0.1).astype(int), 0, len(_IT155_MAXR) - 1)]
    return np.minimum(np.minimum(cb(tb - 0.07), cb(tb)), cb(tb + 0.07)) - 0.008   # +-7 cm: ring vertices lean across bin edges


def _clear_cut(d, key):
    """b8: the brush SPINS (spin block, child prefix VR_RollerV3_Brush) -> the cut must be rotationally symmetric: near the hub end
    every fibre tip radius is limited to (band profile x TIPS - CUT_M x w(t)); w = 1 up to T_CUT0, fades to 0 at T_CUT1."""
    root, tip = d["root"], d["tip"]
    def rad(P):
        rel = P - H[None]; t_ = rel @ A
        return t_, np.linalg.norm(rel - A[None] * t_[:, None], axis=1)
    t_r, r_r = rad(root); t_t, r_t = rad(tip)
    w = np.clip((T_CUT1 - t_t) / (T_CUT1 - T_CUT0), 0, 1)
    r_max = np.minimum(profile(np.clip(t_t, EDG[0], EDG[5] - 1e-4))[0] * TIPS - CUT_M * w, _cap_it155(t_t))
    over = r_t > r_max
    f = np.ones(len(r_t))
    f[over] = np.clip((r_max[over] - r_r[over]) / np.maximum(r_t[over] - r_r[over], 1e-4), 0.25, 1.0)
    zone = w > 0.5
    r0 = float(r_t[zone].max()) if zone.any() else None
    d["tip"] = root + (tip - root) * f[:, None]
    CUT_LOG[key] = {"fibres_shortened": int((f < 0.999).sum()), "zone_max_tip_radius_before": round(r0, 3) if r0 is not None else None,
                    "zone_max_tip_radius_after": round(float(rad(d["tip"])[1][zone].max()), 3) if zone.any() else None}


for _k in ("Body", "Face", "Far"):
    _dd = SS[_k].cat()
    _soft_and_vary(_dd)
    if True:                                       # b8: cut + it155 radius cap on every fibre set
        _clear_cut(_dd, _k)
    SS[_k].d = {k: [v] for k, v in _dd.items()}
print("CHECK b8 clearance cut", json.dumps(CUT_LOG), "POM_PT", [round(float(x), 3) for x in POM_PT])

LOCK_PTS = []
# ring colour = mix root -> mid -> tip per ring (root point = root, tip point = tip)
SMID = 0.80                                                      # root -> mid below SMID, mid -> tip above


def ring_mix(s):
    return (0, (s / SMID) ** 0.7) if s <= SMID else (1, (s - SMID) / (1 - SMID))


AO_MIN = float(os.environ.get("RV8_AOMIN", "0.80"))     # v8: occlusion at the fibre roots (his roots V .73, b9 .94)
CREV = float(os.environ.get("RV8_CREV", "0.10"))        # v8: extra darkening in the crevice between two bands
AO_LO = float(os.environ.get("RV8_AOLO", "0.80"))
AO_W = float(os.environ.get("RV8_AOW", "0.5"))
AO_FACE = json.loads(os.environ.get("RV8_AOFACE", "[0.20, 0.70, 0.85]"))   # v8b: face fan occlusion lo / hi ratio + its minimum       # v8: ratio (radius / band profile) where the occlusion starts to lift


def _smooth(x, a, b):
    x = np.clip((x - a) / max(b - a, 1e-6), 0, 1)
    return x * x * (3 - 2 * x)


def ao_factor(P, face=False):
    """v8: baked volume shading per vertex - dark roots deep in the band, bright soft tips, darker crevices between bands"""
    rel = P - H[None]; t = rel @ A; r = np.linalg.norm(rel - A[None] * t[:, None], axis=1)
    if face:
        sv = _smooth(r / RK[0], AO_FACE[0], AO_FACE[1])
        return AO_FACE[2] + (1 - AO_FACE[2]) * sv
    else:
        prof = profile(np.clip(t, EDG[0], EDG[5] - 1e-4))[0]
        sv = _smooth(r / np.maximum(prof, 1e-3), min(UND, AO_LO) - 0.06, 0.985)
    ao = AO_MIN + (1 - AO_MIN) * sv
    de = np.min(np.abs(t[:, None] - EDG[None, 1:5]), axis=1)
    return ao * (1 - CREV * np.exp(-(de / 0.028) ** 2) * (1 - 0.7 * sv))


def build_locks(name, d, noroot=False, face=False):
    """vectorized soft locks -> one mesh (Unity-space CCW-outward faces reversed for the reflecting B())"""
    root, tip, w, q, cu, flat = d["root"], d["tip"], d["w"], d["q"], d["curl"], d["flat"]
    n = len(root); NR = len(LS)
    L = tip - root
    dirv = nrm_rows(L)
    fax = d["fax"]
    a1 = fax - dirv * (fax * dirv).sum(1)[:, None]
    bad = np.linalg.norm(a1, axis=1) < 0.2
    if bad.any():
        ref = np.where((np.abs(dirv[bad] @ E2) < 0.9)[:, None], E2[None], E1[None])
        a1[bad] = np.cross(dirv[bad], ref)
    a1 = nrm_rows(a1); a2 = np.cross(dirv, a1)
    ph = nrng.uniform(0, 2 * math.pi, n)
    twist = nrng.uniform(-0.9, 0.9, n)
    ph_s = nrng.uniform(0, 2 * math.pi, n)                     # soft spiral over the lock = curled volume
    pn = d["pn"]
    NVL = 2 + NR * LK
    V = np.empty((n, NVL, 3)); NV = np.empty((n, NVL, 3)); VC = np.empty((n, NVL, 3))
    cr, cm, ct = d["cr"], d["cm"], d["ct"]                 # b7: sRGB, baked below
    V[:, 0] = root; NV[:, 0] = pn; VC[:, 0] = cr
    for j, s in enumerate(LS):
        cen = root + L * s + q * (cu * s * s)[:, None]
        rc = cr + (cm - cr) * RING_MIX if j == 0 else cm + (ct - cm) * ((0.80 if j == len(LS) - 1 else 0.35) * TIP_MIX)   # b9: last ring near the tip colour   # b8: outer ring = body, a little lighter
        for k in range(LK):
            a_ = ph + 2 * math.pi * k / LK + twist * s
            ca, sa = np.cos(a_)[:, None], np.sin(a_)[:, None]
            rv = ca * flat[:, None] * a1 + sa * a2
            rn = nrm_rows(ca / flat[:, None] * a1 + sa * a2)
            V[:, 1 + j * LK + k] = cen + (w * LR[j])[:, None] * rv
            NV[:, 1 + j * LK + k] = nrm_rows(PNB * pn + (1 - PNB) * rn)
            VC[:, 1 + j * LK + k] = np.clip(rc * (1 + STRK * np.cos(2 * math.pi * k / LK + ph_s))[:, None], 0, 1)   # b9: fibre streaks
    V[:, -1] = tip + q * cu[:, None]
    NV[:, -1] = pn if PNB >= 1.0 else nrm_rows(0.6 * pn + 0.4 * dirv)
    VC[:, -1] = cm + (ct - cm) * TIP_MIX
    _ao = ao_factor(V.reshape(-1, 3), face).reshape(n, NVL)
    _wl = np.array([BAND_CLS[b] == "W" for b in d["band"].astype(int)])
    _ao[_wl] = 1 - (1 - _ao[_wl]) * AO_W                                             # v8b: whites keep their light
    VC = np.clip(VC * _ao[:, :, None], 0, 1)   # v8: volume / occlusion
    _bk = bake_light(VC.reshape(-1, 3), NV.reshape(-1, 3))
    _isw = np.repeat(np.array([BAND_CLS[b] == "W" for b in d["band"].astype(int)]), NVL)
    _bk[_isw] = 0.45 * _bk[_isw] + 0.55 * np.clip(VC.reshape(-1, 3)[_isw] * 1.02, 0, 1)   # b9: creamy whites keep their light (approved 249,223,248)
    VC = srgb2lin(enc(_bk)).reshape(n, NVL, 3)   # b8: attribute = linear; the FBX exporter (colors_type SRGB) writes enc() = the value Unity must get
    LOCK_PTS.append(V.reshape(-1, 3).copy())
    # faces (local): root cone, ring quads, tip cone
    loc = []
    for k in range(LK):
        k1 = (k + 1) % LK
        loc.append((0, 1 + k1, 1 + k))
    for j in range(NR - 1):
        for k in range(LK):
            k1 = (k + 1) % LK
            lo_k, lo_k1 = 1 + j * LK + k, 1 + j * LK + k1
            up_k, up_k1 = 1 + (j + 1) * LK + k, 1 + (j + 1) * LK + k1
            loc.append((lo_k, lo_k1, up_k1)); loc.append((lo_k, up_k1, up_k))
    for k in range(LK):
        k1 = (k + 1) % LK
        loc.append((1 + (NR - 1) * LK + k, 1 + (NR - 1) * LK + k1, NVL - 1))
    loc = np.array(loc)
    if noroot:                                   # b7 side bristles: root cone hidden in the undercoat -> dropped (3 tris / 4 verts each)
        loc = loc[LK:] - 1
        V = V[:, 1:]; NV = NV[:, 1:]; VC = VC[:, 1:]; NVL -= 1
    TPL = len(loc)
    Fa = ((np.arange(n) * NVL)[:, None, None] + loc[None]).reshape(-1, 3)[:, ::-1]      # reversed for Blender
    o = np.array(B(H))
    Vb = Bn(V.reshape(-1, 3)) - o
    me = bpy.data.meshes.new(name)
    me.from_pydata(Vb.tolist(), [], Fa.tolist())
    nl = len(me.loops)
    assert nl == len(Fa) * 3, (nl, len(Fa))
    for nm in ("P", "W", "C"):
        me.materials.append(mat(BAND_MAT[nm]))
    band = d["band"].astype(int)
    cls_idx = np.array([("P", "W", "C").index(BAND_CLS[b]) for b in range(5)])[band]
    me.polygons.foreach_set("material_index", np.repeat(cls_idx, TPL).astype(np.int32))
    lv = Fa.ravel()
    col = np.ones((nl, 4), np.float32); col[:, :3] = VC.reshape(-1, 3)[lv]
    set_col(me, col.ravel())
    # COHERENT UVs: per lock (angle around the axis x 0.55 m, axial + 0.3 radial) x UVS, tiny local offset along / around the lock
    rel = root - H[None]
    ax_ = rel @ A
    th = np.arctan2(rel @ E2, rel @ E1)
    rr = np.linalg.norm(rel - A[None] * ax_[:, None], axis=1)
    base = np.stack([th * 0.55 * UVS, (ax_ + 0.3 * rr) * UVS], 1)
    locuv = np.zeros((NVL, 2))
    for j, s in enumerate(LS):
        for k in range(LK):
            locuv[1 + j * LK + k] = (0.002 * k / LK, 0.004 * s)
    locuv[-1] = (0.001, 0.004)
    UVv = base[:, None] + locuv[None]
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", UVv.reshape(-1, 2)[lv].astype(np.float32).ravel())
    try:
        me.shade_smooth()
    except Exception:
        me.polygons.foreach_set("use_smooth", np.ones(len(Fa), bool))
    NB = Bn(NV.reshape(-1, 3))
    try:
        me.normals_split_custom_set_from_vertices(NB.tolist())
    except Exception as ex:
        print("WARN custom normals", ex)
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.location = B(H)
    return ob


fib_objs = []
fib_count = 0
for key, nm in (("Body", "VR_RollerV3_Brush_FibresBody"), ("Face", "VR_RollerV3_Brush_FibresFace"), ("Far", "VR_RollerV3_Brush_FibresFar")):
    d = SS[key].cat()
    nlk = len(d["root"])
    nsp = max(2 if key == "Body" else 1, int(math.ceil(nlk * (NV_LOCK - (1 if key == "Body" else 0)) / 64000)))   # 64,000 verts per mesh (16-bit indices)
    assert key == "Body" or nsp == 1, (key, nsp)
    assert nsp <= 2, (key, nsp)                                                       # same object names as b5
    per = int(math.ceil(nlk / nsp))
    for i in range(nsp):
        sub = {k: v[i * per:(i + 1) * per] for k, v in d.items()}
        fib_objs.append(build_locks(nm + ("" if i == 0 else "_%d" % (i + 1)), sub, noroot=(key == "Body"), face=(key == "Face")))
    fib_count += nlk

# envelope check (side locks): every lock vertex radius / band profile radius at its axial position
_lp = np.concatenate(LOCK_PTS)
_rel = _lp - H[None]; _ax = _rel @ A
_rr = np.linalg.norm(_rel - A[None] * _ax[:, None], axis=1)
_m = (_ax > t_lo[0] + 0.01) & (_ax < EDG[5] - 0.01)
_ratio = _rr[_m] / profile(_ax[_m])[0]
ENV_CHECK = {"max": round(float(_ratio.max()), 4), "p999": round(float(np.quantile(_ratio, 0.999)), 4),
             "p99": round(float(np.quantile(_ratio, 0.99)), 4)}
print("CHECK envelope ratio (lock verts / band profile)", ENV_CHECK)


# ------------------------------------------------------------------ finish solids, hierarchy
o_hub = hub.finish(H)
o_disc = disc.finish(H)
o_arm = arm.finish(H)
o_und = und.finish(H, under_cols)
_uc = np.empty(len(o_und.data.vertices) * 3, np.float32); o_und.data.vertices.foreach_get("co", _uc); _uc = _uc.reshape(-1, 3)
UND_PTS = np.stack([-(_uc[:, 0] + o_und.location.x), _uc[:, 2] + o_und.location.z, -(_uc[:, 1] + o_und.location.y)], 1)   # Unity world
root_e = bpy.data.objects.new("VR_RollerV3", None)
root_e.empty_display_type = 'ARROWS'; root_e.empty_display_size = 0.3
scene.collection.objects.link(root_e)
root_e.location = B(H)
parts = [o_und] + fib_objs + [o_hub, o_disc, o_arm]
bpy.context.view_layer.update()
for ob in parts:
    ob.parent = root_e
    ob.matrix_parent_inverse = root_e.matrix_world.inverted()
marker = bpy.data.objects.new("VR_RollerV3_AxisMarker", None)
marker.empty_display_type = 'SINGLE_ARROW'; marker.empty_display_size = 0.25
scene.collection.objects.link(marker)
marker.location = B(H + A * 1.0)
bpy.context.view_layer.update()

tris, verts = {}, {}
for ob in parts:
    me = ob.data
    me.calc_loop_triangles()
    tris[ob.name] = len(me.loop_triangles); verts[ob.name] = len(me.vertices)
TRI_TOTAL = sum(tris.values())
print("CHECK triangles", TRI_TOTAL, tris)
print("CHECK max verts per mesh", max(verts.values()), "fibres", fib_count, "tufts", fib_count // SPT, "build s", round(time.time() - T0, 1))

# ------------------------------------------------------------------ numbers for the lead (Unity world)
far_c = H + A * EDG[5]
centre = H + A * (0.5 * (EDG[0] + EDG[5]))
a_s, b_s = proj(H), proj(H + A * 0.5)
dvh = nrm(H - C)
info = {
    "tag": TAG, "fit": os.path.relpath(FIT_PATH, ROOT).replace("\\", "/"),
    "hub_point": [round(float(x), 4) for x in H], "axis": [round(float(x), 5) for x in A],
    "angle_axis_vs_view_ray_at_hub_deg": round(math.degrees(math.acos(float(A @ dvh))), 2),
    "screen_axis_deg_below_horizontal": round(math.degrees(math.atan2((b_s[1] - a_s[1]) * 864, (b_s[0] - a_s[0]) * 1536)), 2),
    "brush_face_plane_centre": [round(float(x), 4) for x in H + A * TB], "brush_far_end_centre": [round(float(x), 4) for x in far_c],
    "brush_centre": [round(float(x), 4) for x in centre],
    "hub_radius": round(RH, 4), "hub_length": round(LH, 4), "boss_radius": round(RB, 4), "boss_height": BH,
    "disc_radius": round(RD, 4), "disc_thickness": round(DD, 4), "near_fan_DL": round(DL, 4),
    "band_edges_t_from_hub_face": [round(float(x), 4) for x in EDG], "band_classes": BAND_CLS,
    "band_radii": [round(float(x), 4) for x in RK], "band_edge_fraction_m": round(MM, 3), "far_end_fraction_mf": round(MF, 3),
    "undercoat_fraction": UND, "side_root_fraction": RC, "strands_per_tuft": SPT,
    "locks": {"ring_s": LS.tolist(), "ring_r": LR.tolist(), "side_r": LW, "white_r": LWW, "face_r": LWF, "face_flat": FFLAT,
              "curl": list(CURL), "proxy_normal_w": PNB, "value_jitter": VJ, "edge_splay": EDGE_SPL, "tris_per_lock": 2 * LK * len(LS), "sides_per_lock": LK,
              "envelope_ratio": ENV_CHECK},
    "tufts": {"face": N_FACE, "side": int(nb_.sum()), "far": N_FAR, "side_per_band": [int(x) for x in nb_]},
    "arm": {"attach": [round(float(x), 4) for x in P_attach], "collar": [round(float(x), 4) for x in p_collar],
            "top_mount": [round(float(x), 4) for x in p_end], "lean_lambda": round(float(LAM), 3),
            "r_stem": round(r_stem, 4), "r_collar": round(r_collar, 4), "r_upper": round(r_up, 4)},
    "triangles": TRI_TOTAL, "tris_by_object": tris, "verts_by_object": verts, "fibres": fib_count,
}
anch = {"hub_face_centre": H, "boss_top": H - A * BH, "hub_back": H + A * LH, "disc_front": H + A * LH, "brush_face": H + A * TB,
        "far_end_centre": far_c, "arm_attach": P_attach, "collar": p_collar}
info["projected"] = {k: [round(proj(v)[0], 4), round(proj(v)[1], 4)] for k, v in anch.items()}

# clearance over the runner path: every strand tip (actual geometry), at rest and lifted
cl_pts = [(p["x"], p["y"], p["z"]) for p in json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]]
cl = np.array(cl_pts)
seg = np.linalg.norm(np.diff(cl, axis=0), axis=1); Sacc = np.concatenate([[0], np.cumsum(seg)])
tips_all = np.concatenate(LOCK_PTS)                                # b6: every lock vertex (actual geometry)
low_idx = np.argsort(tips_all[:, 1])[:4000]
cand = tips_all[low_idx]
a2 = cl[:-1][:, [0, 2]]; ab = cl[1:][:, [0, 2]] - a2                     # segments (horizontal)
qq = cand[:, [0, 2]]
tt = np.clip(((qq[:, None, :] - a2[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
dd_ = np.linalg.norm(qq[:, None, :] - (a2[None] + tt[..., None] * ab[None]), axis=-1)
ib = np.argmin(dd_, 1); tb_ = tt[np.arange(len(cand)), ib]
rows = np.stack([cand[:, 0], cand[:, 1], cand[:, 2], dd_[np.arange(len(cand)), ib], Sacc[ib] + tb_ * seg[ib],
                 cl[ib, 1] + tb_ * (cl[ib + 1, 1] - cl[ib, 1])], 1)
nz = rows[rows[:, 3] < 1.2]
clr = {"lowest_tip_y_rest": round(float(tips_all[:, 1].min()), 3),
       "lowest_tip_world_rest": [round(float(x), 3) for x in tips_all[np.argmin(tips_all[:, 1])]], "water_y": 0.034}
if len(nz):
    clr["path_s_range_within_1p2m"] = [round(float(nz[:, 4].min()), 2), round(float(nz[:, 4].max()), 2)]
    lo_y = float(nz[:, 1].min())
    clr["lowest_tip_y_within_1p2m_rest"] = round(lo_y, 3)
    clr["above_water_rest"] = round(lo_y - 0.034, 3)
    clr["above_water_lifted_0p85"] = round(lo_y + 0.85 - 0.034, 3)
    clr["above_water_lifted_1p0"] = round(lo_y + 1.0 - 0.034, 3)
    clr["per_s_bin"] = []
    for s0 in np.arange(8.5, 11.5, 0.5):
        m_ = (nz[:, 4] >= s0) & (nz[:, 4] < s0 + 0.5)
        if m_.any():
            clr["per_s_bin"].append({"s": [float(s0), float(s0 + 0.5)], "lowest_tip_y": round(float(nz[m_][:, 1].min()), 3)})
info["clearance_runner"] = clr
print("CHECK clearance", json.dumps(clr))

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
for nm, Pq in [("runner_s8.69", np.array([0.88, 0.034, 10.3])), ("hub", H), ("far", far_c)]:
    co = world_to_camera_view(scene, cam, B(Pq))
    u_f, v_f, _ = proj(Pq)
    ver.append((nm, round(co.x, 4), round(1 - co.y, 4), round(u_f, 4), round(v_f, 4)))
print("VERIFY camera (name, blender u, v, formula u, v)", ver)
info["camera_verify"] = ver

# ------------------------------------------------------------------ neighbour clearance probe (read-only FBX imports)
if DO_PROBE:
    from mathutils.bvhtree import BVHTree
    POS = np.array([2.2306, 0.0342, 7.8895]); TH = math.radians(154.8085); SCL = 0.37
    A_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/"
    neigh = [("VR_BackWallV1", A_DIR + "BackWallV1/VR_BackWallV1.fbx", False), ("VR_DrumV3_Shell", A_DIR + "DrumV3/VR_DrumV3_Shell.fbx", False),
             ("VR_DrumV2_Door", A_DIR + "DrumV2/VR_DrumV2_Door.fbx", False), ("VRS_Console", A_DIR + "OpeningStudy_v2/VRS_Console.fbx", True),
             ("VRS_Hall", A_DIR + "OpeningStudy_v2/VRS_Hall.fbx", True), ("VR_TowelStacks", A_DIR + "Console/VR_TowelStacks_v1.fbx", True)]
    samp = np.concatenate([tips_all[::3]] + [np.array([[-v.co.x - ob.location.x, (v.co.z + ob.location.z), -(v.co.y + ob.location.y)] for v in ob.data.vertices])
                                              for ob in (o_hub, o_disc, o_arm)])
    keep = set(bpy.data.objects)
    probe = {}
    for nm, path, study in neigh:
        if not os.path.exists(path):
            probe[nm] = "missing"; continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.fbx(filepath=path)
        except Exception as ex:
            probe[nm] = "import failed: %s" % ex; continue
        new = [o for o in bpy.data.objects if o not in before]
        dg = bpy.context.evaluated_depsgraph_get()
        allv, allp, off = [], [], 0
        for o in new:
            if o.type != 'MESH':
                continue
            me = o.evaluated_get(dg).to_mesh()
            nv = len(me.vertices)
            if nv:
                co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
                M = np.array(o.matrix_world)
                b = co @ M[:3, :3].T + M[:3, 3]
                u = np.stack([-b[:, 0], b[:, 2], -b[:, 1]], 1)
                if study:
                    u = u * SCL
                    u = np.stack([u[:, 0] * math.cos(TH) + u[:, 2] * math.sin(TH), u[:, 1], -u[:, 0] * math.sin(TH) + u[:, 2] * math.cos(TH)], 1) + POS
                allp += [tuple(int(i) + off for i in p.vertices) for p in me.polygons]
                allv.append(u); off += nv
            o.evaluated_get(dg).to_mesh_clear()
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        if not allv:
            probe[nm] = "no mesh"; continue
        Vn = np.concatenate(allv)
        tr = BVHTree.FromPolygons([Vector(v) for v in Vn], allp, all_triangles=False, epsilon=0.0)
        best_ = (1e9, None)
        for q in samp[::2]:
            hit = tr.find_nearest(Vector(q), 3.0)
            if hit[0] is not None and hit[3] < best_[0]:
                best_ = (hit[3], [round(float(x), 3) for x in q])
        probe[nm] = {"min_dist_m": round(best_[0], 3) if best_[1] else ">3", "at": best_[1]}
        print("CHECK probe", nm, probe[nm])
    info["neighbour_clearance"] = probe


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


def pv_fibre(m, glow=0.06, rim=0.10):
    """Unity BWK/Soft _Mode 4 look: albedo = vertex colour, rough plush PBR, emission = albedo x (glow + rim x fresnel^3)"""
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "PV"     # b8: predicted Unity screen colour
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.78
    for k, v in (("Sheen Weight", 0.15), ("Sheen Roughness", 0.5), ("Specular IOR Level", 0.25)):
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    ms = nt.nodes.new("ShaderNodeMath"); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = rim; ms.inputs[2].default_value = glow
    nt.links.new(pw.outputs[0], ms.inputs[0])
    if "Emission Color" in bs.inputs:
        nt.links.new(at.outputs["Color"], bs.inputs["Emission Color"])
        nt.links.new(ms.outputs[0], bs.inputs["Emission Strength"])
    nt.links.new(bs.outputs[0], out.inputs[0])


def pv_simple(m, rgb, metal, rough, coat=0.0, emis=0.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*srgb2lin(rgb), 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
    if emis > 0 and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (*srgb2lin(rgb), 1); bs.inputs["Emission Strength"].default_value = emis
    nt.links.new(bs.outputs[0], out.inputs[0])


def pv_flat(m, rgb):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1); em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])


DISC_RGB, RING_RGB = (0.80, 0.56, 0.90), (0.52, 0.30, 0.68)


def pv_baked(m, rim=0.12):
    """b7 Unity BWK/VRBaked look: colour = vertex colour (+ faint fresnel rim)"""
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "PV"     # b8: predicted Unity screen colour
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    ms = nt.nodes.new("ShaderNodeMath"); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = rim; ms.inputs[2].default_value = 1.0
    nt.links.new(pw.outputs[0], ms.inputs[0])
    mx = nt.nodes.new("ShaderNodeVectorMath"); mx.operation = 'SCALE'
    nt.links.new(at.outputs["Color"], mx.inputs[0]); nt.links.new(ms.outputs[0], mx.inputs["Scale"])
    nt.links.new(mx.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs[0])


def preview_look():
    for nm in BAND_MAT.values():
        pv_baked(mat(nm))
    pv_simple(mat(GOLD), (0.95, 0.70, 0.33), 1.0, 0.30, coat=0.3, emis=0.12)   # b9: = the suggested scene-only warm hub gold
    pv_simple(mat(GOLDF), (0.95, 0.70, 0.33), 1.0, 0.24, coat=0.3, emis=0.05)
    pv_simple(mat(DISC), DISC_RGB, 0.0, 0.30, coat=0.5, emis=0.06)
    pv_simple(mat(RING), RING_RGB, 0.0, 0.35, coat=0.3, emis=0.04)


def label_look():
    flat = {BAND_MAT["P"]: (1, 0, 0), BAND_MAT["W"]: (0, 1, 0), BAND_MAT["C"]: (0, 0, 1), GOLD: (1, 1, 0), GOLDF: (1, 0.5, 0),
            DISC: (1, 0, 1), RING: (0.5, 0, 1)}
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


ctr = H + A * (0.35 * EDG[5])
lights = [light("PV_Key", 'AREA', ctr + np.array([-1.6, 2.4, -2.2]), ctr, 560, 2.5, (1.0, 0.94, 0.95)),
          light("PV_Fill", 'AREA', C + np.array([0.3, 0.6, 0.0]), ctr, 260, 3.0, (0.88, 0.84, 1.0)),
          light("PV_Rim", 'AREA', ctr + np.array([1.8, 1.2, 2.6]), ctr, 450, 2.0, (0.85, 0.72, 1.0))]


def render(path, w, h, cam_obj, samples=48):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y = w, h
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if scene.render.film_transparent else 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


marker.hide_render = True; root_e.hide_render = True
preview_look()
bg.inputs["Color"].default_value = (*srgb2lin((0.16, 0.10, 0.24)), 1)
bg.inputs["Strength"].default_value = 1.0
scene.render.film_transparent = True
scene.render.image_settings.color_mode = 'RGBA'
_cm = scene.render.image_settings
render(WORK + "/%s_preview.png" % TAG, 1536, 864, cam)
scene.render.film_transparent = False

if DO_3Q:
    # second angle (3D proof): from camera-left / front, a little above, looking at the hub face, disc, arm and the tufts
    side = nrm(np.cross(UP, A))
    if side @ (C - ctr) < 0:
        side = -side
    p3 = H - A * 2.3 - side * 1.5 + UP * 0.45
    cd3 = bpy.data.cameras.new("PV_3Q"); cd3.lens = 30.0; cd3.sensor_fit = 'HORIZONTAL'; cd3.sensor_width = 36.0
    c3 = bpy.data.objects.new("PV_3Q", cd3); scene.collection.objects.link(c3)
    c3.location = B(p3)
    look_at = H + A * 0.55 + UP * 0.15
    c3.rotation_euler = (B(look_at) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(WORK + "/%s_3q.png" % TAG, 1280, 720, c3, samples=40)
    info["view34_camera"] = {"pos": [round(float(x), 3) for x in p3], "look_at": [round(float(x), 3) for x in look_at]}

if DO_LABEL:
    for lo in lights:
        lo.hide_render = True
    label_look()
    bg.inputs["Color"].default_value = (0, 0, 0, 1)
    scene.render.filter_size = 0.01
    render(WORK + "/%s_label.png" % TAG, 1536, 864, cam, samples=1)
    scene.render.filter_size = 1.5
    for lo in lights:
        lo.hide_render = False

json.dump(info, open(CAP + "/%s_info.json" % TAG, "w"), indent=1)
print("CHECK info", json.dumps({k: info[k] for k in ("hub_point", "axis", "angle_axis_vs_view_ray_at_hub_deg", "screen_axis_deg_below_horizontal", "projected")}))

# ------------------------------------------------------------------ FBX (only the roller group)
if DO_EXPORT:
    preview_look()
    # the three band materials only drive the label render; colour lives in the vertex colours -> every spinning brush mesh gets
    # ONE fibre material; the hub's label face slot merges back into VRM_Gold
    fib_mat = mat("VRM_RollerV8Fibre")
    pv_baked(fib_mat)
    for ob in fib_objs + [o_und]:
        me = ob.data
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        me.materials.clear()
        me.materials.append(fib_mat)
        me.update()
    me = o_hub.data
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    me.materials.clear(); me.materials.append(mat(GOLD)); me.update()
    INTENDED = {}
    for ob in parts:                                    # b8: drop the preview-only attribute, keep "Col" (= the FBX value)
        me = ob.data
        a_ = me.color_attributes.get("Col")
        buf = np.empty(len(me.loops) * 4, np.float32); a_.data.foreach_get("color", buf)
        INTENDED[ob.name] = [round(float(x) * 255, 1) for x in np.median(_l2s(buf.reshape(-1, 4)[:, :3]), 0)]
        pv_ = me.color_attributes.get("PV")
        if pv_ is not None:
            me.color_attributes.remove(pv_)
        me.color_attributes.active_color = me.color_attributes.get("Col")
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root_e, marker] + parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root_e
    path = OUT_DIR + "/" + FBX_NAME
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
              apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
              bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    print("EXPORTED", path, "objects", len(parts) + 2, "tris", TRI_TOTAL, "MB", round(os.path.getsize(path) / 1e6, 2))
    ref = {ob.name: [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box] for ob in parts}
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    worst = 0.0
    names = []
    for ob in bpy.data.objects:
        names.append(ob.name)
        if ob.type != 'MESH' or ob.name not in ref:
            continue
        bb = [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
        mn0 = np.min(np.array(ref[ob.name]), 0); mx0 = np.max(np.array(ref[ob.name]), 0)
        mn1 = np.min(np.array(bb), 0); mx1 = np.max(np.array(bb), 0)
        worst = max(worst, float(np.abs(mn0 - mn1).max()), float(np.abs(mx0 - mx1).max()))
    roots = [o.name for o in bpy.data.objects if o.parent is None]
    print("VERIFY fbx round trip: max world-bounds error", round(worst, 5), "m; top-level nodes", roots, "objects", len(names))
    # b8: RAW FBX vertex colours (expanded by ColorIndex) must equal the intended sRGB-encoded values (b7 bug = linear numbers)
    import addon_utils, sys as _sys
    _p = [m_.__file__ for m_ in addon_utils.modules() if m_.__name__.endswith("io_scene_fbx")]
    _sys.path.insert(0, os.path.dirname(os.path.dirname(_p[0])))
    from io_scene_fbx import parse_fbx
    _root, _ = parse_fbx.parse(path)
    raw = {}
    for el in [c for c in _root.elems if c.id == b"Objects"][0].elems:
        if el.id != b"Geometry":
            continue
        nm_ = el.props[1].split(b"\x00")[0].decode()
        for le in el.elems:
            if le.id == b"LayerElementColor":
                cols_ = idx_ = None
                for sub in le.elems:
                    if sub.id == b"Colors":
                        cols_ = np.array(sub.props[0], float).reshape(-1, 4)[:, :3]
                    if sub.id == b"ColorIndex":
                        idx_ = np.array(sub.props[0], int)
                if cols_ is not None:
                    full = cols_[idx_] if idx_ is not None else cols_
                    raw.setdefault(nm_, [round(float(x) * 255, 1) for x in np.median(full, 0)])
    vc_check = {k: {"intended": INTENDED.get(k), "fbx_raw": raw.get(k)} for k in INTENDED}
    print("VERIFY fbx raw vertex colours (median 0-255)", json.dumps(vc_check))
    info["fbx_vc_check"] = vc_check


# ------------------------------------------------------------------ b8 vs b7 clearance (actual geometry, same measure for both)
def cl_stats(P):
    P = np.asarray(P, float)
    a2 = _cl[:-1][:, [0, 2]]; ab = _cl[1:][:, [0, 2]] - a2; sg = np.linalg.norm(np.diff(_cl, axis=0), axis=1)
    low = P[np.argsort(P[:, 1])[:6000]]
    qq = low[:, [0, 2]]
    tt = np.clip(((qq[:, None, :] - a2[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
    dd = np.linalg.norm(qq[:, None, :] - (a2[None] + tt[..., None] * ab[None]), axis=-1)
    ib = np.argmin(dd, 1); s_ = _cs[ib] + tt[np.arange(len(low)), ib] * sg[ib]; dmin = dd[np.arange(len(low)), ib]
    near = dmin < 1.2
    t_ax = (low - H[None]) @ A
    out = {"lowest_y_within_1p2m": round(float(low[near, 1].min()), 3) if near.any() else None,
           "hub_zone_lowest_y_within_1p2m": round(float(low[near & (t_ax < T_CUT1), 1].min()), 3) if (near & (t_ax < T_CUT1)).any() else None,
           "per_s_bin_lowest_y": []}
    for s0 in np.arange(8.5, 11.5, 0.5):
        m_ = near & (s_ >= s0) & (s_ < s0 + 0.5)
        if m_.any():
            out["per_s_bin_lowest_y"].append([float(s0), round(float(low[m_, 1].min()), 3)])
    ss = np.linspace(8.6, 9.8, 25)
    line = np.stack([np.interp(ss, _cs, _cl[:, 0]), np.interp(ss, _cs, _cl[:, 1]) + 0.95, np.interp(ss, _cs, _cl[:, 2])], 1)
    out["min_dist_to_path_line_s8.6-9.8_at_+0.95m"] = round(float(np.min(np.linalg.norm(P[:, None, :] - line[None], axis=-1))), 3)
    # roller's own frame (the brush spins): max fibre radius per 0.1 m of axial position t from the hub face
    rel = P - H[None]; ta = rel @ A; ra = np.linalg.norm(rel - A[None] * ta[:, None], axis=1)
    out["max_radius_per_t"] = [[round(float(t0), 2), round(float(ra[(ta >= t0) & (ta < t0 + 0.1)].max()), 3)]
                               for t0 in np.arange(0.2, 1.8, 0.1) if ((ta >= t0) & (ta < t0 + 0.1)).any()]
    return out


b8_pts = np.concatenate(LOCK_PTS + [UND_PTS])
cmp_ = {TAG: cl_stats(b8_pts)}
for _lbl, _fbx in (("b9_it422", B9_FBX),):   # b9: same measure on the integrated FBXs
    if not os.path.exists(_fbx):
        continue
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=_fbx)
    bpy.context.view_layer.update()
    pts7 = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("VR_RollerV3_Brush"):
            co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            M = np.array(ob.matrix_world); b = co @ M[:3, :3].T + M[:3, 3]
            pts7.append(np.stack([-b[:, 0], b[:, 2], -b[:, 1]], 1))
    if pts7:
        cmp_[_lbl] = cl_stats(np.concatenate(pts7))
print("CHECK clearance b9 vs b8 / b6", json.dumps(cmp_))
info["clearance_vs_integrated"] = cmp_
info["clearance_cut"] = CUT_LOG
info["vc_gain_unity"] = VC_GAIN
json.dump(info, open(CAP + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1), "s")
