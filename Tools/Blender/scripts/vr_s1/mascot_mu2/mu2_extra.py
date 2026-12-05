# MU2 revise extra checks (blender:mu2-revise 2026-12-05): the critic's gates that clone_measure.py does not report, measured the SAME way on
# HIS and on the MU2 composite: pom free-outline circle fit / roughness / spikes, the 12 px band under the cuff (left + middle), the stripe
# pale rows (lightness only, rib grooves ignored), plus a compact HIS | MU2 r0 | MU2 now close-up sheet.
# uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I mu2_extra.py <tag> [sheet]
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
R = "C:/Users/josia/thanksgiving/"; OD = R + "Captures/meshy_1204/mu2/blender/"; MS = R + "Captures/meshy_1204/mu2/measure/"; W, H = 1536, 864
tag = sys.argv[1] if len(sys.argv) > 1 else "MU2"
HL = np.asarray(Image.open(MS + "his_parts.png")); info = json.load(open(MS + "his_parts_info.json"))
ycb = np.load(R + "Tools/Blender/work/mascot_mu2/targets.npz")["ycb"]
def ld(p):
    im = Image.open(p).convert("RGB"); return np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), np.float32)
def lab(a):
    c = a / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]); xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
HISi = ld(R + "Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png"); MUi = ld(OD + "MU2_composite_1536.png")
ren = np.asarray(Image.open(OD + "render/MU2_locked_2x.png").convert("RGBA"), np.float32) / 255.0
alpha = ren[..., 3].reshape(H, 2, W, 2).mean((1, 3))
out = {"tag": tag}
# 1 pom free outline: rays from HIS label-circle centre; a ray is "free" where HIS outline borders the background
cx, cy, cr = info["pom_circle"]; th = np.radians(np.arange(0, 360, 1.0)); rs = np.arange(30, 160, 0.5)
X = cx + np.cos(th)[:, None] * rs[None]; Y = cy + np.sin(th)[:, None] * rs[None]
def run_r(m):   # first exit radius of the mask along each ray (walking out from r=30)
    o = np.full(len(m), np.nan)
    for i in range(len(m)):
        z = np.nonzero(~m[i])[0]
        if len(z) and z[0] > 0: o[i] = rs[z[0] - 1] + 0.25
    return o
r_his = run_r(ndi.map_coordinates(((HL >= 1) & (HL <= 9)).astype(float), [Y, X], order=0) > 0.5)
pom_end = ndi.map_coordinates((HL == 1).astype(float), [cy + np.sin(th) * (r_his - 1.5), cx + np.cos(th) * (r_his - 1.5)], order=0) > 0.5
free = np.isfinite(r_his) & pom_end
r_mu = run_r(ndi.map_coordinates(alpha, [Y, X], order=1) > 0.5)
def stats(r):
    ok = free & np.isfinite(r); x = cx + np.cos(th[ok]) * r[ok]; y = cy + np.sin(th[ok]) * r[ok]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; a, b, c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; rad = float(np.sqrt(c + a * a + b * b))
    rr = np.where(ok, r, np.nan); m = np.isfinite(rr).astype(float); s = ndi.gaussian_filter1d(np.nan_to_num(rr), 4, mode="wrap") / np.maximum(ndi.gaussian_filter1d(m, 4, mode="wrap"), 1e-3)
    hf = np.where(ok, r - s, np.nan); pk = ok & (hf > np.roll(np.nan_to_num(hf, nan=-99), 1)) & (hf >= np.roll(np.nan_to_num(hf, nan=-99), -1))
    return {"circle_fit_free_arc": [round(float(a), 1), round(float(b), 1), round(rad, 1)], "r_mean_free": round(float(np.nanmean(r[ok])), 1),
            "rough_p90_px": round(float(np.nanpercentile(np.abs(hf[ok]), 90)), 2), "spikes_gt4": int((pk & (hf > 4)).sum()), "spikes_gt8": int((pk & (hf > 8)).sum()), "n": int(ok.sum())}
