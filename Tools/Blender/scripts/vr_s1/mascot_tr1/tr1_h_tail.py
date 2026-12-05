# TR1 step H (numpy only): tail puff test with a real z-buffer at the LOCKED camera (his tail circle from his_parts_params: 541, 674, r 31)
# and at HIS standalone camera (his tail = the round puff low centre-left: circle measured on his picture, approx 469, 1001, r 90).
# Bump = how much closer the model surface is inside the circle than the local smooth surface (median-filtered depth), in screen px.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_h_tail.py
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_tr1"); import tr1_common as TC
R = TC.R; OUT = R + "Captures/tripo_1205/inspect/"
REG = json.load(open(OUT + "TR1_register.json")); M = np.array(REG["tr1_world_to_mg1_model"])
d = np.load(OUT + "tr1_mesh.npz"); V = d["co"].astype(np.float64) @ M[:3, :3].T + M[:3, 3]; Ft = d["tris"]; del d
MG = TC.load_mg1(); body = MG["O3_Body"]
def zbuf(Vm, Fm, cam):
    pj, W, H = TC.CAMS[cam]; q, z = pj(Vm); m, _, Z = TC.raster(q, z, Fm, W, H, None, want_depth=True); return m, Z.astype(np.float64)
def find_tail(Z, m, cx, cy, r, ppu):
    """protrusion map = local smooth depth (gaussian 1.2 r) minus depth, in screen px; the strongest protruding blob within 3 r of his tail"""
    H, W = Z.shape; x0, x1, y0, y1 = int(max(cx - 5 * r, 0)), int(min(cx + 5 * r, W)), int(max(cy - 5 * r, 0)), int(min(cy + 5 * r, H))
    z = Z[y0:y1, x0:x1].copy(); mm = m[y0:y1, x0:x1] & np.isfinite(z)
    if mm.sum() < 100: return None
    idx = ndi.distance_transform_edt(~mm, return_distances=False, return_indices=True); zf = z[idx[0], idx[1]]
    sm = ndi.gaussian_filter(zf, sigma=1.2 * r); prot = (sm - zf) * ppu; prot[~mm] = 0
    yy, xx = np.mgrid[y0:y1, x0:x1]; near = np.hypot(xx - cx, yy - cy) < 3 * r
    thr = max(0.25 * float(prot[near & mm].max()), 0.5); lb, n = ndi.label((prot > thr) & near & mm)
    if n == 0: return {"found": False, "max_protrusion_px": round(float(prot[near & mm].max()), 2)}
    best = None
    for i in range(1, n + 1):
        b = lb == i; sc = float(prot[b].sum())
        if best is None or sc > best[0]: best = (sc, i)
    b = lb == best[1]; w = prot[b]; bx = float((xx[b] * w).sum() / w.sum()); by = float((yy[b] * w).sum() / w.sum())
    return {"found": True, "centre_px": [round(bx, 1), round(by, 1)], "offset_from_his_px": [round(bx - cx, 1), round(by - cy, 1)],
            "peak_protrusion_px": round(float(w.max()), 2), "area_px": int(b.sum()), "equiv_radius_px": round(float(np.sqrt(b.sum() / np.pi)), 1)}
out = {}
for cam, (cx, cy, r) in (("locked", (541, 674, 31)), ("standalone", (490, 1017, 88))):
    for tag, Vm, Fm in (("TR1", V, Ft), ("MG1_body", body[0], body[1])):
        m, Z = zbuf(Vm, Fm, cam)
        ppu = (TC.W0 * TC.CAM["fx"] / float(np.median(Z[np.isfinite(Z)]))) if cam == "locked" else TC.KSA
        out.setdefault(cam, {})[tag] = find_tail(Z, m, cx, cy, r, ppu)
out["his_tail_circles_px"] = {"locked": [541, 674, 31], "standalone": [490, 1017, 88], "note": "locked = his_parts_params.json; standalone = read off his picture (ball x 402-578, y 932-1102)"}
print(json.dumps(out, indent=1)); json.dump(out, open(OUT + "H_tail.json", "w"), indent=1)
