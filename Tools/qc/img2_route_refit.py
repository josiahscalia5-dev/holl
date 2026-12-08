"""img2_route_refit.py - HIS IMAGE2 waterway -> the route curve our track needs, with an HONEST camera (owner 12-08 07:54: "Do not merely
tilt the walls or manipulate the camera to imitate curvature").

cam_img2 (all section-1 renders) is yawed 15.4 deg right of the straight track so the straight tunnel's far end lands where his does. Here
the camera looks ALONG the track (yaw 0, like the gameplay camera behind the mascot); its lateral position, height and pitch are fitted so
that HIS near waterway edges (image bottom, where a curve does not show yet) land on OUR real water edges. With that camera his whole
waterway is back-projected onto the water plane: the sideways offset of his waterway centre vs ours at each track distance s = the curve
the gameplay route must get. Measurement only; nothing in the project changes.

Run: uv run --quiet --python 3.12 --with numpy --with opencv-python-headless python -I Tools/qc/img2_route_refit.py <our_render.png> <tag>
Out: Captures/qc/<tag>/ROUTE_REFIT.jpg + route_refit.json
"""
import sys, json, math, os
import numpy as np
import cv2

R = "C:/Users/josia/thanksgiving"
sys.path.insert(0, R + "/Tools/qc")
sys.path.insert(0, R + "/Captures/tunnel_props_1207/scripts")
import img2_route_fit as RF  # noqa: E402  (water_edges, robust_fit, cam_img2 model, IMG2)
import tp_geom as G  # noqa: E402

IW, IH, YW = RF.IW, RF.IH, RF.YW
VFOV = RF.cam["vfov_deg"]
FPX = RF.FPX


def edges_poly(path):
    rows, _ = RF.water_edges(cv2.imread(path))
    cl, _ = RF.robust_fit(rows[:, 0], rows[:, 1])
    cr, _ = RF.robust_fit(rows[:, 0], rows[:, 2])
    return cl, cr, rows[:, 0].min(), rows[:, 0].max()


def cam_basis(s_c, lat, h, pitch_deg, yaw_deg=0.0):
    p, f, r = G.tframe(s_c)
    pos = p + r * lat + np.array([0, 1.0, 0]) * h
    ya = math.radians(yaw_deg)
    fy = f * math.cos(ya) + r * math.sin(ya)
    pa = math.radians(pitch_deg)
    F = G.nrm(fy * math.cos(pa) - np.array([0, 1.0, 0]) * math.sin(pa))
    RR = G.nrm(np.cross([0, 1.0, 0], F))
    U = np.cross(F, RR)
    return pos, F, RR, U


def ground_pts(pos, F, RR, U, xs, ys):
    d = F[None] + RR[None] * ((xs - IW / 2) / FPX)[:, None] - U[None] * ((ys - IH / 2) / FPX)[:, None]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    t = (YW - pos[1]) / np.minimum(d[:, 1], -1e-4)
    return pos[None] + t[:, None] * d


