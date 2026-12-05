# MG1 step A (numpy only, no Blender) - HIS Meshy GLB (read only) -> colour classes, region labels, registration at the locked camera,
# and a UV-preserving clustered copy (~1 M tris) that Blender can load cheaply (look renders, bake source, game-mesh decimation).
#  - colour class per face from the base colour at the face centre (pink / purple / pale / other)
#  - specks / streaks cleanup: a voxel-neighbourhood majority (white or purple specks inside pink -> body, pink specks inside the hat -> hat)
#  - regions: 1 body (incl. arms, feet, tail) | 2 crown | 3 stripe | 4 cuff | 5 pom (ball above the crown, sphere fit)
#  - registration to HIS opening mascot at the locked compare camera (MU1 b_register method, depth fixed at the g03 / v4 depth)
#  - clustering: position voxel (shared, no cracks) x UV island (own UV) -> valid UVs, original texture still maps 1:1
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_a_analyse.py
import sys, json, struct, time, numpy as np
from PIL import Image
from scipy import sparse, ndimage as ndi
from scipy.sparse.csgraph import connected_components
R = "C:/Users/josia/thanksgiving/"
sys.path.insert(0, R + "Captures/meshy_1203/o3/v3/work"); import common as C
SRC = R + "Captures/meshy_1205/src/Meshy_AI_Bubble_Wash_Mascot_Fixed_Stripe_20261205_texture.glb"
OUT = R + "Captures/meshy_1205/mg1/blender/"; WK = R + "Tools/Blender/work/mascot_mg1/"
VOX_CLUSTER = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0042
t0 = time.time()
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
b = open(SRC, "rb").read(); n0 = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + n0]); o = 20 + n0
n1 = struct.unpack("<I", b[o:o + 4])[0]; BIN = memoryview(b)[o + 8:o + 8 + n1]
def acc(i):
    a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; st = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; dt = {5126: np.float32, 5125: np.uint32}[a["componentType"]]
    x = np.frombuffer(BIN, dt, a["count"] * nc, st); return x.reshape(a["count"], nc) if nc > 1 else x
pr = js["meshes"][0]["primitives"][0]
P = acc(pr["attributes"]["POSITION"]); Vm = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32)   # glTF Y-up -> Blender Z-up model space
UV = np.array(acc(pr["attributes"]["TEXCOORD_0"]), np.float32); F = np.array(acc(pr["indices"]), np.int32).reshape(-1, 3)
del P, BIN, b
nV, nF = len(Vm), len(F); log("read", nV, nF)
TEX = np.asarray(Image.open(R + "Captures/meshy_1205/src/tex/basecolor.jpg").convert("RGB")); TS = TEX.shape[0]
def sample(uv):
    x = np.clip(((uv[:, 0] % 1) * TS).astype(np.int32), 0, TS - 1); y = np.clip(((uv[:, 1] % 1) * TS).astype(np.int32), 0, TS - 1); return TEX[y, x]
def classify(c):   # c uint8 (N,3) -> 0 other 1 pink 2 purple 3 pale
    c = c.astype(np.float32) / 255; mx = c.max(1); mn = c.min(1); d = mx - mn + 1e-6; s = d / (mx + 1e-6); r, g, bl = c[:, 0], c[:, 1], c[:, 2]
    h = np.where(mx == r, ((g - bl) / d) % 6, np.where(mx == g, (bl - r) / d + 2, (r - g) / d + 4)) * 60
    k = np.zeros(len(c), np.uint8)
    k[(s >= 0.25) & ((h >= 300) | (h < 25))] = 1; k[(s >= 0.2) & (h >= 235) & (h < 300)] = 2; k[(s < 0.28) & (mx > 0.60)] = 3
    return k
# face centre colour class + centre position (chunked)
FC = np.empty((nF, 3), np.float32); FCOL = np.empty((nF, 3), np.uint8)
for s0 in range(0, nF, 1000000):
    f = F[s0:s0 + 1000000]; FC[s0:s0 + len(f)] = (Vm[f[:, 0]] + Vm[f[:, 1]] + Vm[f[:, 2]]) / 3
    FCOL[s0:s0 + len(f)] = sample((UV[f[:, 0]] + UV[f[:, 1]] + UV[f[:, 2]]) / 3)
