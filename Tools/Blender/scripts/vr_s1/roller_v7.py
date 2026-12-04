# VR_S1 opening screen - ROLLER v7 (agent blender:brush-v7, owner 2026-12-04 09:58 + 10:47 guide item 1 "long radial tufts, fuller
# cyan / white bands, preserve the gold hub").
# NEW construction (not a repeat of b1-b11 strand locks / c1 cards / it251 cards / v6 shells):
#   1. BAND BODIES = smooth rounded dome rings (one per band, touching, his band order / widths from the v6 fit, b9 axis / hub / spin),
#      radius = his tip envelope (capped by the b9 clearance) minus the outline-tuft length; ONE 2048 atlas (UV row per band).
#   2. GROOM = real strand geometry (tapered 3-sided tubes, ~80k strands in tuft clumps) lying along each band from its valley / the
#      collar to its crest (radiating outward, a starburst on the hub face), darker roots -> his band colour -> light tips.
#   3. BAKE (Cycles, selected -> active, 4096 then 2x down-sampled to 2048 by the post script): LIT (combined, spin-symmetric light rig:
#      sun along the roller axis from the hub side + uniform sky => the fibre self-shadowing between strands is IN the texture and
#      stays correct while the roller spins), ALBEDO (diffuse colour) and a tangent-space NORMAL map of the fibres.
#   4. OUTLINE TUFTS = real tapered ribbon clumps (6 strands per tuft) only on every band crest (= the silhouette and the band-over-band
#      outline seen from the compare camera, all around because the roller spins), vertex colour root -> tip.
#   5. Mount (gold hub / lavender disc / gold arm), root empty VR_RollerV3, axis marker = imported UNCHANGED from the b9 FBX.
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v7.py roller_v7_<tag>
#   env: RV7_TAG (r1), RV7_RES (4096 bake), RV7_SPC (clump spacing m), RV7_LITS (lit bake samples), RV7_SUN, RV7_AMB, RV7_EXPORT (1)
# Coordinates: UNITY world metres, converted with B(u) = (-x, -z, y) exactly like roller_v3*.py / roller_v6_shellcores.py.
import bpy, bmesh, json, math, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
CAP3 = ROOT + "/Captures/vr_s1/roller_v3"
OUTC = ROOT + "/Captures/vr_s1/roller_v7"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV7"
B9_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
TAG = os.environ.get("RV7_TAG", "r1")
RES = int(os.environ.get("RV7_RES", "4096"))
SPC = float(os.environ.get("RV7_SPC", "0.028"))
LITS = int(os.environ.get("RV7_LITS", "10"))
SUN = float(os.environ.get("RV7_SUN", "1.3"))
AMB = float(os.environ.get("RV7_AMB", "0.70"))
DO_EXPORT = os.environ.get("RV7_EXPORT", "1") == "1"
BAKED = OUTC + "/bake4k"
os.makedirs(OUTC, exist_ok=True); os.makedirs(ASSET, exist_ok=True); os.makedirs(BAKED, exist_ok=True)
rng = np.random.default_rng(20261205)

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
    a = np.asarray(a, float); return np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)


def Un(b):
    b = np.asarray(b, float); return np.stack([-b[..., 0], b[..., 2], -b[..., 1]], -1)


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def srgb2lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ his brush = the measured fit of roller_v3 (fit_p0, whole IoU .868)
fit = json.load(open(CAP3 + "/tools/fit_p0.json"))
P_ = fit["params"]
A = nrm(fit["axis"]); H = np.array(fit["hub_point"])
RD, DD, DL, LH = P_["rd"] * 0.75, P_["dd"], P_["DL"], P_["lh"]
TB = LH + DD
EF_HIS = np.array(P_["edges"], float)                    # 6 edges: P1 | W1 | C | W2 | P2 (t from the hub point along A)
# v7: both WHITE bands made more substantial (v6 measured them narrower than his on screen: the front band's tips hide their front)
EF = EF_HIS.copy()
WEXP = json.loads(os.environ.get("RV7_WEXP", "[0.0, 0.022, 0.026, 0.020]"))   # +W1 far edge, -W2 near edge, +W2 far edge (m)
EF[2] += WEXP[1]; EF[3] -= WEXP[2]; EF[4] += WEXP[3]
RK = np.array(P_["R"], float); MM = float(P_["m"]); MF = float(P_["mf"])
BAND_CLS = ["P", "W", "C", "W", "P"]
BAND_NAMES = ["Band0_HubPink", "Band1_White", "Band2_Cyan", "Band3_White", "Band4_FarPink"]
E1 = nrm(np.cross(UP, A)); E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2
TL = np.array(json.loads(os.environ.get("RV7_TL", "[0.095, 0.075, 0.085, 0.08, 0.095]")), float)   # outline tuft length per band (r1 .05-.065)
LEAN = 0.30
# r2 outline-tuft softness: ribbons per tuft, base width (m), tuft spacing along a row (m), tip splay sigma (m), root colour ramp start
TK = int(os.environ.get("RV7_TK", "5"))
TW = float(os.environ.get("RV7_TW", "0.010"))
TSP = float(os.environ.get("RV7_TSP", "0.016"))
TSPL = float(os.environ.get("RV7_TSPL", "0.014"))
TQ0 = float(os.environ.get("RV7_TQ0", "0.38"))
# r3 groom: max clump length off the hub face (m), strand lift off the surface (x length), clump tip pull, LIT floor (x albedo)
GL = float(os.environ.get("RV7_GL", "0.10"))
LIFT = json.loads(os.environ.get("RV7_LIFT", "[0.07, 0.22]"))
PULL = json.loads(os.environ.get("RV7_PULL", "[0.55, 0.85]"))
LFLOOR = float(os.environ.get("RV7_LFLOOR", "0.0"))


def _c(*v):
    return np.array(v, float) / 255.0


# his band colours = approved pixel percentiles inside his colour classes (roller_v6 band_colours.json), SCREEN sRGB root / mid / tip
STOPS = [[_c(198, 77, 149), _c(243, 136, 199), _c(250, 194, 236)],     # hub pink
         [_c(226, 180, 224), _c(246, 219, 246), _c(253, 248, 252)],    # white (lavender roots)
         [_c(84, 152, 198), _c(122, 186, 224), _c(180, 240, 252)],     # cyan
         [_c(226, 180, 224), _c(246, 219, 246), _c(253, 248, 252)],    # white
         [_c(178, 92, 160), _c(236, 128, 199), _c(250, 192, 236)]]     # far pink
