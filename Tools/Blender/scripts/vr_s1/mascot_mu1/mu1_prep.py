# blender:mu1-build prep (pure numpy / PIL, no Blender): colour targets measured on HIS approved picture + fur-card alpha textures.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_prep.py
import json, os, numpy as np
from PIL import Image, ImageFilter
R = "C:/Users/josia/thanksgiving/"
WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; OUT = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"
os.makedirs(OUT, exist_ok=True)
A = np.asarray(Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB").resize((1536, 864), Image.LANCZOS)).astype(float) / 255
M = np.asarray(Image.open(WK + "mask_approved.png").convert("L")) > 127
mx, mn = A.max(-1), A.min(-1); s = (mx - mn) / (mx + 1e-6); v = mx
d = np.where(mx - mn < 1e-6, 1e-6, mx - mn); r, g, b = A[..., 0], A[..., 1], A[..., 2]
h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
yy, xx = np.mgrid[0:864, 0:1536]
pink = M & (s >= 0.28) & ((h >= 300) | (h < 20)) & (v > 0.45) & (yy > 520)
purple = M & (s >= 0.2) & (h >= 235) & (h < 300)
pale = M & (s < 0.32) & (v > 0.62) & (yy > 360) & (yy < 520) & (xx > 360) & (xx < 720)
cuff = purple & (yy > 470) & (yy < 600); crown = purple & (yy > 330) & (yy < 420) & (xx > 520)
pom = purple & (np.hypot(xx - 483, yy - 314) < 90)
def med(m): return [round(float(x) * 255) for x in np.median(A[m], 0)]
def pct(m, q): L = A[m].mean(1); sel = A[m][(L >= np.percentile(L, q[0])) & (L <= np.percentile(L, q[1]))]; return [round(float(x) * 255) for x in sel.mean(0)]
# pom radial profile: dark core -> bright tips
rr = np.hypot(xx - 483, yy - 314); prof = []
for r0 in range(0, 100, 10):
    m = M & (rr >= r0) & (rr < r0 + 10) & (s >= 0.15) & (h >= 235) & (h < 310)
    if m.sum() > 20: prof.append([r0, med(m)])
T = {"his_pink_body_median": med(pink), "his_pink_body_dark_p10_30": pct(pink, (10, 30)), "his_pink_body_light_p75_95": pct(pink, (75, 95)),
     "his_cuff_median": med(cuff), "his_crown_median": med(crown), "his_stripe_median": med(pale), "his_stripe_px": int(pale.sum()),
     "his_pom_median": med(pom), "his_pom_radial_profile_px_srgb": prof,
     "note": "screen colours (sRGB 0-255) of HIS approved picture inside his mascot mask; albedo targets for the MU1 bakes are derived from these (Blender preview light is roughly neutral; final calibration in Unity)"}
json.dump(T, open(WK + "mu1_targets.json", "w"), indent=1); print(json.dumps(T))
# fur card textures (RGBA, v = 0 root at the bottom row .. 1 tip at the top). Strands live in u 0 .. 0.875, the strip u 0.9 .. 1.0 is solid
# opaque white (cores / tail / foot balls use it so one alpha-clip material serves the whole part).
rng = np.random.default_rng(7)
def card(n, wmin, wmax, lmin, lmax, wav, W=256, H=512, name="card"):
    a = np.zeros((H, W)); c = np.zeros((H, W)); SW = int(W * 0.875)
    ys = np.arange(H)[:, None] / (H - 1); xs = np.arange(W)[None, :]
    for i in range(n):
        x0 = rng.uniform(0.07, 0.93) * SW; L = rng.uniform(lmin, lmax); w0 = rng.uniform(wmin, wmax); ph = rng.uniform(0, 6.3); bend = rng.uniform(-1, 1) * wav
        xc = x0 + bend * ys ** 1.6 * SW * 0.12 + np.sin(ys * 7 + ph) * wav * 3
        t = np.clip(ys / L, 0, 1); wid = w0 * (1 - t) ** 0.85 + 0.6
        prof = np.clip(1 - np.abs(xs - xc) / wid, 0, 1) ** 1.3
        along = np.where(ys <= L, 1.0, 0.0) * (1 - np.clip((t - 0.65) / 0.35, 0, 1) ** 1.5)
        ai = prof * along; gain = rng.uniform(0.82, 1.0)
        c = np.where(ai > a, gain * (0.85 + 0.15 * prof), c); a = np.maximum(a, ai)
    a[:, SW:] = 0; c[:, SW:] = 0; a[:, int(W * 0.9):] = 1; c[:, int(W * 0.9):] = 1
    rgba = np.dstack([c, c, c, a]); im = Image.fromarray((np.flipud(rgba) * 255).astype(np.uint8), "RGBA")
    im.save(OUT + name); return a.mean()
print("body card coverage", card(15, 7, 11, 0.72, 1.0, 1.0, name="MU1_FurCard_body.png"))
print("pom card coverage", card(30, 5, 8, 0.62, 1.0, 1.3, name="MU1_FurCard_pom.png"))
print("DONE prep")
