# TR1 step B (numpy only): label every triangle of HIS Tripo mascot (tr1_mesh.npz from tr1_a_import.py, Blender world, Z up)
#   colour class from the base colour at the triangle's UV centroid -> voxel-neighbourhood majority (specks) -> regions
#   (pom = top ball found by a sphere fit + radial-normal test, stripe = pale band between crown and cuff found per angle around the hat
#   axis, crown above / cuff below) -> connectivity clean-up on the WELDED surface (small islands take their neighbours' label).
# Legend: 0 other, 1 body (pink body + arms + feet + tail), 2 crown, 3 stripe, 4 cuff, 5 pom  (hat = 2 | 4).
# Writes Captures/tripo_1205/inspect/tr1_labels.npz (LAB uint8 per triangle, CLS raw colour class, legend) + B_parts.json + B_labels_views.png.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_b_parts.py
import json, time, numpy as np
from PIL import Image
from scipy import sparse
from scipy.sparse.csgraph import connected_components
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
d = np.load(OUT + "tr1_mesh.npz"); co = d["co"]; F = d["tris"]; UV = d["uv_vert"]; nV, nF = len(co), len(F)
TEX = np.asarray(Image.open(OUT + "tex/basecolor.jpg").convert("RGB")); S = TEX.shape[0]
FC = (co[F[:, 0]] + co[F[:, 1]] + co[F[:, 2]]) / 3
AR = 0.5 * np.linalg.norm(np.cross(co[F[:, 1]] - co[F[:, 0]], co[F[:, 2]] - co[F[:, 0]]), axis=1).astype(np.float64)
uvc = (UV[F[:, 0]] + UV[F[:, 1]] + UV[F[:, 2]]) / 3
FCOL = TEX[np.clip(((1 - uvc[:, 1]) * S).astype(np.int32), 0, S - 1), np.clip((uvc[:, 0] * S).astype(np.int32), 0, S - 1)]; del uvc
def hsv(c):
    c = c.astype(np.float32) / 255; mx = c.max(-1); mn = c.min(-1); dd = mx - mn + 1e-6; s = dd / (mx + 1e-6); r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60; return h, s, mx
h, s, v = hsv(FCOL)
CLS = np.zeros(nF, np.uint8)                       # 0 other 1 pink 2 purple 3 pale (pale wins over the hue classes)
CLS[(s >= 0.25) & ((h >= 300) | (h < 25))] = 1; CLS[(s >= 0.2) & (h >= 235) & (h < 300)] = 2; CLS[(s < 0.32) & (v > 0.60)] = 3
INFO["raw_class_area_pct"] = {k: round(100 * float(AR[CLS == i].sum() / AR.sum()), 2) for i, k in enumerate(("other", "pink", "purple", "pale"))}
log("raw classes (area %)", INFO["raw_class_area_pct"])
H_ = float(co[:, 2].max() - co[:, 2].min())
# ---- voxel majority (area weighted, 3x3x3 neighbourhood of 0.9 % of the height)
VS = 0.009 * H_; q = np.floor(FC / VS).astype(np.int64); q -= q.min(0); dims = q.max(0) + 3; q += 1
key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]; uk, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); nvx = len(uk)
cnt = np.bincount(inv * 4 + CLS, weights=AR, minlength=nvx * 4).reshape(nvx, 4)
ux = uk // (dims[1] * dims[2]); uy = (uk // dims[2]) % dims[1]; uz = uk % dims[2]; nb = np.zeros_like(cnt)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            k2 = ((ux + dx) * dims[1] + (uy + dy)) * dims[2] + (uz + dz); j = np.clip(np.searchsorted(uk, k2), 0, nvx - 1); ok = uk[j] == k2
            nb[ok] += cnt[j[ok]]
fr = nb[inv] / np.maximum(nb[inv].sum(1, keepdims=True), 1e-12); del nb, q, key
CL = CLS.copy()
flip_body = (CL != 1) & (fr[:, 1] > 0.62); CL[flip_body] = 1
hatfr = fr[:, 2] + fr[:, 3]; flip_hat = (CLS == 1) & (hatfr > 0.72); CL[flip_hat] = np.where(fr[flip_hat, 2] >= fr[flip_hat, 3], 2, 3)
oth = CL == 0; CL[oth] = np.argmax(fr[oth][:, 1:], 1).astype(np.uint8) + 1
pale_to_body = (CLS == 3) & (CL == 1)
INFO["voxel_cleanup"] = {"voxel": round(VS, 5), "to_body_faces": int(flip_body.sum()), "pale_faces_to_body": int(pale_to_body.sum()),
                         "pale_area_to_body_pct_of_body": round(100 * float(AR[pale_to_body].sum() / AR[CL == 1].sum()), 3),
                         "to_hat_faces": int(flip_hat.sum()), "other_faces": int(oth.sum())}
