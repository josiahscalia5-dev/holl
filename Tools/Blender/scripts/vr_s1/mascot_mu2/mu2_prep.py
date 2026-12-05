# MU2 prep (uv python): MU1 body albedo / normal PNG -> float16 .npy for Blender (rows bottom-up = Blender / UV v order).
import numpy as np
from PIL import Image
R = "C:/Users/josia/thanksgiving/"; A = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"; BL = R + "Tools/Blender/work/mascot_mu2/"
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
alb = np.asarray(Image.open(A + "MU1_Body_albedo.png").convert("RGB"), np.float32)[::-1]
nrm = np.asarray(Image.open(A + "MU1_Body_normal.png").convert("RGB"), np.float32)[::-1] / 255.0
np.save(BL + "mu1_body_albedo_lin.npy", lin(alb).astype(np.float16)); np.save(BL + "mu1_body_normal.npy", nrm.astype(np.float16))
print(alb.shape, nrm.shape, "albedo mean sRGB", alb.reshape(-1, 3).mean(0).round(1))
