# VR_S1 opening screen - ROLLER v4 c1 (agent blender:opening-asset, opening-gate audit N1, 2026-12-03): the giant fluffy roller's
# fibres rebuilt as ALPHA STRAND CARDS over an opaque scalloped tuft undercoat (b5-b10 = opaque per-strand geometry, all read as
# stiff bristles / stacked discs; audit RANKED.md N1 + OG1_AUDIT_it201.md item 3).
# Mount (gold hub + lavender disc + gold arm), the root empty and the axis marker are taken UNCHANGED from the b9 FBX (in Unity since
# it201: hub size + warm hub gold MATCHED), so the 10 object names / pivot / axis / scale stay identical to b9 (integration = an FBX
# swap in the config; the spin block (child prefix VR_RollerV3_Brush) works unchanged).
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v4_cards.py roller_v4_c1
#   env: RV4_TAG (c1), RV4_EXPORT (1), RV4_W (json [pink, cyan, white] band widths m, far pink = rest), RV4_R (json 4 band radii),
#        RV4_FACE / RV4_SIDE / RV4_FAR (card counts), RV4_3Q (1)
# Coordinates: UNITY world metres, converted with B(u) = (-x, -z, y) exactly like roller_v3*.py.
import bpy, bmesh, json, math, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
CAP3 = ROOT + "/Captures/vr_s1/roller_v3"
OUTC = ROOT + "/Captures/vr_s1/roller_v4/c1"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV4"
B9_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
TAG = os.environ.get("RV4_TAG", "c1")
FBX_NAME = "VR_RollerV4_cards_%s.fbx" % TAG
ATLAS_NAME = "T_RollerV4_StrandAtlas.png"
DO_EXPORT = os.environ.get("RV4_EXPORT", "1") == "1"
DO_3Q = os.environ.get("RV4_3Q", "1") == "1"
os.makedirs(OUTC, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
rng = np.random.default_rng(20261203)

# ------------------------------------------------------------------ locked compare camera (Unity world) = roller_v3_b9_pastel.py
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37


def proj(P):
    d = np.asarray(P, float) - C; z = float(d @ FWD)
    return (0.5 + FX * float(d @ RIGHT) / z, CY - FY * float(d @ UP) / z, z)


def B(u):
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


def Bn(a):
    a = np.asarray(a, float); return np.stack([-a[:, 0], -a[:, 2], a[:, 1]], 1)


def Un(b):
    b = np.asarray(b, float); return np.stack([-b[:, 0], b[:, 2], -b[:, 1]], 1)


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def srgb2lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _l2s(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


# Unity colour chain of b9 (BWK/VRBaked-style pow 2.2 x _Gain -> URP post it155..it201) and its inverse - unchanged from b9
VC_GAIN = 1.8
POST = dict(exposure=-0.15, contrast=22.0, saturation=12.0)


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
    x = np.maximum(np.asarray(fbx01, float), 0) ** 2.2 * VC_GAIN * 2 ** POST["exposure"]
    x = np.maximum(_logc2lin((_lin2logc(x) - 0.4135884) * (1 + POST["contrast"] / 100) + 0.4135884), 0)
    lum = (x * np.array([0.2126, 0.7152, 0.0722])).sum(-1, keepdims=True)
    x = np.maximum(lum + (1 + POST["saturation"] / 100) * (x - lum), 0)
    return np.clip(_neutral(x), 0, 1)


def enc(screen01):
    t = np.clip(np.asarray(screen01, float), 0, 1); v = t.copy()
    for _ in range(45):
        v = np.clip(v + 0.7 * (t - _l2s(unity_screen_lin(v))), 0, 1)
    return v


# ------------------------------------------------------------------ measured fit (same file + same derived values as b9)
fit = json.load(open(CAP3 + "/tools/fit_p0.json"))
P_ = fit["params"]
A = nrm(fit["axis"]); H = np.array(fit["hub_point"])
RH, LH, RD, DD, DL = P_["rh"] * 0.75, P_["lh"], P_["rd"] * 0.75, P_["dd"], P_["DL"]
EF = np.array(P_["edges"], float)
TB = LH + DD
E1 = nrm(np.cross(UP, A)); E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2
MF = P_["mf"]
# c1 bands near -> far: PINK (face fan + its rim) / CYAN / thin WHITE / FAR PINK (no second pink band, audit N1).
# Widths: compromise between the audit's starting values (.19 / .40 / .14 / .66) and b9's measured approved centre-line probe
# (cyan t ~.69-1.03 from the hub face = .41 m of pink before the cyan): pink .36 / cyan .36 / white .14 / far pink = rest (.53).
W3 = json.loads(os.environ.get("RV4_W", "[0.46, 0.31, 0.16]"))
E0, E5 = float(EF[0]), float(EF[5])
EDG = np.array([E0, E0 + W3[0], E0 + W3[0] + W3[1], E0 + W3[0] + W3[1] + W3[2], E5])
RK = np.array(json.loads(os.environ.get("RV4_R", json.dumps([P_["R"][0], P_["R"][2] * 0.98, 0.58, P_["R"][4] * 0.94]))), float)
MM = float(os.environ.get("RV4_MM", "0.88"))      # notch between bands = distinct rounded disc rings
BAND_CLS = ["P", "C", "W", "P"]
LABEL_RGB = {"P": (1, 0, 0), "W": (0, 1, 0), "C": (0, 0, 1)}


def profile(t):
    t = np.asarray(t, float)
    bi = (t >= EDG[1]).astype(int) + (t >= EDG[2]) + (t >= EDG[3])
    lo, hi = EDG[bi], EDG[bi + 1]
    x = np.clip((t - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    shape = 1 - (1 - MM) * (2 * x - 1) ** 2
    shape = np.where((bi == 0) & (x < 0.5), 1.0, shape)
    far = (bi == 3) & (x > 0.5)
    shape = np.where(far, np.sqrt(np.clip(1 - (1 - MF) * ((x - 0.5) / 0.5) ** 2, 0, 1)), shape)
    return RK[bi] * shape, bi


def face_t(rho):
    return TB - DL * np.clip((np.asarray(rho, float) - RD) / max(RK[0] - RD, 1e-3), 0, 1) ** 1.4


# clearance rule of b8 / b9 UNCHANGED (rotationally symmetric, the brush spins): cut over the face fan + first 12 cm, fading to 0 at
# b9's cyan start + 4 cm (absolute t), and the it155 per-t radius cap - 8 mm
TIPS, CUT_M = 0.995, 0.10
T_CUT0, T_CUT1 = E0 + 0.12, 0.6814 + 0.04
_IT155_MAXR = [0.55, 0.549, 0.547, 0.563, 0.569, 0.586, 0.601, 0.605, 0.597, 0.574, 0.575, 0.636, 0.651, 0.645, 0.605, 0.599]


def _cap_it155(t):
    cb = lambda x: np.array(_IT155_MAXR)[np.clip(np.floor((x - 0.2) / 0.1).astype(int), 0, len(_IT155_MAXR) - 1)]
    tb = np.asarray(t, float)
    return np.minimum(np.minimum(cb(tb - 0.07), cb(tb)), cb(tb + 0.07)) - 0.008


def r_max(t):
    t = np.asarray(t, float)
    w = np.clip((T_CUT1 - t) / (T_CUT1 - T_CUT0), 0, 1)
    return np.minimum(profile(np.clip(t, EDG[0], EDG[4] - 1e-4))[0] * TIPS - CUT_M * w, _cap_it155(t))


def tr_of(P):
    rel = np.asarray(P, float) - H[None]; t = rel @ A
    return t, np.linalg.norm(rel - A[None] * t[:, None], axis=1)


# ------------------------------------------------------------------ colours (wanted SCREEN sRGB, audit spec + approved class medians)
def _c(*v):
    return np.array(v, float) / 255.0


STOPS = {"P": [_c(222, 70, 150), _c(242, 118, 192), _c(252, 196, 226)],   # r6 vivid (r5 pale mauve)   # r2 lighter (r1 meanV .787 vs approved .877)
         "C": [_c(64, 166, 222), _c(100, 194, 238), _c(186, 236, 252)],
         "W": [_c(242, 232, 247), _c(253, 245, 253), _c(255, 252, 255)]}
STOP_Q = (0.0, 0.25, 1.0)
KEYL = nrm(-0.50 * RIGHT + 0.80 * UP - 0.45 * FWD)
BOUNCE = np.array([0.10, 0.02, 0.13])


def ramp(cls_arr, q):
    q = np.clip(np.asarray(q, float), 0, 1)
    out = np.zeros((len(q), 3))
    for k, st in STOPS.items():
        m = cls_arr == k
        if not m.any():
            continue
        qq = q[m]
        a = np.clip(qq / STOP_Q[1], 0, 1)[:, None]; b = np.clip((qq - STOP_Q[1]) / (1 - STOP_Q[1]), 0, 1)[:, None]
        out[m] = np.where(qq[:, None] < STOP_Q[1], st[0] + (st[1] - st[0]) * a, st[1] + (st[2] - st[1]) * b)
    return out


def bake_light(cols, nrmls):
    d = np.clip(((nrmls @ KEYL) + 0.5) / 1.5, 0, 1)
    f = 0.94 + 0.22 * d                                     # r3: brighter (r2 meanV .813 vs approved .877)
    up = np.clip(-(nrmls @ UP), 0, 1)
    c = np.clip(cols * f[:, None] + BOUNCE[None] * up[:, None] * 0.6, 0, 1)
    sheen = 0.22 * np.clip(nrmls @ KEYL, 0, 1)[:, None] ** 2
    return np.clip(c + (1 - c) * sheen, 0, 1)


def band_blend(t, cls_now):
    """soft colour class mix at the band edges: returns the neighbour class + weight (0..0.5)"""
    nb = np.array(cls_now, dtype=object); w = np.zeros(len(t))
    for e in range(1, 4):
        d = t - EDG[e]
        ww = 0.5 * np.clip(1 - np.abs(d) / 0.02, 0, 1) ** 1.5
        m = ww > w
        nb[m] = np.where(d[m] < 0, BAND_CLS[e], BAND_CLS[e - 1])
        w[m] = ww[m]
    return nb, w


# ------------------------------------------------------------------ 0. scene: b9 mount + hierarchy from its FBX (names kept)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=B9_FBX)
bpy.context.view_layer.update()
objs = {o.name: o for o in bpy.data.objects}
print("CHECK b9 import objects", sorted(objs.keys()))


def world_pts(ob):
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world); return Un(co @ M[:3, :3].T + M[:3, 3])


_lay = json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]
_cl = np.array([(p["x"], p["y"], p["z"]) for p in _lay])
_cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_cl, axis=0), axis=1))])


