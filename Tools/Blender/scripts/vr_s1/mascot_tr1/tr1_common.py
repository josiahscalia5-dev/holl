# TR1 shared helpers (numpy only): MG1 parts in MG1 model space, the two camera mappings (HIS standalone + locked compare camera),
# ONE triangle rasterizer (z-buffer + part labels) and HIS masks. Spaces (same chain as Captures/meshy_1205/mg1p/dev/standalone_cam.py):
#   MG1 model (g03 model space, Blender Z up) = npz matrix_world @ co + pivot_model   --Fit (O3_PARTS fit_matrix_world_model_to_cam)-->
#   locked compare camera space Vc (camera at origin, looks down -Z, +Y up)  --Tinv (A_analysis.json)--> raw Meshy model space Vm
#   HIS standalone (orthographic, 1254 x 1254): x = uc + k Rsa[0].(Vm - c0), y = vc - k Rsa[1].(Vm - c0)
#   locked: x = 1536 (0.5 + fx X / -Z), y = 864 (cy - fy Y / -Z)
import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse.csgraph import connected_components
from scipy import sparse
R = "C:/Users/josia/thanksgiving/"
PJ = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/O3_PARTS.json"))
A = json.load(open(R + "Captures/meshy_1205/mg1/blender/A_analysis.json"))
CT = json.load(open(R + "Captures/meshy_1205/mg1/blender/C_texture.json"))
FIT = np.array(PJ["blender"]["fit_matrix_world_model_to_cam"], float); CAM = PJ["blender"]["camera"]
T = np.array(A["matrix_world_model_to_cam"], float); TINV = np.linalg.inv(T)
SF = CT["standalone_fit"]; RSA = np.array(SF["R_model_to_cam"], float); KSA = float(SF["k_px_per_model_unit"]); UC, VC = SF["centre_px"]
WSA, HSA = SF["image"]; C0 = np.array(SF["model_centre"], float)
W0, H0 = CAM["w"], CAM["h"]
# labels used everywhere: 0 none, 1 body, 2 crown, 3 stripe, 4 cuff, 5 pom, 6 hat (crown + cuff, MG1's O3_Hat)
def to_h(M, P): return P @ M[:3, :3].T + M[:3, 3]
def proj_locked(Pm):
    Vc = to_h(FIT, Pm); z = -Vc[:, 2]
    return np.stack([W0 * (0.5 + CAM["fx"] * Vc[:, 0] / z), H0 * (CAM["cy"] - CAM["fy"] * Vc[:, 1] / z)], 1), z
def proj_sa(Pm):
    Vm = to_h(TINV, to_h(FIT, Pm)) - C0
    return np.stack([UC + KSA * (Vm @ RSA[0]), VC - KSA * (Vm @ RSA[1])], 1), -(Vm @ RSA[2])
CAMS = {"standalone": (proj_sa, WSA, HSA), "locked": (proj_locked, W0, H0)}
def load_mg1():
    out = {}
    for p in PJ["parts"]:
        pn = p["name"]
        if pn == "O3_BodyFur": continue
        d = np.load(R + "Captures/meshy_1205/mg1p/mesh/%s.npz" % pn); M = d["matrix_world"].astype(float)
        V = d["co"].astype(float) @ M[:3, :3].T + M[:3, 3] + np.array(p["pivot_model"], float); F = d["tris"].astype(np.int64)
        if pn == "O3_Pom":   # core only = the largest connected piece (the 4,200 tuft cards are tiny separate pieces)
            e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]; G = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V), len(V)))
            nc, comp = connected_components(G, directed=False); fc = comp[F[:, 0]]; big = np.argmax(np.bincount(fc)); F = F[fc == big]
        out[pn] = (V, F)
    return out
