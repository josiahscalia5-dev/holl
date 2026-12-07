# VR_S1 opening - ROLLER v9 "cushion cylinder" (specialist B, recon batch 1, lead 4aa64a05, owner brief 2026-12-06 21:25).
# Measured plan: Captures/full_1206/fixplan_2035/FIXPLAN_RESULTS_tunnel_water_brush.txt section '3 BRUSH' steps 1-3.
#   * ONE constant tip radius (R_TIP 0.52 m) on the fitted axis (b9 axis pitched +3 deg far-end-down, rms 5.3 px vs his trace);
#     no CUT_M, no _IT155_MAXR, no b9 cap (the roller lifts 1.7 m at run start; clearance re-measured below).
#   * one rounded CUSHION body per band (half-superellipse) + a DOMED hub face carrying his deep-violet root ring.
#   * ~5.4k opaque tapered tuft CLUMPS (4 three-sided strands each) along the cushion NORMALS +-15 deg (never in band planes, no face fan).
#   * his band layout (near pink | thin pale ring | cyan | narrow lavender-white | wider far pink), vertex colours = his frame's colours
#     (dark root, band mid, pastel tip, +-10 % clump jitter, crevice darkening) mapped into b9's vertex-colour space (same Unity
#     material VRM_RollerV3Fibre = BWK/VRBaked gain 1.8 sat 1.4) by the b9 pink / cyan transfer measured at run time.
#   * gold hub, lavender disc, arm, root empty VR_RollerV3, axis marker imported UNCHANGED from VR_RollerV3_b9_pastel.fbx.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v9_cushion.py roller_v9_<tag>
#   env RV9_TAG, RV9_NCL, RV9_K, RV9_RTIP, RV9_PITCH, RV9_EDGES (json 6 t values), RV9_EXPORT (1), RV9_PHONE (1)
# Coordinates: UNITY world metres, B(u) = (-x, -z, y) like roller_v3*/v7.
import bpy, json, math, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
OUT = ROOT + "/Captures/full_1206/recon_2125/b/brush"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV9"
B9_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
TAG = os.environ.get("RV9_TAG", "v9a")
NCL = int(os.environ.get("RV9_NCL", "5400"))
K = int(os.environ.get("RV9_K", "4"))
R_TIP = float(os.environ.get("RV9_RTIP", "0.52"))
PITCH = float(os.environ.get("RV9_PITCH", "3.0"))
EDGES = json.loads(os.environ.get("RV9_EDGES", "[0.281, 0.86, 0.97, 1.30, 1.49, 1.90]"))
FB = float(os.environ.get("RV9_FACEBULGE", "0.03"))
JIT = float(os.environ.get("RV9_JIT", "7"))          # v9b: +-7 deg (v9a 15 deg read shaggy)
FACE_TILT = float(os.environ.get("RV9_FACETILT", "35"))   # v9b: face tufts = radial burst tilted 35 deg out of the face plane
UV_VIOLET = float(os.environ.get("RV9_UVIOL", "0.42"))
LBIAS = float(os.environ.get("RV9_FACERAD", "0.35"))
DO_EXPORT = os.environ.get("RV9_EXPORT", "1") == "1"
DO_PHONE = os.environ.get("RV9_PHONE", "1") == "1"
os.makedirs(OUT, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
rng = np.random.default_rng(20261206)
UP = np.array([0.0, 1.0, 0.0])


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


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def delin(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def rot(v, k, ang):
    k = nrm(k); return v * np.cos(ang) + np.cross(k, v) * np.sin(ang) + k * (k @ v) * (1 - np.cos(ang))


# ------------------------------------------------------------------ locked compare camera (Unity) = cyl_project.py (1280x720 px)
C = np.array([2.2306, 1.0332, 7.8895]); LA = np.array([-2.0254, 1.0332, 16.9385])
FWD = nrm(LA - C); RIGHT = nrm(np.array([FWD[2], 0.0, -FWD[0]])); UPC = np.cross(FWD, RIGHT)
FPX = 888.89


def proj(P):
    d = np.asarray(P, float) - C; xc, yc, zc = d @ RIGHT, d @ UPC, d @ FWD
    return 640 + FPX * xc / zc, 360 - FPX * yc / zc - 360 * 0.26, zc


# ------------------------------------------------------------------ the fitted cylinder axis (fixplan step 1)
H = np.array([0.028629817670838165, 1.6530511955912814, 10.826293469862936])
A0 = nrm([0.2625203867127677, -0.04351432598673836, 0.9639447857601071])
A = nrm(rot(A0, nrm(np.cross(UP, A0)), math.radians(PITCH)))
E1 = nrm(np.cross(UP, A)); E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2
print("CHECK axis new", A.round(5).tolist(), "old", A0.round(5).tolist())


def tr_of(P):
    rel = np.asarray(P, float) - H[None]; t = rel @ A
    return t, np.linalg.norm(rel - A[None] * t[:, None], axis=1)


# ------------------------------------------------------------------ his colours (screen sRGB 0-255): root / mid / tip per class
def _c(*v):
    return np.array(v, float) / 255.0


HIS = {"P":  [_c(178, 70, 142), _c(236, 118, 196), _c(250, 192, 234)],     # near pink (mid = his band mean)
       "Q":  [_c(205, 160, 214), _c(242, 214, 244), _c(253, 242, 253)],    # thin pale ring
       "C":  [_c(58, 112, 168), _c(95, 167, 207), _c(182, 228, 246)],      # cyan
       "L":  [_c(128, 98, 168), _c(179, 147, 203), _c(236, 218, 246)],     # lavender-white
       "F":  [_c(166, 64, 140), _c(228, 111, 194), _c(248, 186, 230)],     # far pink
       "V":  [_c(78, 38, 108), _c(133, 73, 161), _c(196, 112, 204)]}       # deep-violet root ring on the face
BANDS = ["P", "Q", "C", "L", "F"]

# ------------------------------------------------------------------ 0. b9 import: mount kept, brush measured then removed
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=B9_FBX)
bpy.context.view_layer.update()
objs = {o.name: o for o in bpy.data.objects}
print("CHECK b9 import objects", sorted(objs.keys()))


def world_pts(ob):
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world); return Un(co @ M[:3, :3].T + M[:3, 3])