def cl_stats(P):
    """= roller_v3_b9_pastel.py cl_stats (same measure for b9 and c1)"""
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
    t_, r_ = tr_of(P)
    out["max_radius_per_t"] = [[round(float(t0), 2), round(float(r_[(t_ >= t0) & (t_ < t0 + 0.1)].max()), 3)]
                               for t0 in np.arange(0.2, 1.8, 0.1) if ((t_ >= t0) & (t_ < t0 + 0.1)).any()]
    return out


brush_names = [n for n in objs if n.startswith("VR_RollerV3_Brush")]
b9_pts = np.concatenate([world_pts(objs[n]) for n in brush_names])
CL_B9 = cl_stats(b9_pts)
print("CHECK b9 clearance", json.dumps(CL_B9))
root_e = objs["VR_RollerV3"]; marker = objs["VR_RollerV3_AxisMarker"]
mounts = [objs[n] for n in ("VR_RollerV3_Mount_Hub", "VR_RollerV3_Mount_Disc", "VR_RollerV3_Mount_Arm")]
# the importer may give the root an axis-conversion rotation / scale: restore b9's export state (root = pure translation at the hub
# point, identity rotation, scale 1) while keeping every child's world matrix
_keep = {o.name: o.matrix_world.copy() for o in [marker] + mounts}
print("CHECK imported root matrix", [[round(x, 4) for x in row] for row in root_e.matrix_world])
root_e.matrix_world = Matrix.Translation(B(H))
bpy.context.view_layer.update()
for o in [marker] + mounts:
    o.matrix_world = _keep[o.name]
