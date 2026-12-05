# TR1 build K3 (numpy / scipy / PIL): textures on the fresh K2 UV layouts.
#  albedo = direct transfer of HIS Tripo base colour (k-nearest raw TR1 vertices of the SAME part, so no purple can reach the body), band-limited
#           (UV-space Gaussian after a push-pull fill: no feature under ~3 screen px = no sand), then graded to the colour that the real Unity light
#           needs (it471 measurements); body also gets MG1P's seam-free soft directional fur-tone pattern (from 3D positions). Every empty texel is
#           push-pull filled from covered texels only.
#  normal maps (hat, stripe) = the light-smoothed full-res knit normals (crinkle removed, ribs kept) in each texel's MikkTSpace frame (Blender
#           tangents), low-passed; the body and pom get NO normal map (lesson 1).
# Run: uv run --quiet --python 3.12 --with numpy --with scipy --with pillow python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_k3_textures.py
import json, time, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
R = "C:/Users/josia/thanksgiving/"; INS = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"; OUT = R + "Captures/tripo_1205/build/"
AS = R + "Assets/BubbleWashKingdom/Art/Projected/Mascot_TR1/"; os.makedirs(AS, exist_ok=True)
t0 = time.time(); INFO = {}
def log(*a): print("K3 %.0fs" % (time.time() - t0), *a, flush=True)
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def s2l(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
CAM = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/O3_PARTS.json"))["blender"]["camera"]
K1 = np.load(WK + "tr1_k1.npz"); K2 = np.load(WK + "tr1_k2.npz"); M = np.array(json.load(open(OUT + "k1_info.json"))["M_tr1_world_to_cam"])
# ------------------------------------------------------------------ targets (sRGB albedo), from the it471 Unity measurements
MG1P_BODY_LIN = np.array(json.load(open(R + "Captures/meshy_1205/mg1p/tex/s3_info.json"))["base_linear"])
BODY_GAIN = np.array([0.678, 0.352, 0.608])          # ranking it471 'default': linear gain his / Unity for the body
TGT = {"body": MG1P_BODY_LIN * BODY_GAIN,
       # MG1P hat albedos (crown 87,34,147 | cuff 86,39,145 | stripe 217,163,216) rendered too light in it471 inside his part labels:
       # crown 151,58,200 vs his 136,51,184; cuff 139,52,176 vs 115,42,165; stripe 243,188,232 vs 226,177,221 -> linear gain his / it471
       "crown": s2l(np.array([87, 34, 147]) / 255) * s2l(np.array([136, 51, 184]) / 255) / s2l(np.array([151, 58, 200]) / 255),
       "cuff": s2l(np.array([86, 39, 145]) / 255) * s2l(np.array([115, 42, 165]) / 255) / s2l(np.array([139, 52, 176]) / 255),
       "stripe": s2l(np.array([217, 163, 216]) / 255) * s2l(np.array([226, 177, 221]) / 255) / s2l(np.array([243, 188, 232]) / 255)}
INFO["targets_srgb"] = {k: [int(round(x)) for x in l2s(v) * 255] for k, v in TGT.items()}; log("targets", INFO["targets_srgb"])
# ------------------------------------------------------------------ rasteriser (face id + barycentrics), shared by UV space and screen space
def raster_ids(q, F, W, H, z=None):
    tq = q[F]; xmn = np.maximum(np.floor(tq[..., 0].min(1) - 0.5).astype(np.int64) + 1, 0); xmx = np.minimum(np.floor(tq[..., 0].max(1) - 0.5).astype(np.int64), W - 1)
    ymn = np.maximum(np.floor(tq[..., 1].min(1) - 0.5).astype(np.int64) + 1, 0); ymx = np.minimum(np.floor(tq[..., 1].max(1) - 0.5).astype(np.int64), H - 1)
    sz = np.maximum(xmx - xmn, ymx - ymn) + 1; valid = (xmx >= xmn) & (ymx >= ymn); PIX, FID, BAR, DEP = [], [], [], []
    edges = [0, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 256, 512, 4096]
    for lo_, s in zip(edges[:-1], edges[1:]):
        sel = np.where(valid & (sz <= s) & (sz > lo_))[0]
        if not len(sel): continue
        oy, ox = np.mgrid[0:s, 0:s]; ox = ox.ravel(); oy = oy.ravel(); step = max(1, 3000000 // (s * s))
        for c0 in range(0, len(sel), step):
            ii = sel[c0:c0 + step]; a = tq[ii, 0]; b = tq[ii, 1]; c = tq[ii, 2]
            px = xmn[ii, None] + ox[None]; py = ymn[ii, None] + oy[None]; inb = (px <= xmx[ii, None]) & (py <= ymx[ii, None]); fx = px + 0.5; fy = py + 0.5
            w0 = (b[:, 0, None] - fx) * (c[:, 1, None] - fy) - (b[:, 1, None] - fy) * (c[:, 0, None] - fx)
            w1 = (c[:, 0, None] - fx) * (a[:, 1, None] - fy) - (c[:, 1, None] - fy) * (a[:, 0, None] - fx)
            w2 = (a[:, 0, None] - fx) * (b[:, 1, None] - fy) - (a[:, 1, None] - fy) * (b[:, 0, None] - fx)
            ar = w0 + w1 + w2; ins = inb & (((w0 >= 0) & (w1 >= 0) & (w2 >= 0)) | ((w0 <= 0) & (w1 <= 0) & (w2 <= 0))) & (np.abs(ar) > 1e-12)
            if not ins.any(): continue
            r_, k_ = np.nonzero(ins); ars = ar[r_, k_]; bb = np.stack([w0[r_, k_], w1[r_, k_], w2[r_, k_]], 1) / ars[:, None]
            PIX.append(py[r_, k_] * W + px[r_, k_]); FID.append(ii[r_]); BAR.append(bb.astype(np.float32))
            if z is not None: DEP.append((bb * z[F[ii[r_]]]).sum(1).astype(np.float32))
    fid = np.full(H * W, -1, np.int64); bar = np.zeros((H * W, 3), np.float32)
    if PIX:
        pix = np.concatenate(PIX); fi = np.concatenate(FID); ba = np.concatenate(BAR)
        if z is not None: o = np.lexsort((np.concatenate(DEP), pix)); pix, fi, ba = pix[o], fi[o], ba[o]; fst = np.r_[True, pix[1:] != pix[:-1]]; pix, fi, ba = pix[fst], fi[fst], ba[fst]
        fid[pix] = fi; bar[pix] = ba
    return fid.reshape(H, W), bar.reshape(H, W, 3)
def pushpull(img, wgt):
    pyr = [(img * wgt[..., None], wgt)]
    while pyr[-1][1].shape[0] > 1:
        c, w = pyr[-1]; h = c.shape[0] // 2; pyr.append((c.reshape(h, 2, h, 2, -1).sum((1, 3)), w.reshape(h, 2, h, 2).sum((1, 3))))
    cur = pyr[-1][0] / np.maximum(pyr[-1][1], 1e-12)[..., None]
    for k in range(len(pyr) - 2, -1, -1):
        c, w = pyr[k]; S = c.shape[0]
        up = np.stack([ndi.zoom(cur[..., ch], 2, order=1, mode="nearest", grid_mode=True) for ch in range(cur.shape[-1])], -1)[:S, :S]
        own = c / np.maximum(w, 1e-12)[..., None]; a = np.clip(w, 0, 1)[..., None]; cur = own * a + up * (1 - a)
    return cur
def mips(a):
    out = [a]
    while out[-1].shape[0] > 32: x = out[-1]; h = x.shape[0] // 2; out.append(x.reshape(h, 2, h, 2, -1).mean((1, 3)))
    return out
def lstar(lin): Y = lin @ np.array([0.2126, 0.7152, 0.0722]); return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
def tex_checks(img8, purple_check):
    lin = s2l(img8.astype(np.float64) / 255); res = {}
    for k, mp in enumerate(mips(lin)[:7]):
        s8 = l2s(mp) * 255; blk = float((s8.max(-1) < 40).mean() * 100); pur = float((s8[..., 2] > s8[..., 0]).mean() * 100) if purple_check else None
        L = lstar(mp); dark = float((L < ndi.median_filter(L, 7, mode="nearest") - 6).mean() * 100) if k <= 5 else None
        res["mip%d" % k] = {"black_pct": round(blk, 4), "purple_pct": None if pur is None else round(pur, 4), "dark_fleck_pct": None if dark is None else round(dark, 3)}
    return res
# ------------------------------------------------------------------ per-part texel geometry
def part_texels(pn, RES):
    V = K2[pn + "_V"].astype(np.float64); F = K2[pn + "_F"].astype(np.int64); UV = K2[pn + "_UV"].astype(np.float64)
    nF = len(F); FL = np.arange(nF * 3).reshape(nF, 3); q = np.stack([UV[..., 0].ravel() * RES, (1 - UV[..., 1].ravel()) * RES], 1)
    fid, bar = raster_ids(q, FL, RES, RES); cov = fid >= 0; ys, xs = np.nonzero(cov); f = fid[ys, xs]; b = bar[ys, xs].astype(np.float64)
    P = (b[:, :, None] * V[F[f]]).sum(1); Nn = nrm((b[:, :, None] * K2[pn + "_LN"][f].astype(np.float64)).sum(1))
    T = (b[:, :, None] * K2[pn + "_LT"][f].astype(np.float64)).sum(1); S = np.sign((b * K2[pn + "_LS"][f]).sum(1) + 1e-9)
    # UV islands (connected faces through shared UV edges) for the notes
    return dict(V=V, F=F, UV=UV, cov=cov, ys=ys, xs=xs, f=f, b=b, P=P, N=Nn, T=T, S=S)
def islands(pn):
    F = K2[pn + "_F"].astype(np.int64); UV = np.round(K2[pn + "_UV"].astype(np.float64) * 1e5).astype(np.int64); nF = len(F)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    keys = {}; pairs = []
    for fi in range(nF):
        for k in range(3):
            a_, b_ = F[fi, k], F[fi, (k + 1) % 3]; ua, ub = tuple(UV[fi, k]), tuple(UV[fi, (k + 1) % 3])
            key = (min(a_, b_), max(a_, b_), *(ua + ub if a_ < b_ else ub + ua))
            if key in keys: pairs.append((keys[key], fi))
            else: keys[key] = fi
    pr = np.array(pairs) if pairs else np.zeros((0, 2), int); G = coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(nF, nF))
    return int(connected_components(G, directed=False)[0])
# ------------------------------------------------------------------ raw TR1 vertex colours per part (camera space)
d = np.load(INS + "tr1_mesh.npz"); co = d["co"]; tris = d["tris"]; uvv = d["uv_vert"]; del d
LAB = np.load(INS + "tr1_labels.npz")["LAB"]
BC = np.asarray(Image.open(INS + "tex/basecolor.jpg").convert("RGB")); HB, WB = BC.shape[:2]
x = np.clip(uvv[:, 0] * WB - 0.5, 0, WB - 1.001); y = np.clip((1 - uvv[:, 1]) * HB - 0.5, 0, HB - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
VC = np.zeros((len(co), 3), np.float32)
for dy, dx, w in ((0, 0, (1 - fx) * (1 - fy)), (0, 1, fx * (1 - fy)), (1, 0, (1 - fx) * fy), (1, 1, fx * fy)):
    VC += (s2l(BC[y0 + dy, x0 + dx].astype(np.float32) / 255) * w).astype(np.float32)
del BC, uvv, x, y, x0, y0, fx, fy
PC = (co.astype(np.float64) @ M[:3, :3].T + M[:3, 3]).astype(np.float32); del co
def part_vertices(labs):
    m = np.isin(LAB, labs); u = np.unique(tris[m].ravel()); return PC[u], VC[u]
med_check = {}
for nm, labs in (("body", [1]), ("crown", [2]), ("stripe", [3]), ("cuff", [4])):
    _, c_ = part_vertices(labs); med_check[nm] = [int(round(v)) for v in l2s(np.median(c_, 0)) * 255]
INFO["tr1_vertex_colour_medians_srgb"] = med_check; log("tr1 colours", med_check)
def transfer(tx, labs, k=6):
    Pv, Cv = part_vertices(labs); tree = cKDTree(Pv); out = np.zeros((len(tx["P"]), 3))
    for s0 in range(0, len(tx["P"]), 400000):
        dd, ii = tree.query(tx["P"][s0:s0 + 400000], k=k, workers=-1); w = 1 / np.maximum(dd, 1e-5); out[s0:s0 + 400000] = (Cv[ii] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    return out
def lowpass_ratio(tx, col, RES, sigma, groups):
    img = np.zeros((RES, RES, 3)); wg = np.zeros((RES, RES)); img[tx["ys"], tx["xs"]] = col; wg[tx["ys"], tx["xs"]] = 1
    full = pushpull(img, wg); lp = np.stack([ndi.gaussian_filter(full[..., c], sigma, mode="nearest") for c in range(3)], -1)[tx["ys"], tx["xs"]]
    Q = np.ones_like(lp)
    for gm in groups: Q[gm] = lp[gm] / np.median(lp[gm], 0)
    return Q
def save_rgb(tx, col_lin, RES, path):
    img = np.zeros((RES, RES, 3)); wg = np.zeros((RES, RES)); img[tx["ys"], tx["xs"]] = col_lin; wg[tx["ys"], tx["xs"]] = 1
    out8 = np.round(l2s(pushpull(img, wg)) * 255).astype(np.uint8); Image.fromarray(out8).save(path, compress_level=6); return out8
# ------------------------------------------------------------------ BODY albedo
RB = 2048; tb = part_texels("O3_Body", RB); capf = K2["O3_Body_cap"][tb["f"]]; real = ~capf
INFO["O3_Body"] = {"texels_covered_pct": round(100 * float(tb["cov"].mean()), 1), "uv_islands": islands("O3_Body")}
col = transfer(tb, [1]); Q = np.clip(lowpass_ratio(tb, col, RB, 2.5, [real]), 0.75, 1.3); Q[capf] = 1.0
# MG1P fur-tone pattern (Captures/meshy_1205/mg1p/tex/s3_albedo.py, same noise + LIC), flow = straight down on the surface, lengths in 1920-px units
def rot(seed):
    qq = np.random.default_rng(seed).normal(size=4); qq /= np.linalg.norm(qq); a, b_, c, d_ = qq
    return np.array([[1 - 2 * (c * c + d_ * d_), 2 * (b_ * c - a * d_), 2 * (b_ * d_ + a * c)], [2 * (b_ * c + a * d_), 1 - 2 * (b_ * b_ + d_ * d_), 2 * (c * d_ - a * b_)],
                     [2 * (b_ * d_ - a * c), 2 * (c * d_ + a * b_), 1 - 2 * (b_ * b_ + c * c)]])
KX, KY, KZ = np.uint32(0x8DA6B343), np.uint32(0xD8163841), np.uint32(0xCB1AB31F)
def vnoise(Qp, seed):
    fl = np.floor(Qp); f = Qp - fl; i = fl.astype(np.int64); w = f * f * f * (f * (f * 6 - 15) + 10)
    hx = [(i[:, 0] + dd).astype(np.uint32) * KX for dd in (0, 1)]; hy = [(i[:, 1] + dd).astype(np.uint32) * KY for dd in (0, 1)]; hz = [(i[:, 2] + dd).astype(np.uint32) * KZ for dd in (0, 1)]
    out = np.zeros(len(Qp)); S_ = np.uint32(seed)
    for dx in (0, 1):
        wx = w[:, 0] if dx else 1 - w[:, 0]
        for dy in (0, 1):
            wy = wx * (w[:, 1] if dy else 1 - w[:, 1]); hxy = hx[dx] ^ hy[dy] ^ S_
            for dz in (0, 1):
                hh = hxy ^ hz[dz]; hh ^= hh >> np.uint32(15); hh *= np.uint32(0x2C1B3C6D); hh ^= hh >> np.uint32(12); hh *= np.uint32(0x297A2D39); hh ^= hh >> np.uint32(15)
                out += (hh.astype(np.float64) * (2.0 / 4294967295.0) - 1.0) * wy * (w[:, 2] if dz else 1 - w[:, 2])
    return out
def lic(Pc, fc, h, L, Kn, seed, shift=0.0):
    Rm = rot(seed) / h; acc = np.zeros(len(Pc))
    for tt in np.linspace(-L / 2, L / 2, Kn): acc += vnoise((Pc + (tt + shift) * fc) @ Rm.T, seed)
    return acc / Kn
STRAND, CLUMP, TIPG = 0.07, 0.08, 0.12
PX = float(np.median(-tb["P"][real, 2]) / (1920 * CAM["fx"])); upv = K1["up"].astype(np.float64); INFO["O3_Body"]["px_cam_1920"] = round(PX, 6)
n_ = len(tb["P"]); strand = np.zeros(n_); clump = np.zeros(n_); dcl = np.zeros(n_)
with np.errstate(over="ignore"):
    for s0 in range(0, n_, 200000):
        sl = slice(s0, min(n_, s0 + 200000)); Pc, Nc = tb["P"][sl], tb["N"][sl]
        f0 = -upv[None] + (Nc @ upv)[:, None] * Nc; fn_ = np.linalg.norm(f0, axis=1, keepdims=True); alt = np.cross(Nc, np.cross(upv, [1.0, 0, 0])[None])
        f0 = nrm(np.where(fn_ > 0.05, f0, alt)); b0 = np.cross(Nc, f0)
        sw = vnoise(Pc @ rot(11).T / 0.30, 11) + 0.5 * vnoise(Pc @ rot(12).T / 0.15, 12); th = np.deg2rad(15.0) * np.tanh(sw / 0.35)
        fc = np.cos(th)[:, None] * f0 + np.sin(th)[:, None] * b0
        strand[sl] = 0.6 * lic(Pc, fc, 1.7 * PX, 8 * PX, 7, 101) + 0.4 * lic(Pc, fc, 2.6 * PX, 13 * PX, 7, 202)
        clump[sl] = lic(Pc, fc, 14 * PX, 28 * PX, 5, 303)
        dcl[sl] = lic(Pc, fc, 14 * PX, 28 * PX, 5, 303, shift=+9 * PX) - lic(Pc, fc, 14 * PX, 28 * PX, 5, 303, shift=-9 * PX)
def zs(v): return (v - np.median(v[real])) / (v[real].std() + 1e-12)
sn, cn, dn = zs(strand), zs(clump), dcl / (dcl[real].std() + 1e-12); tip = np.clip(cn / 1.2, 0, 1) * np.clip(-dn / 1.2, 0, 1); tip = tip * tip * (3 - 2 * tip)
Tt = 1.0 + STRAND * sn + CLUMP * cn + TIPG * tip; Tt /= np.median(Tt[real]); Tt[capf] = 1.0
colB = TGT["body"][None] * Q * Tt[:, None]; lum = (colB * np.array([0.2126, 0.7152, 0.0722])).sum(1, keepdims=True); colB = colB + (lum - colB) * (0.15 * tip[:, None])
b8 = save_rgb(tb, colB, RB, AS + "TR1_Body_albedo.png")
INFO["O3_Body"].update({"tr1_ratio_Q_p1_p99": np.percentile(Q[real], [1, 99], axis=0).round(3).tolist(), "fur_tone_T_p1_p50_p99": np.percentile(Tt[real], [1, 50, 99]).round(3).tolist(),
                        "strand_clump_tip": [STRAND, CLUMP, TIPG], "albedo_median_srgb": [int(v) for v in np.median(b8[tb["cov"]], 0)], "checks": tex_checks(b8, True)})
mg1p8 = np.asarray(Image.open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1P/MG1P_Body_albedo.png").convert("RGB"))
INFO["O3_Body"]["mg1p_albedo_median_srgb"] = [int(v) for v in np.median(mg1p8.reshape(-1, 3), 0)]; log("body", INFO["O3_Body"])
# unlit grain at the locked camera (MG1P recipe metric: std of red - blur(red, 1 px) in his body label), albedo sampled at mip 1
W0, H0 = CAM["w"], CAM["h"]
def proj(P): z = -P[:, 2]; return np.stack([W0 * (0.5 + CAM["fx"] * P[:, 0] / z), H0 * (CAM["cy"] - CAM["fy"] * P[:, 1] / z)], 1), z
qv, zv = proj(tb["V"]); fidS, barS = raster_ids(qv, tb["F"], W0, H0, zv); okS = fidS >= 0
uvS = (barS[okS][:, :, None] * tb["UV"][fidS[okS]]).sum(1); m1 = mips(b8.astype(np.float64))[1]; h1 = m1.shape[0]
img = np.zeros((H0, W0)); img[okS] = m1[np.clip(((1 - uvS[:, 1]) * h1).astype(int), 0, h1 - 1), np.clip((uvS[:, 0] * h1).astype(int), 0, h1 - 1), 0]
HP = np.asarray(Image.open(R + "Captures/meshy_1204/mu2/measure/his_parts.png")); hb = ndi.binary_erosion(HP == 5, iterations=4) & ndi.binary_erosion(okS, iterations=4)
HIS = np.asarray(Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB").resize((W0, H0), Image.LANCZOS)).astype(np.float64)
def hp1(a, m): return round(float((a - ndi.gaussian_filter(a, 1.0))[m].std()), 2)
INFO["O3_Body"]["unlit_grain_hp1_locked"] = {"TR1": hp1(img, hb), "HIS": hp1(HIS[..., 0], ndi.binary_erosion(HP == 5, iterations=4)), "MG1P_reported": 2.28}
log("grain", INFO["O3_Body"]["unlit_grain_hp1_locked"])
del tb, col, Q, strand, clump, dcl, sn, cn, dn, tip, Tt, colB
# ------------------------------------------------------------------ HAT (crown + cuff) + STRIPE: albedo + normal map
HV = K1["hat_V"].astype(np.float64); HN = K1["hat_N"].astype(np.float64); htree = cKDTree(HV)
def bake_normal(tx, RES, strength, sigma):
    nt = np.zeros((len(tx["P"]), 3))
    for s0 in range(0, len(tx["P"]), 400000):
        dd, ii = htree.query(tx["P"][s0:s0 + 400000], k=8, workers=-1); w = 1 / np.maximum(dd, 1e-5); nt[s0:s0 + 400000] = (HN[ii] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    nt = nrm(nt); Nn = tx["N"]; Tg = nrm(tx["T"] - (tx["T"] * Nn).sum(1, keepdims=True) * Nn); Bg = tx["S"][:, None] * np.cross(Nn, Tg)
    ts = np.stack([(nt * Tg).sum(1), (nt * Bg).sum(1), (nt * Nn).sum(1)], 1); ts[:, :2] *= strength; ts = nrm(ts)
    img = np.zeros((RES, RES, 3)); wg = np.zeros((RES, RES)); img[tx["ys"], tx["xs"]] = ts; wg[tx["ys"], tx["xs"]] = 1
    full = pushpull(img, wg); full = np.stack([ndi.gaussian_filter(full[..., c], sigma, mode="nearest") for c in range(3)], -1); full = nrm(full)
    ang = np.degrees(np.arccos(np.clip(full[tx["ys"], tx["xs"], 2], -1, 1)))
    return np.round((full * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8), [round(float(v), 2) for v in np.percentile(ang, [50, 90, 99])]
def fine_energy(n8, mask=None):   # mean angle (deg) between the map and its 1-texel Gaussian blur, at mips 0 / 1 / 2 (opening camera ~ mip 1-2)
    out = []
    for k, mp in enumerate(mips(n8.astype(np.float64) / 127.5 - 1)[:3]):
        v = nrm(mp); bl = nrm(np.stack([ndi.gaussian_filter(v[..., c], 1.0, mode="nearest") for c in range(3)], -1)); a = np.degrees(np.arccos(np.clip((v * bl).sum(-1), -1, 1)))
        mk = None if mask is None else (mask if k == 0 else ndi.zoom(mask.astype(float), 1 / 2 ** k, order=0) > 0.5)
        out.append(round(float(a[mk].mean() if mk is not None else a.mean()), 3))
    return out
RH = 2048; th_ = part_texels("O3_Hat", RH); labt = K2["O3_Hat_lab"][th_["f"]]; capt = K2["O3_Hat_cap"][th_["f"]]
crown = (labt == 2) & ~capt; cuff = labt == 4
col = transfer(th_, [2, 4]); Q = np.clip(lowpass_ratio(th_, col, RH, 1.5, [crown, cuff]), 0.8, 1.2); Q[capt] = 1.0
colH = np.where(cuff[:, None], TGT["cuff"][None], TGT["crown"][None]) * Q
h8 = save_rgb(th_, colH, RH, AS + "TR1_Hat_albedo.png"); hn8, hang = bake_normal(th_, RH, 1.0, 1.0); Image.fromarray(hn8).save(AS + "TR1_Hat_normal.png", compress_level=6)
INFO["O3_Hat"] = {"texels_covered_pct": round(100 * float(th_["cov"].mean()), 1), "uv_islands": islands("O3_Hat"), "albedo_median_crown_cuff_srgb": [[int(v) for v in np.median(h8[th_["ys"][crown], th_["xs"][crown]], 0)], [int(v) for v in np.median(h8[th_["ys"][cuff], th_["xs"][cuff]], 0)]],
                  "normal_angle_deg_p50_p90_p99": hang, "normal_fine_energy_mip0_1_2": fine_energy(hn8, th_["cov"]), "checks_albedo": tex_checks(h8, False)}
log("hat", INFO["O3_Hat"]); del th_, col, Q, colH
RS = 1024; ts_ = part_texels("O3_HatStripe", RS); allm = np.ones(len(ts_["P"]), bool)
col = transfer(ts_, [3]); Q = np.clip(lowpass_ratio(ts_, col, RS, 1.0, [allm]), 0.85, 1.15)
s8 = save_rgb(ts_, TGT["stripe"][None] * Q, RS, AS + "TR1_HatStripe_albedo.png"); sn8, sang = bake_normal(ts_, RS, 0.7, 0.8); Image.fromarray(sn8).save(AS + "TR1_HatStripe_normal.png", compress_level=6)
INFO["O3_HatStripe"] = {"texels_covered_pct": round(100 * float(ts_["cov"].mean()), 1), "uv_islands": islands("O3_HatStripe"), "albedo_median_srgb": [int(v) for v in np.median(s8[ts_["cov"]], 0)],
                        "normal_angle_deg_p50_p90_p99": sang, "normal_fine_energy_mip0_1_2": fine_energy(sn8, ts_["cov"]), "checks_albedo": tex_checks(s8, False)}
log("stripe", INFO["O3_HatStripe"])
# reference: the fine-detail energy of MG1's crinkled hat normal and MG1P's flat one (whole texture)
INFO["reference_normal_fine_energy_mip0_1_2"] = {"MG1_Hat_normal (crinkled)": fine_energy(np.asarray(Image.open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/MG1_Hat_normal.png").convert("RGB"))),
                                                 "MG1P_Hat_normal (flat)": fine_energy(np.asarray(Image.open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1P/MG1P_Hat_normal.png").convert("RGB"))),
                                                 "MG1_Body_normal (gave the sand)": fine_energy(np.asarray(Image.open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/MG1_Body_normal.png").convert("RGB")))}
json.dump(INFO, open(OUT + "k3_info.json", "w"), indent=1, default=float)
print("DONE K3 %.0fs" % (time.time() - t0))
