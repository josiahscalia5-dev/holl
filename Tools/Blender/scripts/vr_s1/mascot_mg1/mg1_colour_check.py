# MG1: per-part colour check of a locked-camera composite vs HIS, sampled inside HIS part labels (eroded) - registration is close (IoU 0.89).
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/meshy_1205/mg1/blender/"
comp = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float); his = np.asarray(Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB")).astype(float)
lab = np.asarray(Image.open(R + "Captures/meshy_1204/mu2/measure/his_parts.png"))
def to_lab(c):
    c = c / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089]); f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
out = {}
for k, nm in ((1, "pom"), (2, "crown"), (3, "stripe"), (4, "cuff"), (5, "body"), (6, "arm"), (7, "tail")):
    m = ndi.binary_erosion(lab == k, iterations=6 if k < 6 else 3)
    if m.sum() < 50: continue
    a, b = np.median(comp[m], 0), np.median(his[m], 0); la, lb = to_lab(a), to_lab(b)
    hp = lambda img: float(np.std((img[..., 0] - ndi.gaussian_filter(img[..., 0], 1.0))[m]))
    out[nm] = {"mine_srgb": a.round(1).tolist(), "his_srgb": b.round(1).tolist(), "mine_lab": la.round(1).tolist(), "his_lab": lb.round(1).tolist(),
               "ratio_his_over_mine": (b / np.maximum(a, 1)).round(3).tolist(), "grain_hp1_mine": round(hp(comp), 2), "grain_hp1_his": round(hp(his), 2)}
json.dump(out, open(OUT + "measure/" + (sys.argv[2] if len(sys.argv) > 2 else "colour_check") + ".json", "w"), indent=1)
for k, v in out.items(): print(k, "mine", v["mine_srgb"], "his", v["his_srgb"], "Lab", v["mine_lab"], v["his_lab"], "grain", v["grain_hp1_mine"], v["grain_hp1_his"])