FCLS = classify(FCOL); log("raw classes", np.bincount(FCLS, minlength=4).tolist())
# --- voxel neighbourhood majority (about 1 cm voxels; 3x3x3 neighbourhood)
VS = 0.018; q = np.floor(FC / VS).astype(np.int64); q -= q.min(0); dims = q.max(0) + 3; q += 1
key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]
uk, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); nvx = len(uk)
cnt = np.bincount(inv * 4 + FCLS, minlength=nvx * 4).reshape(nvx, 4).astype(np.float32)
ux = uk // (dims[1] * dims[2]); uy = (uk // dims[2]) % dims[1]; uz = uk % dims[2]; nb = np.zeros_like(cnt)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            k2 = ((ux + dx) * dims[1] + (uy + dy)) * dims[2] + (uz + dz); j = np.searchsorted(uk, k2); j = np.clip(j, 0, nvx - 1); ok = uk[j] == k2
            nb[ok] += cnt[j[ok]]
fr = nb[inv] / nb[inv].sum(1, keepdims=True); del nb
CL = FCLS.copy()
flip_body = (CL != 1) & (fr[:, 1] > 0.62); CL[flip_body] = 1
hatfr = fr[:, 2] + fr[:, 3]; flip_hat = (FCLS == 1) & (hatfr > 0.72); CL[flip_hat] = np.where(fr[flip_hat, 2] >= fr[flip_hat, 3], 2, 3)
oth = CL == 0; CL[oth] = np.argmax(fr[oth][:, 1:], 1).astype(np.uint8) + 1
log("cleanup: body-flips", int(flip_body.sum()), "hat-flips", int(flip_hat.sum()), "other", int(oth.sum()), "classes", np.bincount(CL, minlength=4).tolist())
del fr
# --- regions
up = np.array([0, 0, 1.0], np.float32)
pid = np.where(CL == 2)[0]; hh = FC[pid, 2]
top = pid[hh >= np.percentile(hh, 93)]; c0 = FC[top].mean(0).astype(np.float64); r0 = float(np.percentile(np.linalg.norm(FC[top] - c0, axis=1), 85))
for _ in range(6):
    dd = np.linalg.norm(FC[pid] - c0, axis=1); near = pid[dd < 1.25 * r0]
    c0 = FC[near].mean(0).astype(np.float64); r0 = float(np.percentile(np.linalg.norm(FC[near] - c0, axis=1), 80))
