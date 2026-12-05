# TR1 step F (numpy only): material + geometry facts of HIS Tripo mascot, in numbers.
#  1 baked light / AO in the base colour: per part, correlation of the albedo lightness L* with the normal's up component and with the
#    cavity (displacement from the locally smoothed surface; negative = concave)
#  2 normal map: deviation from flat per part at mip 0 and at the mip the LOCKED opening camera actually samples (texel density measured
#    on the registered mesh) + the same number for MG1's body normal map (the map that gave the sand speckles) at mip 1.5 for calibration
#  3 geometry: relief + normal variation at 2 / 8 screen-pixel scales (opening camera) per part = what a normal-map bake would carry;
#    knit ribs around the hat (FFT of the radius around the stripe axis); fur in the geometry = the same relief numbers on the body
#  4 UV: island count (from tr1_c), texel density p10 / p50 / p90 per part, gutter colour (uncovered texels vs nearest island texel)
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_f_material.py
import sys, json, time, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_tr1"); import tr1_common as TC
R = TC.R; OUT = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
d = np.load(OUT + "tr1_mesh.npz"); co = d["co"].astype(np.float64); F = d["tris"]; UV = d["uv_vert"]; vn = d["vnormal"].astype(np.float64); del d
LAB = np.load(OUT + "tr1_labels.npz")["LAB"]; W = np.load(WK + "tr1_weld.npz")["W"]; nW = int(W.max()) + 1
REG = json.load(open(OUT + "TR1_register.json")); M = np.array(REG["tr1_world_to_mg1_model"]); s_reg = float(np.linalg.norm(M[:3, 0]))
TEX = np.asarray(Image.open(OUT + "tex/basecolor.jpg").convert("RGB")); S = TEX.shape[0]
N8 = np.asarray(Image.open(OUT + "tex/normal.png").convert("RGB"))
PN = {1: "body", 2: "crown", 3: "stripe", 4: "cuff", 5: "pom"}
nF = len(F); e1 = co[F[:, 1]] - co[F[:, 0]]; e2 = co[F[:, 2]] - co[F[:, 0]]; FN = np.cross(e1, e2); AR = 0.5 * np.linalg.norm(FN, axis=1); FN /= np.maximum(2 * AR[:, None], 1e-15)
FC = (co[F[:, 0]] + co[F[:, 1]] + co[F[:, 2]]) / 3; uvc = (UV[F[:, 0]] + UV[F[:, 1]] + UV[F[:, 2]]) / 3
FCOL = TEX[np.clip(((1 - uvc[:, 1]) * S).astype(int), 0, S - 1), np.clip((uvc[:, 0] * S).astype(int), 0, S - 1)].astype(np.float64) / 255
def lstar(c):
    l = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); Y = l @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
LF = lstar(FCOL)
# ---- screen scale at the locked camera: model-space length of one pixel at the mascot depth
Pm = FC @ M[:3, :3].T + M[:3, 3]; q, z = TC.proj_locked(Pm); zmed = float(np.median(z))
px_model = zmed / (TC.W0 * TC.CAM["fx"]) * float(np.linalg.norm(TC.FIT[:3, 0]))**-1   # model units per px  (camera units / fit scale)
px_tr1 = px_model / s_reg; INFO["screen_px_at_locked_camera"] = {"tr1_units": round(px_tr1, 6), "mg1_model_units": round(px_model, 6), "tr1_height_px": round(float(np.ptp(co[:, 2])) / px_tr1, 1)}
log("px", INFO["screen_px_at_locked_camera"])
# ---- welded vertex positions / normals (area weighted) for the geometry facts
Wp = np.zeros((nW, 3)); Wn = np.zeros((nW, 3)); cnt = np.bincount(W, minlength=nW).astype(np.float64)
for k in range(3): Wp[:, k] = np.bincount(W, co[:, k], minlength=nW) / cnt
FW = W[F]
for c in range(3):
    for k in range(3): Wn[:, k] += np.bincount(FW[:, c], FN[:, k] * AR, minlength=nW)
