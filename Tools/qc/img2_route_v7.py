"""img2_route_v7.py - FIT the curved route v7 to HIS IMAGE2 in image space (owner 12-08 08:12: reuse the curvature measurements, treat
radius ~50 m / bend ~4 m ahead / ~2.8 m left at 16 m as ESTIMATES and verify them against his approved reference; no camera tricks).

What is matched (all in his 1672 x 941 IMAGE2 pixels, nothing manipulated):
  1 HIS waterway: the inner edges of both pink banks per row (img2_route_fit.water_edges on IMAGE2), vs OUR slide edges (cfg_it604
    slide edges L / R) swept along the candidate route and projected through an HONEST camera (on the route at s 30.65, yaw 0 = looking
    along the local track tangent like the gameplay camera; only its sideways offset, height and pitch are free).
  2 near anchors that round 6 traced onto HIS image through cam_img2: his 11 stars, the near arch ring at s 34.6, the porthole centre.
    Their cam_img2 projections = where they are in HIS image; the candidate must put them there through the honest camera after the
    route bend (the fake s5b shell shear is removed: stars are taken at their true drum positions).
Model: Route.from_params(a, b, D1, d, D2) (Tools/qc/route_v7_geom.py); minimum radius >= 15 m (gameplay safety).
Run:  uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python -I Tools/qc/img2_route_v7.py [tag] [--write]
Out:  Captures/qc/<tag>/route_v7_fit.json + ROUTE_V7_FIT.jpg; with --write also Captures/step1_1130/layout/v7/layout.json (v6 untouched).
"""
import sys, json, math, os, runpy
import numpy as np
import cv2
from scipy.optimize import least_squares

R = "C:/Users/josia/thanksgiving"
sys.path.insert(0, R + "/Tools/qc")
sys.path.insert(0, R + "/Captures/tunnel_props_1207/scripts")
import img2_route_fit as RF  # noqa: E402
import tp_geom as G  # noqa: E402
import route_v7_geom as RV  # noqa: E402

TAG = next((a for a in sys.argv[1:] if not a.startswith("--")), "tun_route_v7")
OD = os.path.join(R, "Captures/qc", TAG); os.makedirs(OD, exist_ok=True)
IW, IH, FPX = RF.IW, RF.IH, RF.FPX
S_C = 30.65
HWS = runpy.run_path(R + "/Captures/umodeler_1207/newstart_2p83/pass603/proj603.py")["HWS"]
EE = json.load(open(R + "/Captures/tunnel3d_1207/work/v8/cfg_it604.json", encoding="utf-8"))["slide"]["edges"]
T8O = json.load(open(R + "/Captures/tunnel_section1_1207/T8_OVR_s6.json", encoding="utf-8"))
TPO = json.load(open(R + "/Captures/tunnel_section1_1207/TP_OVR_s6.json", encoding="utf-8"))
CAM2 = (RF.C, RF.F, RF.RR, RF.U)

# ---------------------------------------------------------------- HIS waterway edges (rows kept by the robust fit)
IMG2 = cv2.imread(RF.IMG2)
rows, _ = RF.water_edges(IMG2)
hy, hxl, hxr = rows[:, 0], rows[:, 1], rows[:, 2]
cl, kl = RF.robust_fit(hy, hxl); cr, kr = RF.robust_fit(hy, hxr)
HY_L, HX_L, HY_R, HX_R = hy[kl], hxl[kl], hy[kr], hxr[kr]
print("his edge rows: L %d (y %d..%d)  R %d (y %d..%d)" % (len(HY_L), HY_L.min(), HY_L.max(), len(HY_R), HY_R.min(), HY_R.max()))

# ---------------------------------------------------------------- our slide edges along s
SE = np.arange(S_C + 0.8, 170.0, 0.05)
LAT_L = np.array([HWS(EE["L"], s) for s in SE]); LAT_R = np.array([HWS(EE["R"], s) for s in SE])
Z0 = np.zeros_like(SE)


def x_at_rows(x, y, z, Y):
    ok = z > 0.3; x, y = x[ok], y[ok]
    if len(y) < 3: return np.full(len(Y), np.nan)
    bad = np.flatnonzero(np.diff(y) >= 0); n = bad[0] + 1 if len(bad) else len(y)
    x, y = x[:n], y[:n]
    return np.interp(Y, y[::-1], x[::-1], left=np.nan, right=np.nan)


def edges(route, cam):
    xl, yl, zl = RV.project(route.TP(SE, LAT_L, Z0), cam, FPX, IW, IH)
    xr, yr, zr = RV.project(route.TP(SE, LAT_R, Z0), cam, FPX, IW, IH)
    return (xl, yl, zl), (xr, yr, zr)


# ---------------------------------------------------------------- anchors traced in round 6 (targets = their cam_img2 projections)
BEND = T8O["bend"]


