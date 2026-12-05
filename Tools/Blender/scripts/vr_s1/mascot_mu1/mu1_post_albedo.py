# blender:mu1-build post-process (PIL / numpy, no Blender): the run-3 groom bake gave a dark, speckled ("mangy") body albedo
# (dark base showing between the 70k strands). Keep that bake as work/MU1_Body_albedo_rawbake.png and write a soft plush albedo:
# light blur + luminance-preserving recolour to HIS bright pink with the strand contrast compressed (exponent .45).
# Run: uv run --quiet --python 3.12 --with pillow --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_post_albedo.py
import json, os, shutil, numpy as np
from PIL import Image, ImageFilter
R = "C:/Users/josia/thanksgiving/"; WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; OUT = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"
TG = json.load(open(WK + "mu1_targets.json")); src = WK + "MU1_Body_albedo_rawbake.png"
if not os.path.exists(src): shutil.copy(OUT + "MU1_Body_albedo.png", src)
im = Image.open(src).convert("RGB").filter(ImageFilter.GaussianBlur(1.6)); A = np.asarray(im).astype(float) / 255
L = A.mean(-1); valid = L > 0.03; Lm = L[valid].mean()
tgt = np.array(TG["his_pink_body_light_p75_95"]) / 255 * 0.95
rel = np.clip((L / Lm), 0.2, 3) ** 0.45; out = np.clip(tgt[None, None, :] * rel[..., None], 0, 1); out[~valid] = tgt
Image.fromarray((out * 255).astype(np.uint8)).save(OUT + "MU1_Body_albedo.png")
o = out[valid]; print("raw mean", (A[valid].mean(0) * 255).round(), "new mean", (o.mean(0) * 255).round(), "p10", (np.percentile(o, 10, 0) * 255).round(), "p90", (np.percentile(o, 90, 0) * 255).round())