bpy.context.view_layer.update()
print("CHECK root at", [round(x, 4) for x in Un(np.array([root_e.matrix_world.translation]))[0]], "hub point", H.round(4).tolist())
for n in brush_names:
    me = objs[n].data; bpy.data.objects.remove(objs[n], do_unlink=True); bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ 1. strand atlas (512 x 512 RGBA, 2 x 2 variants)
def make_atlas(path):
    S = 256; img = np.zeros((512, 512, 4), np.float32)
    yy, xx = np.mgrid[0:S, 0:S]
    v = (yy + 0.5) / S; x = (xx + 0.5) / S                    # v = 0 at the ROOT (bottom row of the Blender image)
    for ci, (cx, cy) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        r = np.random.default_rng(100 + ci)
        ns = [46, 58, 66, 40][ci]; ncl = [2, 3, 3, 2][ci]   # r5: 2-3 locks per card
        ccen = np.sort(r.uniform(0.14, 0.86, ncl)); clean = r.uniform(-0.10, 0.10, ncl); ccurl = r.uniform(-0.06, 0.06, ncl)
        alpha = np.zeros((S, S)); lum = np.zeros((S, S))
        for s in range(ns):
            k = r.integers(ncl)
            x0 = np.clip(ccen[k] + r.normal(0, 0.05), 0.04, 0.96)   # r4: tight clumps = visible locks with gaps
            Ls = r.uniform(0.72, 0.98) * (1.0 - 0.18 * abs(x0 - ccen[k]) / 0.2)       # clump centre longest = rounded tuft head
            Ls = float(np.clip(Ls, 0.55, 0.98))
            lean = clean[k] + r.normal(0, 0.025); curl = ccurl[k] + r.normal(0, 0.015)
            q = np.clip(v / Ls, 0, 1)
            xc = x0 + lean * q ** 1.2 + curl * q ** 2.5
            w0 = r.uniform(1.0, 3.0) / S * 0.5                                   # half width 0.5-1.5 px
            hw = w0 * (1.0 - 0.55 * q ** 2)
            d = np.abs(x - xc)
            cov = np.clip((hw - d) * S + 0.5, 0, 1)
            tipf = np.clip((Ls - v) / 0.07, 0, 1); tipf = tipf * tipf * (3 - 2 * tipf)   # soft rounded tip
            a_s = cov * tipf * (v <= Ls)
            core = 1.0 - 0.25 * np.clip(d / np.maximum(hw, 1e-4), 0, 1) ** 2
            l_s = r.uniform(0.85, 1.0) * core
            upd = a_s > alpha
            lum = np.where(upd, l_s, lum); alpha = np.maximum(alpha, a_s)
        alpha = np.maximum(alpha, (v < 0.10).astype(float))                    # solid root strip merges into the undercoat
        alpha = alpha * (1.0 - 0.22 * v)                                       # gentle global fade root -> tip
        lum = np.where(lum > 0, lum, 0.88) * (0.82 + 0.18 * np.clip(v / 0.7, 0, 1))   # r6: root .62 -> 1.0, dark between strands (depth inside each card)
        img[cy * S:(cy + 1) * S, cx * S:(cx + 1) * S, 0] = lum
        img[cy * S:(cy + 1) * S, cx * S:(cx + 1) * S, 1] = lum
        img[cy * S:(cy + 1) * S, cx * S:(cx + 1) * S, 2] = lum
        img[cy * S:(cy + 1) * S, cx * S:(cx + 1) * S, 3] = alpha
    im = bpy.data.images.new("T_RollerV4_StrandAtlas", 512, 512, alpha=True, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    im.alpha_mode = 'STRAIGHT'
    cov = [round(float((img[cy * 256:(cy + 1) * 256, cx * 256:(cx + 1) * 256, 3] > 0.4).mean()), 3) for cx, cy in [(0, 0), (1, 0), (0, 1), (1, 1)]]
    print("CHECK atlas", path, "clip>0.4 coverage per variant", cov)
    return im, cov


ATLAS_IMG, ATLAS_COV = make_atlas(ASSET + "/" + ATLAS_NAME)


# ------------------------------------------------------------------ 2. card builder
class Cards:
    def __init__(self):
        self.V, self.N, self.UV, self.COL, self.LB, self.root, self.cid = [], [], [], [], [], [], []
        self.n = 0


def build_cards(P0, D, L, Wd, Wv, Bv, cls, qfun, nrm_env, variant):
    """P0 roots (n,3), D unit dirs, L lengths, Wd unit width dirs, Wv widths, Bv bend vectors (x L, at the tip), cls band class,
    qfun(s, P) -> colour ramp position per section, nrm_env (n,3) envelope proxy normals. 4 sections -> 8 verts / 3 quads per card."""
    n = len(P0); secs = np.array([0.0, 1 / 3, 2 / 3, 1.0])
    pts = np.zeros((n, 4, 2, 3)); uvs = np.zeros((n, 4, 2, 2)); cols = np.zeros((n, 4, 2, 3))
    cu = (variant % 2) * 0.5; cvv = (variant // 2) * 0.5
    for i, s in enumerate(secs):
        c = P0 + D * (L * s)[:, None] + Bv * (L * s * s)[:, None]
        w = Wv * (1.0 - 0.30 * s)
        pts[:, i, 0] = c - Wd * (0.5 * w)[:, None]; pts[:, i, 1] = c + Wd * (0.5 * w)[:, None]
        uvs[:, i, 0, 0] = cu + 0.012; uvs[:, i, 1, 0] = cu + 0.488
        uvs[:, i, :, 1] = cvv + 0.004 + 0.492 * s
        q = qfun(s, c)
        nb, wb = band_blend(tr_of(c)[0], cls)
        col = ramp(cls, q); col2 = ramp(nb, q)
        col = col + (col2 - col) * wb[:, None]
        cols[:, i, 0] = cols[:, i, 1] = col
    return pts, uvs, cols


def to_mesh(name, pts, uvs, cols_screen, nrm_env, labels, mname):
    n = pts.shape[0]
    V = pts.reshape(-1, 3)                                      # (n*8, 3) Unity world
    base = np.arange(n)[:, None] * 8
    quads = []
    for i in range(3):
        a = 2 * i
        quads.append(np.stack([base[:, 0] + a, base[:, 0] + a + 1, base[:, 0] + a + 3, base[:, 0] + a + 2], 1))
    F = np.concatenate(quads, 0)
    o = np.array(B(H))
    Vb = Bn(V) - o[None]
    me = bpy.data.meshes.new(name)
    me.from_pydata(Vb.tolist(), [], F.tolist())
    me.update()
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", uvs.reshape(-1, 2)[li].astype(np.float32).ravel())
    cs = cols_screen.reshape(-1, 3)
    nv = np.repeat(nrm_env, 8, 0)
    lit = bake_light(cs, nv)
    e = enc(lit)
    col_attr = np.ones((len(li), 4), np.float32); col_attr[:, :3] = srgb2lin(e)[li]
    a1 = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); a1.data.foreach_set("color", col_attr.ravel())
    pv = np.ones((len(li), 4), np.float32); pv[:, :3] = unity_screen_lin(e)[li]
    a2 = me.color_attributes.new("PV", 'FLOAT_COLOR', 'CORNER'); a2.data.foreach_set("color", pv.ravel())
    lb = np.ones((len(li), 4), np.float32); lb[:, :3] = np.repeat(labels, 8, 0)[li]
    a3 = me.color_attributes.new("LB", 'FLOAT_COLOR', 'CORNER'); a3.data.foreach_set("color", lb.ravel())
    me.color_attributes.active_color = a1
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    nb_ = Bn(nv); me.shade_smooth()
    try:
        me.normals_split_custom_set_from_vertices([tuple(x) for x in nb_])
    except Exception as ex:
        print("WARN custom normals", ex)
    me.materials.append(bpy.data.materials.get(mname) or bpy.data.materials.new(mname))
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.location = B(H)
    return ob


def er_et(theta):
    er = np.cos(theta)[:, None] * E1[None] + np.sin(theta)[:, None] * E2[None]
    et = -np.sin(theta)[:, None] * E1[None] + np.cos(theta)[:, None] * E2[None]
    return er, et


def rot_about(v, axis, ang):
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return v * c + np.cross(axis, v) * s + axis * (axis * v).sum(1, keepdims=True) * (1 - c)


def fit_clear(P0, D, L, Bv, Wv, Wd):
    """scale every card about its root so that all its section points (+ half width) stay inside r_max(t)"""
    f = np.ones(len(P0)); t0, r0 = tr_of(P0)
    for s in (1 / 3, 2 / 3, 1.0):
        c = P0 + D * (L * s)[:, None] + Bv * (L * s * s)[:, None]
        for sg in (-1, 1):
            pp = c + sg * Wd * (0.5 * Wv * (1 - 0.3 * s))[:, None]
            t_, r_ = tr_of(pp); rm = r_max(t_)
            over = r_ > rm
            ff = np.ones(len(P0)); ff[over] = np.clip((rm[over] - r0[over]) / np.maximum(r_[over] - r0[over], 1e-4) / s, 0.2, 1.0)
            f = np.minimum(f, ff)
    return L * f, int((f < 0.999).sum())


N_FACE = int(os.environ.get("RV4_FACE", "2400"))
N_SIDE = int(os.environ.get("RV4_SIDE", "20000"))
N_FAR = int(os.environ.get("RV4_FAR", "1800"))
UND = 0.74
LOG = {}

# (a) SIDE cards: clumps of 4-7 radial cards over every band side, length = band dome profile, edge cards lean out (rounded rings)
bandL = EDG[1:] - EDG[:-1]; area = 2 * math.pi * RK * bandL
area[2] *= 1.25                                                     # thin white ring a little denser (clean ring, no gaps)
nside = np.round(N_SIDE * area / area.sum()).astype(int)
P_l, D_l, L_l, Wd_l, Wv_l, Bv_l, cls_l, ne_l, var_l, q0_l = [], [], [], [], [], [], [], [], [], []
for b in range(4):
    nb = int(nside[b]); ncl = max(1, nb // 5)
    lo, hi = EDG[b] + (0.02 if b == 0 else 0.0), EDG[b + 1]
    tc = rng.uniform(lo, hi, ncl); thc = rng.uniform(0, 2 * math.pi, ncl)
    cj = rng.normal(0, math.radians(5), (ncl, 2)); clf = rng.uniform(0.95, 1.0, ncl)
    ci = rng.integers(0, ncl, nb)
    dt = rng.normal(0, 0.012, nb); dth = rng.normal(0, 0.012, nb) / RK[b]
    t = np.clip(tc[ci] + dt, lo, hi - 1e-4); th = thc[ci] + dth
    er, et = er_et(th)
    x = (t - EDG[b]) / bandL[b]
    lean = np.where(x < 0.5, 0.12, 0.40 if b < 3 else 0.55) * (2 * x - 1) * (0.75 if b == 2 else 1.0)   # r2: little lean toward the hub (camera side)
    if b == 3:
        lean = np.where(x > 0.5, 0.55 + 1.2 * (x - 0.5), lean)            # far end rounds over
    D = nrm_rows(er + lean[:, None] * A[None] + (cj[ci, 0] + rng.normal(0, math.radians(2), nb))[:, None] * A[None]
                 + (cj[ci, 1] + rng.normal(0, math.radians(2), nb))[:, None] * et)
    rr = UND * profile(t)[0] - 0.012
    P0 = H[None] + A[None] * t[:, None] + er * rr[:, None]
    dist_c = np.sqrt(dt ** 2 + (dth * RK[b]) ** 2)
    lf = clf[ci] * rng.uniform(0.97, 1.0, nb) * (1 - 0.06 * np.clip(dist_c / 0.025, 0, 1) ** 2)
    rtip = profile(np.clip(t + lean * 0.06, EDG[0], EDG[4] - 1e-4))[0] * TIPS * lf
    L = (rtip - rr) / np.maximum((D * er).sum(1), 0.45)
    phi = rng.uniform(-math.radians(30), math.radians(30), nb)
    Wd = nrm_rows(rot_about(et - D * (D * et).sum(1, keepdims=True), D, phi))
    Wv = rng.uniform(0.018, 0.026, nb)   # r5 (r4 2.8-4.2 cm read grey + blotchy): wide clumped cards (r3 1.2-2 cm read as blurred fuzz: strands below 1 px)
    Bv = 0.10 * np.sign(lean)[:, None] * A[None] * np.abs(lean)[:, None] / 0.55 + rng.normal(0, 0.025, nb)[:, None] * et - 0.04 * er
    P_l.append(P0); D_l.append(D); L_l.append(L); Wd_l.append(Wd); Wv_l.append(Wv); Bv_l.append(Bv)
    cls_l.append(np.array([BAND_CLS[b]] * nb, dtype=object)); ne_l.append(nrm_rows(er + 0.6 * lean[:, None] * A[None]))
    var_l.append(rng.integers(0, 4, nb))
SIDE = dict(P0=np.concatenate(P_l), D=np.concatenate(D_l), L=np.concatenate(L_l), Wd=np.concatenate(Wd_l), Wv=np.concatenate(Wv_l),
            Bv=np.concatenate(Bv_l), cls=np.concatenate(cls_l), ne=np.concatenate(ne_l), var=np.concatenate(var_l))
SIDE["L"], LOG["side_cut"] = fit_clear(SIDE["P0"], SIDE["D"], SIDE["L"], SIDE["Bv"], SIDE["Wv"], SIDE["Wd"])
SIDE["lf_jit"] = rng.uniform(-0.03, 0.03, len(SIDE["L"]))

# (b) FACE fan: radial cards lying in the (slightly concave) hub face, rooted from the lavender disc outward, swirl + forward bulge
nf = N_FACE
ncf = nf // 4; cth = rng.uniform(0, 2 * math.pi, ncf); cfi = rng.integers(0, ncf, nf)
th = cth[cfi] + rng.normal(0, 0.02, nf)
u_ = rng.uniform(0, 1, nf) ** 1.5
rho0 = 0.97 * RD + (0.70 * RK[0] - 0.97 * RD) * u_
er, et = er_et(th)
rho_t = RK[0] * TIPS * rng.uniform(0.90, 1.0, nf)
t0 = face_t(rho0) + 0.014 + rng.uniform(-0.004, 0.004, nf)
tt = face_t(rho_t) - rng.uniform(0.0, 0.025, nf)
P0 = H[None] + A[None] * t0[:, None] + er * rho0[:, None]
Pt = H[None] + A[None] * tt[:, None] + er * rho_t[:, None] + et * (rng.normal(0, 0.02, nf) * (rho_t - rho0))[:, None]
vec = Pt - P0; L = np.linalg.norm(vec, axis=1); D = vec / L[:, None]
phi = rng.uniform(-math.radians(25), math.radians(25), nf)
Wd = nrm_rows(rot_about(et - D * (D * et).sum(1, keepdims=True), D, phi))
Wv = rng.uniform(0.020, 0.030, nf)
Bv = rng.normal(0, 0.03, nf)[:, None] * et - A[None] * rng.uniform(0.0, 0.10, nf)[:, None]
FACE = dict(P0=P0, D=D, L=L, Wd=Wd, Wv=Wv, Bv=Bv, cls=np.array(["P"] * nf, dtype=object),
            ne=nrm_rows(-A[None] * 0.85 + er * 0.35), var=rng.integers(0, 4, nf), rho0=rho0)
FACE["L"], LOG["face_cut"] = fit_clear(FACE["P0"], FACE["D"], FACE["L"], FACE["Bv"], FACE["Wv"], FACE["Wd"])

# (c) FAR end: cards over the rounded far cap, pointing out and back (+A)
nfa = N_FAR
t = E5 - 0.16 * rng.uniform(0, 1, nfa) ** 0.8
th = rng.uniform(0, 2 * math.pi, nfa); er, et = er_et(th)
rr = np.maximum(UND * profile(np.clip(t, EDG[0], E5 - 1e-4))[0] - 0.01, 0.05)
al = np.radians(25 + 55 * np.clip((t - (E5 - 0.16)) / 0.16, 0, 1))
D = nrm_rows(er * np.cos(al)[:, None] + A[None] * np.sin(al)[:, None] + rng.normal(0, 0.06, (nfa, 1)) * et)
L = rng.uniform(0.10, 0.16, nfa)
L = np.minimum(L, np.maximum((E5 + 0.05 - t) / np.maximum((D @ A), 0.2), 0.04))
P0 = H[None] + A[None] * t[:, None] + er * rr[:, None]
Wd = nrm_rows(np.cross(D, er)); Wv = rng.uniform(0.018, 0.026, nfa)
Bv = 0.06 * A[None] + rng.normal(0, 0.04, nfa)[:, None] * et
FAR = dict(P0=P0, D=D, L=L, Wd=Wd, Wv=Wv, Bv=Bv, cls=np.array(["P"] * nfa, dtype=object), ne=nrm_rows(er + A[None]),
           var=rng.integers(0, 4, nfa))
FAR["L"], LOG["far_cut"] = fit_clear(FAR["P0"], FAR["D"], FAR["L"], FAR["Bv"], FAR["Wv"], FAR["Wd"])


def all_card_pts(S):
    out = []
    for s in (0.0, 1 / 3, 2 / 3, 1.0):
        c = S["P0"] + S["D"] * (S["L"] * s)[:, None] + S["Bv"] * (S["L"] * s * s)[:, None]
        for sg in (-1, 1):
            out.append(c + sg * S["Wd"] * (0.5 * S["Wv"] * (1 - 0.3 * s))[:, None])
    return np.concatenate(out)


# (d) clearance "never lower than b9 at any s-bin" (rest pose, same cl_stats): shrink a rotationally symmetric t-window around
# any offending point and re-check (the brush spins, so the fix must hold at every angle)
b9_bins = {b[0]: b[1] for b in CL_B9["per_s_bin_lowest_y"]}
SHRINK = []
for it in range(8):
    allp = np.concatenate([all_card_pts(S) for S in (SIDE, FACE, FAR)])
    cs_ = cl_stats(allp)
    bad = [(s0, y) for s0, y in cs_["per_s_bin_lowest_y"] if s0 in b9_bins and y < b9_bins[s0] - 1e-4]
    if cs_["lowest_y_within_1p2m"] is not None and CL_B9["lowest_y_within_1p2m"] is not None and cs_["lowest_y_within_1p2m"] < CL_B9["lowest_y_within_1p2m"] - 1e-4:
        bad.append(("all", cs_["lowest_y_within_1p2m"]))
    if not bad:
        break
    low = allp[np.argsort(allp[:, 1])[:300]]
    a2 = _cl[:-1][:, [0, 2]]; ab = _cl[1:][:, [0, 2]] - a2
    qq = low[:, [0, 2]]
    tt_ = np.clip(((qq[:, None, :] - a2[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
    dd = np.linalg.norm(qq[:, None, :] - (a2[None] + tt_[..., None] * ab[None]), axis=-1).min(1)
    tl = tr_of(low[dd < 1.2])[0]
    tw0, tw1 = float(tl.min()) - 0.03, float(tl.max()) + 0.03
    SHRINK.append([round(tw0, 3), round(tw1, 3), bad])
    for S in (SIDE, FACE, FAR):
        tp = tr_of(S["P0"] + S["D"] * S["L"][:, None])[0]
        m = (tp >= tw0) & (tp <= tw1)
        S["L"][m] *= 0.96
LOG["shrink_iterations"] = SHRINK
CL_C1 = cl_stats(np.concatenate([all_card_pts(S) for S in (SIDE, FACE, FAR)]))
print("CHECK clearance c1 cards", json.dumps(CL_C1), "shrink", json.dumps(SHRINK))


def card_set_to_mesh(name, S, qmode):
    def qfun(s, c):
        if qmode == "face":
            rr = tr_of(c)[1]
            return 0.45 * s + 0.55 * np.clip((rr - RD) / (RK[0] - RD), 0, 1)
        return np.clip(s * (1.0 + S.get("lf_jit", 0.0)), 0, 1)
    allp, allu, allc = [], [], []
    for vv in range(4):
        m = S["var"] == vv
        sub = {k: (v[m] if isinstance(v, np.ndarray) and len(v) == len(S["var"]) else v) for k, v in S.items()}
        def qf(s, c, sub=sub):
            if qmode == "face":
                rr = tr_of(c)[1]
                return 0.45 * s + 0.55 * np.clip((rr - RD) / (RK[0] - RD), 0, 1)
            return np.clip(s * (1.0 + sub["lf_jit"]), 0, 1) if "lf_jit" in sub else s * np.ones(len(c))
        p, u, c = build_cards(sub["P0"], sub["D"], sub["L"], sub["Wd"], sub["Wv"], sub["Bv"], sub["cls"], qf, sub["ne"], vv)
        allp.append(p); allu.append(u); allc.append(c)
        S.setdefault("_order", []).append(np.where(m)[0])
    order = np.concatenate(S["_order"])
    ne = S["ne"][order]; cls = S["cls"][order]
    lab = np.array([LABEL_RGB[k] for k in cls], float)
    return to_mesh(name, np.concatenate(allp), np.concatenate(allu), np.concatenate(allc), ne, lab, "VRM_RollerV4Card")


# ------------------------------------------------------------------ 3. undercoat: opaque scalloped tuft volume (one revolve)
NT = 128
prof = []
for rho in np.linspace(0.92 * RD, UND * RK[0], 8):
    prof.append((float(face_t(rho)) + 0.030, float(rho)))
for t in np.linspace(E0 + 0.035, E5 - 0.03, 96):
    prof.append((float(t), float(UND * profile(t)[0])))
for k in range(1, 9):
    a = k / 8 * math.pi / 2
    prof.append((E5 - 0.03 + 0.05 * math.sin(a), max(float(UND * profile(E5 - 1e-4)[0]) * math.cos(a), 0.008)))
prof = np.array(prof)
th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
NPf = len(prof)
tt_g = np.repeat(prof[:, 0][:, None], NT, 1); rr_g = np.repeat(prof[:, 1][:, None], NT, 1)
bi_g = profile(np.clip(tt_g, EDG[0], E5 - 1e-4))[1]
scal = 1.0 + 0.06 * (np.abs(np.cos(8 * th[None] + 0.7 * bi_g)) ** 0.6 - 0.55)
side_m = np.repeat((np.arange(NPf) >= 8)[:, None], NT, 1)          # rows 0-7 = flat face plate (no scallop, face normal)
rr_g = np.where(side_m, rr_g * scal, rr_g)
er_g = np.cos(th)[None, :, None] * E1[None, None] + np.sin(th)[None, :, None] * E2[None, None]
UV_ = H[None, None] + A[None, None] * tt_g[..., None] + er_g * rr_g[..., None]
Vu = UV_.reshape(-1, 3)
quads = []
for i in range(NPf - 1):
    for j in range(NT):
        j2 = (j + 1) % NT
        quads.append((i * NT + j, i * NT + j2, (i + 1) * NT + j2, (i + 1) * NT + j))
Fu = np.array(quads, np.int64)
nrm_u = np.where(side_m[..., None], er_g + 0.0 * A[None, None], -A[None, None] + 0 * er_g).reshape(-1, 3)
cls_u = np.array([BAND_CLS[b] for b in bi_g.ravel()], dtype=object)
nbu, wbu = band_blend(tt_g.ravel(), cls_u)
cu_ = ramp(cls_u, np.full(len(cls_u), 0.08)); cu2 = ramp(nbu, np.full(len(cls_u), 0.08))
col_u = (cu_ + (cu2 - cu_) * wbu[:, None]) * 0.93
o = np.array(B(H))
meu = bpy.data.meshes.new("VR_RollerV3_Brush_Undercoat")
meu.from_pydata([tuple(x) for x in (Bn(Vu) - o[None])], [], [tuple(int(a) for a in q) for q in Fu])
meu.update()
li = np.empty(len(meu.loops), np.int32); meu.loops.foreach_get("vertex_index", li)
lit = bake_light(col_u, nrm_rows(nrm_u)); e = enc(lit)
ca = np.ones((len(li), 4), np.float32); ca[:, :3] = srgb2lin(e)[li]
a1 = meu.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); a1.data.foreach_set("color", ca.ravel())
pv = np.ones((len(li), 4), np.float32); pv[:, :3] = unity_screen_lin(e)[li]
meu.color_attributes.new("PV", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", pv.ravel())
lb = np.ones((len(li), 4), np.float32); lb[:, :3] = np.array([LABEL_RGB[k] for k in cls_u], float)[li]
meu.color_attributes.new("LB", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", lb.ravel())
meu.color_attributes.active_color = a1
bm = bmesh.new(); bm.from_mesh(meu); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(meu); bm.free()
meu.shade_smooth()
meu.uv_layers.new(name="UVMap")
meu.materials.append(bpy.data.materials.get("VRM_RollerV3Fibre") or bpy.data.materials.new("VRM_RollerV3Fibre"))
o_und = bpy.data.objects.new("VR_RollerV3_Brush_Undercoat", meu); scene.collection.objects.link(o_und); o_und.location = B(H)
UND_PTS = Vu

# ------------------------------------------------------------------ 4. meshes, hierarchy (b9 names), triangles
half = len(SIDE["L"]) // 2
SIDE_A = {k: (v[:half] if isinstance(v, np.ndarray) and len(v) == len(SIDE["L"]) else v) for k, v in SIDE.items()}
SIDE_B = {k: (v[half:] if isinstance(v, np.ndarray) and len(v) == len(SIDE["L"]) else v) for k, v in SIDE.items()}
o_b1 = card_set_to_mesh("VR_RollerV3_Brush_FibresBody", SIDE_A, "side")
o_b2 = card_set_to_mesh("VR_RollerV3_Brush_FibresBody_2", SIDE_B, "side")
o_fa = card_set_to_mesh("VR_RollerV3_Brush_FibresFace", FACE, "face")
o_fr = card_set_to_mesh("VR_RollerV3_Brush_FibresFar", FAR, "side")
fib_objs = [o_und, o_b1, o_b2, o_fa, o_fr]
bpy.context.view_layer.update()
for ob in fib_objs:
    ob.parent = root_e
    ob.matrix_world = Matrix.Translation(B(H))
bpy.context.view_layer.update()
parts = fib_objs + mounts
tris, verts = {}, {}
for ob in parts:
    me = ob.data; me.calc_loop_triangles()
    tris[ob.name] = len(me.loop_triangles); verts[ob.name] = len(me.vertices)
TRI_TOTAL = sum(tris.values())
print("CHECK triangles", TRI_TOTAL, json.dumps(tris), "verts", json.dumps(verts), "cards side/face/far", len(SIDE["L"]), nf, nfa,
      "side per band", nside.tolist(), "cuts", json.dumps(LOG))
CL_ALL = cl_stats(np.concatenate([all_card_pts(S) for S in (SIDE, FACE, FAR)] + [UND_PTS]))

# ------------------------------------------------------------------ 5. preview materials + renders (compare cam, label, 3Q)
def set_engine():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng; return eng
        except TypeError:
            continue
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; return 'CYCLES'


ENG = set_engine()
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'


def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return nt


def pv_card(m, attr="PV", rim=0.10):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = ATLAS_IMG; tx.interpolation = 'Linear'
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; nt.links.new(uvn.outputs[0], tx.inputs[0])
    mx = nt.nodes.new("ShaderNodeVectorMath"); mx.operation = 'MULTIPLY'
    nt.links.new(at.outputs["Color"], mx.inputs[0])
    if attr == "PV":
        nt.links.new(tx.outputs["Color"], mx.inputs[1])
    else:
        mx.inputs[1].default_value = (1, 1, 1)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    nt.links.new(mx.outputs[0], em.inputs["Color"])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.4
    nt.links.new(tx.outputs["Alpha"], gt.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gt.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        try:
            m.blend_method = 'CLIP'
        except Exception:
            pass


def pv_attr_emis(m, attr):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])


def pv_simple(m, rgb, metal, rough, coat=0.0, emis=0.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*srgb2lin(rgb), 1)
    bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
    if emis > 0 and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (*srgb2lin(rgb), 1); bs.inputs["Emission Strength"].default_value = emis
    nt.links.new(bs.outputs[0], out.inputs[0])


def pv_flat(m, rgb):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1)
    nt.links.new(em.outputs[0], out.inputs[0])


mount_mats = sorted({sl.material.name for ob in mounts for sl in ob.material_slots if sl.material})
print("CHECK mount materials", mount_mats)


def preview_look():
    pv_card(bpy.data.materials["VRM_RollerV4Card"], "PV")
    pv_attr_emis(bpy.data.materials["VRM_RollerV3Fibre"], "PV")
    for nm in mount_mats:
        if "Gold" in nm:
            pv_simple(bpy.data.materials[nm], (0.95, 0.70, 0.33), 1.0, 0.30, coat=0.3, emis=0.12)
        elif "Ring" in nm:
            pv_simple(bpy.data.materials[nm], (0.52, 0.30, 0.68), 0.0, 0.35, coat=0.3, emis=0.04)
        else:
            pv_simple(bpy.data.materials[nm], (0.80, 0.56, 0.90), 0.0, 0.30, coat=0.5, emis=0.06)


def label_look():
    pv_card(bpy.data.materials["VRM_RollerV4Card"], "LB")
    pv_attr_emis(bpy.data.materials["VRM_RollerV3Fibre"], "LB")
    for nm in mount_mats:
        pv_flat(bpy.data.materials[nm], (1, 1, 0) if "Gold" in nm else (1, 0, 1))


world = bpy.data.worlds.new("PV_World"); scene.world = world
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
    lo.location = B(loc_u); lo.rotation_euler = (B(aim_u) - B(loc_u)).to_track_quat('-Z', 'Y').to_euler()
    return lo


ctr = H + A * (0.35 * E5)
lights = [light("PV_Key", 'AREA', ctr + np.array([-1.6, 2.4, -2.2]), ctr, 560, 2.5, (1.0, 0.94, 0.95)),
          light("PV_Fill", 'AREA', C + np.array([0.3, 0.6, 0.0]), ctr, 260, 3.0, (0.88, 0.84, 1.0)),
          light("PV_Rim", 'AREA', ctr + np.array([1.8, 1.2, 2.6]), ctr, 450, 2.0, (0.85, 0.72, 1.0))]
cd = bpy.data.cameras.new("PV_CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()


def render(path, w, h, cam_obj, samples=32, transparent=False):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


marker.hide_render = True; root_e.hide_render = True
preview_look()
bg.inputs["Color"].default_value = (*srgb2lin((0.16, 0.10, 0.24)), 1); bg.inputs["Strength"].default_value = 1.0
render(OUTC + "/%s_preview_rgba.png" % TAG, 1536, 864, cam, samples=32, transparent=True)
info = {"tag": TAG, "engine": ENG}
if DO_3Q:
    side = nrm(np.cross(UP, A))
    if side @ (C - ctr) < 0:
        side = -side
    p3 = H - A * 2.3 - side * 1.5 + UP * 0.45
    cd3 = bpy.data.cameras.new("PV_3Q"); cd3.lens = 30.0; cd3.sensor_fit = 'HORIZONTAL'; cd3.sensor_width = 36.0
    c3 = bpy.data.objects.new("PV_3Q", cd3); scene.collection.objects.link(c3)
    c3.location = B(p3); look_at = H + A * 0.55 + UP * 0.15
    c3.rotation_euler = (B(look_at) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(OUTC + "/%s_3q.png" % TAG, 1280, 720, c3, samples=32)
for lo in lights:
    lo.hide_render = True
label_look()
bg.inputs["Color"].default_value = (0, 0, 0, 1)
scene.render.filter_size = 0.01
render(OUTC + "/%s_label.png" % TAG, 1536, 864, cam, samples=1)
scene.render.filter_size = 1.5

info.update({"hub_point": H.round(4).tolist(), "axis": A.round(5).tolist(), "band_edges_t_from_hub_face": EDG.round(4).tolist(),
             "band_classes": BAND_CLS, "band_radii": RK.round(4).tolist(), "notch_mm": MM, "undercoat_fraction": UND,
             "cards": {"side": int(len(SIDE["L"])), "side_per_band": nside.tolist(), "face": nf, "far": nfa, "tris_per_card": 6},
             "card_width_m": [0.012, 0.020], "atlas": ASSET + "/" + ATLAS_NAME, "atlas_clip_coverage": ATLAS_COV,
             "triangles": TRI_TOTAL, "tris_by_object": tris, "verts_by_object": verts, "cut_log": LOG,
             "clearance_b9_same_measure": CL_B9, "clearance_c1_cards": CL_C1, "clearance_c1_cards_plus_undercoat": CL_ALL,
             "projected": {"hub": [round(x, 4) for x in proj(H)[:2]], "far_end": [round(x, 4) for x in proj(H + A * E5)[:2]]}})

# ------------------------------------------------------------------ 6. FBX (b9 names; cards = VRM_RollerV4Card, undercoat = VRM_RollerV3Fibre)
if DO_EXPORT:
    for ob in fib_objs:
        me = ob.data
        for nm in ("PV", "LB"):
            a_ = me.color_attributes.get(nm)
            if a_ is not None:
                me.color_attributes.remove(a_)
        me.color_attributes.active_color = me.color_attributes.get("Col")
    for ob in mounts:
        me = ob.data
        for a_ in list(me.color_attributes):
            if a_.name in ("PV", "LB"):
                me.color_attributes.remove(a_)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root_e, marker] + parts:
        ob.hide_render = False; ob.select_set(True)
    bpy.context.view_layer.objects.active = root_e
    path = ASSET + "/" + FBX_NAME
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
              apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
              bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    print("EXPORTED", path, "tris", TRI_TOTAL, "MB", round(os.path.getsize(path) / 1e6, 2))
    ref = {ob.name: [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box] for ob in parts}
    names_before = sorted([o.name for o in [root_e, marker] + parts])
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    worst = 0.0
    names = sorted(o.name for o in bpy.data.objects)
    for ob in bpy.data.objects:
        if ob.name in ref:
            bb = [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
            worst = max(worst, max((Vector(a) - Vector(b)).length for a, b in zip(bb, ref[ob.name])))
    mats = {o.name: [s.material.name for s in o.material_slots if s.material] for o in bpy.data.objects if o.type == 'MESH'}
    print("VERIFY fbx round trip worst", round(worst, 5), "names equal b9 set", names == names_before, names, json.dumps(mats))
    info["fbx"] = {"path": path, "MB": round(os.path.getsize(path) / 1e6, 2), "roundtrip_worst_m": round(worst, 5),
                   "objects": names, "materials": mats}
json.dump(info, open(OUTC + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1), "s")