def bend_disp(s, th):
    e = (1.0 - G.sstep(BEND["s2"], BEND["s3"], s)) if "s3" in BEND else 1.0
    return BEND["dmax"] * G.sstep(BEND["s0"], BEND["s1"], s) * G.sstep(BEND["th_a"], BEND["th_b"], th) * e


ANC = []    # name, built position (r6, v6 world incl. shear), true position (no shear), weight
for k, q in enumerate(T8O["stars_explicit"]):
    A, r, f = G.axis(q["s"]); Xu = A + G.Dir(r, q["th"]) * (G.Rw(q["s"]) - T8O["star"]["standoff"])
    ANC.append(("star_%s_s%.1f" % (q["kind"], q["s"]), Xu - r * bend_disp(q["s"], q["th"]), Xu, 1.0))
for th in (0, 20, 45, 70, 90, 110):
    A, r, f = G.axis(34.6); X = A + G.Dir(r, th) * (G.Rw(34.6) - 0.12)
    ANC.append(("arch34.6_th%d" % th, X, X, 1.0))
po = TPO["porthole"]["xform"]; X = G.TP(po["s"], po["lat"], po["h"])
ANC.append(("porthole_centre", X, X, 2.0))
TGT = []
for nm, Xb, Xu, w in ANC:
    tx, ty, tz = RV.project(Xb, CAM2, FPX, IW, IH); TGT.append((float(tx[0]), float(ty[0])))
TGT = np.array(TGT); XU = np.array([a[2] for a in ANC]); WANC = np.array([a[3] for a in ANC])
IN_IMG = (TGT[:, 0] > -150) & (TGT[:, 0] < IW + 150) & (TGT[:, 1] > -150) & (TGT[:, 1] < IH + 150)


def anchor_xy(route, cam):
    X7, _ = RV.deform_points(XU, route); x, y, z = RV.project(X7, cam, FPX, IW, IH); return x, y


WA = float(os.environ.get("RV7_WA", "1.5"))
RMIN = float(os.environ.get("RV7_RMIN", "15"))


def unpack(p, fixed=None):
    if fixed is not None: return fixed + list(p)
    return list(p)


def build(p8):
    a, ba, D1, db, D2, lat, h, pitch = p8
    route = RV.Route.from_params(a, a + ba, D1, a + ba + db, D2)
    return route, RV.cam_basis(route, S_C, lat, h, pitch)


def residuals(p8, wa=WA):
    a, ba, D1, db, D2, lat, h, pitch = p8
    route, cam = build(p8)
    (xl, yl, zl), (xr, yr, zr) = edges(route, cam)
    rl = np.nan_to_num(x_at_rows(xl, yl, zl, HY_L) - HX_L, nan=60.0)
    rr = np.nan_to_num(x_at_rows(xr, yr, zr, HY_R) - HX_R, nan=60.0)
    ax, ay = anchor_xy(route, cam)
    ra = np.r_[(ax - TGT[:, 0])[IN_IMG] * WANC[IN_IMG], (ay - TGT[:, 1])[IN_IMG] * WANC[IN_IMG]] * wa
    r1 = ba / (1.5 * max(math.radians(abs(D1)), 1e-6)); r2 = db / (1.5 * max(math.radians(abs(D2)), 1e-6))
    pen = np.array([max(0.0, RMIN - r1) * 40.0, max(0.0, RMIN - r2) * 40.0])
    return np.r_[rl, rr, ra, pen]


def stats(p8):
    route, cam = build(p8)
    (xl, yl, zl), (xr, yr, zr) = edges(route, cam)
    el = x_at_rows(xl, yl, zl, HY_L) - HX_L; er = x_at_rows(xr, yr, zr, HY_R) - HX_R
    ax, ay = anchor_xy(route, cam); da = np.hypot(ax - TGT[:, 0], ay - TGT[:, 1])[IN_IMG]
    k = route.curvature(); m = (RV.SG > 28) & (RV.SG < 110)
    disp = {}
    for ahead in (4, 8, 12, 16, 24):
        s = S_C + ahead; P7 = route.frame(np.array([s]))[0][0]
        P6, F6, R6 = RV.V6.frame(np.array([s])); disp["%dm" % ahead] = round(float((P7 - P6[0]) @ R6[0]), 2)
    return dict(edge_L_med_px=round(float(np.nanmedian(np.abs(el))), 1), edge_L_p90_px=round(float(np.nanpercentile(np.abs(el), 90)), 1),
                edge_R_med_px=round(float(np.nanmedian(np.abs(er))), 1), edge_R_p90_px=round(float(np.nanpercentile(np.abs(er), 90)), 1),
                edge_nan=int(np.isnan(el).sum() + np.isnan(er).sum()),
                anchors_med_px=round(float(np.median(da)), 1), anchors_p90_px=round(float(np.percentile(da, 90)), 1),
                r_min_m=round(float(1.0 / max(np.abs(k[m]).max(), 1e-6)), 1),
                heading_change_deg=round(float(route.heading_deg()[RV.SG > 120][0] - route.heading_deg()[np.searchsorted(RV.SG, 28.0)]), 1),
                lateral_vs_v6_ahead_of_camera_m=disp)


