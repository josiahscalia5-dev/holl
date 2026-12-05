# MG1 step C2 (numpy): pom / crown split around the FITTED pom sphere (step C used the biased step-A centre for the stray test and pushed
# the lower pom back to the crown). pom = (inside 0.92 r) or (lighter pom colour and inside 1.12 r); everything else stays crown.
import json, struct, time, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
R = "C:/Users/josia/thanksgiving/"; SRC = R + "Captures/meshy_1205/src/Meshy_AI_Bubble_Wash_Mascot_Fixed_Stripe_20261205_texture.glb"
OUT = R + "Captures/meshy_1205/mg1/blender/"; WK = R + "Tools/Blender/work/mascot_mg1/"; TX = R + "Captures/meshy_1205/src/tex/"
t0 = time.time(); C = json.load(open(OUT + "C_texture.json"))
b = open(SRC, "rb").read(); n0 = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + n0]); o = 20 + n0
n1 = struct.unpack("<I", b[o:o + 4])[0]; BIN = memoryview(b)[o + 8:o + 8 + n1]
def acc(i):
    a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; st = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; dt = {5126: np.float32, 5125: np.uint32}[a["componentType"]]
    x = np.frombuffer(BIN, dt, a["count"] * nc, st); return x.reshape(a["count"], nc) if nc > 1 else x
pr = js["meshes"][0]["primitives"][0]; P = acc(pr["attributes"]["POSITION"]); Vm = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32)
UV = np.array(acc(pr["attributes"]["TEXCOORD_0"]), np.float32); F = np.array(acc(pr["indices"]), np.int32).reshape(-1, 3); del P, BIN, b
nF = len(F); LB = np.load(WK + "mg1_labels.npz"); REG = LB["REG"].copy()
TEX = np.asarray(Image.open(TX + "basecolor.jpg").convert("RGB")); S = TEX.shape[0]
FC = (Vm[F[:, 0]] + Vm[F[:, 1]] + Vm[F[:, 2]]) / 3
uv = (UV[F[:, 0]] + UV[F[:, 1]] + UV[F[:, 2]]) / 3; FCOL = TEX[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] * S).astype(int), 0, S - 1)].astype(np.float32); del uv
cP = np.array(C["pom_sphere_model"]["centre"]); rP = C["pom_sphere_model"]["r_p50"]
for it in range(2):
    d = np.linalg.norm(FC - cP, axis=1); cand = np.where(((REG == 2) | (REG == 5)) & (d < 1.3 * rP))[0]
    VS = 0.02; q = np.floor(FC[cand] / VS).astype(np.int64); q -= q.min(0); dims = q.max(0) + 3; q += 1
    key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]; uk, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); nv = len(uk)
    sumc = np.stack([np.bincount(inv, FCOL[cand, k], minlength=nv) for k in range(3)], 1); cnt = np.bincount(inv, minlength=nv).astype(np.float64)
    ux = uk // (dims[1] * dims[2]); uy = (uk // dims[2]) % dims[1]; uz = uk % dims[2]; ns = np.zeros_like(sumc); nc_ = np.zeros_like(cnt)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k2 = ((ux + dx) * dims[1] + (uy + dy)) * dims[2] + (uz + dz); j = np.clip(np.searchsorted(uk, k2), 0, nv - 1); ok = uk[j] == k2
                ns[ok] += sumc[j[ok]]; nc_[ok] += cnt[j[ok]]
    fv = ((ns[:, 0] + ns[:, 1]) / 2 / nc_)[inv]; thr = C["pom_split"]["thr_RG"]
    dc = d[cand]; pom = (dc < 0.92 * rP) | ((fv > thr) & (dc < 1.12 * rP))
    REG[cand] = 2; REG[cand[pom]] = 5
    pf = np.where(REG == 5)[0]; Pp = FC[pf].astype(np.float64); Am = np.c_[2 * Pp, np.ones(len(Pp))]; sol = np.linalg.lstsq(Am, (Pp ** 2).sum(1), rcond=None)[0]
    cP = sol[:3]; dP = np.linalg.norm(Pp - cP, axis=1); rP = float(np.percentile(dP, 50))
    print("CHECK it", it, "pom faces", len(pf), "centre", cP.round(4).tolist(), "r50", round(rP, 4), "r95", round(float(np.percentile(dP, 95)), 4), "r05", round(float(np.percentile(dP, 5)), 4), flush=True)
np.savez_compressed(WK + "mg1_labels.npz", REG=REG, FCLS=LB["FCLS"], CL=LB["CL"])
d2 = np.load(WK + "mg1_cluster.npz"); Vc_, Fc_ = d2["V"], d2["F"]; cc = (Vc_[Fc_[:, 0]] + Vc_[Fc_[:, 1]] + Vc_[Fc_[:, 2]]) / 3
tree = cKDTree(FC[::2]); _, ii = tree.query(cc, k=1, workers=2); creg = REG[::2][ii].astype(np.uint8)
np.savez(WK + "mg1_cluster.npz", V=Vc_, UV=d2["UV"], F=Fc_, REG=creg, CL=d2["CL"])
C["pom_split_fix"] = {"faces": int((REG == 5).sum()), "centre_model": cP.round(5).tolist(), "r_p50": round(rP, 5), "r_p95": round(float(np.percentile(dP, 95)), 5), "r_p05": round(float(np.percentile(dP, 5)), 5)}
C["cluster_regions"] = {k: int((creg == i).sum()) for i, k in ((1, "body"), (2, "crown"), (3, "stripe"), (4, "cuff"), (5, "pom"))}
json.dump(C, open(OUT + "C_texture.json", "w"), indent=1); print("CHECK cluster", C["cluster_regions"], "%.0fs" % (time.time() - t0))