brush_names = [n for n in objs if n.startswith("VR_RollerV3_Brush")]
b9_pts = np.concatenate([world_pts(objs[n]) for n in brush_names])
fibre_mat = None
b9_cols = []
for n in brush_names:
    me = objs[n].data
    for sl in objs[n].material_slots:
        if sl.material and "Fibre" in sl.material.name and fibre_mat is None:
            fibre_mat = sl.material
    ca = me.color_attributes.active_color or (me.color_attributes[0] if len(me.color_attributes) else None)
    if ca is not None:
        a = np.empty(len(ca.data) * 4, np.float32)
        try:
            ca.data.foreach_get("color_srgb", a)
        except Exception:
            ca.data.foreach_get("color", a); a = delin(a)
        b9_cols.append(a.reshape(-1, 4)[:, :3])
print("CHECK fibre material", fibre_mat.name if fibre_mat else None)
b9c = np.concatenate(b9_cols) if b9_cols else np.zeros((0, 3))


def hsv(a):
    mx = a.max(-1); mn = a.min(-1); d = mx - mn + 1e-6; r, g, b = a[:, 0], a[:, 1], a[:, 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, (mx - mn) / (mx + 1e-6), mx


h_, s_, v_ = hsv(b9c)
mP = ((h_ >= 300) | (h_ < 15)) & (s_ > 0.25) & (v_ > 0.4)
mC = (h_ >= 165) & (h_ < 225) & (s_ > 0.2)
mW = (s_ < 0.18) & (v_ > 0.75)
b9P = np.median(b9c[mP], 0); b9C = np.median(b9c[mC], 0); b9W = np.median(b9c[mW], 0) if mW.any() else np.ones(3)
kP = lin(b9P) / lin(HIS["P"][1]); kC = lin(b9C) / lin(HIS["C"][1])
KT = np.clip(np.sqrt(kP * kC), 0.25, 3.0)
print("CHECK b9 vc medians sRGB P", (b9P * 255).round(), "C", (b9C * 255).round(), "W", (b9W * 255).round(),
      "| transfer k per channel (linear)", KT.round(3), "kP", kP.round(3), "kC", kC.round(3))

root_e = objs["VR_RollerV3"]; marker = objs["VR_RollerV3_AxisMarker"]
mounts = [objs[n] for n in ("VR_RollerV3_Mount_Hub", "VR_RollerV3_Mount_Disc", "VR_RollerV3_Mount_Arm")]
_keep = {o.name: o.matrix_world.copy() for o in [marker] + mounts}
root_e.matrix_world = Matrix.Translation(B(H))
bpy.context.view_layer.update()
for o in [marker] + mounts:
    o.matrix_world = _keep[o.name]
bpy.context.view_layer.update()
for n in brush_names:
    me = objs[n].data; bpy.data.objects.remove(objs[n], do_unlink=True); bpy.data.meshes.remove(me)
if fibre_mat is None:
    fibre_mat = bpy.data.materials.new("VRM_RollerV3Fibre")
dt_, dr_ = tr_of(world_pts(objs["VR_RollerV3_Mount_Disc"]))
ht_, hr_ = tr_of(world_pts(objs["VR_RollerV3_Mount_Hub"]))
print("CHECK disc t %.3f..%.3f r max %.3f | hub t %.3f..%.3f r max %.3f" % (dt_.min(), dt_.max(), dr_.max(), ht_.min(), ht_.max(), hr_.max()))

# ------------------------------------------------------------------ 1. profile (t, r): domed face -> cushion side -> far cap
RV = R_TIP - 0.165                       # valley body radius
RC = {"P": R_TIP - 0.110, "Q": R_TIP - 0.125, "C": R_TIP - 0.110, "L": R_TIP - 0.118, "F": R_TIP - 0.110}
r_f0 = float(min(dr_.max() + 0.004, 0.30)); t_f0 = float(dt_.max() - 0.01)
t_rim = EDGES[0] + 0.085
t_cap = EDGES[5] - 0.095
face = [(t_f0 + 0.012, 0.06)]   # v9c: closed inner end behind the lavender disc (v9b showed the body interior through the flange gap)
for u in np.linspace(0, 1, 26):
    face.append((t_f0 + (t_rim - t_f0) * u - FB * math.sin(math.pi * u) ** 0.9, r_f0 + (RC["P"] - r_f0) * u))
NFACE = len(face)


def band_idx(t):
    return int(np.clip(np.searchsorted(EDGES, t, side='right') - 1, 0, 4))


def cushion(t):
    b = band_idx(t); ta = max(EDGES[b], t_rim) if b == 0 else EDGES[b]; tb = min(EDGES[b + 1], t_cap) if b == 4 else EDGES[b + 1]
    x = np.clip(abs((t - (ta + tb) / 2) / max((tb - ta) / 2, 1e-3)), 0, 1)
    rc = RC[BANDS[b]]
    if b == 0:      # the near pink cushion keeps its crest toward the face rim (no valley at the rim)
        x = np.clip((t - (ta + tb) / 2) / max((tb - ta) / 2, 1e-3), 0, 1)
    if b == 4:
        x = np.clip(((ta + tb) / 2 - t) / max((tb - ta) / 2, 1e-3), 0, 1)
    return RV + (rc - RV) * (1 - x ** 2.5) ** (1 / 2.5)


side = [(t, cushion(t)) for t in np.arange(t_rim + 0.02, t_cap - 0.04, 0.018)]
r_end = side[-1][1]
cap = []
for a in np.linspace(0, math.pi / 2, 8)[1:]:
    cap.append((t_cap - 0.04 + 0.055 * math.sin(a), 0.30 + (r_end - 0.30) * math.cos(a)))
cap += [(t_cap + 0.02, 0.18), (t_cap + 0.022, 0.06)]
PRF = np.array(face + side + cap, float)
for _ in range(2):                                          # Chaikin, endpoints kept
    Q = [PRF[0]]
    for i in range(len(PRF) - 1):
        Q += [0.75 * PRF[i] + 0.25 * PRF[i + 1], 0.25 * PRF[i] + 0.75 * PRF[i + 1]]
    Q.append(PRF[-1]); PRF = np.array(Q)
PRF = PRF[np.unique(np.r_[np.arange(0, len(PRF), 3), len(PRF) - 1])]
PT, PR = PRF[:, 0], PRF[:, 1]
TG = nrm_rows(np.gradient(PRF, axis=0))
NT, NR = -TG[:, 1], TG[:, 0]                                # outward normal in (t, r)
FACE_END = int(np.argmin(np.abs(PT - t_rim) + np.abs(PR - RC["P"])))
print("CHECK profile pts", len(PRF), "face end idx", FACE_END, "t %.3f..%.3f r %.3f..%.3f" % (PT.min(), PT.max(), PR.min(), PR.max()))

# ------------------------------------------------------------------ helpers
def mk_tris(name, V, T):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.ascontiguousarray(Bn(V) - np.array(B(H))[None], np.float32).ravel())
    me.loops.add(len(T) * 3); me.loops.foreach_set("vertex_index", np.ascontiguousarray(T, np.int32).ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def set_cols(me, name, cv_lin):
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    ca = np.ones((len(li), 4), np.float32); ca[:, :3] = np.clip(cv_lin[li], 0, 1)
    me.color_attributes.new(name, 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())


def fix_orient(me, V, outward_pts):
    """flip faces whose normal points toward the axis (body) - uses the face centre vs its radial direction"""
    me.update()
    fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = Un(fn.reshape(-1, 3))
    return fn


def colour_for(cls, q, val, deep):
    st = HIS[cls]
    q = np.clip(q, 0, 1)[..., None]
    c = np.where(q < 0.5, st[0] + (st[1] - st[0]) * (q / 0.5), st[1] + (st[2] - st[1]) * ((q - 0.5) / 0.5) ** 1.1)
    return np.clip(c * (val * deep)[..., None], 0, 1)


def cls_at(t, u_face):
    """class per root: face -> violet root ring (u < .32) blending into pink; side -> his bands (t jittered)"""
    out = []
    for tt, uf in zip(t, u_face):
        if uf >= 0:
            out.append("V" if uf < UV_VIOLET + rng.normal(0, 0.04) else "P")
        else:
            out.append(BANDS[band_idx(tt + rng.normal(0, 0.006))])
    return np.array(out)


# ------------------------------------------------------------------ 2. body (revolved profile)
NA = 60
ang = np.linspace(0, 2 * math.pi, NA, endpoint=False)
RAD = np.cos(ang)[:, None] * E1[None] + np.sin(ang)[:, None] * E2[None]           # NA x 3
VB = (H[None, None] + A[None, None] * PT[:, None, None] + PR[:, None, None] * RAD[None]).reshape(-1, 3)
M_ = len(PT)
i, j = np.meshgrid(np.arange(M_ - 1), np.arange(NA), indexing='ij')
a0 = (i * NA + j).ravel(); a1 = (i * NA + (j + 1) % NA).ravel(); b0 = a0 + NA; b1 = a1 + NA
TB = np.concatenate([np.stack([a0, b0, b1], 1), np.stack([a0, b1, a1], 1)])
# orientation: normal must point outward along (NT, NR)
e1 = VB[TB[:, 1]] - VB[TB[:, 0]]; e2 = VB[TB[:, 2]] - VB[TB[:, 0]]; fnu = np.cross(e1, e2)
pi_ = np.repeat(np.arange(M_ - 1), NA); pi_ = np.concatenate([pi_, pi_]); aj = np.concatenate([j.ravel(), j.ravel()])
outw = NT[pi_][:, None] * A[None] + NR[pi_][:, None] * RAD[aj]
flip = (fnu * outw).sum(1) < 0
TB[flip] = TB[flip][:, [0, 2, 1]]
pcls = []
for k_ in range(M_):
    if k_ <= FACE_END:
        uf = (PR[k_] - r_f0) / max(RC["P"] - r_f0, 1e-3); pcls.append("V" if uf < UV_VIOLET else "P")
    else:
        pcls.append(BANDS[band_idx(PT[k_])])
crest = np.clip((PR - RV) / 0.04, 0, 1)
bc = np.array([colour_for(pcls[k_], np.array(0.12), np.array(1.0), np.array(0.78 + 0.12 * crest[k_])) for k_ in range(M_)])
CB = np.repeat(bc, NA, 0)
me_b = mk_tris("VR_RollerV3_Brush_V9Body", VB, TB)
set_cols(me_b, "Prev", lin(CB)); set_cols(me_b, "Col", lin(CB) * KT[None])
print("CHECK body verts", len(VB), "tris", len(TB))

# ------------------------------------------------------------------ 3. tuft clumps on the body, along the cushion normals +-15 deg
seg_len = np.linalg.norm(np.diff(PRF, axis=0), axis=1)
w = seg_len * 0.5 * (PR[1:] + PR[:-1])
cw = np.concatenate([[0], np.cumsum(w)]); cw /= cw[-1]
u_ = (np.arange(NCL) + rng.uniform(0, 1, NCL)) / NCL                # stratified along the area
si = np.clip(np.searchsorted(cw, u_, side='right') - 1, 0, M_ - 2)
fr = (u_ - cw[si]) / np.maximum(cw[si + 1] - cw[si], 1e-9)
tR = PT[si] + (PT[si + 1] - PT[si]) * fr; rR = PR[si] + (PR[si + 1] - PR[si]) * fr
nt = NT[si] + (NT[si + 1] - NT[si]) * fr; nr = NR[si] + (NR[si + 1] - NR[si]) * fr
tgt = TG[si] + (TG[si + 1] - TG[si]) * fr[:, None]
nn = np.sqrt(nt ** 2 + nr ** 2); nt /= nn; nr /= nn
ph = rng.uniform(0, 2 * math.pi, NCL)
radv = np.cos(ph)[:, None] * E1[None] + np.sin(ph)[:, None] * E2[None]
tanv = -np.sin(ph)[:, None] * E1[None] + np.cos(ph)[:, None] * E2[None]
root = H[None] + A[None] * tR[:, None] + rR[:, None] * radv
N3 = nt[:, None] * A[None] + nr[:, None] * radv
T3 = nrm_rows(tgt[:, :1] * A[None] + tgt[:, 1:2] * radv)
th = np.radians(rng.uniform(0, JIT, NCL)); ps = rng.uniform(0, 2 * math.pi, NCL)
D = nrm_rows(np.cos(th)[:, None] * N3 + np.sin(th)[:, None] * (np.cos(ps)[:, None] * T3 + np.sin(ps)[:, None] * tanv))
onface = si < FACE_END
uface = np.where(onface, (rR - r_f0) / max(RC["P"] - r_f0, 1e-3), -1.0)
ft = math.radians(FACE_TILT)
D[onface] = nrm_rows(math.cos(ft) * radv[onface] + math.sin(ft) * (-A[None]) + 0.12 * rng.normal(0, 1, (int(onface.sum()), 3)))   # face: radial BURST tilted out of the face plane (not a flat fan)
radial_comp = np.maximum((D * radv).sum(1), 0.35)
L = np.clip((R_TIP - rR) / radial_comp, 0.08, 0.13) * rng.uniform(0.90, 1.04, NCL)
L = np.where(onface, rng.uniform(0.09, 0.13, NCL) * np.where(uface < UV_VIOLET, 0.72, 1.0), L)
farcap = tR > t_cap - 0.03
L = np.where(farcap, rng.uniform(0.08, 0.11, NCL), L)
CLS = cls_at(tR, uface)
val = np.clip(1 + rng.normal(0, 0.06, NCL), 0.9, 1.1)
deepc = np.where(onface, 0.82, 0.70 + 0.30 * np.clip((rR - RV) / 0.04, 0, 1))
bnd = np.array(EDGES[1:5])
fringe = (~onface) & (np.abs(tR[:, None] - bnd[None]).min(1) < 0.035) & (rng.uniform(0, 1, NCL) < 0.7)
fringe |= onface & (uface > 0.9)                                    # pale rim of the near face (his thin pale ring)
# strands: K per clump; root ring (3), mid ring (3), tip (1)
NS = NCL * K
ci = np.repeat(np.arange(NCL), K)
kk = np.tile(np.arange(K), NCL)
oa = (kk / K) * 2 * math.pi + rng.uniform(-0.5, 0.5, NS)
orad = rng.uniform(0.006, 0.016, NS)
offs = (np.cos(oa)[:, None] * T3[ci] + np.sin(oa)[:, None] * tanv[ci]) * orad[:, None]
pull = rng.uniform(0.45, 0.75, NS)
Ls = L[ci] * rng.uniform(0.88, 1.05, NS)
r0 = root[ci] + offs - N3[ci] * 0.004
tip = root[ci] + D[ci] * Ls[:, None] + offs * (1 - pull)[:, None] + rng.normal(0, 0.006, (NS, 3))
bend = rng.normal(0, 0.008, (NS, 3))
mid = r0 + N3[ci] * (Ls * 0.45)[:, None] * 0.6 + (tip - r0) * 0.55 * 0.4 + bend
sd = nrm_rows(tip - r0)
ref = np.where(np.abs(sd @ A)[:, None] < 0.9, A[None], E1[None])
b1 = nrm_rows(np.cross(sd, ref)); b2 = np.cross(sd, b1)
rr0 = rng.uniform(0.0050, 0.0075, NS); rr1 = rr0 * 0.55
ca3 = np.array([0, 2 * math.pi / 3, 4 * math.pi / 3])
ring = lambda c, rr: c[:, None, :] + rr[:, None, None] * (np.cos(ca3)[None, :, None] * b1[:, None, :] + np.sin(ca3)[None, :, None] * b2[:, None, :])
VT = np.concatenate([ring(r0, rr0), ring(mid, rr1), tip[:, None, :]], 1)            # NS x 7 x 3
base = (np.arange(NS) * 7)[:, None]
tri = []
for k_ in range(3):
    k2 = (k_ + 1) % 3
    tri += [np.stack([base[:, 0] + k_, base[:, 0] + k2, base[:, 0] + 3 + k2], 1),
            np.stack([base[:, 0] + k_, base[:, 0] + 3 + k2, base[:, 0] + 3 + k_], 1),
            np.stack([base[:, 0] + 3 + k_, base[:, 0] + 3 + k2, base[:, 0] + 6], 1)]
TT = np.concatenate(tri)
# colours per vertex: root / mid / tip (his classes), clump value jitter, crevice darkening at the root
Cv = np.zeros((NS, 7, 3))
cls_s = CLS[ci]
for cl in set(cls_s.tolist()):
    m = cls_s == cl
    if not m.any():
        continue
    v_ = val[ci][m]; dp = deepc[ci][m]
    Cv[m, 0:3] = colour_for(cl, np.zeros(m.sum()), v_, dp)[:, None, :]
    Cv[m, 3:6] = colour_for(cl, np.full(m.sum(), 0.55) + rng.normal(0, 0.05, m.sum()), v_, np.ones(m.sum()))[:, None, :]
    tq = rng.uniform(0.70, 0.86, m.sum())
    tq = np.where(fringe[ci][m], rng.uniform(0.93, 1.0, m.sum()), tq)
    Cv[m, 6] = colour_for(cl, tq, v_, np.ones(m.sum()))
VTf = VT.reshape(-1, 3); Cf = Cv.reshape(-1, 3)
# split into chunks of <= 60k verts, ordered along the axis (Unity 16-bit index friendly)
order = np.argsort(tR[ci] + 0.0)
per = max(1, 60000 // (7 * K)) * K
tuft_objs = []
clump_of_strand = ci
sord = np.argsort(tR[clump_of_strand], kind='stable')
chunks = [sord[i0:i0 + per] for i0 in range(0, NS, per)]
for c_i, ss in enumerate(chunks):
    vidx = (ss[:, None] * 7 + np.arange(7)[None]).ravel()
    remap = np.full(NS * 7, -1, np.int64); remap[vidx] = np.arange(len(vidx))
    tsel = TT.reshape(9, NS, 3)[:, ss].reshape(-1, 3)
    tl = remap[tsel]
    me = mk_tris("VR_RollerV3_Brush_V9Tufts_%d" % c_i, VTf[vidx], tl)
    set_cols(me, "Prev", lin(Cf[vidx])); set_cols(me, "Col", lin(Cf[vidx]) * KT[None])
    me.color_attributes.active_color = me.color_attributes["Col"]
    me.materials.append(fibre_mat)
    ob = bpy.data.objects.new(me.name, me); scene.collection.objects.link(ob)
    ob.parent = root_e; ob.matrix_world = Matrix.Translation(B(H))
    tuft_objs.append(ob)
me_b.color_attributes.active_color = me_b.color_attributes["Col"]
me_b.materials.append(fibre_mat)
body_ob = bpy.data.objects.new(me_b.name, me_b); scene.collection.objects.link(body_ob)
body_ob.parent = root_e; body_ob.matrix_world = Matrix.Translation(B(H))
for ob in tuft_objs + [body_ob]:
    ob.data.update()
ntri_t = NS * 9; ntri_b = len(TB)
print("CHECK clumps", NCL, "strands", NS, "tuft tris", ntri_t, "body tris", ntri_b, "TOTAL", ntri_t + ntri_b, "objects", len(tuft_objs) + 1)

# ------------------------------------------------------------------ 4. measures: envelope vs his trace, clearance, door distance
ALLP = np.concatenate([VB, VTf])
px, py, pz = proj(ALLP)
HIS_TOP = {560: 15, 600: 25, 630: 40, 660: 54, 728: 95}
HIS_BOT = {560: 258, 600: 256, 630: 264, 670: 268, 720: 278}
env = {}
for X, v in HIS_TOP.items():
    m = np.abs(px - X) < 2.0; env["top%d" % X] = round(float(py[m].min() - v), 1) if m.any() else None
for X, v in HIS_BOT.items():
    m = np.abs(px - X) < 2.0; env["bot%d" % X] = round(float(py[m].max() - v), 1) if m.any() else None
print("ENVELOPE resid px (+ = lower than his; gate +-8)", json.dumps(env))
_lay = json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]
_cl = np.array([(p["x"], p["y"], p["z"]) for p in _lay])
_cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_cl, axis=0), axis=1))])