Wn /= np.maximum(np.linalg.norm(Wn, axis=1, keepdims=True), 1e-15)
WL = np.zeros(nW, np.uint8); WL[FW[:, 0]] = LAB; WL[FW[:, 1]] = LAB; WL[FW[:, 2]] = LAB
def smooth_at(r):
    """voxel (size r) 3x3x3 neighbourhood mean of positions and normals per welded vertex"""
    qv = np.floor(Wp / r).astype(np.int64); qv -= qv.min(0); dims = qv.max(0) + 3; qv += 1
    key = (qv[:, 0] * dims[1] + qv[:, 1]) * dims[2] + qv[:, 2]; uk, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); n = len(uk)
    sp = np.stack([np.bincount(inv, Wp[:, k], minlength=n) for k in range(3)], 1); sn = np.stack([np.bincount(inv, Wn[:, k], minlength=n) for k in range(3)], 1); sc = np.bincount(inv, minlength=n).astype(np.float64)
    ux = uk // (dims[1] * dims[2]); uy = (uk // dims[2]) % dims[1]; uz = uk % dims[2]; ap = np.zeros_like(sp); an = np.zeros_like(sn); ac = np.zeros_like(sc)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k2 = ((ux + dx) * dims[1] + (uy + dy)) * dims[2] + (uz + dz); j = np.clip(np.searchsorted(uk, k2), 0, n - 1); ok = uk[j] == k2
                ap[ok] += sp[j[ok]]; an[ok] += sn[j[ok]]; ac[ok] += sc[j[ok]]
    ps = ap[inv] / ac[inv, None]; ns = an[inv]; ns /= np.maximum(np.linalg.norm(ns, axis=1, keepdims=True), 1e-15); return ps, ns
geo = {}
for npx in (2, 8):
    r = npx * px_tr1 / 1.5; ps, ns = smooth_at(r)
    disp = ((Wp - ps) * Wn).sum(1) / px_tr1; ang = np.degrees(np.arccos(np.clip((Wn * ns).sum(1), -1, 1)))
    geo[npx] = (disp, ang)
geom = {}
for k, nm in PN.items():
    m = WL == k
    geom[nm] = {"relief_2px_abs_p50_p90_px": np.percentile(np.abs(geo[2][0][m]), [50, 90]).round(3).tolist(),
                "normal_var_2px_p50_p90_deg": np.percentile(geo[2][1][m], [50, 90]).round(2).tolist(),
                "relief_8px_abs_p50_p90_px": np.percentile(np.abs(geo[8][0][m]), [50, 90]).round(3).tolist(),
                "normal_var_8px_p50_p90_deg": np.percentile(geo[8][1][m], [50, 90]).round(2).tolist()}
INFO["geometry_relief"] = {"unit": "displacement from the locally smoothed surface in SCREEN PIXELS of the locked opening camera; normal variation = angle between "
                           "the vertex normal and the smoothed normal (scale = 2 or 8 screen px)", "per_part": geom}
log("geometry", json.dumps(geom))
# ---- 1 baked light / AO: per face, L* vs normal-up and vs cavity (8 px scale)
cav_w = geo[8][0]; cavF = cav_w[FW].mean(1)
def corr(a, b, w):
    w = w / w.sum(); ma, mb = w @ a, w @ b; return float((w @ ((a - ma) * (b - mb))) / np.sqrt((w @ (a - ma) ** 2) * (w @ (b - mb) ** 2)))
def rankc(a, b, w): return corr(np.argsort(np.argsort(a)).astype(float), np.argsort(np.argsort(b)).astype(float), w)
baked = {}
for k, nm in PN.items():
    m = LAB == k; a = AR[m]; nz = FN[m, 2]; L = LF[m]; cv = cavF[m]
    baked[nm] = {"corr_L_vs_normal_up": round(corr(L, nz, a), 3), "rank_corr_L_vs_normal_up": round(rankc(L, nz, a), 3),
                 "corr_L_vs_cavity": round(corr(L, cv, a), 3), "L_top_facing": round(float(np.average(L[nz > 0.5], weights=a[nz > 0.5])), 2) if (nz > 0.5).any() else None,
                 "L_bottom_facing": round(float(np.average(L[nz < -0.5], weights=a[nz < -0.5])), 2) if (nz < -0.5).any() else None,
                 "L_concave_p10": round(float(np.average(L[cv < np.percentile(cv, 10)], weights=a[cv < np.percentile(cv, 10)])), 2),
                 "L_convex_p90": round(float(np.average(L[cv > np.percentile(cv, 90)], weights=a[cv > np.percentile(cv, 90)])), 2),
                 "L_p5_p50_p95": np.percentile(L, [5, 50, 95]).round(2).tolist()}