ok2 = free & np.isfinite(r_mu); e = (r_his - r_mu)[ok2]; A2 = np.c_[np.cos(th[ok2]), np.sin(th[ok2]), np.ones(ok2.sum())]
sh = np.linalg.lstsq(A2, e, rcond=None)[0]
out["pom_outline"] = {"free_deg": int(free.sum()), "HIS": stats(r_his), tag: stats(r_mu), "move_px_dx_dy_dr_to_his": [round(float(v), 1) for v in sh],
                      "mean_abs_gap_px": round(float(np.abs(e).mean()), 2)}
# 2 band under the cuff (12 px under HIS cuff line) - left x330-420, middle x420-640: Lab median (all pixels, like the critic)
LH, LM = lab(HISi), lab(MUi)
def band(L_, x0, x1):
    pts = [L_[int(np.ceil(ycb[x])) + k, x] for x in range(x0, x1) if np.isfinite(ycb[x]) for k in range(12)]
    return [round(float(v), 1) for v in np.median(np.array(pts), 0)] if pts else None
out["under_cuff_Lab"] = {"left_x330_420": {"HIS": band(LH, 330, 420), tag: band(LM, 330, 420)}, "mid_x420_640": {"HIS": band(LH, 420, 640), tag: band(LM, 420, 640)}}
# 3 stripe pale rows: L max over x +-3 (ignores the dark rib grooves), threshold = mid of HIS stripe / cuff medians, longest run y 300-520
def pale_rows(L_):
    thr = 0.5 * (np.median(L_[..., 0][HL == 3]) + np.median(L_[..., 0][HL == 4])); res = {}
    for x in (360, 440, 520, 560, 590, 620, 650, 680):
        col = L_[300:520, x - 3:x + 4, 0].max(1) > thr; l_, n_ = ndi.label(col)
        if not n_: res[x] = None; continue
        sz = ndi.sum(col, l_, range(1, n_ + 1)); k = int(np.argmax(sz)) + 1; ys = np.nonzero(l_ == k)[0]; res[x] = [int(ys.min() + 300), int(ys.max() + 300)]
    return res, round(float(thr), 1)
ph, th_h = pale_rows(LH); pm_, th_m = pale_rows(LM)
out["stripe_pale_rows"] = {"x": list(ph.keys()), "HIS": list(ph.values()), tag: list(pm_.values()), "thr_L": [th_h, th_m],
                           "max_gap_px_x360_650": max((max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(list(ph.values())[:7], list(pm_.values())[:7]) if a and b), default=None)}
json.dump(out, open(OD + "measure/" + tag + "_extra.json", "w"), indent=1); print(json.dumps(out))
if "sheet" in sys.argv[2:]:
    his = Image.fromarray(HISi.astype(np.uint8)); r0 = Image.open(OD + "MU2_composite_1536_r0.png").convert("RGB"); now = Image.fromarray(MUi.astype(np.uint8))
    rows = [((400, 330, 700, 600), 1.6), ((340, 190, 560, 420), 1.6), ((330, 540, 520, 745), 1.8), ((690, 470, 850, 590), 2.2), ((500, 630, 760, 730), 1.8)]
    outr = []
    for box, s in rows:
        tl = [im.crop(box).resize((int((box[2] - box[0]) * s), int((box[3] - box[1]) * s)), Image.LANCZOS) for im in (his, r0, now)]
        rw = Image.new("RGB", (sum(t.width for t in tl) + 20, tl[0].height), (25, 25, 25)); x = 0
        for t in tl: rw.paste(t, (x, 0)); x += t.width + 10
        outr.append(rw)
    Wd = max(r.width for r in outr); sh_ = Image.new("RGB", (Wd, sum(r.height for r in outr) + 10 * len(outr) + 18), (25, 25, 25)); d = ImageDraw.Draw(sh_); y = 18
    for i, l in enumerate(("HIS (approved)", "MU2 r0 (critic REVISE)", "MU2 %s (Blender preview)" % tag)): d.text((4 + i * (outr[0].width // 3), 3), l, fill=(255, 255, 0))
    for r in outr: sh_.paste(r, (0, y)); y += r.height + 10
    if sh_.width > 1500: sh_ = sh_.resize((1500, int(sh_.height * 1500 / sh_.width)), Image.LANCZOS)
    sh_.save(OD + "rev_" + tag + ".jpg", quality=86); print("sheet", OD + "rev_" + tag + ".jpg", sh_.size)