def pom_dist(P):
    ss = np.linspace(8.69, 9.2, 18); out = 9.0
    for hgt in (0.95, 1.10, 1.30):
        line = np.stack([np.interp(ss, _cs, _cl[:, 0]), np.interp(ss, _cs, _cl[:, 1]) + hgt, np.interp(ss, _cs, _cl[:, 2])], 1)
        for i0 in range(0, len(P), 40000):
            out = min(out, float(np.linalg.norm(P[i0:i0 + 40000, None, :] - line[None], axis=-1).min()))
    return round(out, 3)


cl = {"v9_min_dist_pom_line_s8.69-9.2_h0.95-1.30": pom_dist(tip), "b9_same": pom_dist(b9_pts[::3])}
door = {}
for f in ("DoorV3/VR_DoorV3.fbx", "PortalTunnelV1/VR_PT1_PortalBulbs.fbx", "PortalTunnelV1/VR_PT1_RimLip.fbx"):
    pre = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/" + f)
    except Exception as e:
        door[f] = "import failed %s" % e; continue
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in pre]
    pts = [world_pts(o) for o in new if o.type == 'MESH' and len(o.data.vertices)]
    if pts:
        dp = np.concatenate(pts)
        dp = dp[np.linalg.norm(dp - (H + A * 1.6)[None], axis=1) < 2.5]
        if len(dp):
            from_tips = tip[tR[ci] > 1.2]; from_tips = from_tips[::max(1, len(from_tips) // 1500)]
            b9far = b9_pts[(b9_pts - H[None]) @ A0 > 1.2]; b9far = b9far[::max(1, len(b9far) // 1500)]
            dm = db = 9.0
            for i0 in range(0, len(dp), 2000):
                dm = min(dm, float(np.linalg.norm(from_tips[:, None, :] - dp[None, i0:i0 + 2000], axis=-1).min()))
                db = min(db, float(np.linalg.norm(b9far[:, None, :] - dp[None, i0:i0 + 2000], axis=-1).min()))
            door[f] = {"v9_min_m": round(dm, 3), "b9_min_m": round(db, 3), "n_pts": int(len(dp))}
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
print("CLEARANCE", json.dumps(cl), "DOOR", json.dumps(door))

# ------------------------------------------------------------------ 5. previews (EEVEE, unlit vertex colours = BWK/VRBaked-like)
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        scene.render.engine = eng; break
    except TypeError:
        continue
ENG = scene.render.engine
if ENG == 'CYCLES':
    scene.cycles.samples = 16
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
world = bpy.data.worlds.new("RV9_World"); scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (*lin((0.62, 0.55, 0.78)), 1); bg.inputs["Strength"].default_value = 0.9
sdl = bpy.data.lights.new("RV9_Key", 'SUN'); sdl.energy = 2.0
sun = bpy.data.objects.new("RV9_Key", sdl); scene.collection.objects.link(sun)
sun.rotation_euler = (B(-FWD * 0.5 + UP * 0.8 + RIGHT * 0.3) * -1).to_track_quat('-Z', 'Y').to_euler()


def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt_ = m.node_tree
    for n in list(nt_.nodes):
        nt_.nodes.remove(n)
    return nt_


def mat_emis_attr(m, attr):
    nt_ = nodes_clear(m); o_ = nt_.nodes.new("ShaderNodeOutputMaterial")
    at = nt_.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    em = nt_.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    nt_.links.new(at.outputs["Color"], em.inputs["Color"]); nt_.links.new(em.outputs[0], o_.inputs[0])


def mat_simple(m, rgb, metal, rough, emis=0.0):
    nt_ = nodes_clear(m); o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); p = nt_.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*lin(rgb), 1); p.inputs["Metallic"].default_value = metal; p.inputs["Roughness"].default_value = rough
    try:
        p.inputs["Emission Color"].default_value = (*lin(rgb), 1); p.inputs["Emission Strength"].default_value = emis
    except Exception:
        pass
    nt_.links.new(p.outputs[0], o_.inputs[0])


mat_emis_attr(fibre_mat, "Prev")
for nm in sorted({sl.material.name for ob in mounts for sl in ob.material_slots if sl.material}):
    m = bpy.data.materials[nm]
    if "Gold" in nm:
        mat_simple(m, (0.95, 0.70, 0.33), 1.0, 0.30, 0.5)
    elif "Ring" in nm:
        mat_simple(m, (0.52, 0.30, 0.68), 0.0, 0.35, 0.6)
    else:
        mat_simple(m, (0.80, 0.56, 0.90), 0.0, 0.30, 0.6)
marker.hide_render = True


def cam_from(pos, fwd, upc, name, vertical_fov=None, compare=False):
    cd = bpy.data.cameras.new(name)
    if compare:
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0; cd.shift_y = -0.13 * 20.25 / 36.0
    else:
        cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(vertical_fov)
    cd.clip_start, cd.clip_end = 0.05, 300.0
    co = bpy.data.objects.new(name, cd); scene.collection.objects.link(co)
    rgt = nrm(np.cross(upc, fwd)); u2 = np.cross(fwd, rgt)
    rb_, ub_, bb_ = B(rgt), B(u2), -B(fwd)
    co.matrix_world = Matrix.Translation(B(pos)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
    return co


def render(path, w, h, cam_obj, samples=16, pct=100):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, pct
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


cam_c = cam_from(C, FWD, UP, "PV_Compare", compare=True)
render(OUT + "/%s_compare_rgba.png" % TAG, 1536, 864, cam_c)
if DO_PHONE:
    pp = np.array([1.3527, 2.633, 5.6678]); pl = np.array([1.9767, 0.35, 15.3838]); pu = np.array([0.0198, 0.9736, 0.2275])
    cam_p = cam_from(pp, nrm(pl - pp), nrm(pu), "PV_Phone", vertical_fov=70.0)
    render(OUT + "/%s_phone_rgba.png" % TAG, 1080, 1920, cam_p, samples=12)
sidev = nrm(np.cross(UP, A)); ctr = H + A * 1.0
if sidev @ (C - ctr) < 0:
    sidev = -sidev
p3 = H - A * 1.6 + sidev * 1.6 + UP * 0.5
cam_3 = cam_from(p3, nrm(ctr - p3), UP, "PV_3q", vertical_fov=40.0)
render(OUT + "/%s_3q_rgba.png" % TAG, 1280, 720, cam_3, samples=12, pct=75)

# ------------------------------------------------------------------ 6. export (root + marker + mounts + body + tufts), info json
info = {"tag": TAG, "engine": ENG, "axis_unity": A.round(5).tolist(), "axis_b9": A0.round(5).tolist(), "hub_point_unity": H.round(4).tolist(),
        "edges_t": EDGES, "r_tip": R_TIP, "pitch_deg": PITCH, "face_bulge": FB, "clumps": NCL, "strands_per_clump": K,
        "tris_tufts": ntri_t, "tris_body": ntri_b, "tris_total": ntri_t + ntri_b, "envelope_resid_px": env, "clearance": cl, "door": door,
        "transfer_k_linear": KT.round(4).tolist(), "b9_vc_median_srgb": {"P": (b9P * 255).round().tolist(), "C": (b9C * 255).round().tolist(),
        "W": (b9W * 255).round().tolist()}, "disc_t_r": [round(float(dt_.min()), 3), round(float(dt_.max()), 3), round(float(dr_.max()), 3)],
        "objects": [root_e.name, marker.name] + [o.name for o in mounts] + [body_ob.name] + [o.name for o in tuft_objs],
        "material": fibre_mat.name}
if DO_EXPORT:
    for ob in tuft_objs + [body_ob]:
        a_ = ob.data.color_attributes.get("Prev")
        if a_ is not None:
            ob.data.color_attributes.remove(a_)
        ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
    mat_simple(fibre_mat, (0.95, 0.6, 0.85), 0.0, 0.8)
    for o in [sun] + [o for o in bpy.data.objects if o.type == 'CAMERA']:
        bpy.data.objects.remove(o, do_unlink=True)
    marker.hide_render = False
    path = ASSET + "/VR_RollerV9_%s.fbx" % TAG
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root_e, marker] + mounts + [body_ob] + tuft_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root_e
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
              axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='OFF', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    info["fbx"] = path; info["fbx_MB"] = round(os.path.getsize(path) / 1e6, 2)
    print("EXPORTED", path, "MB", info["fbx_MB"])
json.dump(info, open(OUT + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1), "s")