LABEL_RGB = {"P": (1, 0, 0), "W": (0, 1, 0), "C": (0, 0, 1)}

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
T_CUT1 = 0.6814 + 0.04


def tr_of(P):
    rel = np.asarray(P, float) - H[None]; t = rel @ A
    return t, np.linalg.norm(rel - A[None] * t[:, None], axis=1)


def cl_stats(P):
    """= roller_v3_b9_pastel.py / roller_v6 cl_stats (same measure for b9 and v7)"""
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
    Ps = P if len(P) < 400000 else P[rng.choice(len(P), 400000, replace=False)]
    dl = np.full(len(Ps), 9.0)
    for i0 in range(0, len(Ps), 50000):
        dl[i0:i0 + 50000] = np.linalg.norm(Ps[i0:i0 + 50000, None, :] - line[None], axis=-1).min(1)
    out["min_dist_to_path_line_s8.6-9.8_at_+0.95m"] = round(float(dl.min()), 3)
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
_keep = {o.name: o.matrix_world.copy() for o in [marker] + mounts}
root_e.matrix_world = Matrix.Translation(B(H))
bpy.context.view_layer.update()
for o in [marker] + mounts:
    o.matrix_world = _keep[o.name]
bpy.context.view_layer.update()
for n in brush_names:                                       # old b9 fibre / disc meshes are NOT part of v7
    me = objs[n].data; bpy.data.objects.remove(objs[n], do_unlink=True); bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ 1. profiles (= v6): his tip envelope capped by b9's clearance
CAPB = [(float(a), float(b) - 0.004) for a, b in CL_B9["max_radius_per_t"]]
_ss = np.linspace(8.6, 9.8, 49)
_line = np.stack([np.interp(_ss, _cs, _cl[:, 0]), np.interp(_ss, _cs, _cl[:, 1]) + 0.95, np.interp(_ss, _cs, _cl[:, 2])], 1)
LQ_T, LQ_R = tr_of(_line)
DMIN = float(CL_B9["min_dist_to_path_line_s8.6-9.8_at_+0.95m"]) + 0.002


def line_ok(t, r):
    t = np.asarray(t, float); r = np.asarray(r, float)
    d2 = (t[..., None] - LQ_T) ** 2 + (r[..., None] - LQ_R) ** 2
    return np.sqrt(d2.min(-1)) >= DMIN


def cap_bin(t):
    t = np.asarray(t, float); out = np.full(t.shape, CAPB[0][1])
    for t0, r in CAPB:
        out = np.where(t >= t0 - 1e-9, r, out)
    out = np.where(t >= CAPB[-1][0] + 0.1, CAPB[-1][1] - 0.02, out)
    return out


TG = np.arange(EF[0] - 0.12, EF[5] + 0.12, 0.002)
_cb = cap_bin(TG)
_w = 15
_pad = np.pad(_cb, _w, mode='edge')
_mn = np.lib.stride_tricks.sliding_window_view(_pad, 2 * _w + 1).min(-1)
_bl = np.convolve(np.pad(_mn, 10, mode='edge'), np.ones(21) / 21.0, mode='valid')
CAPS = np.minimum(_bl, _cb)


def cap_s(t):
    return np.interp(t, TG, CAPS)


def band_of(t):
    return np.clip(np.searchsorted(EF[1:5], np.asarray(t, float), side='right'), 0, 4)


def r_design(t):
    """his tip envelope per band (fit on HIS band edges, so the wider white bands keep his outline shape)"""
    t = np.asarray(t, float); bi = np.clip(np.searchsorted(EF_HIS[1:5], t, side='right'), 0, 4)
    lo, hi = EF_HIS[bi], EF_HIS[bi + 1]
    x = np.clip((t - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    shape = 1 - (1 - MM) * (2 * x - 1) ** 2
    shape = np.where((bi == 0) & (x < 0.5), 1.0, shape)
    far = (bi == 4) & (x > 0.5)
    shape = np.where(far, np.sqrt(np.clip(1 - (1 - MF) * ((x - 0.5) / 0.5) ** 2, 0, 1)), shape)
    return RK[bi] * shape


def r_tip(t):
    return np.minimum(r_design(t), cap_s(t))


RRIM = float(r_tip(EF[0] + 0.005))


def face_t(rho):
    return TB - DL * np.clip((np.asarray(rho, float) - RD) / max(RRIM - RD, 1e-3), 0, 1) ** 1.4


def chaikin(P, it=2):
    P = np.asarray(P, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q.append(0.75 * a + 0.25 * b); Q.append(0.25 * a + 0.75 * b)
        Q.append(P[-1]); P = np.array(Q)
    return P


SN, CS = LEAN / math.sqrt(1 + LEAN ** 2), 1 / math.sqrt(1 + LEAN ** 2)
_Lg = TL[band_of(TG)]
_Lg = np.convolve(np.pad(_Lg, 15, mode='edge'), np.ones(31) / 31.0, mode='valid')


def tl_of(t):
    return np.interp(np.asarray(t, float), TG, _Lg)


def side_body(t):
    t = np.asarray(t, float); L = tl_of(t)
    return np.maximum(r_tip(t + L * SN) - L * CS * 0.85, 0.12)


def resample(P, step):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(math.ceil(s[-1] / step)), 4); u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)


MER = []
for b in range(5):
    L = TL[b]; lo, hi = EF[b], EF[b + 1]
    n = max(6, int(math.ceil((hi - lo) / 0.015)))
    ts = np.linspace(lo, hi, n + 1)
    side = np.stack([ts, side_body(ts)], 1)
    if b == 0:                                               # hub dome: face (collar -> rim) + rounded shoulder + side
        t_s0 = lo + 0.05
        side = np.stack([np.linspace(t_s0, hi, n + 1), side_body(np.linspace(t_s0, hi, n + 1))], 1)
        rho_fe = float(side[0, 1]) - 0.015
        rf = np.linspace(RD - 0.012, rho_fe, 14)
        tf = np.minimum(face_t(np.minimum(rf + 0.94 * L, RRIM)) + 0.035, TB + 0.012)
        side = np.concatenate([np.stack([tf, rf], 1), side], 0)
    if b == 4:
        side = side[side[:, 0] <= hi - 0.035]
        tl_, rl_ = side[-1]
        ang = np.linspace(0, math.pi / 2, 7)[1:]
        side = np.concatenate([side, np.stack([tl_ + 0.035 * np.sin(ang), 0.04 + (rl_ - 0.04) * np.cos(ang)], 1)], 0)
    MER.append(resample(chaikin(side, 2), 0.010))
for b in range(4):
    MER[b + 1][0] = MER[b][-1]

# global meridian (bands share their edge point) -> seamless normals across bands
GM = np.concatenate([MER[0]] + [MER[b][1:] for b in range(1, 5)])
GB = np.concatenate([np.zeros(len(MER[0]), int)] + [np.full(len(MER[b]) - 1, b) for b in range(1, 5)])
GS = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(GM, axis=0), axis=1))])
_d = nrm_rows(np.gradient(GM, axis=0))
GN = np.stack([-_d[:, 1], _d[:, 0]], 1)                       # (n_t, n_rho)
# orientation: on the band sides n_rho must be > 0 (outward)
if np.median(GN[:, 1]) < 0:
    GN = -GN
