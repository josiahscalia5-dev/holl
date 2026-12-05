# TR1 step D (numpy only): the identity test in numbers. ONE projection + ONE rasteriser (tr1_common.py) for both models and both cameras:
#   (a) TR1 registered (TR1_register.json) and (b) MG1 (O3_Body + O3_Hat + O3_HatStripe + pom core, the baseline geometry)
#   at HIS standalone camera (vs the non-white pixels of his standalone picture) and at the LOCKED compare camera (vs his_parts.png).
# IoU whole + per part (hat incl. stripe / stripe / pom / body), arm / foot coverage, tail depth bump; difference pictures (red = his only,
# green = model only, grey = both); labelled renders. Then a small similarity refinement (rotation / scale / shift only) of TR1 toward HIS
# silhouettes; kept only when the mean IoU rises clearly (>= +0.01). Writes D_silhouette.json, D_diff_*.png, D_labels_*.png.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_d_silhouette.py
import sys, json, time, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_tr1"); import tr1_common as TC
R = TC.R; OUT = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
REG = json.load(open(OUT + "TR1_register.json")); M_icp = np.array(REG["tr1_world_to_mg1_model"], float)
d = np.load(OUT + "tr1_mesh.npz"); coF = d["co"].astype(np.float64); FF = d["tris"]; LF = np.load(OUT + "tr1_labels.npz")["LAB"]; del d
c = np.load(WK + "tr1_cluster.npz"); coC = c["V"].astype(np.float64); FCc = c["F"]; LCc = c["LAB"]
MG = TC.load_mg1(); mg_V = []; mg_F = []; mg_L = []; off = 0
for pn, (V, Fm) in MG.items(): mg_V.append(V); mg_F.append(Fm + off); mg_L.append(np.full(len(Fm), TC.MG1_LAB[pn], np.uint8)); off += len(V)
mgV = np.concatenate(mg_V); mgF = np.concatenate(mg_F); mgL = np.concatenate(mg_L)
Msa, Psa, sa_info = TC.his_sa(); Mlk, Plk, OCC, HP = TC.his_locked(); CARE = ~OCC
INFO["his_standalone_pom_circle_px"] = sa_info["pom_circle"]
HIS = {"standalone": (Msa, Psa, None), "locked": (Mlk, Plk, CARE)}
def render(V, Fm, L, cam, f=1.0, depth=False):
    pj, W, H = TC.CAMS[cam]; q, z = pj(V); W2, H2 = int(round(W * f)), int(round(H * f))
    m, lb = TC.raster(q * f, z, Fm, W2, H2, L)
    return m, lb
def evaluate(V, Fm, L, tag):
    out = {}
    for cam in ("standalone", "locked"):
        m, lb = render(V, Fm, L, cam); Mh, Ph, care = HIS[cam]
        r = TC.part_ious(lb, Ph, care)
        if cam == "locked":
            rw = TC.part_ious(lb, Ph, care & (np.arange(TC.H0)[:, None] <= 745)); r["all_above_waterline"] = rw["all"]
            for nm, k in (("arm", 6), ("foot", 8), ("tail", 7)):
                hm = HP == k; r[nm + "_covered_by_model_pct"] = round(100 * float((hm & (lb == 1)).sum() / max(hm.sum(), 1)), 1)
            near_arm = ndi.binary_dilation(HP == 6, iterations=30) & ~Mh; r["arm_spill_px_outside_his_outline_near_arm"] = int((near_arm & m).sum())
        out[cam] = r; out[cam + "_area_px"] = int(m.sum()); out[cam + "_his_area_px"] = int((Mh if care is None else Mh & care).sum())
        np.save(WK + "lab_%s_%s.npy" % (tag, cam), lb)
    out["mean_iou_all"] = round((out["standalone"]["all"] + out["locked"]["all"]) / 2, 4)
    return out
