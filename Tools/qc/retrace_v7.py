"""retrace_v7.py - re-place the round-6 traced details on the CURVED route v7 (owner 12-08 ~08:55: "one focused, measurement-driven correction
pass using the existing round 6 assets on the new curved layout v7 ... Correct the positioning ... of every object along the curved route").

Round 6 traced his details onto IMAGE2 through cam_img2 (camera turned 15.4 deg, straight route). Their image positions there = where they are in
HIS image. Here every detail is re-traced: the pixel of its round-6 centre (cam_img2) is cast through the HONEST camera (layout v7 route_v7.camera,
looking along the curved track) onto the same kind of support:
  stars + porthole  -> the drum wall cylinder (same radius), size scaled so the apparent size stays;  porthole + coins also keep their view angle
  tube bases        -> the same height above the track;   bubbles + side coins -> the same distance from the camera (same apparent size)
and the hit point is written back as BUILDER PARAMETERS in track coordinates (s, lat, h) - the builders then place them on v6 and the v6 -> v7 map
bends them onto the curve (section1_render_v7.py; the same map for the Unity scene copy).
Out: Captures/tunnel_section1_1207/T8_OVR_s7.json + TP_OVR_s7.json (from the s6v7 overrides), Captures/tunnel_section1_1207/v7/retrace_s7.json.
Run: uv run --quiet --python 3.12 --with numpy --with opencv-python-headless python -I Tools/qc/retrace_v7.py
"""
import sys, json, math, copy
import numpy as np

R = "C:/Users/josia/thanksgiving"
sys.path.insert(0, R + "/Tools/qc"); sys.path.insert(0, R + "/Captures/tunnel_props_1207/scripts")
import img2_route_fit as RF  # noqa: E402  (cam_img2 basis C, F, RR, U; FPX; IW, IH)
import tp_geom as G  # noqa: E402  (v6 TP / axis / Rw / Dir)
import route_v7_geom as RV  # noqa: E402

H = R + "/Captures/tunnel_section1_1207"
TDS = 12.6                                            # TP_DS of the round-6 props build (tubes / bubbles s are stored without it)
T8 = json.load(open(H + "/T8_OVR_s6v7.json", encoding="utf-8")); TP = json.load(open(H + "/TP_OVR_s6v7.json", encoding="utf-8"))
T8R6 = json.load(open(H + "/T8_OVR_s6.json", encoding="utf-8"))
LAY = json.load(open(R + "/Captures/step1_1130/layout/v7/layout.json", encoding="utf-8")); CAMP = LAY["route_v7"]["camera"]
route = RV.Route.from_layout(R + "/Captures/step1_1130/layout/v7/layout.json")
IW, IH, FPX = RF.IW, RF.IH, RF.FPX
C2 = (RF.C, RF.F, RF.RR, RF.U)
CH = RV.cam_basis(route, CAMP["s_c"], CAMP["lat"], CAMP["h"], CAMP["pitch_down"], 0.0)
HAX = 1.0                                             # drum axis height above the track for s > 18.5 (t7 / t8 near_offset fades out)


def proj(X, cam):
    x, y, z = RV.project(np.asarray(X, float)[None], cam, FPX, IW, IH); return float(x[0]), float(y[0]), float(z[0])


def ray(px, py, cam):
    pos, F, RR, U = cam; d = F + RR * (px - IW / 2) / FPX - U * (py - IH / 2) / FPX; return pos, d / np.linalg.norm(d)


def tc7(X): return RV.route_coords(np.asarray(X, float)[None], route)[0]       # v7 world -> (s, lat, h)


def hit(pos, d, f, t0=0.4, t1=40.0, dt=0.05):
    """first t along the ray with f(track coords) = 0 (scan + bisection)"""
    ts = np.arange(t0, t1, dt); prev = None
    for t in ts:
        v = f(tc7(pos + d * t))
        if prev is not None and np.sign(v) != np.sign(prev[1]):
            a, b, fa = prev[0], t, prev[1]
            for _ in range(30):
                m = 0.5 * (a + b); fm = f(tc7(pos + d * m))
                if np.sign(fm) == np.sign(fa): a, fa = m, fm
                else: b = m
            t = 0.5 * (a + b); return t, tc7(pos + d * t)
        prev = (t, v)
    return None, None