RANGES = []
i0 = 0
for b in range(5):
    n_ = len(MER[b]); RANGES.append((i0, i0 + n_)); i0 += n_ - 1
CREST = []
for b in range(5):
    a_, e_ = RANGES[b]; k = a_ + int(np.argmax(GM[a_:e_, 1])); CREST.append(k)
print("CHECK meridian pts", len(GM), "length %.3f m" % GS[-1], "crest s", [round(float(GS[k]), 3) for k in CREST],
      "crest rho", [round(float(GM[k, 1]), 3) for k in CREST], "edges t", EF.round(3).tolist())


def strand_dir(nt_, nr_):
    """outline-tuft direction in the meridian plane: normal + lean away from the hub; on the hub FACE mostly radial (= v6)"""
    facew = smoothstep(0.3, 0.8, -nt_)
    dt = nt_ + LEAN; dr = nr_ + 1.6 * facew
    ln = np.sqrt(dt ** 2 + dr ** 2)
    return dt / ln, dr / ln, facew


def allowed_len(t0, r0, dt, dr, L):
    ok = np.ones_like(t0, bool); best = np.zeros_like(t0)
    for f in np.linspace(0.08, 1.0, 24):
        ti, ri = t0 + dt * L * f, r0 + dr * L * f
        good = ok & (ri <= cap_s(ti) + 1e-6) & line_ok(ti, ri)
        best = np.where(good, L * f, best); ok = good
    return best


def surf(s, phi, h=0.0):
    """point on the body surface (global meridian coordinate s, angle phi) lifted by h along the normal; Unity coords"""
    t = np.interp(s, GS, GM[:, 0]); r = np.interp(s, GS, GM[:, 1])
    nt_ = np.interp(s, GS, GN[:, 0]); nr_ = np.interp(s, GS, GN[:, 1])
    rh = np.cos(phi)[..., None] * E1 + np.sin(phi)[..., None] * E2
    P = H + A * (t + nt_ * h)[..., None] + (r + nr_ * h)[..., None] * rh
    Nw = nt_[..., None] * A + nr_[..., None] * rh
    return P, Nw, rh


# ------------------------------------------------------------------ 2. band BODY meshes + atlas UV (u = phi / 2pi, one v row per band)
NPHI = 96
PHI = np.linspace(0, 2 * math.pi, NPHI + 1)
PADV = 20.0 / RES
slen = np.array([GS[RANGES[b][1] - 1] - GS[RANGES[b][0]] for b in range(5)])
rowh = (1 - 6 * PADV) * slen / slen.sum()
ROWS = []
v0 = PADV
for b in range(5):
    ROWS.append((v0, v0 + rowh[b])); v0 += rowh[b] + PADV
TEXEL_V = (RES / 2) * rowh / slen
print("CHECK atlas rows", [(round(a, 4), round(c, 4)) for a, c in ROWS], "texels/m along the fibres @2048", TEXEL_V.round(0).tolist(),
      "across (u) @2048 at the crest", [round(2048 / (2 * math.pi * GM[k, 1]), 0) for k in CREST])


def mk_mesh(name, V, Q):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.ascontiguousarray(V, np.float32).ravel())
    me.loops.add(len(Q) * 4); me.loops.foreach_set("vertex_index", np.ascontiguousarray(Q, np.int32).ravel())
    me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.arange(0, len(Q) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def grid_quads(M, Nc, off=0):
    i, j = np.meshgrid(np.arange(M - 1), np.arange(Nc - 1), indexing='ij')
    a0 = (i * Nc + j).ravel() + off
    return np.stack([a0, a0 + Nc, a0 + Nc + 1, a0 + 1], 1)   # orientation fixed below by the normal check


def set_corner_colors(me, name, cv):
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    ca = np.ones((len(li), 4), np.float32); ca[:, :3] = cv[li]
    me.color_attributes.new(name, 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())


def orient_ok(me, an_vert):
    fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    d = float((fn * an_vert[li[ls]]).sum(1).mean())
    if d < 0:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    return d


BODY = []
for b in range(5):
    a_, e_ = RANGES[b]; s_b = GS[a_:e_]; M = e_ - a_
    S2, PH2 = np.meshgrid(s_b, PHI, indexing='ij')
    Pw, Nw, _ = surf(S2, PH2)
    uv = np.stack([PH2 / (2 * math.pi), ROWS[b][0] + (ROWS[b][1] - ROWS[b][0]) * (S2 - s_b[0]) / (s_b[-1] - s_b[0])], -1)
    BODY.append(dict(P=Pw.reshape(-1, 3), N=Nw.reshape(-1, 3), uv=uv.reshape(-1, 2), M=M, Nc=NPHI + 1))


def build_body(b, name, local=True):
    d = BODY[b]
    V = Bn(d["P"]) - (np.array(B(H))[None] if local else 0)
    me = mk_mesh(name, V, grid_quads(d["M"], d["Nc"]))
    dd = orient_ok(me, Bn(d["N"]))
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", d["uv"][li].astype(np.float32).ravel())
    set_corner_colors(me, "LB", np.array([LABEL_RGB[BAND_CLS[b]]] * len(d["P"]), float))
    me.shade_smooth()
    try:
        me.normals_split_custom_set_from_vertices([tuple(x) for x in nrm_rows(Bn(d["N"]))])
    except Exception as ex:
        print("CHECK custom normals failed", ex)
    return me, dd


# ------------------------------------------------------------------ render / bake helpers
def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return nt


def mat_attr_emis(m, attr, strength=1.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])