def fit(x0, lo, hi, free, base, wa=WA):
    """least squares over the free parameter indices; the rest fixed at base"""
    def f(q):
        p = list(base); [p.__setitem__(i, v) for i, v in zip(free, q)]; return residuals(p, wa)
    r = least_squares(f, [x0[i] for i in free], bounds=([lo[i] for i in free], [hi[i] for i in free]), loss="soft_l1", f_scale=12.0,
                      diff_step=1e-3, max_nfev=400)
    p = list(base); [p.__setitem__(i, v) for i, v in zip(free, r.x)]
    return p, float(np.sqrt(np.mean(r.fun ** 2)))


LO = [29.0, 1.5, 0.0, 1.0, -10.0, -1.6, 0.5, -6.0]
HI = [38.0, 22.0, 35.0, 45.0, 25.0, 1.6, 2.0, 12.0]
CAMI = [5, 6, 7]
res = {}

# A) today's straight route, honest camera refit (= what removing the yaw trick alone gives)
pA, eA = fit([33, 5, 0, 5, 0, 0.0, 1.05, 0.5], LO, HI, CAMI, [33, 5, 0, 5, 0, 0.0, 1.05, 0.5])
res["A_straight_v6_honest_camera"] = dict(params=pA, rms=eA, **stats(pA))
# B) the estimate he was given (radius ~50 m from ~4 m ahead of the camera): smoothstep turn s 34.65 -> 52.1 of 20 deg, camera refit
pB, eB = fit([34.65, 17.45, 20.0, 5, 0, 0.0, 1.05, 0.5], LO, HI, CAMI, [34.65, 17.45, 20.0, 5, 0, 0.0, 1.05, 0.5])
res["B_estimate_R50_from_4m"] = dict(params=pB, rms=eB, **stats(pB))
# C) full fit (route + camera), multi-start
best = None
for a0 in (30.0, 32.0, 34.0):
    for D10 in (12.0, 18.0):
        for ba0 in (4.0, 9.0):
            x0 = [a0, ba0, D10, 10.0, 4.0, 0.0, 1.05, 0.5]
            p, e = fit(x0, LO, HI, list(range(8)), x0)
            if best is None or e < best[1]: best = (p, e)
pC, eC = best
res["C_fit_route_and_camera"] = dict(params=pC, rms=eC, **stats(pC))
# D) water edges only (anchors weight 0) from C - shows how much the anchors pull
pD, eD = fit(pC, LO, HI, list(range(8)), pC, wa=0.0)
res["D_fit_water_only"] = dict(params=pD, rms=eD, **stats(pD))
names = ["a", "b-a", "D1_deg", "d-b", "D2_deg", "cam_lat", "cam_h", "cam_pitch_down"]
for k, v in res.items():
    v["params"] = {n: round(float(x), 3) for n, x in zip(names, v["params"])}
    print(k, json.dumps(v))

# ---------------------------------------------------------------- sheet: IMAGE2 + edges / anchors, and a top view
def draw(img, p8, col, lw=3, anchors=True):
    route, cam = build(p8)
    (xl, yl, zl), (xr, yr, zr) = edges(route, cam)
    for x, y, z in ((xl, yl, zl), (xr, yr, zr)):
        ok = (z > 0.3) & (y > 0) & (y < IH) & (x > -2000) & (x < IW + 2000)
        pts = np.stack([x[ok], y[ok]], 1).astype(np.int32)
        if len(pts) > 1: cv2.polylines(img, [pts], False, col, lw, cv2.LINE_AA)
    if anchors:
        ax, ay = anchor_xy(route, cam)
        for (tx, ty), mx, my, ok in zip(TGT, ax, ay, IN_IMG):
            if not ok: continue
            cv2.line(img, (int(tx), int(ty)), (int(mx), int(my)), col, 1, cv2.LINE_AA)
            cv2.drawMarker(img, (int(mx), int(my)), col, cv2.MARKER_TILTED_CROSS, 14, 2)


ov = IMG2.copy()
for (y_, x_) in zip(HY_L, HX_L): cv2.circle(ov, (int(x_), int(y_)), 2, (255, 255, 255), -1)
for (y_, x_) in zip(HY_R, HX_R): cv2.circle(ov, (int(x_), int(y_)), 2, (255, 255, 255), -1)
for (tx, ty), ok in zip(TGT, IN_IMG):
    if ok: cv2.circle(ov, (int(tx), int(ty)), 9, (255, 255, 255), 2, cv2.LINE_AA)