INFO["baked_light_in_basecolor"] = baked; log("baked", json.dumps(baked))
# ---- 4 UV texel density + mip at the locked camera
ea = (UV[F[:, 1]] - UV[F[:, 0]]).astype(np.float64); eb = (UV[F[:, 2]] - UV[F[:, 0]]).astype(np.float64)
uvA = 0.5 * np.abs(ea[:, 0] * eb[:, 1] - ea[:, 1] * eb[:, 0]) * S * S; del ea, eb          # texels
tex_per_px = np.sqrt(uvA / np.maximum(AR / px_tr1 ** 2, 1e-15))                                         # texels per screen px (surface facing the camera)
mip = np.log2(np.maximum(tex_per_px, 1e-6))
uvd = {}
for k, nm in PN.items():
    m = (LAB == k) & (AR > 0); w = AR[m]; o = np.argsort(tex_per_px[m]); cw = np.cumsum(w[o]) / w.sum()
    pct = [float(tex_per_px[m][o][np.searchsorted(cw, p)]) for p in (0.1, 0.5, 0.9)]
    uvd[nm] = {"texels_per_screen_px_p10_p50_p90": [round(x, 2) for x in pct], "mip_sampled_p50": round(float(np.log2(pct[1])), 2)}
INFO["uv_texel_density_4096"] = uvd; log("uv density", json.dumps(uvd))
# ---- 2 normal map deviation from flat per part (UV label raster at 1024, upsampled) at mip 0 and at the sampled mip
LBuv = np.zeros((1024, 1024), np.uint8)
quv = np.stack([UV[:, 0] * 1024, (1 - UV[:, 1]) * 1024], 1); _, LBuv = TC.raster(quv, np.zeros(len(UV)), F, 1024, 1024, LAB)
cover = LBuv > 0
def ang_mip(N8_, lev):
    """angle from flat (deg) of the box-filtered decoded normal map at mip lev, computed in row chunks (uint8 input)"""
    f = 2 ** lev; Sz = N8_.shape[0]; out = np.empty((Sz // f, Sz // f), np.float32)
    for r0 in range(0, Sz, 512):
        blk = N8_[r0:r0 + 512].astype(np.float32) / 127.5 - 1.0
        if f > 1: blk = blk.reshape(blk.shape[0] // f, f, Sz // f, f, 3).mean((1, 3))
        nz = blk[..., 2] / np.maximum(np.sqrt((blk ** 2).sum(-1)), 1e-6); out[r0 // f:(r0 + blk.shape[0] * (f if f > 1 else 1)) // f] = np.degrees(np.arccos(np.clip(nz, -1, 1)))
    return out
nmap = {}
for lev in (0, 1, 2, 3):
    ang = ang_mip(N8, lev); lb = np.asarray(Image.fromarray(LBuv).resize((ang.shape[1], ang.shape[0]), Image.NEAREST))
    for k, nm in PN.items():
        a = ang[lb == k]
        if len(a): nmap.setdefault(nm, {})["mip%d_deg_p50_p90_p99" % lev] = np.percentile(a, [50, 90, 99]).round(2).tolist()
    del ang
INFO["normal_map_deviation_from_flat"] = nmap
# MG1 calibration: MG1 body normal map at mip 1 / 2 (it gave the sand speckles; the opening camera samples it at about mip 1.4-1.8)
try:
    mg = np.load(R + "Captures/meshy_1205/mg1p/mesh/O3_Body.npz"); uv0 = mg["uv0"].astype(np.float64); tl = mg["tri_loops"]
    MN8 = np.asarray(Image.open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/MG1_Body_normal.png").convert("RGB"))
    Sm = MN8.shape[0]; qq = np.stack([uv0[:, 0] * 512, (1 - uv0[:, 1]) * 512], 1); _, lbm = TC.raster(qq, np.zeros(len(qq)), tl, 512, 512, None)
    cal = {"size": Sm}
    for lev in (0, 1, 2):
        ang = ang_mip(MN8, lev)
        lb = np.asarray(Image.fromarray((lbm > 0).astype(np.uint8)).resize((ang.shape[1], ang.shape[0]), Image.NEAREST)) > 0
        cal["mip%d_deg_p50_p90_p99" % lev] = np.percentile(ang[lb], [50, 90, 99]).round(2).tolist()
    INFO["MG1_body_normal_map_calibration"] = cal
except Exception as ex:
    INFO["MG1_body_normal_map_calibration"] = {"error": str(ex)[:200]}
log("normal map", json.dumps(nmap), INFO["MG1_body_normal_map_calibration"])
# ---- gutter colour: uncovered texels of the base colour vs the nearest island texel (1024 label raster upsampled x4 is too coarse at
# 4096 -> rasterise coverage at 4096 directly)
del FC, FN, FCOL, uvc, LF, Pm, q, z, cav_w, cavF, uvA, tex_per_px, mip
def cover(qv, Fm, Wd, Ht):
    """coverage-only rasteriser (pixel centres), chunked; same rule as tr1_common.raster"""
    cv = np.zeros(Ht * Wd, bool); tq = qv[Fm]
    xmn = np.maximum(np.floor(tq[..., 0].min(1) - 0.5).astype(np.int64) + 1, 0); xmx = np.minimum(np.floor(tq[..., 0].max(1) - 0.5).astype(np.int64), Wd - 1)
    ymn = np.maximum(np.floor(tq[..., 1].min(1) - 0.5).astype(np.int64) + 1, 0); ymx = np.minimum(np.floor(tq[..., 1].max(1) - 0.5).astype(np.int64), Ht - 1)
    sz = np.maximum(xmx - xmn, ymx - ymn) + 1; ok = (xmx >= xmn) & (ymx >= ymn); lo_ = 0
    for s_ in (1, 2, 3, 4, 6, 8, 16, 32, 64, 256, 4096):
        sel = np.where(ok & (sz <= s_) & (sz > lo_))[0]; lo_ = s_
        if not len(sel): continue
        oy, ox = np.mgrid[0:s_, 0:s_]; ox = ox.ravel(); oy = oy.ravel(); step = max(1, 1500000 // (s_ * s_))
        for c0 in range(0, len(sel), step):
            ii = sel[c0:c0 + step]; a = tq[ii, 0]; b = tq[ii, 1]; c = tq[ii, 2]
            px = xmn[ii, None] + ox[None]; py = ymn[ii, None] + oy[None]; inb = (px <= xmx[ii, None]) & (py <= ymx[ii, None]); fx = px + 0.5; fy = py + 0.5
            w0 = (b[:, 0, None] - fx) * (c[:, 1, None] - fy) - (b[:, 1, None] - fy) * (c[:, 0, None] - fx)
            w1 = (c[:, 0, None] - fx) * (a[:, 1, None] - fy) - (c[:, 1, None] - fy) * (a[:, 0, None] - fx)
            w2 = (a[:, 0, None] - fx) * (b[:, 1, None] - fy) - (a[:, 1, None] - fy) * (b[:, 0, None] - fx)
            ins = inb & (((w0 >= 0) & (w1 >= 0) & (w2 >= 0)) | ((w0 <= 0) & (w1 <= 0) & (w2 <= 0)))
            cv[(py * Wd + px)[ins]] = True
    return cv.reshape(Ht, Wd)
quv4 = np.stack([UV[:, 0] * S, (1 - UV[:, 1]) * S], 1); cov4 = cover(quv4, F, S, S)
gut = ~cov4; dist, (iy, ix) = ndi.distance_transform_edt(gut, return_indices=True)
T32 = TEX.astype(np.float32); diff = np.abs(T32 - T32[iy, ix]).max(-1)
INFO["uv_gutters"] = {"uncovered_texel_pct": round(100 * float(gut.mean()), 2), "median_srgb_uncovered": np.median(TEX[gut], 0).round(0).tolist(),
                      "max_channel_diff_to_nearest_island_texel_p50_p90": {"1-2 px": np.percentile(diff[gut & (dist <= 2)], [50, 90]).round(1).tolist(),
                                                                          "3-8 px": np.percentile(diff[gut & (dist > 2) & (dist <= 8)], [50, 90]).round(1).tolist(),
                                                                          ">8 px": np.percentile(diff[gut & (dist > 8)], [50, 90]).round(1).tolist() if (gut & (dist > 8)).any() else None},
                      "gutter_width_px_p50_p90": np.percentile(dist[gut], [50, 90]).round(1).tolist()}
log("gutters", INFO["uv_gutters"])
# ---- 3 knit ribs: radius around the stripe axis vs angle, cuff + crown bands, FFT
B = json.load(open(OUT + "B_parts.json")); ax = np.array(B["stripe_band"]["axis_tr1"]); cs = np.array(B["stripe_band"]["centre_tr1"])
u1 = np.cross(ax, [1.0, 0, 0]); u1 /= np.linalg.norm(u1); u2 = np.cross(ax, u1)
ribs = {}
for k, nm in ((4, "cuff"), (2, "crown"), (3, "stripe"), (1, "body")):
    m = WL == k; P = Wp[m] - cs; hgt = P @ ax; th = np.arctan2(P @ u2, P @ u1); rad = np.sqrt((P @ u1) ** 2 + (P @ u2) ** 2)
    hb = np.percentile(hgt, [35, 65]); sel = (hgt >= hb[0]) & (hgt <= hb[1]); NB = 1440
    bi = ((th[sel] + np.pi) / (2 * np.pi) * NB).astype(int) % NB; rs = np.bincount(bi, rad[sel], minlength=NB) / np.maximum(np.bincount(bi, minlength=NB), 1)
    have = np.bincount(bi, minlength=NB) > 0
    if have.mean() < 0.6: ribs[nm] = {"coverage": round(float(have.mean()), 2)}; continue
    idx = np.arange(NB); rs = np.interp(idx, idx[have], rs[have], period=NB); trend = ndi.uniform_filter1d(rs, 61, mode="wrap"); hp = rs - trend
    sp = np.abs(np.fft.rfft(hp)); fr = np.arange(len(sp)); band = (fr >= 12) & (fr <= 300); kpk = int(fr[band][np.argmax(sp[band])])
    noise = float(np.median(sp[band])); rmean = float(rs.mean())
    ribs[nm] = {"coverage": round(float(have.mean()), 2), "dominant_ribs_per_turn": kpk, "peak_to_median": round(float(sp[kpk] / max(noise, 1e-12)), 1),
                "rib_amplitude_px": round(float(2 * sp[kpk] / NB / px_tr1), 3), "rib_period_px_at_locked_cam": round(float(2 * np.pi * rmean / kpk / px_tr1), 2),
                "hp_rms_px": round(float(hp.std() / px_tr1), 3)}
INFO["knit_ribs_geometry"] = ribs; log("ribs", json.dumps(ribs))
try:
    HM = json.load(open(R + "Captures/meshy_1204/mu2/measure/HIS_measure.json")); INFO["his_rib_reference_locked_px"] = {}
    def walk(o, path=""):
        if isinstance(o, dict):
            if "rib_period_px" in o: INFO["his_rib_reference_locked_px"][path] = {"groove_spacing_px": o["rib_period_px"], "spectral_px": (o.get("rib_spectrum") or {}).get("spectral_px")}
            for k_, v_ in o.items(): walk(v_, path + "/" + str(k_))
    walk(HM)
except Exception as ex: INFO["his_rib_reference"] = str(ex)[:100]
json.dump(INFO, open(OUT + "F_material.json", "w"), indent=1)
log("DONE material")