def mat_flat(m, rgb):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1)
    nt.links.new(em.outputs[0], out.inputs[0])


def mat_simple(m, rgb, metal, rough, coat=0.0, emis=0.0):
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


def mat_fibre(m):
    """bake high-poly fibre material: Principled, base colour = point attribute Col (linear), soft sheen, low gloss"""
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.55
    for k, v in (("Specular IOR Level", 0.30), ("Sheen Weight", 0.45), ("Sheen Roughness", 0.4)):
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    nt.links.new(bs.outputs[0], out.inputs[0])


world = bpy.data.worlds.new("RV7_World"); scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
cd = bpy.data.cameras.new("PV_CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'

# ------------------------------------------------------------------ 3. GROOM (bake high-poly): tapered 3-sided tubes in tuft clumps
NPT = 6
FR = np.linspace(0, 1, NPT)
G_P, G_N, G_R, G_C = [], [], [], []
n_groom = []
for b in range(5):
    a_, e_ = RANGES[b]; s_b = GS[a_:e_]; r_b = GM[a_:e_, 1]; sc_ = GS[CREST[b]]
    w = np.concatenate([[0], np.cumsum(np.diff(s_b) * 0.5 * (r_b[1:] + r_b[:-1]))])
    area = 2 * math.pi * w[-1]
    ncl = int(area / SPC ** 2)
    # clump roots: area-weighted, half of them biased toward the valley / collar side (long streaks from the roots to the crest)
    u_ = rng.uniform(0, 1, ncl)
    s_area = np.interp(u_ * w[-1], w, s_b)
    far_side = s_area > sc_
    s_low = np.where(far_side, s_b[-1] - (s_b[-1] - sc_) * rng.uniform(0, 1, ncl) ** 1.6,
                     s_b[0] + (sc_ - s_b[0]) * rng.uniform(0, 1, ncl) ** 1.6)
    s_c = np.where(rng.uniform(0, 1, ncl) < 0.5, s_area, s_low)
    p_c = rng.uniform(0, 2 * math.pi, ncl)
    dir_c = np.where(s_c > sc_, -1.0, 1.0)
    dist = np.abs(sc_ - s_c)
    L_c = np.clip(dist * rng.uniform(0.85, 1.18, ncl) + rng.uniform(0.012, 0.045, ncl), 0.035, 0.36)
    # r3: r2's strands ran root -> crest (0.1-0.38 m) = a combed straw look; his band sides are overlapping SHORT tuft clusters.
    # Only the hub FACE keeps the long radial starburst; elsewhere a clump is <= GL long (shingled tufts all over the band).
    face_c = (b == 0) & (s_c < sc_)
    L_c = np.where(face_c, L_c, np.minimum(L_c, GL * rng.uniform(0.7, 1.25, ncl)))
    per = rng.integers(8, 14, ncl)
    ci = np.repeat(np.arange(ncl), per); ns = len(ci)
    rc = np.interp(s_c, GS, GM[:, 1])
    s0 = s_c[ci] + rng.normal(0, 0.011, ns) * dir_c[ci]
    ph0 = p_c[ci] + rng.normal(0, 0.011, ns) / np.maximum(rc[ci], 0.08)
    L = L_c[ci] * rng.uniform(0.86, 1.06, ns)
    pull = rng.uniform(PULL[0], PULL[1], ns)
    drift = rng.normal(0, 0.012, ncl)[ci]                     # slight common curve of the clump (radians at the tip)
    h0 = rng.uniform(0.0015, 0.009, ns); lift = rng.uniform(LIFT[0], LIFT[1], ns)
    S = s0[:, None] + dir_c[ci][:, None] * L[:, None] * FR[None]
    S = np.clip(S, 0.0, GS[-1])
    PH = ph0[:, None] + (p_c[ci] - ph0)[:, None] * pull[:, None] * FR[None] ** 1.5 + drift[:, None] * FR[None] ** 2
    Hh = np.minimum(h0[:, None] + lift[:, None] * L[:, None] * FR[None] * (1 - 0.25 * FR[None]), 0.06)
    Pw, Nw, _ = surf(S, PH, Hh)
    # colour: root -> mid -> tip (his percentiles), deeper roots for clumps rooted in the valley / at the collar, clump + strand tone
    st = STOPS[b]
    q = np.clip(FR[None] + rng.normal(0, 0.04, (ns, 1)), 0, 1)
    q3 = q[..., None]
    col = np.where(q3 < 0.55, st[0] + (st[1] - st[0]) * (q3 / 0.55), st[1] + (st[2] - st[1]) * ((q3 - 0.55) / 0.45) ** 1.2)
    deep = 1 - 0.18 * smoothstep(0.03, 0.16, dist[ci])[:, None] * (1 - FR[None]) ** 2
    tone = ((1 + rng.normal(0, 0.05, ncl))[ci] * (1 + rng.normal(0, 0.03, ns)))[:, None]
    col = np.clip(col * (deep * tone)[..., None], 0, 1)
    rad = (0.0029 * rng.uniform(0.8, 1.15, ns))[:, None] * (1 - 0.82 * FR[None] ** 1.2)
    G_P.append(Pw); G_N.append(Nw); G_R.append(rad); G_C.append(col)
    n_groom.append(int(ns))
    print("CHECK groom band", b, "clumps", ncl, "strands", ns, "area m2 %.2f" % area, "L mean %.3f max %.3f" % (L.mean(), L.max()))
GP = np.concatenate(G_P); GNw = np.concatenate(G_N); GR = np.concatenate(G_R); GC = np.concatenate(G_C)
NSTR = len(GP)
# tubes: 3 verts per point, frame from the strand tangent + the surface normal
Tg = nrm_rows(np.gradient(GP, axis=1))
B1 = nrm_rows(np.cross(Tg, GNw)); N1 = np.cross(B1, Tg)
angs = np.radians([90.0, 210.0, 330.0])
OFF = np.cos(angs)[None, None, :, None] * B1[:, :, None, :] + np.sin(angs)[None, None, :, None] * N1[:, :, None, :]
TV = GP[:, :, None, :] + GR[:, :, None, None] * OFF          # (ns, NPT, 3, 3)
TV = Bn(TV.reshape(-1, 3))
base = (np.arange(NSTR) * NPT * 3)[:, None, None]
k_, j_ = np.meshgrid(np.arange(NPT - 1), np.arange(3), indexing='ij')
a0 = base + (k_ * 3 + j_)[None]; a1 = base + (k_ * 3 + (j_ + 1) % 3)[None]
TQ = np.stack([a0, a1, a1 + 3, a0 + 3], -1).reshape(-1, 4)          # outward winding (r1 bake showed the other order points inward)
me_g = mk_mesh("RV7_Groom", TV, TQ)
gcol = np.ones((len(TV), 4), np.float32); gcol[:, :3] = srgb2lin(np.repeat(GC.reshape(-1, 3), 3, 0))
me_g.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", gcol.ravel())
me_g.shade_smooth()
m_fib = bpy.data.materials.new("RV7_Fibre"); mat_fibre(m_fib); me_g.materials.append(m_fib)
o_groom = bpy.data.objects.new("RV7_Groom", me_g); scene.collection.objects.link(o_groom)
print("CHECK groom total strands", NSTR, "verts", len(TV), "quads", len(TQ), round(time.time() - T0, 1), "s")

# underlayer: body copy 2 mm inside, deep root colour (what shows between the fibres)
U_V, U_Q, U_C = [], [], []
off = 0
for b in range(5):
    d = BODY[b]
    U_V.append(Bn(d["P"] - d["N"] * 0.002)); U_Q.append(grid_quads(d["M"], d["Nc"], off)); off += len(d["P"])
    U_C.append(np.repeat(srgb2lin(STOPS[b][0] * 0.72)[None], len(d["P"]), 0))
me_u = mk_mesh("RV7_Under", np.concatenate(U_V), np.concatenate(U_Q))
ucol = np.ones((off, 4), np.float32); ucol[:, :3] = np.concatenate(U_C)
me_u.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", ucol.ravel())
me_u.materials.append(m_fib)
o_under = bpy.data.objects.new("RV7_Under", me_u); scene.collection.objects.link(o_under)

# bake low-poly = all 5 bodies in one world-space mesh with the atlas UVs
L_V, L_Q, L_N, L_UV = [], [], [], []
off = 0
for b in range(5):
    d = BODY[b]
    L_V.append(Bn(d["P"])); L_Q.append(grid_quads(d["M"], d["Nc"], off)); L_N.append(Bn(d["N"])); L_UV.append(d["uv"]); off += len(d["P"])
me_l = mk_mesh("RV7_BakeLow", np.concatenate(L_V), np.concatenate(L_Q))
LN = np.concatenate(L_N); LUV = np.concatenate(L_UV)
print("CHECK bakelow orientation", round(orient_ok(me_l, LN), 3))
li = np.empty(len(me_l.loops), np.int32); me_l.loops.foreach_get("vertex_index", li)
me_l.uv_layers.new(name="UVMap").data.foreach_set("uv", LUV[li].astype(np.float32).ravel())
me_l.shade_smooth()
me_l.normals_split_custom_set_from_vertices([tuple(x) for x in nrm_rows(LN)])
o_low = bpy.data.objects.new("RV7_BakeLow", me_l); scene.collection.objects.link(o_low)
for k in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
    try:
        setattr(o_low, k, False)                             # the bake target itself never shades / shadows the fibres
    except Exception:
        pass

# ------------------------------------------------------------------ 4. BAKES (Cycles)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
for k, v in (("max_bounces", 3), ("diffuse_bounces", 2), ("glossy_bounces", 1), ("transmission_bounces", 0),
             ("transparent_max_bounces", 0), ("volume_bounces", 0)):
    try:
        setattr(scene.cycles, k, v)
    except Exception:
        pass
m_low = bpy.data.materials.new("RV7_BakeTarget"); nt_l = nodes_clear(m_low)
img_node = nt_l.nodes.new("ShaderNodeTexImage"); outl = nt_l.nodes.new("ShaderNodeOutputMaterial")
bsl = nt_l.nodes.new("ShaderNodeBsdfDiffuse"); nt_l.links.new(bsl.outputs[0], outl.inputs[0])
me_l.materials.append(m_low)
for o in bpy.data.objects:
    o.select_set(False)
o_groom.select_set(True); o_under.select_set(True); o_low.select_set(True)
bpy.context.view_layer.objects.active = o_low
for o in mounts + [marker]:
    o.hide_render = True


def bake(kind, name, samples, colorspace, **kw):
    img = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img_node.image = img; nt_l.nodes.active = img_node
    scene.cycles.samples = samples
    t1 = time.time()
    # r2 FIX: bpy.ops re-uses the LAST pass_filter of the operator for unset properties -> r1's COMBINED bake ran with the
    # DIFFUSE call's {'COLOR'} filter = no light = a black LIT texture. Every bake now passes its filter explicitly.
    if kind == 'COMBINED':
        kw.setdefault("pass_filter", {'EMIT', 'DIRECT', 'INDIRECT', 'DIFFUSE', 'GLOSSY', 'TRANSMISSION'})
    elif kind == 'NORMAL':
        kw.setdefault("pass_filter", set())
    try:
        rb = scene.render.bake
        for k_, v_ in (("use_pass_direct", True), ("use_pass_indirect", True), ("use_pass_diffuse", True), ("use_pass_glossy", True),
                       ("use_pass_transmission", True), ("use_pass_emit", True)):
            if hasattr(rb, k_):
                setattr(rb, k_, v_ if kind == 'COMBINED' else getattr(rb, k_))
    except Exception as ex:
        print("CHECK bake settings", ex)
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=0.075, max_ray_distance=0.0, margin=12,
                        use_clear=True, target='IMAGE_TEXTURES', **kw)
    px = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)[:, :3]
    print("CHECK bake", kind, "mean rgb", px.mean(0).round(3).tolist(), "black<0.04 frac", round(float((px.max(1) < 0.04).mean()), 3))
    p = BAKED + "/V7_%s_%s.png" % (name.split("_")[-1], TAG)
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    print("PREVIEW bake", kind, p, "samples", samples, round(time.time() - t1, 1), "s")
    return img, p


