# blender:mu1-revise r1 texture pass (PIL / numpy / scipy, no Blender), critic fixes 2 + 5:
#  body albedo: low-pass the groom bake (remove detail finer than ~3 texels -> no sandpaper speckle), deepen toward HIS screen pink
#               (critic: -12 % value, less blue); strand detail stays only in the normal map (strength set in mu1_params.json)
#  hat albedo:  stripe texels white -> HIS soft lavender (albedo 172,112,172; screen target 231,190,229), very dark purple texels (crack-like slits at the pom cut) lifted
#  hat AO:      clamped to >= 0.6 (the black rib-groove slits on the crown)
# r0 originals: Captures/meshy_1204/ultra_fluffy/work/r0_backup/ (and work/MU1_Body_albedo_rawbake.png = the raw groom bake)
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_r1_textures.py
import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
R = "C:/Users/josia/thanksgiving/"; WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; OUT = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"
B0 = WK + "r0_backup/"; INFO = {}
# --- body
A = np.asarray(Image.open(WK + "MU1_Body_albedo_rawbake.png").convert("RGB")).astype(float) / 255
L = A.mean(-1); valid = L > 0.03
Lf = np.where(valid, L, 0); wv = ndi.gaussian_filter(valid.astype(float), 4.0); Lb = ndi.gaussian_filter(Lf, 4.0) / np.maximum(wv, 1e-3)
Lb = ndi.median_filter(Lb, 5)
rel = np.clip(Lb / Lb[valid].mean(), 0.3, 2.5) ** 0.30            # only the broad light / shade variation of the groom bake survives
tgt = np.array([216, 100, 148]) / 255                              # HIS screen median 214,97,154 with b* +6 (less blue); r0 was 232,123,173
out = np.clip(tgt[None, None] * rel[..., None], 0, 1); out[~valid] = tgt
Image.fromarray((out * 255).round().astype(np.uint8)).save(OUT + "MU1_Body_albedo.png")
o = out[valid] * 255; hp = (out.mean(-1) - ndi.gaussian_filter(out.mean(-1), 1.0))[valid] * 255
INFO["body"] = {"mean": o.mean(0).round().tolist(), "p10": np.percentile(o, 10, 0).round().tolist(), "p90": np.percentile(o, 90, 0).round().tolist(), "texel_hp1_std": round(float(hp.std()), 2)}
# --- hat albedo
H = np.asarray(Image.open(B0 + "MU1_Hat_albedo.png").convert("RGB")).astype(float) / 255
mx, mn = H.max(-1), H.min(-1); s = (mx - mn) / (mx + 1e-6); pale = (s < 0.45) & (mx > 0.5) & (H[..., 1] > 0.38)
lav = np.array([160, 102, 162]) / 255   # r0 albedo 192,150,187 already rendered near-white (L 94) in the bright preview rig -> deeper + more chroma
Lp = H[pale].mean(-1); relp = (Lp / Lp.mean()) ** 0.8
H2 = H.copy(); H2[pale] = np.clip(lav[None] * relp[:, None], 0, 1)
pur = (~pale) & (mx > 0.02); Lq = H2.mean(-1); floor = 0.55 * np.median(Lq[pur])   # lift crack-dark purple texels to >= 55 % of the median
k = np.where(pur & (Lq < floor), floor / np.maximum(Lq, 1e-3), 1.0); k = np.minimum(k, 4.0); H2 = np.clip(H2 * k[..., None], 0, 1)
Image.fromarray((H2 * 255).round().astype(np.uint8)).save(OUT + "MU1_Hat_albedo.png")
INFO["hat"] = {"pale_texels": int(pale.sum()), "stripe_old_mean": (H[pale].mean(0) * 255).round().tolist(), "stripe_new_mean": (H2[pale].mean(0) * 255).round().tolist(),
               "lifted_dark_texels": int((k > 1).sum())}
# --- hat AO clamp
AO = np.asarray(Image.open(B0 + "MU1_Hat_ao.png").convert("L")).astype(float) / 255
AO2 = np.maximum(AO, 0.6); Image.fromarray((AO2 * 255).round().astype(np.uint8)).convert("RGB").save(OUT + "MU1_Hat_ao.png")
INFO["ao"] = {"old_p5": round(float(np.percentile(AO, 5)), 3), "new_min": round(float(AO2.min()), 3)}
json.dump(INFO, open(WK + "MU1_r1_textures.json", "w"), indent=1); print(json.dumps(INFO))
