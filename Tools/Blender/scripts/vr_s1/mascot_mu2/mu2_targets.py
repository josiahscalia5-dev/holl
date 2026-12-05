# MU2 (blender:mu2-build 2026-12-04): targets for the Blender build, from HIS part labels (mu2/measure/his_parts.png).
# Writes Tools/Blender/work/mascot_mu2/targets.npz:
#  lab = his labels; idx_body / idx_hat = for every pixel the nearest pixel of HIS outer outline (body group / hat group);
#  ycb = his cuff-bottom curve y(x) (cuff directly above body), stripe polys; ratio = smooth his / it435 linear colour on the body.
import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
R = "C:/Users/josia/thanksgiving/"; M = R + "Captures/meshy_1204/mu2/measure/"; W, H = 1536, 864
L = np.asarray(Image.open(M + "his_parts.png")); info = json.load(open(M + "his_parts_info.json"))
cx, cy, cr = info["pom_circle"]; yy, xx = np.mgrid[0:H, 0:W]
def outer(mask, okbg):
    e = mask & ~ndi.binary_erosion(mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    nb = ndi.binary_dilation(okbg, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    return e & nb
body = np.isin(L, [5, 6, 7, 9]); bodyb = outer(body, ~np.isin(L, [5, 6, 7, 9]) & ~np.isin(L, [1, 2, 3, 4])) & (yy < 712)
hat = np.isin(L, [2, 3, 4]); hatb = outer(hat, L == 0) & (np.hypot(xx - cx, yy - cy) > cr + 8)
def nearest(b):
    _, ind = ndi.distance_transform_edt(~b, return_indices=True); return ind.astype(np.int16)
ycb = np.full(W, np.nan)
for x in range(W):
    col = L[:, x]; c = np.nonzero(col == 4)[0]
    if len(c) and c[-1] + 2 < H and col[c[-1] + 2] in (5, 6): ycb[x] = c[-1] + 0.5
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def ld(p):
    im = Image.open(p).convert("RGB"); return np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), float)
his = lin(ld(R + "Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png"))
a435 = lin(ld(R + "Captures/step1_1130/vr2/it435/compare_0s_unity.png")); L435 = np.asarray(Image.open(M + "it435_parts.png"))
mk = ndi.binary_erosion((L == 5) & (L435 == 5), iterations=3).astype(float)
def nconv(img, m, s): return ndi.gaussian_filter(img * m, s) / np.maximum(ndi.gaussian_filter(m, s), 1e-4)
ratio = np.zeros((H, W, 3), np.float32); wt = ndi.gaussian_filter(mk, 14)
for c in range(3):
    r1 = nconv(his[..., c], mk, 14) / np.maximum(nconv(a435[..., c], mk, 14), 1e-4)
    r2 = nconv(his[..., c], mk, 60) / np.maximum(nconv(a435[..., c], mk, 60), 1e-4)   # wide fallback (extrapolation)
    a = np.clip(wt / 0.25, 0, 1); ratio[..., c] = np.clip(r1 * a + r2 * (1 - a), 0.5, 2.2)
np.savez_compressed(R + "Tools/Blender/work/mascot_mu2/targets.npz", lab=L, idx_body=nearest(bodyb), idx_hat=nearest(hatb), ycb=ycb,
                    stripe_top=np.array(info["stripe_fit"]["top_poly"]), stripe_bot=np.array(info["stripe_fit"]["bot_poly"]),
                    stripe_x=np.array(info["stripe_fit"]["x_range"]), pom=np.array([cx, cy, cr]), ratio=ratio.astype(np.float16), bodyb=bodyb, hatb=hatb)
v = ratio[(L == 5)]; print("ratio body mean", v.mean(0).round(3), "p10/p90 lum", np.percentile(v.mean(1), [10, 90]).round(3))
print("ycb defined x", np.nonzero(~np.isnan(ycb))[0][[0, -1]], "body outline px", bodyb.sum(), "hat outline px", hatb.sum())
for x in (360, 420, 480, 540, 600, 660, 720): print("x", x, "ycb", ycb[x], "stripe top/bot", round(np.polyval(info["stripe_fit"]["top_poly"], x), 1), round(np.polyval(info["stripe_fit"]["bot_poly"], x), 1))