# spin-symmetric light rig for the LIT bake: sun travelling along +axis (from the hub side), uniform lavender-white sky
bg.inputs["Color"].default_value = (*srgb2lin((0.97, 0.94, 1.0)), 1); bg.inputs["Strength"].default_value = AMB
sund = bpy.data.lights.new("RV7_SunAxis", 'SUN'); sund.energy = SUN; sund.angle = 0.6
sun = bpy.data.objects.new("RV7_SunAxis", sund); scene.collection.objects.link(sun)
sun.rotation_euler = Vector(B(A)).to_track_quat('-Z', 'Y').to_euler()
img_alb, p_alb = bake('DIFFUSE', "RV7_albedo", 2, 'sRGB', pass_filter={'COLOR'})
img_nrm, p_nrm = bake('NORMAL', "RV7_normal", 2, 'Non-Color', normal_space='TANGENT')
img_lit, p_lit = bake('COMBINED', "RV7_lit", LITS, 'sRGB')
# r2: LIT exposure = his colours. The LIT bake keeps the RELATIVE fibre self-shadowing; one global gain puts its median luminance
# on the albedo median * LITG (screen colours were measured on his frame). A failed (black) LIT bake falls back to the albedo.
_pa = np.empty(RES * RES * 4, np.float32); img_alb.pixels.foreach_get(_pa); _pa = _pa.reshape(RES, RES, 4)
_pl = np.empty(RES * RES * 4, np.float32); img_lit.pixels.foreach_get(_pl); _pl = _pl.reshape(RES, RES, 4)
_vv = (np.arange(RES) + 0.5) / RES
_in = np.zeros(RES, bool)
for a_, c_ in ROWS:
    _in |= (_vv >= a_) & (_vv <= c_)
