# TR1 step C (numpy only): (1) UV islands + a UV-preserving clustered copy of HIS Tripo mesh (position voxel shared = no cracks, UV per
# island) for Blender (Decimate) and the silhouette rasteriser; (2) similarity registration TR1 (Blender world) -> MG1 model space:
# part-centroid Umeyama start + multi-start check around the up axis + part-aware trimmed ICP (rotation, translation, ONE uniform scale);
# mirror test (reported only). Writes Captures/tripo_1205/inspect/TR1_register.json, Tools/Blender/work/mascot_tr1/tr1_cluster.npz.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_c_register.py
import sys, json, time, numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_tr1"); import tr1_common as TC
R = TC.R; OUT = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
d = np.load(OUT + "tr1_mesh.npz"); co = d["co"]; F = d["tris"]; UV = d["uv_vert"]; nV, nF = len(co), len(F)
LAB = np.load(OUT + "tr1_labels.npz")["LAB"]
AR = 0.5 * np.linalg.norm(np.cross(co[F[:, 1]] - co[F[:, 0]], co[F[:, 2]] - co[F[:, 0]]), axis=1).astype(np.float64)
# ---------------- (1) UV islands + clustered copy
e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]; G = sparse.coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(nV, nV)).tocsr(); del e
nis, isl = connected_components(G, directed=False); del G
fis = isl[F[:, 0]]; ia = np.bincount(fis, weights=AR, minlength=nis); inn = np.bincount(fis, minlength=nis)
INFO["uv_islands"] = {"count": int(nis), "faces_p10_p50_p90": np.percentile(inn, [10, 50, 90]).round(0).tolist(),
                      "islands_under_100_faces": int((inn < 100).sum()), "area_pct_in_islands_under_100_faces": round(100 * float(ia[inn < 100].sum() / AR.sum()), 2),
                      "largest_island_area_pct": round(100 * float(ia.max() / AR.sum()), 2)}