hatpur = np.where((CL == 2) | (CL == 3))[0]
dd = np.linalg.norm(FC[hatpur] - c0, axis=1)
REG = np.ones(nF, np.uint8)           # 1 body
REG[hatpur] = 2
# pom: hat-coloured faces inside 1.18 r of the pom centre and not below its lower cap (the crown stays crown)
pomm = (dd < 1.18 * r0) & ((FC[hatpur] - c0) @ up > -0.62 * r0)
REG[hatpur[pomm]] = 5
log("pom", c0.round(4).tolist(), round(r0, 4), int(pomm.sum()))
# stripe band = pale hat faces (outside the pom); hat axis from a PCA of the stripe faces
st = np.where((REG == 2) & (CL == 3))[0]; Ps = FC[st].astype(np.float64); cs = Ps.mean(0)
ev, evec = np.linalg.eigh(np.cov((Ps - cs).T)); ax = evec[:, 0]
if ax @ (c0 - cs) < 0: ax = -ax
hat = np.where(REG == 2)[0]; Hh = (FC[hat] - cs) @ ax
e1 = np.cross(ax, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
th = np.arctan2((FC[hat] - cs) @ e2, (FC[hat] - cs) @ e1); NB = 120; bi = np.clip(((th + np.pi) / (2 * np.pi) * NB).astype(int), 0, NB - 1)
isst = CL[hat] == 3; lo = np.full(NB, np.nan); hi = np.full(NB, np.nan)
for k in range(NB):
    m = (bi == k) & isst
    if m.sum() > 30: lo[k], hi[k] = np.percentile(Hh[m], [3, 97])
okb = ~np.isnan(lo); idx = np.arange(NB)
lo = np.interp(idx, idx[okb], lo[okb], period=NB); hi = np.interp(idx, idx[okb], hi[okb], period=NB)
L, Hb = lo[bi], hi[bi]; band = Hb - L
reg_h = np.where(Hh < L, 4, np.where(Hh > Hb, 2, 3)).astype(np.uint8)
# inside the band: a purple face counts as stripe only when it lies in the middle 40 % (colour bleeding); near the edges it keeps its band
inb = reg_h == 3; mid = np.abs(Hh - (L + Hb) / 2) < 0.2 * band
pur_edge = inb & (CL[hat] == 2) & ~mid; reg_h[pur_edge] = np.where(Hh[pur_edge] < (L[pur_edge] + Hb[pur_edge]) / 2, 4, 2)
# pale outside the band (far from it) = bleeding into crown / cuff -> keeps the crown / cuff region (texture gets fixed there)
REG[hat] = reg_h
names = {1: "body", 2: "crown", 3: "stripe", 4: "cuff", 5: "pom"}
stats = {names[k]: {"faces": int((REG == k).sum())} for k in names}
for k in names:
    m = REG == k
    if m.any(): stats[names[k]].update({"raw_class_mix": (np.bincount(FCLS[m], minlength=4) / m.sum()).round(4).tolist(), "median_srgb": np.median(FCOL[m], 0).tolist()})
log("regions", json.dumps({k: v["faces"] for k, v in stats.items()}))
np.savez_compressed(WK + "mg1_labels.npz", REG=REG, FCLS=FCLS, CL=CL)
# --- registration at the locked camera (MU1 b_register method)
vcls = np.zeros(nV, np.uint8); vcls[F[:, 0]] = CL; vcls[F[:, 1]] = CL; vcls[F[:, 2]] = CL
rng = np.random.default_rng(1); sub = rng.choice(nV, 220000, replace=False); cen0 = ((Vm.max(0) + Vm.min(0)) / 2).astype(np.float64)
Vs = Vm[sub].astype(np.float64) - cen0; Cs = vcls[sub]
A = np.asarray(Image.open(R + "Captures/meshy_1204/ultra_fluffy/work/mask_approved.png")) > 127
APP = np.asarray(Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB"))
KA = classify(APP.reshape(-1, 3)).reshape(A.shape); KA[KA == 0] = 0; KA[~A] = 0
Ah = A[::2, ::2]; KAh = KA[::2, ::2]; DEPTH = float(C.MX[2, 3])
def rot(yaw, pitch, roll):
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)); cr, sr = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    M0 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ M0
def pose_T(yaw, pitch, roll, s, u, v):
    Rm = rot(yaw, pitch, roll) * s; c = C.unproj(np.array([[u, v]]), DEPTH)[0]; T = np.eye(4); T[:3, :3] = Rm; T[:3, 3] = c - Rm @ cen0; return T, Rm, c
def render(yaw, pitch, roll, s, u, v, full=False):
    T, Rm, c = pose_T(yaw, pitch, roll, s, u, v); Pc = Vs @ Rm.T + c; qq = C.proj(Pc); f = 1 if full else 2
    H, Wd = 864 // f, 1536 // f; xi = (qq[:, 0] / f).astype(int); yi = (qq[:, 1] / f).astype(int); ok = (xi >= 0) & (xi < Wd) & (yi >= 0) & (yi < H)
    M = np.zeros((H, Wd), bool); M[yi[ok], xi[ok]] = True; M = ndi.binary_closing(M, iterations=3 if full else 2); M = ndi.binary_fill_holes(M)
    K = np.zeros((H, Wd), np.uint8); zz = -Pc[:, 2]; oo = np.argsort(zz)[::-1]; oo = oo[ok[oo]]; K[yi[oo], xi[oo]] = Cs[oo]
    K = ndi.grey_dilation(K, size=4 if full else 3) * M; return M, K
