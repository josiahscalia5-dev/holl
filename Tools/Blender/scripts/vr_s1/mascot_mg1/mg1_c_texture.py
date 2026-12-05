# MG1 step C (numpy only): (1) pom / crown split by colour + geometry (the step-A sphere cut ate the crown top), (2) HIS standalone view
# (orthographic silhouette fit to his standalone picture), (3) CLEAN the base colour in atlas space and write region-filled atlases:
#   - UV triangles rasterised with their region label (4096) -> body / hat / pom coverage
#   - body texels: white / lavender / purple / dark specks + light hair streaks pulled back to the local pink (masked low-pass), fine
#     tone variation kept at reduced contrast; hat texels: pale or pink specks in crown / cuff -> local purple, purple specks in the
#     stripe -> local stripe colour, stripe tinted toward HIS white-lavender (knit lightness kept)
#   - every non-body texel of the BODY atlas = nearest body texel (gutters + neighbour islands), same for the HAT atlas and the hat
#     normal map -> a bake can never pull a neighbour colour.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_c_texture.py
import sys, json, struct, time, numpy as np
from PIL import Image
from scipy import ndimage as ndi
R = "C:/Users/josia/thanksgiving/"
SRC = R + "Captures/meshy_1205/src/Meshy_AI_Bubble_Wash_Mascot_Fixed_Stripe_20261205_texture.glb"
OUT = R + "Captures/meshy_1205/mg1/blender/"; WK = R + "Tools/Blender/work/mascot_mg1/"; TX = R + "Captures/meshy_1205/src/tex/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
A = json.load(open(OUT + "A_analysis.json"))
b = open(SRC, "rb").read(); n0 = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + n0]); o = 20 + n0
n1 = struct.unpack("<I", b[o:o + 4])[0]; BIN = memoryview(b)[o + 8:o + 8 + n1]
def acc(i):
    a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; st = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; dt = {5126: np.float32, 5125: np.uint32}[a["componentType"]]
    x = np.frombuffer(BIN, dt, a["count"] * nc, st); return x.reshape(a["count"], nc) if nc > 1 else x
pr = js["meshes"][0]["primitives"][0]
P = acc(pr["attributes"]["POSITION"]); Vm = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32)
UV = np.array(acc(pr["attributes"]["TEXCOORD_0"]), np.float32); F = np.array(acc(pr["indices"]), np.int32).reshape(-1, 3)
del P, BIN, b
nF = len(F); LB = np.load(WK + "mg1_labels.npz"); REG = LB["REG"].copy()
TEX = np.asarray(Image.open(TX + "basecolor.jpg").convert("RGB")); S = TEX.shape[0]
def hsv(c):
    c = c.astype(np.float32) / 255; mx = c.max(-1); mn = c.min(-1); d = mx - mn + 1e-6; s = d / (mx + 1e-6); r, g, bl = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - bl) / d) % 6, np.where(mx == g, (bl - r) / d + 2, (r - g) / d + 4)) * 60; return h, s, mx
# ---------------- (1) pom / crown split: neighbourhood-mean colour (pom = lighter magenta-violet) inside a generous sphere
FC = np.empty((nF, 3), np.float32); FCOL = np.empty((nF, 3), np.float32)
for s0 in range(0, nF, 1000000):
    f = F[s0:s0 + 1000000]; FC[s0:s0 + len(f)] = (Vm[f[:, 0]] + Vm[f[:, 1]] + Vm[f[:, 2]]) / 3
    uv = (UV[f[:, 0]] + UV[f[:, 1]] + UV[f[:, 2]]) / 3; x = np.clip((uv[:, 0] * S).astype(int), 0, S - 1); y = np.clip((uv[:, 1] * S).astype(int), 0, S - 1)
    FCOL[s0:s0 + len(f)] = TEX[y, x]
