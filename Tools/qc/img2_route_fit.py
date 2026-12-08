"""img2_route_fit.py - measure the waterway route HIS IMAGE2 shows, in world metres (owner 12-08 07:54: the ACTUAL curved route, measured).

His waterway edges are found per image row (blue / cyan water between the pink banks), fitted robustly, and back-projected through the
IMAGE2-matched camera (t8_params.json cam_img2, the camera of every section-1 render) onto the water plane. The same is done for one of
our renders; the difference = how far, in metres, the route must move sideways at each track distance s so that our waterway lands where
his does. Nothing is changed in the project; this only measures.

Run: uv run --quiet --python 3.12 --with numpy --with opencv-python-headless python -I Tools/qc/img2_route_fit.py <our_render.png> <tag>
Out: Captures/qc/<tag>/ROUTE_FIT.jpg + route_fit.json
"""
import sys, json, math, os
import numpy as np
import cv2

R = "C:/Users/josia/thanksgiving"
sys.path.insert(0, R + "/Captures/tunnel_props_1207/scripts")
import tp_geom as G  # noqa: E402  (layout v6 gameplay track = the Unity spline; track_coords -> s, lat, h)

IMG2 = R + "/Reference/tunnel_interior_1207/TUNNEL_INTERIOR_REFERENCE_owner_1830.png"
P8 = json.load(open(R + "/Captures/tunnel3d_1207/scripts/t8_params.json", encoding="utf-8"))
cam = P8["cam_img2"]
IW, IH = 1672, 941
C = np.array(cam["pos"], float)
F = G.nrm(np.array(cam["look_at"], float) - C)
RR = G.nrm(np.cross([0, 1.0, 0], F))
U = np.cross(F, RR)
FPX = (IH / 2) / math.tan(math.radians(cam["vfov_deg"]) / 2)
YW = 0.034  # water plane = track height (layout v6 y)


