# TR1 build K2a (numpy / scipy / PIL): part-level ARM STUB lengthening toward HIS outline (lead 13:35; TR1 covered 44 % of his arm area).
# Body low mesh from the K2 cache -> light Taubin (same as K2) -> the arm stub = the protruding vertex region (vertex vs heavily smoothed body)
# that overlaps his arm (his_parts.png label 6) -> moved along its own protrusion axis with a smooth falloff (no crease, nothing else moves).
# The length is chosen by the silhouette match inside the arm zone at the locked camera (his outline incl. the adjacent body, occluder ignored).
# Writes Tools/Blender/work/mascot_tr1/tr1_k2_arm.npz + Captures/tripo_1205/build/k2a_arm.json; K2 then uses this body.
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi, sparse
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_tr1")
from tr1_common import raster
R = "C:/Users/josia/thanksgiving/"; WK = R + "Tools/Blender/work/mascot_tr1/"; OUT = R + "Captures/tripo_1205/build/"
CAM = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/O3_PARTS.json"))["blender"]["camera"]; W0, H0 = CAM["w"], CAM["h"]
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def proj(P): z = -P[:, 2]; return np.stack([W0 * (0.5 + CAM["fx"] * P[:, 0] / z), H0 * (CAM["cy"] - CAM["fy"] * P[:, 1] / z)], 1), z
C = np.load(WK + "tr1_k2_dec.npz"); V = C["body_V"].astype(np.float64); F = C["body_F"].astype(np.int64); VH = C["hat_V"].astype(np.float64); FH = C["hat_F"].astype(np.int64)
n = len(V); de = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; es = np.sort(de, 1); uk, cnt = np.unique(es, axis=0, return_counts=True)
bv = np.zeros(n, bool); bv[uk[cnt == 1].ravel()] = True; E = uk
A = sparse.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); deg = np.asarray(A.sum(1)).ravel()
Lavg = sparse.diags(1 / np.maximum(deg, 1)) @ A; fr = (~bv)[:, None]
for _ in range(8):                                   # identical to K2's taubin_np(V, F, 8)
    for f in (0.5, -0.53): V = V + f * (Lavg @ V - V) * fr
Vs = V.copy()
for _ in range(60): Vs = Vs + 0.6 * (Lavg @ Vs - Vs) * fr
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
for k in range(3): np.add.at(vn, F[:, k], fn)
vn = nrm(vn); prot = ((V - Vs) * vn).sum(1)
HP = np.asarray(Image.open(R + "Captures/meshy_1204/mu2/measure/his_parts.png")); arm = HP == 6; his = (HP >= 1) & (HP <= 8); care = HP != 9
zone = ndi.binary_dilation(arm, iterations=40)
q, z = proj(V); qi = np.clip(q.round().astype(int), 0, [W0 - 1, H0 - 1]); inz = zone[qi[:, 1], qi[:, 0]]; inarm = arm[qi[:, 1], qi[:, 0]]
thr = np.percentile(prot[inz], 70); cand = inz & (prot > thr)
ke = cand[E[:, 0]] & cand[E[:, 1]]; G = sparse.coo_matrix((np.ones(int(ke.sum())), (E[ke, 0], E[ke, 1])), shape=(n, n))
nc, comp = connected_components(G, directed=False); best, bscore = -1, 0
for cc in np.unique(comp[cand]):
    m = cand & (comp == cc); sc_ = int((m & inarm).sum())
    if sc_ > bscore: best, bscore = cc, sc_
stub = cand & (comp == best); axis = nrm((V - Vs)[stub].mean(0)); c0 = V[stub].mean(0)
rs = float(np.percentile(np.linalg.norm(V[stub] - c0, axis=1), 90)); p_tip = float(np.percentile(prot[stub], 90)); p_root = 0.5 * thr
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
dist = np.linalg.norm(V - c0, axis=1); w = ss((prot - p_root) / max(p_tip - p_root, 1e-6)) * ss((2.2 * rs - dist) / (1.2 * rs))
def score(Vx):
    qq, zz = proj(np.r_[Vx, VH]); m, _ = raster(qq, zz, np.r_[F, FH + len(Vx)], W0, H0)
    mz, hz = m & zone & care, his & zone & care
    return {"zone_iou": round(float((mz & hz).sum() / max((mz | hz).sum(), 1)), 4), "arm_covered_pct": round(100 * float((m & arm).sum() / arm.sum()), 1),
            "spill_px_outside_his_in_zone": int((mz & ~his).sum()), "whole_iou": round(float(((m & care) & (his & care)).sum() / max(((m & care) | (his & care)).sum(), 1)), 4)}
res = []
for dlt in (0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11):
    r_ = score(V + dlt * w[:, None] * axis[None]); r_["delta_cam"] = dlt; r_["delta_px"] = round(dlt * W0 * CAM["fx"] / float(-c0[2]), 1); res.append(r_); print(r_, flush=True)
bi = int(np.argmax([r_["zone_iou"] for r_ in res])); ch = res[bi]
if ch["zone_iou"] - res[0]["zone_iou"] < 0.005: ch = res[0]                      # no meaningful gain -> leave the arm as Tripo made it
Vout = V + ch["delta_cam"] * w[:, None] * axis[None]
moved = np.linalg.norm(Vout - V, axis=1) > 1e-6
np.savez(WK + "tr1_k2_arm.npz", V=Vout.astype(np.float32))
info = {"stub_verts": int(stub.sum()), "moved_verts": int(moved.sum()), "axis_cam": axis.round(4).tolist(), "stub_radius_cam": round(rs, 4), "tries": res, "chosen": ch}
json.dump(info, open(OUT + "k2a_arm.json", "w"), indent=1); print("DONE K2a", json.dumps(ch))