def xform(M, V): return V @ M[:3, :3].T + M[:3, 3]
# ---------------- baseline + TR1 (ICP registration), full resolution TR1
INFO["MG1"] = evaluate(mgV, mgF, mgL, "mg1"); log("MG1", json.dumps(INFO["MG1"]))
INFO["TR1_icp"] = evaluate(xform(M_icp, coF), FF, LF, "tr1icp"); log("TR1 icp", json.dumps(INFO["TR1_icp"]))
# ---------------- small similarity refinement toward HIS silhouettes (cluster mesh, half resolution), about TR1's centroid in MG1 model space
f = 0.5
hs = {cam: ndi.zoom(HIS[cam][0].astype(np.float32), f, order=1) > 0.5 for cam in HIS}
care_h = ndi.zoom(CARE.astype(np.float32), f, order=1) > 0.5
Vc0 = xform(M_icp, coC); cen = Vc0.mean(0)
def rotm(rx, ry, rz):
    a, b, g = np.radians([rx, ry, rz]); Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]]); return Rz @ Ry @ Rx
def dM(p):
    Rm = rotm(*p[:3]) * np.exp(p[3]); M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = cen + p[4:7] - Rm @ cen; return M
def score(p):
    V = xform(dM(p), Vc0); s = []
    for cam in ("standalone", "locked"):
        m, _ = render(V, FCc, None, cam, f); s.append(TC.iou(m, hs[cam], care_h if cam == "locked" else None))
    return (s[0] + s[1]) / 2, s
p = np.zeros(7); cur, cs = score(p); start = cur; steps = np.array([2.0, 2.0, 2.0, 0.02, 0.02, 0.02, 0.02]); nev = 1
for rnd in range(4):
    for j in range(7):
        for sg in (1, -1):
            q = p.copy(); q[j] += sg * steps[j]; v, vs = score(q); nev += 1
            if v > cur + 1e-4: p, cur, cs = q, v, vs; break
    steps *= 0.5
log("refine (half res, cluster) start %.4f -> %.4f" % (start, cur), p.round(3).tolist(), "evals", nev)
M_ref = dM(p) @ M_icp
INFO["TR1_refined"] = evaluate(xform(M_ref, coF), FF, LF, "tr1ref"); log("TR1 refined", json.dumps(INFO["TR1_refined"]))
gain = INFO["TR1_refined"]["mean_iou_all"] - INFO["TR1_icp"]["mean_iou_all"]
keep = gain >= 0.01
INFO["refinement"] = {"params_rx_ry_rz_deg_logscale_shift_model": p.round(4).tolist(), "mean_iou_icp": INFO["TR1_icp"]["mean_iou_all"],
                      "mean_iou_refined": INFO["TR1_refined"]["mean_iou_all"], "gain": round(gain, 4), "kept": bool(keep), "rule": "kept only if the full-res mean IoU rises >= 0.01"}
REG["his_refinement"] = {"tr1_world_to_mg1_model_refined": M_ref.round(8).tolist(), "scale_refined": round(float(np.linalg.norm(M_ref[:3, 0])), 6), **INFO["refinement"]}
if keep:
    REG["tr1_world_to_mg1_model_icp_only"] = REG["tr1_world_to_mg1_model"]; REG["tr1_world_to_mg1_model"] = M_ref.round(8).tolist(); REG["scale"] = round(float(np.linalg.norm(M_ref[:3, 0])), 6)
    REG["notes"] += "; tr1_world_to_mg1_model = ICP result followed by the similarity refinement toward HIS silhouettes (kept, see his_refinement)"
json.dump(REG, open(OUT + "TR1_register.json", "w"), indent=1)
best = "tr1ref" if keep else "tr1icp"; INFO["TR1_final_tag"] = best
# ---------------- pictures: difference (red his only, green model only, grey both) + labelled renders
def diff_img(Mh, m, care=None):
    im = np.full(Mh.shape + (3,), 255, np.uint8); both = Mh & m; im[both] = (150, 150, 150); im[Mh & ~m] = (230, 30, 30); im[m & ~Mh] = (30, 180, 30)
    if care is not None: im[~care] = (255, 230, 120)
    return im