_la = _pa[_in, :, :3].mean(-1); _ll = _pl[_in, :, :3].mean(-1)
LITG = float(os.environ.get("RV7_LITG", "0.97"))
if float((_ll < 0.04).mean()) > 0.5:
    print("WARNING LIT bake still black (frac %.3f) -> LIT = albedo" % float((_ll < 0.04).mean()))
    _pl[..., :3] = _pa[..., :3]; LIT_GAIN = None
else:
    LIT_GAIN = float(np.median(_la) * LITG / max(np.median(_ll), 1e-4))
    _pl[..., :3] = np.clip(_pl[..., :3] * LIT_GAIN, 0, 1)
    if LFLOOR > 0:                                           # r3: deep band valleys baked near-black (r2 groove) -> floor at albedo * LFLOOR
        _pl[..., :3] = np.maximum(_pl[..., :3], _pa[..., :3] * LFLOOR)
print("CHECK LIT gain", LIT_GAIN, "albedo median %.3f lit median before %.3f" % (float(np.median(_la)), float(np.median(_ll))))
img_lit.pixels.foreach_set(_pl.ravel()); img_lit.update(); img_lit.save()
sun.hide_render = True
for o in (o_groom, o_under, o_low):
    o.hide_render = True
gm_count = (len(TV), len(TQ))
bpy.data.objects.remove(o_groom, do_unlink=True); bpy.data.meshes.remove(me_g)
bpy.data.objects.remove(o_under, do_unlink=True); bpy.data.meshes.remove(me_u)
for o in mounts + [marker]:
    o.hide_render = False
marker.hide_render = True

# ------------------------------------------------------------------ 5. real BODIES (export objects) + OUTLINE TUFTS
m_body = bpy.data.materials.new("VRM_RollerV7_Body")
m_tuft = bpy.data.materials.new("VRM_RollerV7_Tufts")
body_objs = []
for b in range(5):
    me, dd = build_body(b, "VR_RollerV3_Brush_V7Body_" + BAND_NAMES[b])
    me.materials.append(m_body)
    ob = bpy.data.objects.new(me.name, me); scene.collection.objects.link(ob)
    ob.parent = root_e; ob.matrix_world = Matrix.Translation(B(H))
    body_objs.append(ob)
    print("CHECK body", b, "verts", len(me.vertices), "orientation", round(dd, 3))