log("voxel cleanup", INFO["voxel_cleanup"]); del fr
# ---- pom: top ball of the hat colours
up = np.array([0, 0, 1.0]); pid = np.where(CL == 2)[0]
top = pid[FC[pid, 2] >= np.percentile(FC[pid, 2], 93)]; c0 = FC[top].mean(0).astype(np.float64); r0 = float(np.percentile(np.linalg.norm(FC[top] - c0, axis=1), 85))
for _ in range(8):
    dd = np.linalg.norm(FC[pid] - c0, axis=1); near = pid[dd < 1.25 * r0]
    P = FC[near].astype(np.float64); A_ = np.c_[2 * P, np.ones(len(P))]; sol = np.linalg.lstsq(A_, (P ** 2).sum(1), rcond=None)[0]
    c0 = sol[:3]; r0 = float(np.sqrt(max(sol[3] + c0 @ c0, 1e-12)))
hatpur = np.where((CL == 2) | (CL == 3))[0]
VN = np.cross(co[F[hatpur, 1]] - co[F[hatpur, 0]], co[F[hatpur, 2]] - co[F[hatpur, 0]]); VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-12)
rel = FC[hatpur] - c0; dist = np.linalg.norm(rel, axis=1); radial = (VN * rel).sum(1) / np.maximum(dist, 1e-12)
REG = np.ones(nF, np.uint8); REG[hatpur] = 2
pomm = (dist < 1.22 * r0) & ((rel @ up) > -0.70 * r0) & ((radial > 0.35) | (dist < 0.85 * r0))
REG[hatpur[pomm]] = 5
INFO["pom_sphere_tr1"] = {"centre": c0.round(5).tolist(), "r": round(r0, 5), "faces": int(pomm.sum())}
log("pom", INFO["pom_sphere_tr1"])
# ---- stripe band between crown and cuff (axis = smallest PCA axis of the pale hat faces)
st = np.where((REG == 2) & (CL == 3))[0]; Ps = FC[st].astype(np.float64); cs = np.average(Ps, axis=0, weights=AR[st])
ev, evec = np.linalg.eigh(np.cov((Ps - cs).T, aweights=AR[st])); ax = evec[:, 0]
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
L_, Hb = lo[bi], hi[bi]; band = Hb - L_
reg_h = np.where(Hh < L_, 4, np.where(Hh > Hb, 2, 3)).astype(np.uint8)
inb = reg_h == 3; mid = np.abs(Hh - (L_ + Hb) / 2) < 0.2 * band
pur_edge = inb & (CL[hat] == 2) & ~mid; reg_h[pur_edge] = np.where(Hh[pur_edge] < (L_[pur_edge] + Hb[pur_edge]) / 2, 4, 2)
REG[hat] = reg_h
INFO["stripe_band"] = {"axis_tr1": ax.round(4).tolist(), "centre_tr1": cs.round(4).tolist(), "bins_with_pale": int(okb.sum()),
                       "band_height_tr1_p10_p50_p90": np.percentile(hi - lo, [10, 50, 90]).round(4).tolist()}
log("stripe band", INFO["stripe_band"])
# ---- connectivity clean-up on the WELDED surface: small islands of a label take the most common neighbouring label
_, W = np.unique(co, axis=0, return_inverse=True); W = W.ravel().astype(np.int32); nW = int(W.max()) + 1; FW = W[F]
INFO["weld"] = {"verts": nV, "welded_verts": nW, "uv_seam_duplicates": nV - nW}
np.savez(WK + "tr1_weld.npz", W=W)
vl = np.zeros((nW, 6), np.float64)
for c in range(3): np.add.at(vl, (FW[:, c], REG), AR / 3) if False else None
for c in range(3): vl += np.bincount(FW[:, c] * 6 + REG, weights=AR, minlength=nW * 6).reshape(nW, 6)
moved = {}; REG0 = REG.copy(); pieces = {}
for Lb in (5, 3, 2, 4, 1):
    fi = np.where(REG == Lb)[0]
    if not len(fi): continue
    e = np.r_[FW[fi][:, [0, 1]], FW[fi][:, [1, 2]]]
    G = sparse.coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(nW, nW)).tocsr(); nc, comp = connected_components(G, directed=False); del G, e
    fcomp = comp[FW[fi, 0]]; carea = np.bincount(fcomp, weights=AR[fi], minlength=nc)
    main = carea.max(); small = carea < max(0.02 * main, 1e-9)
    ca_ = np.sort(carea[carea > 0])[::-1]; pieces[int(Lb)] = {'n': int(len(ca_)), 'top5_pct_of_label': (100 * ca_[:5] / ca_.sum()).round(2).tolist()}
    sf = fi[small[fcomp]]
    if not len(sf): moved[int(Lb)] = 0; continue
    # neighbour label = argmax of the vertex label areas around the small island (excluding its own label)
    sc = fcomp[small[fcomp]]; cu, ci = np.unique(sc, return_inverse=True)
    acc = np.zeros((len(cu), 6))
    for c in range(3): np.add.at(acc, ci, vl[FW[sf, c]])
    acc[:, Lb] = -1; acc[:, 0] = -1; newl = np.argmax(acc, 1).astype(np.uint8)
    REG[sf] = newl[ci]; moved[int(Lb)] = int(len(sf))
