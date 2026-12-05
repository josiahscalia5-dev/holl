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
    pj, W, H = TC.CAMS[cam]; q, z = pj(Vm); Fm = np.asarray(Fm, np.int64); tq = q[Fm]
    # reuse the rasteriser: label = triangle index bucket is not needed; depth comes from a second pass with labels = 1 and a depth image
    m, _ = TC.raster(q, z, Fm, W, H, None)
    # depth: nearest vertex depth splat at full density (good enough for a smooth-surface median comparison on dense meshes)
    xi = np.clip(q[:, 0].astype(int), 0, W - 1); yi = np.clip(q[:, 1].astype(int), 0, H - 1); Z = np.full((H, W), np.inf); np.minimum.at(Z, (yi, xi), z)
    return m, Z
def bump(Z, m, cx, cy, r, px_per_unit):
    H, W = Z.shape; yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - cx, yy - cy)
    Zf = np.where(np.isfinite(Z), Z, np.nan); win = (rr < 3 * r)
    sub = Zf.copy(); sub[~win] = np.nan
    # smooth surface = large-scale median of the depth around the circle (ring 1.4 r .. 2.6 r), fitted as a plane in x, y
    ring = (rr > 1.4 * r) & (rr < 2.6 * r) & np.isfinite(Zf) & m; inner = (rr < 0.7 * r) & np.isfinite(Zf) & m
    if ring.sum() < 50 or inner.sum() < 20: return None
    A = np.c_[xx[ring], yy[ring], np.ones(ring.sum())]; cf = np.linalg.lstsq(A, Zf[ring], rcond=None)[0]
    pred = cf[0] * xx[inner] + cf[1] * yy[inner] + cf[2]; dz = pred - Zf[inner]          # > 0 = closer than the plane = bump toward the camera
    return {"inner_closer_than_ring_plane_px": round(float(np.median(dz)) * px_per_unit, 2), "inner_pixels": int(inner.sum()), "covered_inner_pct": round(100 * float((m & (rr < 0.7 * r)).sum() / max((rr < 0.7 * r).sum(), 1)), 1)}
out = {}
for cam, (cx, cy, r) in (("locked", (541, 674, 31)), ("standalone", (469, 1001, 90))):
    pj, W, H = TC.CAMS[cam]
    # px per depth unit: locked = perspective, depth in camera units -> px via W fx / z; standalone = orthographic, depth in raw model units -> px via k
    for tag, Vm, Fm in (("TR1", V, Ft), ("MG1_body", body[0], body[1])):
        m, Z = zbuf(Vm, Fm, cam)
        if cam == "locked": ppu = TC.W0 * TC.CAM["fx"] / float(np.nanmedian(np.where(np.isfinite(Z), Z, np.nan)))
        else: ppu = TC.KSA
        out.setdefault(cam, {})[tag] = bump(Z, m, cx, cy, r, ppu)
print(json.dumps(out, indent=1)); json.dump(out, open(OUT + "H_tail.json", "w"), indent=1)