MG1_LAB = {"O3_Body": 1, "O3_Hat": 6, "O3_HatStripe": 3, "O3_Pom": 5}
def raster(q, z, F, W, H, lab=None, want_depth=False):
    """q (nV,2) px (x right, y down), z depth (bigger = farther), F (nT,3); pixel centres; no culling. Returns cover mask and the
    nearest triangle's label per pixel (0 = none)."""
    F = np.asarray(F, np.int64); lab = np.ones(len(F), np.uint8) if lab is None else np.asarray(lab, np.uint8)
    tq = q[F]; xmn = np.floor(tq[..., 0].min(1) - 0.5).astype(np.int64) + 1; xmx = np.floor(tq[..., 0].max(1) - 0.5).astype(np.int64)
    ymn = np.floor(tq[..., 1].min(1) - 0.5).astype(np.int64) + 1; ymx = np.floor(tq[..., 1].max(1) - 0.5).astype(np.int64)
    xmn = np.maximum(xmn, 0); ymn = np.maximum(ymn, 0); xmx = np.minimum(xmx, W - 1); ymx = np.minimum(ymx, H - 1)
    sz = np.maximum(xmx - xmn, ymx - ymn) + 1; valid = (xmx >= xmn) & (ymx >= ymn)
    PIX, DEP, LAB = [], [], []
    for s in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 64, 128, 256, 512, 2048):
        sel = np.where(valid & (sz <= s) & (sz > {1: 0, 2: 1, 3: 2, 4: 3, 6: 4, 8: 6, 12: 8, 16: 12, 24: 16, 32: 24, 64: 32, 128: 64, 256: 128, 512: 256, 2048: 512}[s]))[0]
        if not len(sel): continue
        oy, ox = np.mgrid[0:s, 0:s]; ox = ox.ravel(); oy = oy.ravel()
        step = max(1, 4000000 // (s * s))
        for c0 in range(0, len(sel), step):
            ii = sel[c0:c0 + step]; a = tq[ii, 0]; b = tq[ii, 1]; c = tq[ii, 2]
            px = xmn[ii, None] + ox[None]; py = ymn[ii, None] + oy[None]; inb = (px <= xmx[ii, None]) & (py <= ymx[ii, None])
            fx = px + 0.5; fy = py + 0.5
            w0 = (b[:, 0, None] - fx) * (c[:, 1, None] - fy) - (b[:, 1, None] - fy) * (c[:, 0, None] - fx)
            w1 = (c[:, 0, None] - fx) * (a[:, 1, None] - fy) - (c[:, 1, None] - fy) * (a[:, 0, None] - fx)
            w2 = (a[:, 0, None] - fx) * (b[:, 1, None] - fy) - (a[:, 1, None] - fy) * (b[:, 0, None] - fx)
            ar = w0 + w1 + w2; ins = inb & (((w0 >= 0) & (w1 >= 0) & (w2 >= 0)) | ((w0 <= 0) & (w1 <= 0) & (w2 <= 0))) & (np.abs(ar) > 1e-12)
            if not ins.any(): continue
            r_, k_ = np.nonzero(ins); ars = ar[r_, k_]
            zz = (w0[r_, k_] * z[F[ii[r_], 0]] + w1[r_, k_] * z[F[ii[r_], 1]] + w2[r_, k_] * z[F[ii[r_], 2]]) / ars
            PIX.append(py[r_, k_] * W + px[r_, k_]); DEP.append(zz.astype(np.float32)); LAB.append(lab[ii[r_]])
    lbl = np.zeros(H * W, np.uint8); dimg = np.full(H * W, np.inf, np.float32)
    if PIX:
        pix = np.concatenate(PIX); dep = np.concatenate(DEP); lb = np.concatenate(LAB)
        o = np.lexsort((dep, pix)); pix, lb, dep = pix[o], lb[o], dep[o]; first = np.r_[True, pix[1:] != pix[:-1]]; lbl[pix[first]] = lb[first]; dimg[pix[first]] = dep[first]
    lbl = lbl.reshape(H, W)
    if want_depth: return lbl > 0, lbl, dimg.reshape(H, W)
    return lbl > 0, lbl
def his_sa():
    """HIS standalone: silhouette (standalone_cam.py rule) + colour parts 1 body / 3 stripe / 6 hat / 5 pom (pom = circle fit on the top arc)."""
    SA = np.asarray(Image.open(R + "Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png").convert("RGB")).astype(np.float32) / 255
    mx = SA.max(-1); mn = SA.min(-1); s_ = (mx - mn + 1e-6) / (mx + 1e-6)
    r, g, b = SA[..., 0], SA[..., 1], SA[..., 2]; d_ = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d_) % 6, np.where(mx == g, (b - r) / d_ + 2, (r - g) / d_ + 4)) * 60
    M = (s_ > 0.12) | (mx < 0.75); M = ndi.binary_opening(M, iterations=2); M = ndi.binary_fill_holes(M)
    lb, n = ndi.label(M); M = lb == (np.argmax(np.bincount(lb.ravel())[1:]) + 1)
    purple = M & (h >= 245) & (h < 300) & (s_ >= 0.25); pale = M & (s_ < 0.30) & (mx > 0.70)
    purple = ndi.binary_opening(purple, iterations=2); pale = ndi.binary_opening(pale, iterations=2)
    # stripe = every non-purple mascot pixel with purple close above AND below in its column (the pale knit band between crown and cuff;
    # pink in its grooves included, pale fuzzy fur fringe elsewhere stays body)
    Hh, Ww = M.shape; rows = np.arange(Hh)[:, None].astype(float)
    last_above = np.maximum.accumulate(np.where(purple, rows, -1e9), axis=0)
    next_below = np.minimum.accumulate(np.where(purple, rows, 1e9)[::-1], axis=0)[::-1]
    da = rows - last_above; db = next_below - rows
    band = M & ~purple & (da < 140) & (db < 140) & (da + db < 200)
    P = np.zeros(M.shape, np.uint8); P[M] = 1; P[purple] = 6; P[band] = 3
    # pom circle: arc fit on the outer silhouette from the top point over the upper-left side (the pom is the top-left ball), refined
    ys, xs = np.nonzero(purple); ytop = ys.min(); xtop = float(np.median(xs[ys == ytop])); Hp = ys.max() - ytop
    edge = M & ~ndi.binary_erosion(M); ey, ex = np.nonzero(edge); ey = ey.astype(float); ex = ex.astype(float)
    sel = (ex <= xtop) & (ey <= ytop + 0.20 * Hp)
    def fit(sel_):
        Am = np.c_[2 * ex[sel_], 2 * ey[sel_], np.ones(int(sel_.sum()))]; sol = np.linalg.lstsq(Am, ex[sel_] ** 2 + ey[sel_] ** 2, rcond=None)[0]
        return sol[0], sol[1], float(np.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2))
    cx, cy, rr = fit(sel)
    for _ in range(3):
        dd = np.hypot(ex - cx, ey - cy); sel = (np.abs(dd - rr) < 0.06 * rr) & (ey < cy + 0.45 * rr) & (ex < cx + 0.5 * rr); cx, cy, rr = fit(sel)
    yy, xx = np.mgrid[0:M.shape[0], 0:M.shape[1]]; inside = (xx - cx) ** 2 + (yy - cy) ** 2 < (1.0 * rr) ** 2
    P[inside & (P == 6)] = 5
    return M, P, {"pom_circle": [round(float(cx), 1), round(float(cy), 1), round(rr, 1)]}