def main():
    ours, tag = sys.argv[1], sys.argv[2]
    od = os.path.join(R, "Captures/qc", tag)
    os.makedirs(od, exist_ok=True)
    s_c = float(RF.cam.get("s_c", 30.65)) if "s_c" in RF.cam else 30.65

    # OUR real water edges: our render was made with cam_img2, so back-projecting it with cam_img2 is exact
    ocl, ocr, oy0, oy1 = edges_poly(ours)
    yy = np.arange(max(oy0, 700), oy1, 5.0)
    C0 = RF.C
    gl = ground_pts(C0, RF.F, RF.RR, RF.U, np.polyval(ocl, yy), yy)
    gr = ground_pts(C0, RF.F, RF.RR, RF.U, np.polyval(ocr, yy), yy)
    our_l = float(np.median(G.track_coords(gl)[:, 1]))
    our_r = float(np.median(G.track_coords(gr)[:, 1]))

    # HIS near edges -> fit an along-track camera (yaw 0) so they land on our edges
    hcl, hcr, hy0, hy1 = edges_poly(RF.IMG2)
    ny = np.arange(max(hy0, 800), hy1, 5.0)
    hxl, hxr = np.polyval(hcl, ny), np.polyval(hcr, ny)
    p0, f0, r0 = G.tframe(s_c)
    best = None
    for pitch in np.arange(0.0, 12.01, 0.5):
        for h in np.arange(0.7, 1.81, 0.05):
            for lat in np.arange(-1.8, 1.01, 0.05):
                pos, F, RR, U = cam_basis(s_c, lat, h, pitch)
                a = ground_pts(pos, F, RR, U, hxl, ny)
                b = ground_pts(pos, F, RR, U, hxr, ny)
                la = (a - p0) @ r0
                lb = (b - p0) @ r0
                err = float(np.mean((la - our_l) ** 2 + (lb - our_r) ** 2))
                if best is None or err < best[0]:
                    best = (err, pitch, h, lat)
    err, pitch, h, lat = best
    pos, F, RR, U = cam_basis(s_c, lat, h, pitch)

    # his whole waterway through that camera
    ay = np.arange(hy0, hy1, 5.0)
    A = ground_pts(pos, F, RR, U, np.polyval(hcl, ay), ay)
    B = ground_pts(pos, F, RR, U, np.polyval(hcr, ay), ay)
    SA, SB = G.track_coords(A), G.track_coords(B)
    our_c = (our_l + our_r) / 2
    prof = []
    for k in range(len(ay)):
        s = (SA[k, 0] + SB[k, 0]) / 2
        cl_ = (SA[k, 1] + SB[k, 1]) / 2
        prof.append(dict(y=float(ay[k]), s=round(float(s), 2), his_l=round(float(SA[k, 1]), 2), his_r=round(float(SB[k, 1]), 2),
                         his_c=round(float(cl_), 2), shift=round(float(cl_ - our_c), 2), width=round(float(np.linalg.norm(B[k] - A[k])), 2)))
    prof.sort(key=lambda q: q["s"])
    out = dict(note=__doc__.split("\n")[0], s_c=s_c, fitted_camera=dict(lat=round(lat, 2), h=round(h, 2), pitch_deg=pitch, yaw_deg=0.0,
               vfov_deg=VFOV, near_fit_rms_m=round(math.sqrt(err), 3)), our_edges=[round(our_l, 2), round(our_r, 2)], profile=prof)
    json.dump(out, open(os.path.join(od, "route_refit.json"), "w"), indent=1)

    # ---- sheet: top view of HIS waterway (honest camera) vs our straight one ----
    TW, TH = 900, 900
    top = np.full((TH, TW, 3), 22, np.uint8)
    s_lo, s_hi = s_c, max(q["s"] for q in prof) + 2
    def tp(s, la):
        return int(TW / 2 + la * 60), int(TH - 50 - (s - s_lo) / (s_hi - s_lo) * (TH - 110))
    for s in range(int(s_lo), int(s_hi) + 1, 2):
        cv2.putText(top, "s %d" % s, (8, tp(s, 0)[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 160), 1)
    for la, col in ((our_l, (0, 170, 255)), (our_r, (0, 170, 255)), (our_c, (0, 120, 200))):
        cv2.line(top, tp(s_lo, la), tp(s_hi, la), col, 2)
    for key, wdt in (("his_l", 2), ("his_r", 2), ("his_c", 4)):
        pts = np.array([tp(q["s"], q[key]) for q in prof], np.int32)
        cv2.polylines(top, [pts], False, (255, 255, 255), wdt, cv2.LINE_AA)
    cv2.putText(top, "TOP VIEW (track metres, 60 px/m; left = -lat)", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.putText(top, "white = HIS waterway via an along-track camera (yaw 0)", (8, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.putText(top, "orange = OUR straight waterway edges; camera lat %.2f h %.2f pitch %.1f (near fit %.2f m)" % (lat, h, pitch, math.sqrt(err)),
                (8, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 170, 255), 1)
    cv2.imwrite(os.path.join(od, "ROUTE_REFIT.jpg"), top, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("fitted along-track camera: lat %.2f h %.2f pitch %.1f  near-edge rms %.3f m; our edges %.2f / %.2f" % (lat, h, pitch, math.sqrt(err), our_l, our_r))
    print("   s    his_c  shift  width")
    for q in prof[::4]:
        print("%5.1f  %6.2f  %5.2f  %5.2f" % (q["s"], q["his_c"], q["shift"], q["width"]))
    print("SHEET", os.path.join(od, "ROUTE_REFIT.jpg"))


if __name__ == "__main__":
    main()