def az_to_cam(Xw, cam_pos, frame_route, s):
    """azimuth (deg) of the direction object -> camera in the local track frame at s (atan2(v.r, v.f))"""
    P, F, Rr = frame_route.frame(np.array([s])); v = np.asarray(cam_pos) - np.asarray(Xw); v[1] = 0
    return math.degrees(math.atan2(float(v @ Rr[0]), float(v @ F[0])))


def bend6(s, th):
    b = T8R6["bend"]; e = (1.0 - G.sstep(b["s2"], b["s3"], s)) if "s3" in b else 1.0
    return b["dmax"] * G.sstep(b["s0"], b["s1"], s) * G.sstep(b["th_a"], b["th_b"], th) * e


rep = {"camera_honest": CAMP, "items": []}
# ------------------------------------------------------------------ stars (his 11, traced in round 6 on the leaning wall)
T8n = copy.deepcopy(T8); new_stars = []
for q in T8["stars_explicit"]:
    s, th = q["s"], q["th"]; A, r, f = G.axis(s); rho = G.Rw(s) - T8["star"]["standoff"]
    X6 = A + G.Dir(r, th) * rho - r * bend6(s, th)                     # where it was in round 6 (sheared wall)
    tx, ty, d_old = proj(X6, C2)
    pos, d = ray(tx, ty, CH)
    t, c = hit(pos, d, lambda c: math.hypot(c[1], c[2] - HAX) - rho)
    if t is None: new_stars.append(q); rep["items"].append(dict(item="star", s=s, th=th, result="no hit - kept")); continue
    th_n = math.degrees(math.atan2(c[2] - HAX, c[1])); q2 = dict(q, s=round(float(c[0]), 3), th=round(th_n, 2), ro=round(q["ro"] * t / np.linalg.norm(X6 - RF.C), 3))
    new_stars.append(q2); rep["items"].append(dict(item="star_" + q["kind"], target_px=[round(tx), round(ty)], old=[s, th, q["ro"]], new=[q2["s"], q2["th"], q2["ro"]]))
T8n["stars_explicit"] = new_stars

# ------------------------------------------------------------------ porthole (+ its wall hole, niche, plate move with it)
TPn = copy.deepcopy(TP)
xf = TP["porthole"]["xform"]; X6 = G.TP(xf["s"], xf["lat"], xf["h"]); tx, ty, _ = proj(X6, C2)
rho = math.hypot(xf["lat"], xf["h"] - HAX); th_old = math.degrees(math.atan2(xf["h"] - HAX, xf["lat"]))
pos, d = ray(tx, ty, CH); t, c = hit(pos, d, lambda c: math.hypot(c[1], c[2] - HAX) - rho)
X7 = route.TP(np.array([c[0]]), np.array([c[1]]), np.array([c[2]]))[0]
k = t / np.linalg.norm(X6 - RF.C)
dyaw = az_to_cam(X7, CH[0], route, c[0]) - az_to_cam(X6, RF.C, RV.V6, xf["s"])
th_new = math.degrees(math.atan2(c[2] - HAX, c[1]))
TPn["porthole"]["xform"] = dict(xf, s=round(float(c[0]), 3), lat=round(float(c[1]), 3), h=round(float(c[2]), 3), yaw_deg=round(xf["yaw_deg"] + dyaw, 2),
                                scale=round(xf["scale"] * k, 3))
ds, dth = float(c[0]) - xf["s"], th_new - th_old


def shift_range(a, b, d, cen, kk): return [round(cen + d + (a - cen) * kk, 3), round(cen + d + (b - cen) * kk, 3)]


