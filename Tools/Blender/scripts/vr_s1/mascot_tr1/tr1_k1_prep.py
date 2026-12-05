# TR1 build K1 (numpy / scipy, no Blender): HIS Tripo mesh -> welded full-res parts in the locked compare-camera space (the MG1 build space,
# camera at origin looking down -Z, +Y up). Body: Taubin pre-smoothing that removes the flaky sculpted relief (sand risk, lesson 1) but keeps the
# shape; hat (crown + stripe + cuff, one welded surface): light Taubin that removes crinkle and keeps the knit ribs. Stripe band edges per azimuth
# in the hat frame (for a clean cut later). Pom: TR1 pom radial shape -> closed smooth core in MG1's core format + 4,200 tuft roots on the visible pom.
# Run: uv run --quiet --python 3.12 --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_k1_prep.py
import json, time, numpy as np
from scipy import sparse
from scipy.spatial import cKDTree
R = "C:/Users/josia/thanksgiving/"; INS = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"; OUT = R + "Captures/tripo_1205/build/"
t0 = time.time()
def log(*a): print("K1 %.0fs" % (time.time() - t0), *a, flush=True)
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def hm(Mx, P): return P @ Mx[:3, :3].T + Mx[:3, 3]
PJ = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/O3_PARTS.json"))
FIT = np.array(PJ["blender"]["fit_matrix_world_model_to_cam"]); CAM = PJ["blender"]["camera"]
REG = np.array(json.load(open(INS + "TR1_register.json"))["tr1_world_to_mg1_model"])
BP = json.load(open(INS + "B_parts.json")); MGP = json.load(open(R + "Captures/meshy_1205/mg1/blender/mg1_params.json"))
M = FIT @ REG
EL = np.array(json.load(open(INS + "E_look_info.json"))["object_matrix_tr1_world_to_locked_cam"])
INFO = {"M_tr1_world_to_cam": M.round(7).tolist(), "maxdiff_vs_inspection_look_matrix": float(np.abs(M - EL).max())}
up = nrm(M[:3, :3] @ np.array([0, 0, 1.0])); INFO["up_cam"] = up.round(5).tolist()
d = np.load(INS + "tr1_mesh.npz"); co = d["co"]; tris = d["tris"].astype(np.int64); del d
W = np.load(WK + "tr1_weld.npz")["W"].astype(np.int64); LAB = np.load(INS + "tr1_labels.npz")["LAB"]
uW, first = np.unique(W, return_index=True); assert len(uW) == W.max() + 1
PW = hm(M, co[first].astype(np.float64)); FW = W[tris]; del tris, W, co, first
log("welded", len(PW), len(FW))
def part(mask):
    F = FW[mask]; u, inv = np.unique(F, return_inverse=True); return PW[u], inv.reshape(-1, 3).astype(np.int64)