def his_locked():
    """HIS opening mascot: his_parts.png 1 pom 2 crown 3 stripe 4 cuff 5 body 6 arm 7 tail 8 foot 9 occluder -> 1 body / 3 stripe / 6 hat / 5 pom,
    plus the don't-care mask (occluder) and the fine part map."""
    HP = np.asarray(Image.open(R + "Captures/meshy_1204/mu2/measure/his_parts.png"))
    P = np.zeros(HP.shape, np.uint8); P[HP == 1] = 5; P[(HP == 2) | (HP == 4)] = 6; P[HP == 3] = 3; P[(HP >= 5) & (HP <= 8)] = 1
    return (HP >= 1) & (HP <= 8), P, HP == 9, HP
def iou(a, b, care=None):
    if care is not None: a = a & care; b = b & care
    return float((a & b).sum() / max((a | b).sum(), 1))
def part_ious(Lm, Ph, care=None):
    """Lm model label image (1 body 2 crown 3 stripe 4 cuff 5 pom 6 hat), Ph his part image (1 body 3 stripe 6 hat 5 pom)."""
    hatm = (Lm == 2) | (Lm == 4) | (Lm == 6) | (Lm == 3); hath = (Ph == 6) | (Ph == 3)
    return {"all": round(iou(Lm > 0, Ph > 0, care), 4), "hat_incl_stripe": round(iou(hatm, hath, care), 4), "stripe": round(iou(Lm == 3, Ph == 3, care), 4),
            "pom": round(iou(Lm == 5, Ph == 5, care), 4), "body": round(iou(Lm == 1, Ph == 1, care), 4)}