log("uv islands", INFO["uv_islands"])
def cluster(vox):
    qv = np.floor(co / vox).astype(np.int64); qv -= qv.min(0); dv = qv.max(0) + 1; vk = (qv[:, 0] * dv[1] + qv[:, 1]) * dv[2] + qv[:, 2]; del qv
    uvx, vinv = np.unique(vk, return_inverse=True); vinv = vinv.ravel(); nx = len(uvx)
    cnt = np.bincount(vinv, minlength=nx).astype(np.float64); Pv = np.stack([np.bincount(vinv, co[:, k], minlength=nx) for k in range(3)], 1) / cnt[:, None]
    k2 = vinv.astype(np.int64) * (nis + 1) + isl; uk2, oinv = np.unique(k2, return_inverse=True); oinv = oinv.ravel(); nO = len(uk2)
    cno = np.bincount(oinv, minlength=nO).astype(np.float64); UVo = np.stack([np.bincount(oinv, UV[:, k], minlength=nO) for k in range(2)], 1) / cno[:, None]
    Vo = Pv[uk2 // (nis + 1)]; Fo = oinv[F]; vxF = vinv[F]
    ok = (vxF[:, 0] != vxF[:, 1]) & (vxF[:, 1] != vxF[:, 2]) & (vxF[:, 0] != vxF[:, 2]); Fo = Fo[ok]; Lo = LAB[ok]
    srt = np.sort(Fo, 1); _, ui = np.unique(srt, axis=0, return_index=True); ui = np.sort(ui); Fo, Lo = Fo[ui], Lo[ui]
    used = np.unique(Fo); remap = np.full(nO, -1, np.int64); remap[used] = np.arange(len(used))
    return Vo[used].astype(np.float32), UVo[used].astype(np.float32), remap[Fo].astype(np.int32), Lo
Vc_, UVc_, Fc_, Lc_ = cluster(0.0030); log("cluster 0.0030", len(Vc_), len(Fc_))
np.savez(WK + "tr1_cluster.npz", V=Vc_, UV=UVc_, F=Fc_, LAB=Lc_)
INFO["cluster"] = {"voxel_tr1": 0.003, "verts": int(len(Vc_)), "tris": int(len(Fc_)), "file": WK + "tr1_cluster.npz", "uv": "Blender convention (v up)"}
# ---------------- (2) registration
rng = np.random.default_rng(7)
def sample(V, Fm, lab, n):
    a = 0.5 * np.linalg.norm(np.cross(V[Fm[:, 1]] - V[Fm[:, 0]], V[Fm[:, 2]] - V[Fm[:, 0]]), axis=1); p = a / a.sum()
    fi = rng.choice(len(Fm), n, p=p); u = rng.random((n, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]
    P = V[Fm[fi, 0]] * (1 - u[:, :1] - u[:, 1:]) + V[Fm[fi, 1]] * u[:, :1] + V[Fm[fi, 2]] * u[:, 1:]
    return P.astype(np.float64), lab[fi]
grp = np.array([0, 1, 6, 3, 6, 5], np.uint8)          # TR1 label -> group (crown / cuff -> hat 6)
Ps, Ls = sample(co.astype(np.float64), F, grp[LAB], 60000)
MG = TC.load_mg1(); Pd_l, Ld_l = [], []
for pn, (V, Fm) in MG.items():
    n = {"O3_Body": 30000, "O3_Hat": 18000, "O3_HatStripe": 5000, "O3_Pom": 7000}[pn]; P, _ = sample(V, Fm, np.zeros(len(Fm), np.uint8), n)
    Pd_l.append(P); Ld_l.append(np.full(n, TC.MG1_LAB[pn], np.uint8))
Pd = np.concatenate(Pd_l); Ld = np.concatenate(Ld_l)
GR = (1, 6, 3, 5)
cen_s = np.array([Ps[Ls == g].mean(0) for g in GR]); cen_d = np.array([Pd[Ld == g].mean(0) for g in GR])
up_d = cen_d[1] - cen_d[0]; up_d /= np.linalg.norm(up_d)
proj_up = Pd @ up_d; H_mg1 = float(proj_up.max() - proj_up.min()); INFO["mg1_height_model_along_up"] = round(H_mg1, 4); INFO["mg1_up_model"] = up_d.round(4).tolist()
def umeyama(X, Y, w=None):
    w = np.ones(len(X)) if w is None else w; w = w / w.sum(); mx = w @ X; my = w @ Y; Xc = X - mx; Yc = Y - my
    S = (Yc * w[:, None]).T @ Xc; U, D, Vt = np.linalg.svd(S); E = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0: E[2, 2] = -1
    Rm = U @ E @ Vt; s = float(np.trace(np.diag(D) @ E) / (w @ (Xc ** 2).sum(1))); return s, Rm, my - s * Rm @ mx
def mat(s, Rm, t): M = np.eye(4); M[:3, :3] = s * Rm; M[:3, 3] = t; return M
trees_d = {g: cKDTree(Pd[Ld == g]) for g in GR}; tree_all = cKDTree(Pd)
def icp(M, Psrc, Lsrc, iters=40, part=True, trim=0.9):
    for it in range(iters):
        Q = Psrc @ M[:3, :3].T + M[:3, 3]; X, Y = [], []
        groups = GR if part else (None,)
        for g in groups:
            ms = (Lsrc == g) if part else np.ones(len(Q), bool); md = (Ld == g) if part else np.ones(len(Pd), bool)
            tr_d = trees_d[g] if part else tree_all
            dd, ii = tr_d.query(Q[ms], workers=2); keep = dd <= np.quantile(dd, trim)
            X.append(Psrc[ms][keep]); Y.append(Pd[md][ii[keep]])
            tr_s = cKDTree(Q[ms]); dd2, jj = tr_s.query(Pd[md], workers=2); keep2 = dd2 <= np.quantile(dd2, trim)
            X.append(Psrc[ms][jj[keep2]]); Y.append(Pd[md][keep2])
        s, Rm, t = umeyama(np.concatenate(X), np.concatenate(Y)); Mn = mat(s, Rm, t)
        if np.abs(Mn - M).max() < 1e-6: M = Mn; break
        M = Mn
    return M
def resid(M, Psrc, Lsrc, part=False):
    Q = Psrc @ M[:3, :3].T + M[:3, 3]
    if part:
        out = {}
        for g in GR:
            a = trees_d[g].query(Q[Lsrc == g], workers=2)[0]; b = cKDTree(Q[Lsrc == g]).query(Pd[Ld == g], workers=2)[0]; dd = np.r_[a, b]
            out[{1: "body", 6: "hat", 3: "stripe", 5: "pom"}[g]] = (100 * np.percentile(dd, [50, 90]) / H_mg1).round(2).tolist()
        return out
    a = tree_all.query(Q, workers=2)[0]; b = cKDTree(Q).query(Pd, workers=2)[0]; dd = np.r_[a, b]
    return (100 * np.percentile(dd, [50, 90]) / H_mg1).round(3).tolist()
def rot_axis(ax, ang):
    ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K
res = {}
for mir in (False, True):
    Pm = Ps * (np.array([-1.0, 1, 1]) if mir else 1.0); cs_ = cen_s * (np.array([-1.0, 1, 1]) if mir else 1.0)
    s0, R0, t0_ = umeyama(cs_, cen_d); M0 = mat(s0, R0, t0_)
    Mc = icp(M0, Pm, Ls, 40, part=True); rc = resid(Mc, Pm, Ls)
    # multi-start check: yaw around MG1's up axis through MG1's centroid, geometric (not part-aware) ICP
    best = (rc[0], Mc, "centroid start, part-aware")
    cpt = Pd.mean(0)
    for yaw in (range(30, 360, 30) if not mir else range(60, 360, 60)):
        Rz = rot_axis(up_d, np.radians(yaw)); Ms = np.eye(4); Ms[:3, :3] = Rz @ M0[:3, :3]; Ms[:3, 3] = Rz @ (M0[:3, 3] - cpt) + cpt
        Mg = icp(Ms, Pm, Ls, 25 if not mir else 15, part=False); rg = resid(Mg, Pm, Ls)
        if rg[0] < best[0] - 0.05: best = (rg[0], Mg, "yaw %d start, geometric" % yaw)
    Mb = icp(best[1], Pm, Ls, 40, part=True); rb = resid(Mb, Pm, Ls); rp = resid(Mb, Pm, Ls, part=True)
    res[mir] = {"M": Mb, "resid_all_p50_p90_pct": rb, "resid_part": rp, "start": best[2], "centroid_start_resid": rc}
    log("mirror" if mir else "normal", res[mir]["start"], rb, rp)
Mbest = res[False]["M"]; s = float(np.linalg.norm(Mbest[:3, 0])); Rb = Mbest[:3, :3] / s
ang = np.degrees(np.arccos(np.clip((np.trace(Rb) - 1) / 2, -1, 1)))
J = {"tr1_world_to_mg1_model": Mbest.round(8).tolist(), "scale": round(s, 6), "rotation_angle_deg": round(float(ang), 2),
     "residual_p50_p90": res[False]["resid_all_p50_p90_pct"], "residual_unit": "percent of MG1 height along its up axis (" + str(round(H_mg1, 4)) + " model units); symmetric nearest-surface distances, 60k TR1 + 60k MG1 samples",
     "residual_per_part_p50_p90_pct": res[False]["resid_part"], "start_used": res[False]["start"],
     "mirror_test": {"resid_all_p50_p90_pct": res[True]["resid_all_p50_p90_pct"], "resid_part": res[True]["resid_part"],
                     "verdict": "mirrored TR1 fits worse - TR1 is not a mirror image" if res[True]["resid_all_p50_p90_pct"][0] > res[False]["resid_all_p50_p90_pct"][0] else "MIRRORED fits better - check handedness"},
     "spaces": "TR1 world = Blender world after the glTF importer (glTF (x, y, z) -> (x, -z, y), object matrix identity; = tr1_mesh.npz co). "
               "MG1 model = g03 model space = MG1 npz matrix_world @ co + pivot_model (O3_PARTS.json). p_mg1_model = M @ [p_tr1_world, 1]. "
               "Then O3_PARTS fit_matrix_world_model_to_cam maps MG1 model -> locked compare camera space; Unity places it with the assembler's o3C2W.",
     "notes": "part-aware trimmed ICP (body / hat / stripe / pom matched within their own part, 10 % worst pairs trimmed), MG1 = O3_Body + O3_Hat + O3_HatStripe + pom core (no cards / tufts)",
     "his_refinement": None}
INFO.update({"register": J}); json.dump(J, open(OUT + "TR1_register.json", "w"), indent=1); json.dump(INFO, open(OUT + "C_register_info.json", "w"), indent=1)
log("DONE register", J["scale"], J["rotation_angle_deg"], J["residual_p50_p90"])