INFO["component_cleanup_faces_moved"] = moved; INFO["pieces_before_cleanup"] = pieces
trans = np.bincount(REG0.astype(np.int64) * 6 + REG, minlength=36).reshape(6, 6); INFO["cleanup_transitions_from_row_to_col"] = trans.tolist()
log("component cleanup", moved, pieces, trans.tolist())
names = {0: "other", 1: "body", 2: "crown", 3: "stripe", 4: "cuff", 5: "pom"}
TARGET = {"body": [215, 98, 155], "crown": [134, 50, 183], "stripe": [225, 176, 219], "cuff": [113, 41, 164], "pom": [131, 59, 188]}
parts = {}
for k, nm in names.items():
    m = REG == k
    if not m.any(): continue
    P = FC[m]; parts[nm] = {"triangles": int(m.sum()), "area_pct": round(100 * float(AR[m].sum() / AR.sum()), 2),
                            "bbox_min_tr1": P.min(0).round(4).tolist(), "bbox_max_tr1": P.max(0).round(4).tolist(),
                            "size_tr1": (P.max(0) - P.min(0)).round(4).tolist(), "size_pct_of_height": (100 * (P.max(0) - P.min(0)) / H_).round(1).tolist(),
                            "median_albedo_srgb": np.median(FCOL[m], 0).round(0).tolist(), "his_on_screen_target_srgb": TARGET.get(nm),
                            "raw_class_mix_area": {cn: round(float(AR[m & (CLS == i)].sum() / AR[m].sum()), 4) for i, cn in enumerate(("other", "pink", "purple", "pale"))}}
INFO["parts"] = parts; INFO["height_tr1"] = H_
INFO["his_extra_targets_srgb"] = {"arm": [242, 109, 167], "tail": [247, 136, 185], "standalone_stripe": [246, 194, 229]}
INFO["legend"] = "0 other, 1 body (pink body + arms + feet + tail), 2 crown, 3 stripe, 4 cuff, 5 pom; hat = 2 | 4"
np.savez_compressed(OUT + "tr1_labels.npz", LAB=REG, CLS=CLS, legend=np.array(INFO["legend"]))
json.dump(INFO, open(OUT + "B_parts.json", "w"), indent=1)
log("parts", json.dumps({k: (v["triangles"], v["area_pct"], v["median_albedo_srgb"]) for k, v in parts.items()}))
# ---- quick labelled views in TR1 space (orthographic splat of face centres, nearest wins): back (+Y view), left, front, right
pal = np.array([[60, 60, 60], [240, 110, 160], [110, 40, 170], [235, 225, 240], [70, 20, 120], [180, 100, 240]], np.uint8)
views = []; Hp = 520
for ang in (90, 180, 270, 0):     # camera direction around Z (deg): 90 = camera on +Y looking toward -Y
    a = np.radians(ang); dvec = np.array([np.cos(a), np.sin(a), 0.0]); right = np.array([-np.sin(a), np.cos(a), 0.0])
    xs = FC @ right; ys = FC[:, 2]; depth = FC @ dvec
    k_ = (Hp - 20) / H_; xi = (Hp / 2 + k_ * xs).astype(int); yi = (Hp - 10 - k_ * (ys - co[:, 2].min())).astype(int)
    ok = (xi >= 0) & (xi < Hp) & (yi >= 0) & (yi < Hp); o = np.argsort(depth); o = o[ok[o]]
    im = np.full((Hp, Hp, 3), 255, np.uint8); im[yi[o], xi[o]] = pal[REG[o]]; views.append(im)
Image.fromarray(np.concatenate(views, 1)).save(OUT + "B_labels_views.png")
log("DONE parts")