c0 = np.array(A["pom_centre_model"]); r0 = A["pom_r_model"]
cand = np.where(((REG == 2) | (REG == 5)) & (np.linalg.norm(FC - c0, axis=1) < 1.3 * r0))[0]
VS = 0.02; q = np.floor(FC[cand] / VS).astype(np.int64); q -= q.min(0); dims = q.max(0) + 3; q += 1
key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]; uk, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); nv = len(uk)
sumc = np.stack([np.bincount(inv, FCOL[cand, k], minlength=nv) for k in range(3)], 1); cnt = np.bincount(inv, minlength=nv).astype(np.float64)
ux = uk // (dims[1] * dims[2]); uy = (uk // dims[2]) % dims[1]; uz = uk % dims[2]; ns = np.zeros_like(sumc); nc_ = np.zeros_like(cnt)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            k2 = ((ux + dx) * dims[1] + (uy + dy)) * dims[2] + (uz + dz); j = np.clip(np.searchsorted(uk, k2), 0, nv - 1); ok = uk[j] == k2
            ns[ok] += sumc[j[ok]]; nc_[ok] += cnt[j[ok]]
mc = ns / nc_[:, None]; feat = (mc[:, 0] + mc[:, 1]) / 2          # pom (158,55,219) vs crown (128,21,182): R+G separates best
fv = feat[inv]; hist, edges = np.histogram(fv, 128); ctr = (edges[:-1] + edges[1:]) / 2
w0 = np.cumsum(hist); w1 = w0[-1] - w0; m0 = np.cumsum(hist * ctr) / np.maximum(w0, 1); m1 = (np.sum(hist * ctr) - np.cumsum(hist * ctr)) / np.maximum(w1, 1)
thr = float(ctr[np.argmax(w0 * w1 * (m0 - m1) ** 2)])
pom_new = cand[fv > thr]
# keep the pom as one blob: voxels connected to the pom centre voxel
newREG = REG.copy(); newREG[cand] = 2; newREG[pom_new] = 5
# drop far-away light specks (anything beyond 1.15 r0 or below the stripe top) back to crown
dd = np.linalg.norm(FC[pom_new] - c0, axis=1); stray = pom_new[dd > 1.15 * r0]; newREG[stray] = 2
INFO["pom_split"] = {"thr_RG": round(thr, 1), "faces_before": int((REG == 5).sum()), "faces_after": int((newREG == 5).sum()), "stray_to_crown": int(len(stray))}
REG = newREG
pf = np.where(REG == 5)[0]; Pp = FC[pf].astype(np.float64)
Am = np.c_[2 * Pp, np.ones(len(Pp))]; bb_ = (Pp ** 2).sum(1); sol = np.linalg.lstsq(Am, bb_, rcond=None)[0]; cP = sol[:3]; rP = float(np.sqrt(sol[3] + cP @ cP))
dP = np.linalg.norm(Pp - cP, axis=1)
INFO["pom_sphere_model"] = {"centre": cP.round(5).tolist(), "r_fit": round(rP, 5), "r_p50": round(float(np.percentile(dP, 50)), 5), "r_p95": round(float(np.percentile(dP, 95)), 5), "r_p05": round(float(np.percentile(dP, 5)), 5)}
log("pom split", INFO["pom_split"], INFO["pom_sphere_model"])
np.savez_compressed(WK + "mg1_labels.npz", REG=REG, FCLS=LB["FCLS"], CL=LB["CL"])
# cluster labels: nearest full-res face centre (voxel lookup is enough: same rule applied through the face centres)
d = np.load(WK + "mg1_cluster.npz"); Vc_, Fc_ = d["V"], d["F"]; cc = (Vc_[Fc_[:, 0]] + Vc_[Fc_[:, 1]] + Vc_[Fc_[:, 2]]) / 3
from scipy.spatial import cKDTree
tree = cKDTree(FC[::3]); _, ii = tree.query(cc, k=1, workers=2); creg = REG[::3][ii]; del tree
np.savez(WK + "mg1_cluster.npz", V=Vc_, UV=d["UV"], F=Fc_, REG=creg.astype(np.uint8), CL=d["CL"])
INFO["cluster_regions"] = {k: int((creg == i).sum()) for i, k in ((1, "body"), (2, "crown"), (3, "stripe"), (4, "cuff"), (5, "pom"))}
log("cluster regions", INFO["cluster_regions"]); del FC, FCOL, cc
# ---------------- (2) HIS standalone view: orthographic silhouette fit to his standalone picture
SA = np.asarray(Image.open(R + "Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png").convert("RGB")); Hs, Ws = SA.shape[:2]
h_, s_, v_ = hsv(SA); Msa = (s_ > 0.12) | (v_ < 0.75); Msa = ndi.binary_opening(Msa, iterations=2); Msa = ndi.binary_fill_holes(Msa)
lb, n = ndi.label(Msa); Msa = lb == (np.argmax(np.bincount(lb.ravel())[1:]) + 1)
st_mask = Msa & (s_ > 0.06) & (s_ < 0.32) & (v_ > 0.8); ys_, xs_ = np.nonzero(st_mask)
his_stripe = np.median(SA[st_mask], 0) if st_mask.sum() > 500 else np.array([238, 200, 228.])
INFO["his_standalone_stripe_srgb"] = his_stripe.round(1).tolist()
f2 = 2; Mh = Msa[::f2, ::f2]; H2, W2 = Mh.shape
LBc = np.zeros(len(Vm), np.uint8); LBc[F[:, 0]] = REG; LBc[F[:, 1]] = REG; LBc[F[:, 2]] = REG
rng = np.random.default_rng(3); sub = rng.choice(len(Vm), 160000, replace=False); cen0 = np.array(A["model_centre_bbox_model"]); Vs = Vm[sub].astype(np.float64) - cen0
def rot(yaw, pitch, roll):
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)); cr, sr = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    M0 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ M0
def rend(yaw, pitch, roll, k, u, v):
    Pc = Vs @ rot(yaw, pitch, roll).T; xi = ((u + k * Pc[:, 0]) / f2).astype(int); yi = ((v - k * Pc[:, 1]) / f2).astype(int)
    ok = (xi >= 0) & (xi < W2) & (yi >= 0) & (yi < H2); M = np.zeros((H2, W2), bool); M[yi[ok], xi[ok]] = True
    M = ndi.binary_closing(M, iterations=2); return ndi.binary_fill_holes(M)