NPT_T = 5
FT = np.linspace(0, 1, NPT_T)
tuft_objs = []; tuft_pts_all = []; tuft_stats = []
for b in range(5):
    k = CREST[b]; s_cr = GS[k]
    rows = [0.0, -0.032] + ([-0.075, -0.125] if b == 0 else [])
    RV, RQ, RC = [], [], []
    nt_count = 0
    for ri, so in enumerate(rows):
        s_row = np.clip(s_cr + so, GS[RANGES[b][0]], GS[RANGES[b][1] - 1])
        r_row = float(np.interp(s_row, GS, GM[:, 1]))
        n_t = int(2 * math.pi * r_row / TSP)
        phc = (np.arange(n_t) + 0.5 * (ri % 2)) / n_t * 2 * math.pi + rng.normal(0, 0.25 / n_t * 2 * math.pi, n_t)
        sr = s_row + rng.normal(0, 0.006, n_t)
        t0 = np.interp(sr, GS, GM[:, 0]); r0 = np.interp(sr, GS, GM[:, 1])
        nt0 = np.interp(sr, GS, GN[:, 0]); nr0 = np.interp(sr, GS, GN[:, 1])
        dt, dr, fw = strand_dir(nt0, nr0)
        jit = rng.normal(0, 0.08, (n_t, 2)); dt, dr = dt + jit[:, 0], dr + jit[:, 1]
        ln = np.sqrt(dt ** 2 + dr ** 2); dt, dr = dt / ln, dr / ln
        sink = 0.014
        tr0, rr0 = t0 - nt0 * sink, r0 - nr0 * sink               # root sunk into the body
        Lw = TL[b] * rng.uniform(0.80, 1.22, n_t) * (1.0 if ri == 0 else 0.92) + sink
        La = allowed_len(tr0, rr0, dt, dr, Lw)
        La = np.where(La < sink + 0.012, sink + 0.012, La)
        bend = rng.uniform(0.08, 0.20, n_t) * rng.choice([-0.6, 1.0], n_t)
        K = TK
        for kk in range(K):
            # r2: SPLAYED soft tufts (r1 tips converged = needles): small root offset, the tip offset grows (a fanned brush tip)
            o_r = rng.normal(0, 0.005, (n_t, 2)); o_tp = rng.normal(0, TSPL, (n_t, 2))
            o_phi = o_r[:, 0][:, None] * (1 - FT[None]) + o_tp[:, 0][:, None] * FT[None] ** 1.3
            o_s2 = o_r[:, 1][:, None] * (1 - FT[None]) + 0.6 * o_tp[:, 1][:, None] * FT[None] ** 1.3
            Lk = La * rng.uniform(0.62, 1.0, n_t)
            tt = tr0[:, None] + o_s2 + dt[:, None] * Lk[:, None] * FT[None] + bend[:, None] * Lk[:, None] * FT[None] ** 2 * 0.5
            rr = rr0[:, None] + dr[:, None] * Lk[:, None] * FT[None]
            # clearance after the bend: shrink toward the root until under the cap
            for _ in range(10):
                bad = ((rr > cap_s(tt) + 1e-6) | ~line_ok(tt, rr)).any(1)
                if not bad.any():
                    break
                tt[bad] = tt[bad, :1] + (tt[bad] - tt[bad, :1]) * 0.92; rr[bad] = rr[bad, :1] + (rr[bad] - rr[bad, :1]) * 0.92
            ph = phc[:, None] + o_phi / np.maximum(rr, 0.08)
            rh = np.cos(ph)[..., None] * E1 + np.sin(ph)[..., None] * E2
            ep = -np.sin(ph)[..., None] * E1 + np.cos(ph)[..., None] * E2
            Pp = H + A * tt[..., None] + rr[..., None] * rh                   # (n_t, NPT_T, 3)
            # r2: ribbon width at a random angle around the strand (r1 = always tangential = seen EDGE-ON on the silhouette = spikes)
            tg = nrm_rows(np.gradient(Pp, axis=1))
            mv = nrm_rows(np.cross(tg, ep))
            th = rng.uniform(0, math.pi, n_t)[:, None, None]
            wv = nrm_rows(np.cos(th) * ep + np.sin(th) * mv)
            wdt = (TW * rng.uniform(0.75, 1.25, n_t))[:, None] * (1 - FT[None] ** 1.15) ** 0.9 + 0.0005
            Vl = Pp - wv * wdt[..., None] * 0.5; Vr = Pp + wv * wdt[..., None] * 0.5
            V = np.stack([Vl, Vr], 2).reshape(-1, 3)                        # per tuft-strand: NPT_T x 2
            base_i = sum(len(x) for x in RV)
            bi = base_i + (np.arange(n_t) * NPT_T * 2)[:, None]
            kq = np.arange(NPT_T - 1)[None]
            Q = np.stack([bi + 2 * kq, bi + 2 * kq + 1, bi + 2 * kq + 3, bi + 2 * kq + 2], -1).reshape(-1, 4)
            st = STOPS[b]
            qf = np.clip(TQ0 + (1 - TQ0) * FT[None] + rng.normal(0, 0.05, (n_t, 1)), 0, 1)[..., None]
            cc = np.where(qf < 0.55, st[0] + (st[1] - st[0]) * (qf / 0.55), st[1] + (st[2] - st[1]) * ((qf - 0.55) / 0.45) ** 1.2)
            cc = np.clip(cc * (1 + rng.normal(0, 0.04, (n_t, 1, 1))), 0, 1)
            RV.append(V); RQ.append(Q); RC.append(np.repeat(cc.reshape(-1, 3), 2, 0))
            tuft_pts_all.append(Pp.reshape(-1, 3))
        nt_count += n_t
    V = np.concatenate(RV); Q = np.concatenate(RQ); Cc = np.concatenate(RC)
    me = mk_mesh("VR_RollerV3_Brush_V7Tufts_" + BAND_NAMES[b], Bn(V) - np.array(B(H))[None], Q)
    set_corner_colors(me, "Col", srgb2lin(Cc))
    set_corner_colors(me, "LB", np.array([LABEL_RGB[BAND_CLS[b]]] * len(V), float))
    me.color_attributes.active_color = me.color_attributes["Col"]
    me.materials.append(m_tuft)
    ob = bpy.data.objects.new(me.name, me); scene.collection.objects.link(ob)
    ob.parent = root_e; ob.matrix_world = Matrix.Translation(B(H))
    tuft_objs.append(ob)
    tuft_stats.append({"band": BAND_NAMES[b], "rows": len(rows), "tufts": int(nt_count), "strands_per_tuft": TK, "quads": int(len(Q))})
    print("CHECK tufts band", b, "tufts", nt_count, "quads", len(Q))
body_pts = np.concatenate([BODY[b]["P"] for b in range(5)])
CL_V7 = cl_stats(np.concatenate([body_pts] + tuft_pts_all))
print("CHECK v7 clearance (bodies + tufts)", json.dumps(CL_V7))

# ------------------------------------------------------------------ 6. DESIGN preview renders (EEVEE): bodies = LIT bake (unlit, like
# URP/Unlit), tufts = vertex colour (unlit, like BWK/VRBaked); mount = simple gold / lavender (its pixels come from Unity in the composite)
def set_eevee():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng; return eng
        except TypeError:
            continue
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 16; return 'CYCLES'


ENG = set_eevee()


def mat_body_preview(m, img, gain=1.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = 'Linear'
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = gain
    nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])


def render(path, w, h, cam_obj, samples=16, transparent=False):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.filter_size = 1.5
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


mount_mats = sorted({sl.material.name for ob in mounts for sl in ob.material_slots if sl.material})
mat_body_preview(m_body, img_lit)
mat_attr_emis(m_tuft, "Col")
for nm in mount_mats:
    if "Gold" in nm:
        mat_simple(bpy.data.materials[nm], (0.95, 0.70, 0.33), 1.0, 0.30, coat=0.3, emis=0.5)
    elif "Ring" in nm:
        mat_simple(bpy.data.materials[nm], (0.52, 0.30, 0.68), 0.0, 0.35, emis=0.6)
    else:
        mat_simple(bpy.data.materials[nm], (0.80, 0.56, 0.90), 0.0, 0.30, emis=0.6)
bg.inputs["Color"].default_value = (*srgb2lin((0.55, 0.50, 0.62)), 1); bg.inputs["Strength"].default_value = 1.0
render(OUTC + "/%s_preview_rgba.png" % TAG, 1536, 864, cam, samples=16, transparent=True)
for o in tuft_objs:
    o.hide_render = True
render(OUTC + "/%s_preview_bodies_only_rgba.png" % TAG, 1536, 864, cam, samples=8, transparent=True)
for o in tuft_objs:
    o.hide_render = False