def score(M, K, Am, KAm):
    iou = (M & Am).sum() / max((M | Am).sum(), 1); both = Am & M & (KAm > 0) & (K > 0)
    agree = (KAm[both] == K[both]).mean() if both.sum() else 0; return iou, agree, iou + 0.5 * agree
ys, xs = np.nonzero(A); tgt_h = ys.max() - ys.min(); tgt_c = np.array([(xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2])
def fit_su(yaw, pitch, roll):
    s, u, v = 0.5, tgt_c[0], tgt_c[1]
    for _ in range(3):
        M, _ = render(yaw, pitch, roll, s, u, v); yy, xx = np.nonzero(M)
        if len(yy) == 0: return s, u, v
        s *= tgt_h / ((yy.max() - yy.min()) * 2.0); u += tgt_c[0] - (xx.max() + xx.min()); v += tgt_c[1] - (yy.max() + yy.min())
    return s, u, v
res = []
for yaw in range(0, 360, 15):
    for pitch in (-15, 0, 15):
        s, u, v = fit_su(yaw, pitch, 0); M, K = render(yaw, pitch, 0, s, u, v); i, a, sc = score(M, K, Ah, KAh); res.append((sc, i, a, yaw, pitch, 0, s, u, v))
res.sort(reverse=True); log("coarse top3", [tuple(round(float(x), 3) for x in r) for r in res[:3]])
best = list(res[0][3:]); steps = [8, 6, 0.04, 8, 8]
for it in range(4):
    for j, stp in ((0, steps[0]), (1, steps[1]), (2, steps[1]), (3, None), (4, steps[3]), (5, steps[4])):
        cand = []
        for dlt in (-1, 1):
            bb = best[:]
            if j == 3: bb[3] = best[3] * (1 + dlt * steps[2])
            else: bb[j] = best[j] + dlt * stp
            M, K = render(*bb); cand.append((score(M, K, Ah, KAh)[2], bb))
        M, K = render(*best); cur = score(M, K, Ah, KAh)[2]; cb = max(cand, key=lambda t: t[0])
        if cb[0] > cur: best = cb[1]
    steps = [x * 0.6 for x in steps]
M, K = render(*best, full=True); iou, agree, sc = score(M, K, A, KA); T, Rm, c = pose_T(*best)
ys2, xs2 = np.nonzero(M)
REGJ = {"pose": dict(zip(["yaw", "pitch", "roll", "scale", "u_px", "v_px"], [round(float(x), 4) for x in best])), "depth_cam_z": DEPTH,
        "model_centre_bbox_model": cen0.round(5).tolist(), "matrix_world_model_to_cam": T.round(7).tolist(), "uniform_scale": round(float(np.linalg.norm(Rm[:, 0])), 5),
        "iou_vs_his_opening": round(float(iou), 4), "colour_class_agreement": round(float(agree), 4),
        "bbox_raw_px": [int(xs2.min()), int(ys2.min()), int(xs2.max()), int(ys2.max())], "bbox_his_px": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]}