def lap_op(n, F):
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
    A = sparse.coo_matrix((np.ones(len(e), np.float32), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A = (A + A.T).tocsr(); A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel(); es = np.sort(e, 1); key = es[:, 0] * n + es[:, 1]; uk, cnt = np.unique(key, return_counts=True)
    bv = np.zeros(n, bool); be = uk[cnt == 1]; bv[be // n] = True; bv[be % n] = True
    return sparse.diags(1.0 / np.maximum(deg, 1)) @ A, bv
def taubin(V, F, iters, lam=0.5, mu=-0.53):
    L, bv = lap_op(len(V), F); fr = (~bv)[:, None].astype(np.float64)
    for _ in range(iters):
        for f in (lam, mu): V = V + f * (L @ V - V) * fr
    return V, bv
def laplace(V, F, iters, lam=0.5):   # plain Laplacian: kills 3-10 px flakes fast, shrink of the 40+ px shape features < 0.3 px
    L, bv = lap_op(len(V), F); fr = (~bv)[:, None].astype(np.float64)
    for _ in range(iters): V = V + lam * (L @ V - V) * fr
    return V, bv
def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    return nrm(vn)
def bumpiness(V, F):   # p50 / p90 angle (deg) between each vertex normal and the mean normal of its 1-ring (= fine relief)
    vn = vnormals(V, F); L, _ = lap_op(len(V), F); m = nrm(L @ vn); a = np.degrees(np.arccos(np.clip((vn * m).sum(1), -1, 1)))
    return [round(float(x), 2) for x in np.percentile(a, [50, 90])]
# ---- body (1) and hat (2 crown, 3 stripe, 4 cuff) as two welded surfaces
VB, FB = part(LAB == 1); INFO["body_raw"] = {"verts": len(VB), "tris": len(FB), "ring_bumpiness_deg_p50_p90": bumpiness(VB, FB)}
VBs, bvb = laplace(VB.copy(), FB, 50); INFO["body_smoothed"] = {"laplace_iters": 50, "ring_bumpiness_deg_p50_p90": bumpiness(VBs, FB), "boundary_verts": int(bvb.sum()),
    "max_move_px_1536": round(float(np.max(np.linalg.norm(VBs - VB, axis=1) / (-VB[:, 2]) * CAM["w"] * CAM["fx"])), 2),
    "p90_move_px_1536": round(float(np.percentile(np.linalg.norm(VBs - VB, axis=1) / (-VB[:, 2]) * CAM["w"] * CAM["fx"], 90)), 2)}
log("body", INFO["body_raw"], INFO["body_smoothed"]); del VB
mh = (LAB >= 2) & (LAB <= 4); VH, FH = part(mh); LH = LAB[mh].astype(np.uint8)
INFO["hat_raw"] = {"verts": len(VH), "tris": len(FH), "ring_bumpiness_deg_p50_p90": bumpiness(VH, FH)}
VHs, bvh = laplace(VH.copy(), FH, 15); NHs = vnormals(VHs, FH)
INFO["hat_smoothed"] = {"laplace_iters": 15, "ring_bumpiness_deg_p50_p90": bumpiness(VHs, FH), "boundary_verts": int(bvh.sum())}
log("hat", INFO["hat_raw"], INFO["hat_smoothed"])
# ---- stripe band edges per azimuth (hat frame), MG1 rule: p3 / p97 per 2-deg bin, periodic fill, 9-bin box smoothing (~1.6 rib periods)
a = nrm(M[:3, :3] @ np.array(BP["stripe_band"]["axis_tr1"])); c = hm(M, np.array([BP["stripe_band"]["centre_tr1"]], float))[0]
e1 = nrm(np.cross(a, [1.0, 0, 0])); e2 = np.cross(a, e1)
fc = VH[FH].mean(1) - c; hh = fc @ a; th = np.arctan2(fc @ e2, fc @ e1); NB = 180; bi = np.clip(((th + np.pi) / (2 * np.pi) * NB).astype(int), 0, NB - 1)
lo = np.full(NB, np.nan); hi = np.full(NB, np.nan); ist = LH == 3
for k in range(NB):
    m_ = (bi == k) & ist
    if m_.sum() > 20: lo[k], hi[k] = np.percentile(hh[m_], [3, 97])
ok = ~np.isnan(lo); ix = np.arange(NB); lo = np.interp(ix, ix[ok], lo[ok], period=NB); hi = np.interp(ix, ix[ok], hi[ok], period=NB)
ker = np.ones(9) / 9; lo = np.convolve(np.r_[lo[-4:], lo, lo[:4]], ker, "valid"); hi = np.convolve(np.r_[hi[-4:], hi, hi[:4]], ker, "valid")
med_h = {int(k): round(float(np.median(hh[LH == k])), 4) for k in (2, 3, 4)}
INFO["stripe_band"] = {"bins_with_stripe": int(ok.sum()), "height_p10_p50_p90_cam": np.percentile(hi - lo, [10, 50, 90]).round(4).tolist(),
                       "median_h_crown_stripe_cuff": med_h, "crown_above": med_h[2] > med_h[3] > med_h[4]}
log("stripe band", INFO["stripe_band"]); del VH
# ---- pom: radial shape of TR1's pom around its sphere centre -> core (MG1 grid 48 x 24, pole toward the camera) + tuft roots
cP = hm(M, np.array([BP["pom_sphere_tr1"]["centre"]], float))[0]; VP, FP = part(LAB == 5); del FW, PW
rel = VP - cP; rad = np.linalg.norm(rel, axis=1); dv = rel / rad[:, None]; tree = cKDTree(dv)
def fib(n):
    g = np.arange(n) + 0.5; z = 1 - 2 * g / n; r = np.sqrt(1 - z * z); ph = np.pi * (1 + 5 ** 0.5) * g; return np.stack([r * np.cos(ph), r * np.sin(ph), z], 1)
DK = fib(2000); ch8 = 2 * np.sin(np.radians(8) / 2); r50 = np.full(len(DK), np.nan); cnt = np.zeros(len(DK), int)
for k, lst in enumerate(tree.query_ball_point(DK, ch8)):
    cnt[k] = len(lst)
    if len(lst) >= 50: r50[k] = np.median(rad[lst])
val = ~np.isnan(r50); R50 = float(np.median(r50[val]))
def sph_interp(Q, sig_deg=10.0):
    cs = np.clip(Q @ DK[val].T, -1, 1); ang = np.degrees(np.arccos(cs)); w = np.exp(-(ang / sig_deg) ** 2) * (ang < 3 * sig_deg)
    ws = w.sum(1); out = np.where(ws > 1e-6, (w * r50[val][None]).sum(1) / np.maximum(ws, 1e-12), R50)
    cs2 = np.clip(Q @ DK.T, -1, 1); ang2 = np.degrees(np.arccos(cs2)); w2 = np.exp(-(ang2 / sig_deg) ** 2) * (ang2 < 3 * sig_deg)
    return out, ws / np.maximum(w2.sum(1), 1e-12)          # radius, share of TR1 pom surface around the direction
K = float(MGP["pom_core_k"]); f = R50 / 0.1855                 # 0.1855 = MG1 (Meshy) pom r50, camera units
pole = nrm(-cP); pe1 = nrm(np.cross(pole, up)); pe2 = np.cross(pole, pe1)
NU, NV = 48, 24; thv = np.linspace(0, np.pi, NV + 1); phv = np.linspace(0, 2 * np.pi, NU + 1); PV, PUV, TH = [], [], []
for j in range(NV + 1):
    for i in range(NU + 1):
        PV.append(pole * np.cos(thv[j]) + (pe1 * np.cos(phv[i]) + pe2 * np.sin(phv[i])) * np.sin(thv[j])); PUV.append((0.75 + 0.25 * i / NU, min(1.0, thv[j] / (0.62 * np.pi)))); TH.append(thv[j])
PV = np.array(PV); rr, share = sph_interp(PV); core_V = cP + PV * (K * rr)[:, None]; core_N = PV
core_F = []
for j in range(NV):
    for i in range(NU):
        a_ = j * (NU + 1) + i; b_ = a_ + 1; c_ = a_ + NU + 1; d_ = c_ + 1; core_F += [(a_, c_, d_), (a_, d_, b_)]
core_F = np.array(core_F); core_along = np.clip(0.35 + 0.4 * np.array(TH) / np.pi, 0, 1)
# tufts: Fibonacci roots kept only where TR1 has a pom surface (share > 0.5), so all 4,200 sit on the visible pom
rng = np.random.default_rng(11); NPC = int(MGP["pom_cards"]); U = fib(int(NPC * 2.2)); _, sh = sph_interp(U); U = U[sh > 0.5]
U = U[np.sort(rng.choice(len(U), NPC, replace=len(U) < NPC))]; U = nrm(U + rng.normal(size=U.shape) * 0.02); ru, _ = sph_interp(U)
tdir = nrm(U + rng.normal(size=U.shape) * np.radians(MGP["pom_jit_deg"])); troot = cP + U * (K * ru - 0.006 * f)[:, None]
tL = rng.uniform(*MGP["pom_len"], NPC) * f; tW = rng.uniform(*MGP["pom_w"], NPC) * f; twd = nrm(np.cross(tdir, rng.normal(size=tdir.shape)))
fw = W0 = CAM["w"]; outer = K * ru + 0.9 * tL
INFO["pom"] = {"centre_cam": cP.round(5).tolist(), "tr1_r50_cam": round(R50, 4), "scale_vs_mg1": round(f, 3), "dirs_with_surface": int(val.sum()),
               "core_r_cam_p10_p50_p90": np.percentile(K * rr, [10, 50, 90]).round(4).tolist(), "tuft_len_cam": [round(MGP["pom_len"][0] * f, 4), round(MGP["pom_len"][1] * f, 4)],
               "outer_r_px_1536_p50": round(float(np.median(outer) * W0 * CAM["fx"] / -cP[2]), 1), "core_tris": len(core_F), "tufts": NPC,
               "tuft_dirs_visible_share_min": round(float(sh.min()), 2)}
log("pom", INFO["pom"])
np.savez(WK + "tr1_k1.npz", body_V=VBs.astype(np.float32), body_F=FB.astype(np.int32), hat_V=VHs.astype(np.float32), hat_F=FH.astype(np.int32), hat_L=LH,
         hat_N=NHs.astype(np.float32), core_V=core_V.astype(np.float32), core_F=core_F.astype(np.int32), core_UV=np.array(PUV, np.float32), core_along=core_along.astype(np.float32),
         core_N=core_N.astype(np.float32), tuft_root=troot.astype(np.float32), tuft_dir=tdir.astype(np.float32), tuft_wdir=twd.astype(np.float32), tuft_L=tL.astype(np.float32),
         tuft_W=tW.astype(np.float32), tuft_N=U.astype(np.float32), band_lo=lo, band_hi=hi, band_axis=a, band_c=c, band_e1=e1, band_e2=e2, pom_c=cP, up=up)
json.dump(INFO, open(OUT + "k1_info.json", "w"), indent=1)
print("DONE K1 %.0fs" % (time.time() - t0))