def iou(M): return (M & Mh).sum() / max((M | Mh).sum(), 1)
ys, xs = np.nonzero(Msa); th_ = ys.max() - ys.min(); tc = np.array([(xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2])
def fitk(yaw, pitch, roll):
    k, u, v = 400.0, tc[0], tc[1]
    for _ in range(3):
        M = rend(yaw, pitch, roll, k, u, v); yy, xx = np.nonzero(M)
        if not len(yy): return k, u, v
        k *= th_ / ((yy.max() - yy.min()) * f2); u += tc[0] - (xx.max() + xx.min()) * f2 / 2; v += tc[1] - (yy.max() + yy.min()) * f2 / 2
    return k, u, v
resl = []
reg_yaw = A["pose"]["yaw"]
for yaw in range(int(reg_yaw) - 60, int(reg_yaw) + 61, 10):
    for pitch in (-25, -12, 0, 12):
        k, u, v = fitk(yaw, pitch, 0); resl.append((iou(rend(yaw, pitch, 0, k, u, v)), yaw, pitch, 0, k, u, v))
resl.sort(reverse=True); best = list(resl[0][1:]); stp = [5, 4, 3, 0.03, 6, 6]
for it in range(4):
    for j in range(6):
        cands = []
        for dl in (-1, 1):
            bb2 = best[:]
            if j == 3: bb2[3] = best[3] * (1 + dl * stp[3])
            else: bb2[j] = best[j] + dl * stp[j]
            cands.append((iou(rend(*bb2)), bb2))
        cur = iou(rend(*best)); cb = max(cands, key=lambda t: t[0])
        if cb[0] > cur: best = cb[1]
    stp = [x * 0.6 for x in stp]
Rsa = rot(*best[:3])
INFO["standalone_fit"] = {"yaw_pitch_roll": [round(float(x), 3) for x in best[:3]], "k_px_per_model_unit": round(float(best[3]), 3), "centre_px": [round(float(best[4]), 2), round(float(best[5]), 2)],
                          "iou": round(float(iou(rend(*best))), 4), "image": [Ws, Hs], "R_model_to_cam": Rsa.round(6).tolist(), "model_centre": cen0.tolist()}
log("standalone fit", INFO["standalone_fit"]["yaw_pitch_roll"], INFO["standalone_fit"]["iou"])
Image.fromarray((np.stack([Mh, rend(*best), np.zeros_like(Mh)], 2) * 255).astype(np.uint8)).save(OUT + "C_standalone_fit_R_his_G_raw.png")
del Vs
# ---------------- (3) UV raster with region labels
LBL = np.zeros((S, S), np.uint8)
Ut = UV[F] * S - 0.5                                   # (nF, 3, 2) texel-centre coordinates
xmn = np.ceil(Ut[..., 0].min(1)).astype(np.int32); xmx = np.floor(Ut[..., 0].max(1)).astype(np.int32)
ymn = np.ceil(Ut[..., 1].min(1)).astype(np.int32); ymx = np.floor(Ut[..., 1].max(1)).astype(np.int32)
wd = np.maximum(xmx - xmn + 1, 0); ht = np.maximum(ymx - ymn + 1, 0); ext = np.maximum(wd, ht)
done = ext == 0; INFO["raster"] = {"faces_without_texel_centre": int(done.sum())}
for K in (2, 4, 8, 16, 32, 64, 128, 256, 512):
    sel = np.where(~done & (ext <= K))[0]; done[sel] = True
    if not len(sel): continue
    oy, ox = np.mgrid[0:K, 0:K]; ox = ox.ravel(); oy = oy.ravel(); chunk = max(1, 2000000 // (K * K))
    for s0 in range(0, len(sel), chunk):
        fi = sel[s0:s0 + chunk]; p0 = Ut[fi, 0]; v0 = Ut[fi, 1] - p0; v1 = Ut[fi, 2] - p0
        qx = xmn[fi, None] + ox[None, :]; qy = ymn[fi, None] + oy[None, :]
        v2x = qx - p0[:, 0:1]; v2y = qy - p0[:, 1:2]
        d00 = (v0 ** 2).sum(1)[:, None]; d01 = (v0 * v1).sum(1)[:, None]; d11 = (v1 ** 2).sum(1)[:, None]
        d20 = v2x * v0[:, 0:1] + v2y * v0[:, 1:2]; d21 = v2x * v1[:, 0:1] + v2y * v1[:, 1:2]; den = d00 * d11 - d01 * d01; den[den == 0] = 1e-12
        b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den; ins = (b1 >= -1e-4) & (b2 >= -1e-4) & (b1 + b2 <= 1 + 1e-4)
        ins &= (qx <= xmx[fi, None]) & (qy <= ymx[fi, None]) & (qx >= 0) & (qy >= 0) & (qx < S) & (qy < S)
        rr = np.broadcast_to(REG[fi, None], ins.shape)
        LBL[qy[ins], qx[ins]] = rr[ins]
    log("raster K", K, len(sel))
del Ut, xmn, xmx, ymn, ymx
INFO["texels"] = {k: int((LBL == i).sum()) for i, k in ((0, "none"), (1, "body"), (2, "crown"), (3, "stripe"), (4, "cuff"), (5, "pom"))}
log("texels", INFO["texels"])
Image.fromarray((np.array([[0, 0, 0], [240, 110, 160], [120, 40, 170], [235, 225, 240], [60, 20, 110], [170, 90, 230]], np.uint8))[LBL]).resize((1024, 1024), Image.NEAREST).save(OUT + "C_atlas_labels_1024.png")
# ---------------- clean
IMG = TEX.astype(np.float32)
def masked_blur(img, m, sig):
    w = ndi.gaussian_filter(m.astype(np.float32), sig); out = np.empty_like(img)
    for k in range(3): out[..., k] = ndi.gaussian_filter(img[..., k] * m, sig) / np.maximum(w, 1e-4)
    return out, w
h_, s_, v_ = hsv(TEX)
body = LBL == 1
pinkish = body & (s_ >= 0.30) & ((h_ >= 300) | (h_ < 25)) & (v_ > 0.35)
ref, w = masked_blur(IMG, pinkish, 6.0)
ref2, w2 = masked_blur(IMG, pinkish, 18.0); ref = np.where((w > 0.05)[..., None], ref, ref2)
dev = IMG - ref; lum_dev = dev.mean(-1)
bad_b = body & (~pinkish | (lum_dev > 22) | (np.abs(dev).max(-1) > 55))      # specks, purple / white bleed, white streaks
INFO["body_clean"] = {"body_texels": int(body.sum()), "replaced_texels": int(bad_b.sum()), "replaced_pct": round(100 * float(bad_b.sum()) / max(int(body.sum()), 1), 2),
                      "light_streak_texels": int((body & pinkish & (lum_dev > 22)).sum()), "nonpink_texels": int((body & ~pinkish).sum())}
OUTB = IMG.copy(); keep = body & ~bad_b
OUTB[keep] = ref[keep] + 0.55 * dev[keep]               # same tone variation, softer (no light hair streaks)
OUTB[bad_b] = ref[bad_b]; del ref, ref2, dev, w, w2, lum_dev, keep
log("body clean", INFO["body_clean"])
hatm = (LBL == 2) | (LBL == 4); strm = LBL == 3
purp = hatm & (s_ >= 0.22) & (h_ >= 235) & (h_ < 300)
refp, wp = masked_blur(IMG, purp, 5.0); refp2, _ = masked_blur(IMG, purp, 16.0); refp = np.where((wp > 0.05)[..., None], refp, refp2)
bad_h = hatm & ~purp & ((s_ < 0.3) | ((h_ >= 300) | (h_ < 30)))
OUTH = IMG.copy(); OUTH[bad_h] = refp[bad_h]; del refp, refp2, wp
paleok = strm & (s_ < 0.35)
refs, ws = masked_blur(IMG, paleok, 5.0); refs2, _ = masked_blur(IMG, paleok, 16.0); refs = np.where((ws > 0.05)[..., None], refs, refs2)
bad_s = strm & ~paleok
OUTH[bad_s] = refs[bad_s]; del refs, refs2, ws, IMG
# stripe tint toward HIS white-lavender: keep each texel's lightness relative to the stripe median
smed = np.median(OUTH[strm], 0); tgt = his_stripe.astype(np.float32)
rel = OUTH[strm].mean(-1, keepdims=True) / max(float(smed.mean()), 1e-3)
OUTH[strm] = np.clip(tgt[None, :] * rel, 0, 255)
INFO["hat_clean"] = {"crown_cuff_texels": int(hatm.sum()), "pale_or_pink_specks_replaced": int(bad_h.sum()), "stripe_texels": int(strm.sum()), "purple_specks_in_stripe_replaced": int(bad_s.sum()),
                     "stripe_median_before": smed.round(1).tolist(), "stripe_target_his": tgt.round(1).tolist()}
log("hat clean", INFO["hat_clean"])

def fill_nearest(img, m):
    idx = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return img[idx[0], idx[1]]
hatall = hatm | strm
BA = fill_nearest(OUTB, body); Image.fromarray(np.clip(BA, 0, 255).astype(np.uint8)).save(WK + "atlas_body_clean.png"); del BA; log("body atlas")
HA = fill_nearest(OUTH, hatall); Image.fromarray(np.clip(HA, 0, 255).astype(np.uint8)).save(WK + "atlas_hat_clean.png"); del HA; log("hat atlas")
NM = np.asarray(Image.open(TX + "normal.png").convert("RGB"))
NH = fill_nearest(NM, hatall); Image.fromarray(NH).save(WK + "atlas_hat_normal_fill.png"); del NH; log("hat normal atlas")
# proof crops (1024 previews): raw vs clean body atlas region
crop = (1400, 1400, 2200, 2200)
raw_c = Image.fromarray(TEX).crop(crop); cl_c = Image.open(WK + "atlas_body_clean.png").crop(crop)
pv = Image.new("RGB", (1600, 800)); pv.paste(raw_c, (0, 0)); pv.paste(cl_c, (800, 0)); pv.save(OUT + "C_body_atlas_raw_vs_clean.jpg", quality=88)
json.dump(INFO, open(OUT + "C_texture.json", "w"), indent=1)
log("DONE")