side = nrm(np.cross(UP, A))
ctr = H + A * (0.35 * EF[5])
if side @ (C - ctr) < 0:
    side = -side
cams3 = []
for nm, p3, la in (("3q", H - A * 2.3 - side * 1.5 + UP * 0.45, H + A * 0.75 + UP * 0.1),
                   ("side", H + A * 0.8 + side * 2.6 + UP * 0.5, H + A * 0.8)):
    cd3 = bpy.data.cameras.new("PV_" + nm); cd3.lens = 30.0; cd3.sensor_fit = 'HORIZONTAL'; cd3.sensor_width = 36.0
    c3 = bpy.data.objects.new("PV_" + nm, cd3); scene.collection.objects.link(c3)
    c3.location = B(p3); c3.rotation_euler = (B(la) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    bg.inputs["Color"].default_value = (*srgb2lin((0.16, 0.10, 0.24)), 1)
    render(OUTC + "/%s_%s.png" % (TAG, nm), 1280, 720, c3, samples=16)
# label render (colour classes) for the measure
for o in body_objs + tuft_objs:
    pass
m_lab = bpy.data.materials.new("PV_Label"); mat_attr_emis(m_lab, "LB")
for o in body_objs + tuft_objs:
    o.data.materials[0] = m_lab
for nm in mount_mats:
    mat_flat(bpy.data.materials[nm], (1, 1, 0) if "Gold" in nm else (1, 0, 1))
bg.inputs["Color"].default_value = (0, 0, 0, 1)
render(OUTC + "/%s_label.png" % TAG, 1536, 864, cam, samples=8)
for o in body_objs:
    o.data.materials[0] = m_body
for o in tuft_objs:
    o.data.materials[0] = m_tuft

# ------------------------------------------------------------------ 7. EXPORT (bodies FBX, tufts FBX, all-in-one FBX) + ROLLER_V7.json
tris = {}
for ob in body_objs + tuft_objs + mounts:
    ob.data.calc_loop_triangles(); tris[ob.name] = len(ob.data.loop_triangles)
tri_body = sum(tris[o.name] for o in body_objs); tri_tuft = sum(tris[o.name] for o in tuft_objs)
info = {"tag": TAG, "engine_preview": ENG, "bake_res": RES, "hub_point_unity": H.round(4).tolist(), "axis_unity": A.round(5).tolist(),
        "band_edges_t_his": EF_HIS.round(4).tolist(), "band_edges_t_v7": EF.round(4).tolist(), "band_names": BAND_NAMES,
        "tuft_length_m": TL.tolist(), "atlas_rows_v": [[round(a, 4), round(c, 4)] for a, c in ROWS],
        "groom": {"strands": int(NSTR), "per_band": n_groom, "clump_spacing_m": SPC, "verts": int(gm_count[0]), "quads": int(gm_count[1])},
        "tufts": tuft_stats, "tuft_params": {"TK": TK, "TW": TW, "TSP": TSP, "TSPL": TSPL, "TQ0": TQ0, "TL": TL.tolist()}, "lit_gain": LIT_GAIN, "groom_params": {"GL": GL, "LIFT": LIFT, "PULL": PULL, "LFLOOR": LFLOOR, "SPC": SPC}, "tris": tris, "tris_bodies": tri_body, "tris_tufts": tri_tuft, "tris_brush_total": tri_body + tri_tuft,
        "clearance_b9_same_measure": CL_B9, "clearance_v7": CL_V7,
        "crest_rho": [round(float(GM[k, 1]), 3) for k in CREST], "his_fit_radii": RK.round(3).tolist(),
        "bake": {"albedo": p_alb, "normal": p_nrm, "lit": p_lit, "sun": SUN, "sky": AMB, "lit_samples": LITS}}
print("CHECK tris bodies", tri_body, "tufts", tri_tuft, "total", tri_body + tri_tuft)


def export(path, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root_e] + parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root_e
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
              apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
              bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='OFF', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    print("EXPORTED", path, "MB", round(os.path.getsize(path) / 1e6, 2))


if DO_EXPORT:
    for ob in body_objs + tuft_objs:
        a_ = ob.data.color_attributes.get("LB")
        if a_ is not None:
            ob.data.color_attributes.remove(a_)
    for ob in tuft_objs:
        ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
    mat_simple(m_body, (0.95, 0.6, 0.85), 0.0, 0.8); mat_simple(m_tuft, (0.95, 0.6, 0.85), 0.0, 0.8)
    for ob in [o_low]:
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in [sun] + [o for o in bpy.data.objects if o.type == 'CAMERA']:
        bpy.data.objects.remove(ob, do_unlink=True)
    marker.hide_render = False
    p_b = ASSET + "/VR_RollerV7_bodies.fbx"; p_t = ASSET + "/VR_RollerV7_tufts.fbx"; p_all = ASSET + "/VR_RollerV7_all.fbx"
    export(p_b, [marker] + mounts + body_objs)
    export(p_t, tuft_objs)
    export(p_all, [marker] + mounts + body_objs + tuft_objs)
    ref = {ob.name: [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box] for ob in mounts + body_objs + tuft_objs}
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=p_all)
    bpy.context.view_layer.update()
    worst = 0.0
    for ob in bpy.data.objects:
        if ob.name in ref:
            bb = [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
            worst = max(worst, max((Vector(a) - Vector(b)).length for a, b in zip(bb, ref[ob.name])))
    names = sorted(o.name for o in bpy.data.objects)
    uvs = {o.name: [l.name for l in o.data.uv_layers] for o in bpy.data.objects if o.type == 'MESH'}
    cols = {o.name: [c.name for c in o.data.color_attributes] for o in bpy.data.objects if o.type == 'MESH'}
    mats = {o.name: [s.material.name for s in o.material_slots if s.material] for o in bpy.data.objects if o.type == 'MESH'}
    print("VERIFY fbx round trip worst", round(worst, 5), names)
    info["fbx"] = {"bodies": p_b, "tufts": p_t, "all": p_all, "MB": {p: round(os.path.getsize(p) / 1e6, 2) for p in (p_b, p_t, p_all)},
                   "roundtrip_worst_m": round(worst, 5), "objects_all": names, "uv_layers": uvs, "color_attributes": cols, "materials": mats}
json.dump(info, open(OUTC + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1), "s")