draw(ov, list(res["A_straight_v6_honest_camera"]["params"].values()), (0, 170, 255), 2)
draw(ov, list(res["C_fit_route_and_camera"]["params"].values()), (60, 255, 60), 3)
cv2.rectangle(ov, (0, 0), (IW, 96), (20, 20, 20), -1)
cv2.putText(ov, "IMAGE2 + white dots = HIS bank edges, white rings = his traced stars / near arch / porthole", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2, cv2.LINE_AA)
cv2.putText(ov, "orange = today's STRAIGHT route through the honest camera (no yaw trick)", (14, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 170, 255), 2, cv2.LINE_AA)
cv2.putText(ov, "green = FITTED curved route v7 (same honest camera model)", (14, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (60, 255, 60), 2, cv2.LINE_AA)

TW, TH = 760, IH
top = np.full((TH, TW, 3), 22, np.uint8)
s_lo, s_hi = 24.0, 96.0
sc_ = (TH - 80) / (s_hi - s_lo)
c0 = RV.V6.frame(np.array([S_C]))[0][0]


def tp(X):
    return int(TW / 2 + (X[0] - c0[0]) * sc_), int(TH - 40 - (X[2] - c0[2] + S_C - s_lo) * sc_)


for s in range(int(s_lo), int(s_hi) + 1, 4):
    P = RV.V6.frame(np.array([float(s)]))[0][0]
    cv2.putText(top, "s %d" % s, (6, tp(P)[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (150, 150, 160), 1)
for route, col in ((RV.V6, (0, 170, 255)), (build(list(res["C_fit_route_and_camera"]["params"].values()))[0], (60, 255, 60))):
    ss = np.arange(s_lo, s_hi, 0.25)
    for lat, w in ((0.0, 2), (-2.12, 1), (2.12, 1), (-1.35, 1), (1.0, 1)):
        pts = np.array([tp(X) for X in route.TP(ss, np.full(len(ss), lat), np.zeros(len(ss)))], np.int32)
        cv2.polylines(top, [pts], False, col, w, cv2.LINE_AA)
pc = build(list(res["C_fit_route_and_camera"]["params"].values()))
cv2.drawMarker(top, tp(pc[1][0]), (255, 255, 255), cv2.MARKER_TRIANGLE_UP, 14, 2)
cv2.putText(top, "TOP VIEW (world metres): orange = v6 today, green = v7 fitted", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
cv2.putText(top, "centre line, water edges, drum wall (r 2.12); triangle = camera", (8, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
sheet = np.concatenate([ov, top], 1)
cv2.imwrite(os.path.join(OD, "ROUTE_V7_FIT.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 86])
out = dict(note=__doc__.split("\n")[0], s_c=S_C, image=[IW, IH], vfov_deg=RF.cam["vfov_deg"], his_edge_rows=[int(len(HY_L)), int(len(HY_R))],
           anchors=[a[0] for a, ok in zip(ANC, IN_IMG) if ok], weight_anchors=WA, r_min_limit=RMIN, results=res)
json.dump(out, open(os.path.join(OD, "route_v7_fit.json"), "w"), indent=1)
print("SHEET", os.path.join(OD, "ROUTE_V7_FIT.jpg"))

if "--write" in sys.argv:
    PICK = {"C": "C_fit_route_and_camera", "D": "D_fit_water_only"}[os.environ.get("RV7_PICK", "D")]
    p = list(res[PICK]["params"].values())
    route = RV.Route.from_params(p[0], p[0] + p[1], p[2], p[0] + p[1] + p[3], p[4])
    os.makedirs(R + "/Captures/step1_1130/layout/v7", exist_ok=True)
    st = res[PICK]
    print("writing layout v7 from", PICK)
    dev, _ = RV.write_layout_v7(route, R + "/Captures/step1_1130/layout/v7/layout.json",
                                "v7 (lead 294159bc, 2026-12-08, owner 08:12 'curved layout as a separate protected version'): v6 + a LEFT bend fitted "
                                "to HIS IMAGE2 waterway + round-6 traced anchors through an honest along-track camera (Tools/qc/img2_route_v7.py); v6 kept",
                                extra=dict(camera=dict(s_c=S_C, lat=p[5], h=p[6], pitch_down=p[7], yaw=0.0, vfov=RF.cam["vfov_deg"]),
                                           r_min_m=st["r_min_m"], heading_change_deg=st["heading_change_deg"],
                                           lateral_vs_v6=st["lateral_vs_v6_ahead_of_camera_m"]))
    print("LAYOUT v7 written; knot re-interpolation max deviation %.4f m" % dev)