pal = np.array([[255, 255, 255], [240, 110, 160], [120, 50, 185], [235, 225, 240], [80, 25, 130], [175, 95, 235], [110, 40, 170]], np.uint8)
for cam, box in (("standalone", (0, 0, TC.WSA, TC.HSA)), ("locked", (300, 170, 880, 790))):
    Mh, Ph, care = HIS[cam]; tiles = []; tl = []
    for tag, nm in (("mg1", "MG1 (baseline)"), (best, "TR1 (his Tripo)")):
        lb = np.load(WK + "lab_%s_%s.npy" % (tag, cam)); tiles.append(diff_img(Mh, lb > 0, care)[box[1]:box[3], box[0]:box[2]]); tl.append(nm)
    sheet = Image.fromarray(np.concatenate(tiles, 1)); dr = ImageDraw.Draw(sheet)
    for i, nm in enumerate(tl):
        r_ = INFO["MG1" if i == 0 else ("TR1_refined" if keep else "TR1_icp")][cam]
        dr.text((10 + i * (box[2] - box[0]), 8), "%s at %s camera - IoU %.3f (red = his only, green = model only)" % (nm, "HIS standalone" if cam == "standalone" else "locked opening", r_["all"]), fill=(0, 0, 0))
    sheet.save(OUT + "D_diff_%s.png" % cam)
    lbT = np.load(WK + "lab_%s_%s.npy" % (best, cam)); lbM = np.load(WK + "lab_mg1_%s.npy" % cam)
    Image.fromarray(np.concatenate([pal[Ph][box[1]:box[3], box[0]:box[2]], pal[lbM][box[1]:box[3], box[0]:box[2]], pal[lbT][box[1]:box[3], box[0]:box[2]]], 1)).save(OUT + "D_labels_%s.png" % cam)
# ---------------- tail depth bump at the locked camera (his tail circle 541,674 r 31): is the model surface closer inside than around?
pj, W, H = TC.CAMS["locked"]
def depth_img(V, Fm):
    q, z = pj(V); m, lb = TC.raster(q, z, Fm, W, H, np.arange(len(Fm)) % 250 + 1)  # labels only to mark coverage
    return q, z
tc = (541, 674, 31); yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - tc[0], yy - tc[1]); inner = rr < tc[2] * 0.6; ring = (rr > tc[2] * 1.3) & (rr < tc[2] * 2.0)
def zbuf(V, Fm):
    q, z = pj(V); tq = q[Fm]; cx = tq[..., 0].mean(1); cy_ = tq[..., 1].mean(1); zz = z[Fm].mean(1)
    sel = (np.abs(cx - tc[0]) < tc[2] * 2.2) & (np.abs(cy_ - tc[1]) < tc[2] * 2.2); xi = cx[sel].astype(int); yi = cy_[sel].astype(int); zs = zz[sel]
    Z = np.full((H, W), np.inf); np.minimum.at(Z, (yi, xi), zs); return Z
for tag, V, Fm in (("MG1", mgV, mgF), ("TR1", xform(M_ref if keep else M_icp, coF), FF)):
    Z = zbuf(V, Fm); zi = Z[inner & np.isfinite(Z)]; zr = Z[ring & np.isfinite(Z)]
    INFO.setdefault("tail_bump_locked", {})[tag] = {"inner_median_depth": round(float(np.median(zi)), 4) if len(zi) else None, "ring_median_depth": round(float(np.median(zr)), 4) if len(zr) else None,
                                                     "bump_model_units_cam": round(float(np.median(zr) - np.median(zi)), 4) if len(zi) and len(zr) else None}
log("tail bump", INFO["tail_bump_locked"])
json.dump(INFO, open(OUT + "D_silhouette.json", "w"), indent=1)
log("DONE silhouette")