nz = TP["porthole"]["niche"]; s0, s1 = shift_range(nz["s0"], nz["s1"], ds, xf["s"], k); t0, t1 = shift_range(nz["th0"], nz["th1"], dth, th_old, k)
TPn["porthole"]["niche"] = dict(nz, s0=s0, s1=s1, th0=t0, th1=t1)
hs = []
for h_ in T8["holes"]:
    a, b = shift_range(h_[0], h_[1], ds, xf["s"], k); c_, d_ = shift_range(h_[2], h_[3], dth, th_old, k); hs.append([a, b, c_, d_])
T8n["holes"] = hs
rep["items"].append(dict(item="porthole", target_px=[round(tx), round(ty)], old=[xf["s"], xf["lat"], xf["h"], xf["yaw_deg"], xf["scale"]],
                         new=list(TPn["porthole"]["xform"].values()), d_s=round(ds, 3), d_theta=round(dth, 2), hole=hs, niche=[s0, s1, t0, t1]))

# ------------------------------------------------------------------ tubes (base point on the platform, 0.3 m up; s stored without TP_DS)
for key in ("A", "B"):
    tb = TP["tubes"][key]; s_act = tb["s"] + TDS; X6 = G.TP(s_act, tb["lat"], 0.3); tx, ty, _ = proj(X6, C2)
    pos, d = ray(tx, ty, CH); t, c = hit(pos, d, lambda c: c[2] - 0.3)
    TPn["tubes"][key] = dict(tb, s=round(float(c[0]) - TDS, 3), lat=round(float(c[1]), 3))
    rep["items"].append(dict(item="tube_" + key, target_px=[round(tx), round(ty)], old=[s_act, tb["lat"]], new=[round(float(c[0]), 3), round(float(c[1]), 3)]))

# ------------------------------------------------------------------ bubbles + side coins: same distance from the camera along the honest ray
nb = []
for b in TP["bubbles"]:
    s_act = b["s"] + TDS; X6 = G.TP(s_act, b["lat"], b["h"]); tx, ty, _ = proj(X6, C2); dist = float(np.linalg.norm(X6 - RF.C))
    pos, d = ray(tx, ty, CH); c = tc7(pos + d * dist)
    nb.append(dict(b, s=round(float(c[0]) - TDS, 3), lat=round(float(c[1]), 3), h=round(float(c[2]), 3)))
    rep["items"].append(dict(item="bubble", target_px=[round(tx), round(ty)], old=[s_act, b["lat"], b["h"]], new=[round(float(c[0]), 3), nb[-1]["lat"], nb[-1]["h"]]))
TPn["bubbles"] = nb
nc = []
for cl in TP["coins_deco"]["list"]:
    s_, lat_, h_, Rr, yaw = cl[:5]; X6 = G.TP(s_, lat_, h_); tx, ty, _ = proj(X6, C2); dist = float(np.linalg.norm(X6 - RF.C))
    pos, d = ray(tx, ty, CH); c = tc7(pos + d * dist); X7 = route.TP(np.array([c[0]]), np.array([c[1]]), np.array([c[2]]))[0]
    dyaw = az_to_cam(X7, CH[0], route, c[0]) - az_to_cam(X6, RF.C, RV.V6, s_)
    sg = 1.0 if lat_ > 0 else -1.0
    nc.append([round(float(c[0]), 3), round(float(c[1]), 3), round(float(c[2]), 3), Rr, round(yaw + sg * dyaw, 1)] + list(cl[5:]))
    rep["items"].append(dict(item="coin", target_px=[round(tx), round(ty)], old=cl[:5], new=nc[-1][:5]))
TPn["coins_deco"] = dict(TP["coins_deco"], list=nc)

for d_ in (T8n, TPn): d_["_note_s7"] = "lead 294159bc 12-08: s6v7 + round-6 details re-traced through the honest camera onto curved route v7 (Tools/qc/retrace_v7.py)"
json.dump(T8n, open(H + "/T8_OVR_s7.json", "w", encoding="utf-8")); json.dump(TPn, open(H + "/TP_OVR_s7.json", "w", encoding="utf-8"))
json.dump(rep, open(H + "/v7/retrace_s7.json", "w", encoding="utf-8"), indent=1)
for it in rep["items"]: print(json.dumps(it))
print("WROTE T8_OVR_s7.json + TP_OVR_s7.json")