log("registration", json.dumps({k: REGJ[k] for k in ("pose", "iou_vs_his_opening", "colour_class_agreement", "bbox_raw_px", "bbox_his_px")}))
Image.fromarray((np.stack([A, M, np.zeros_like(A)], 2) * 255).astype(np.uint8)).save(OUT + "A_mask_overlay_R_his_G_raw.png")
# --- UV islands + clustering (position voxel shared, UV per island)
e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]
G = sparse.coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(nV, nV)).tocsr(); del e
nis, isl = connected_components(G, directed=False); del G; log("uv islands", nis)
qv = np.floor(Vm / VOX_CLUSTER).astype(np.int64); qv -= qv.min(0); dv = qv.max(0) + 1
vk = (qv[:, 0] * dv[1] + qv[:, 1]) * dv[2] + qv[:, 2]; del qv
uvx, vinv = np.unique(vk, return_inverse=True); vinv = vinv.ravel(); nvx2 = len(uvx)
cnt_v = np.bincount(vinv, minlength=nvx2).astype(np.float64)
Pv = np.stack([np.bincount(vinv, Vm[:, k], minlength=nvx2) for k in range(3)], 1) / cnt_v[:, None]
k2 = vinv.astype(np.int64) * (nis + 1) + isl; uk2, oinv = np.unique(k2, return_inverse=True); oinv = oinv.ravel(); nO = len(uk2)
cnt_o = np.bincount(oinv, minlength=nO).astype(np.float64)
UVo = np.stack([np.bincount(oinv, UV[:, k], minlength=nO) for k in range(2)], 1) / cnt_o[:, None]
Vo = Pv[uk2 // (nis + 1)]
Fo = oinv[F]; vxF = vinv[F]
ok = (vxF[:, 0] != vxF[:, 1]) & (vxF[:, 1] != vxF[:, 2]) & (vxF[:, 0] != vxF[:, 2]); Fo = Fo[ok]; Ro = REG[ok]; Co = CL[ok]
srt = np.sort(Fo, 1); _, ui = np.unique(srt, axis=0, return_index=True); ui = np.sort(ui); Fo, Ro, Co = Fo[ui], Ro[ui], Co[ui]
used = np.unique(Fo); remap = np.full(nO, -1, np.int64); remap[used] = np.arange(len(used)); Fo = remap[Fo].astype(np.int32); Vo = Vo[used].astype(np.float32); UVo = UVo[used].astype(np.float32)
log("cluster", VOX_CLUSTER, "verts", len(Vo), "tris", len(Fo))
np.savez(WK + "mg1_cluster.npz", V=Vo, UV=UVo, F=Fo, REG=Ro, CL=Co)
REGJ.update({"source": SRC, "tris": nF, "verts": nV, "uv_islands": int(nis), "bbox_model_min": Vm.min(0).round(4).tolist(), "bbox_model_max": Vm.max(0).round(4).tolist(),
             "regions": stats, "pom_centre_model": c0.round(5).tolist(), "pom_r_model": round(r0, 5), "hat_axis_model": ax.round(5).tolist(), "stripe_centre_model": cs.round(5).tolist(),
             "cleanup": {"voxel": VS, "body_flips": int(flip_body.sum()), "hat_flips": int(flip_hat.sum())},
             "cluster": {"voxel": VOX_CLUSTER, "verts": int(len(Vo)), "tris": int(len(Fo)), "file": WK + "mg1_cluster.npz"}})
json.dump(REGJ, open(OUT + "A_analysis.json", "w"), indent=1)
# --- quick check picture: regions + raw colour at the locked camera (splat of face centres)
Pc = FC.astype(np.float64) @ T[:3, :3].T + T[:3, 3]; qq = C.proj(Pc); xi = qq[:, 0].astype(int); yi = qq[:, 1].astype(int); ok = (xi >= 0) & (xi < 1536) & (yi >= 0) & (yi < 864)
oo = np.argsort(-Pc[:, 2])[::-1]; oo = oo[ok[oo]]   # far first, near last
pal = np.array([[0, 0, 0], [240, 110, 160], [120, 40, 170], [235, 225, 240], [60, 20, 110], [170, 90, 230]], np.uint8)
imR = np.zeros((864, 1536, 3), np.uint8); imR[yi[oo], xi[oo]] = pal[REG[oo]]
imC = np.zeros((864, 1536, 3), np.uint8); imC[yi[oo], xi[oo]] = FCOL[oo]
x0, y0, x1, y1 = 300, 160, 900, 800
Image.fromarray(np.concatenate([imC[y0:y1, x0:x1], imR[y0:y1, x0:x1], APP[y0:y1, x0:x1]], 1)).save(OUT + "A_regions_check.png")
log("DONE")