def water_edges(bgr, y0=470, y1=936, step=4):
    """Inner edges of the two PINK banks per row (= the waterway edges), tracked upward from the bottom row.
    Pink banks are big continuous saturated magenta-pink bands; the water between them has white chevrons / glints, so the pink
    boundary is far more stable than a blue mask."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    pink = (((h >= 140) & (h <= 176)) | (h <= 3)) & (s >= 60) & (v >= 90)
    blue = (h >= 86) & (h <= 130) & (s >= 50) & (v >= 60)
    pm = cv2.morphologyEx((pink * 255).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    bm = cv2.morphologyEx((blue * 255).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 21)))
    W = bgr.shape[1]
    rows, pl, pr = [], None, None
    for y in range(y1, y0, -step):
        b = bm[y] > 0
        p = pm[y] > 0
        if pl is None:      # bottom row: the widest blue run = the water
            xs = np.flatnonzero(np.diff(np.concatenate([[0], b.astype(np.int8), [0]])))
            runs = [(xs[i], xs[i + 1]) for i in range(0, len(xs), 2)]
            if not runs:
                continue
            l0, r0 = max(runs, key=lambda q: q[1] - q[0])
        else:
            l0, r0 = pl, pr
        # left edge: last pink pixel left of the water near the previous left edge; right edge: first pink pixel right of it
        win = 70
        a0, a1 = max(0, int(l0) - win), min(W, int(l0) + win)
        seg = p[a0:a1]
        idx = np.flatnonzero(seg)
        left = a0 + idx[-1] if len(idx) else None
        c0, c1 = max(0, int(r0) - win), min(W, int(r0) + win)
        seg = p[c0:c1]
        idx = np.flatnonzero(seg)
        right = c0 + idx[0] if len(idx) else None
        if left is None or right is None or right - left < 10:
            continue
        # the water between them must be mostly blue (rejects jumps onto foam / walls)
        if b[left:right].mean() < 0.45:
            continue
        pl, pr = left, right
        rows.append((y, left, right))
    return np.array(rows, float), pm


def robust_fit(y, x, deg=3, it=6):
    keep = np.ones(len(y), bool)
    for _ in range(it):
        c = np.polyfit(y[keep], x[keep], deg)
        res = x - np.polyval(c, y)
        sd = max(2.0, np.std(res[keep]))
        nk = np.abs(res) < 2.5 * sd
        if nk.sum() == keep.sum():
            break
        keep = nk
    return c, keep


def ground(x, y):
    d = F + RR * (x - IW / 2) / FPX - U * (y - IH / 2) / FPX
    d = d / np.linalg.norm(d)
    if d[1] >= -1e-4:
        return None
    t = (YW - C[1]) / d[1]
    return C + t * d


def measure(path):
    bgr = cv2.imread(path)
    rows, _ = water_edges(bgr)
    y, xl, xr = rows[:, 0], rows[:, 1], rows[:, 2]
    cl, kl = robust_fit(y, xl)
    cr, kr = robust_fit(y, xr)
    out = []
    for yy in np.arange(y.min(), y.max() + 1, 10.0):
        a, b = np.polyval(cl, yy), np.polyval(cr, yy)
        pa, pb, pc = ground(a, yy), ground(b, yy), ground((a + b) / 2, yy)
        if pa is None or pb is None or pc is None:
            continue
        sc = G.track_coords(np.array([pc, pa, pb]))
        out.append(dict(y=float(yy), xl=float(a), xr=float(b), s=float(sc[0, 0]), lat_c=float(sc[0, 1]), lat_l=float(sc[1, 1]),
                        lat_r=float(sc[2, 1]), width_m=float(np.linalg.norm(pb - pa)), depth=float((pc - C) @ F)))
    return out, (cl, cr, rows)


def main():
    ours, tag = sys.argv[1], sys.argv[2]
    od = os.path.join(R, "Captures/qc", tag)
    os.makedirs(od, exist_ok=True)
    his, (hcl, hcr, hrows) = measure(IMG2)
    our, (ocl, ocr, orows) = measure(ours)
    # pair by s
    res = []
    for h in his:
        if not our:
            break
        o = min(our, key=lambda q: abs(q["s"] - h["s"]))
        if abs(o["s"] - h["s"]) > 1.0:
            continue
        res.append(dict(s=round(h["s"], 2), his_lat_c=round(h["lat_c"], 2), our_lat_c=round(o["lat_c"], 2),
                        shift_m=round(h["lat_c"] - o["lat_c"], 2), his_width=round(h["width_m"], 2), our_width=round(o["width_m"], 2),
                        depth=round(h["depth"], 1)))
    json.dump(dict(camera=cam, his=his, ours=our, paired=res, our_render=ours), open(os.path.join(od, "route_fit.json"), "w"), indent=1)

    # ---- sheet: IMAGE2 with both fitted waterways + a top view of the route shift ----
    im = cv2.imread(IMG2)
    ov = cv2.addWeighted(im, 0.55, cv2.imread(ours), 0.45, 0)
    for (cl, cr, col) in ((hcl, hcr, (255, 255, 255)), (ocl, ocr, (0, 170, 255))):
        ys = np.arange(470, 936, 4)
        for c in (cl, cr):
            pts = np.stack([np.polyval(c, ys), ys], 1).astype(np.int32)
            cv2.polylines(ov, [pts], False, col, 4, cv2.LINE_AA)
        pts = np.stack([(np.polyval(cl, ys) + np.polyval(cr, ys)) / 2, ys], 1).astype(np.int32)
        cv2.polylines(ov, [pts], False, col, 2, cv2.LINE_AA)
    cv2.putText(ov, "white = HIS waterway edges + centre, orange = ours (same IMAGE2 camera)", (16, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
    # top view
    TW, TH = 700, IH
    top = np.full((TH, TW, 3), 22, np.uint8)
    s_lo, s_hi = 28.0, 62.0
    def tp(s, lat):
        return int(TW / 2 + lat * 70), int(TH - 40 - (s - s_lo) / (s_hi - s_lo) * (TH - 80))
    for s in range(int(s_lo), int(s_hi) + 1, 2):
        cv2.putText(top, "s %d" % s, (8, tp(s, 0)[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 160), 1)
    cv2.line(top, tp(s_lo, 0), tp(s_hi, 0), (90, 90, 100), 1)
    for seq, col, key in ((his, (255, 255, 255), "lat_c"), (our, (0, 170, 255), "lat_c")):
        pts = [tp(q["s"], q[key]) for q in seq if s_lo <= q["s"] <= s_hi]
        if len(pts) > 1:
            cv2.polylines(top, [np.array(pts, np.int32)], False, col, 3, cv2.LINE_AA)
        for kk in ("lat_l", "lat_r"):
            pts = [tp(q["s"], q[kk]) for q in seq if s_lo <= q["s"] <= s_hi]
            if len(pts) > 1:
                cv2.polylines(top, [np.array(pts, np.int32)], False, col, 1, cv2.LINE_AA)
    cv2.putText(top, "TOP VIEW in track metres (lateral x70 px/m; left = -lateral)", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    cv2.putText(top, "white = HIS route, orange = ours (centre + edges)", (8, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    sheet = np.concatenate([ov, top], 1)
    cv2.imwrite(os.path.join(od, "ROUTE_FIT.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 86])
    print("s      his_lat  our_lat  shift_m  his_w  our_w  depth")
    for r in res:
        print("%5.1f  %7.2f  %7.2f  %7.2f  %5.2f  %5.2f  %5.1f" % (r["s"], r["his_lat_c"], r["our_lat_c"], r["shift_m"], r["his_width"], r["our_width"], r["depth"]))
    print("SHEET", os.path.join(od, "ROUTE_FIT.jpg"))


if __name__ == "__main__":
    main()
