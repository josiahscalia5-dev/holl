"""route_v7_geom.py - the curved gameplay route v7 = layout v6 + a measured LEFT bend (owner 12-08 08:12: "Create the proposed curved
layout as a separate protected version ... The tunnel, waterway, pink platforms, arches, arrows, coins and surrounding objects must follow
the same natural route. Do not fake the curvature by turning the camera, tilting only the walls or manipulating the comparison image.")

Pure numpy, so the SAME code runs in uv Python (the fit, Tools/qc/img2_route_v7.py) and inside Blender (the preview,
Captures/tunnel_section1_1207/section1_render_v7.py). Layout v6 (Captures/step1_1130/layout/v6/layout.json) is only READ.

Route model: heading offset phi(s) = D1 * sstep(a, b, s) + D2 * sstep(b, d, s) (degrees, LEFT positive) added to the v6 heading; the v6
segment increments are rotated by phi, so v7 == v6 for s <= a, arc length is preserved and everything after the bend keeps its v6 shape,
turned by D1 + D2. Every object follows by the track-frame map  v6 (s, lat, h) -> v7 (s, lat, h)  (deform_points), the same map a Unity
scene copy needs for the static slide / bank / prop meshes.
"""
import json, math, sys
import numpy as np

ROOT = "C:/Users/josia/thanksgiving"
UP = np.array([0.0, 1.0, 0.0])
DS = 0.05
SG = np.arange(-2.0, 230.0 + 1e-9, DS)


def sstep_v(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def bezier_from_knots(K, n=200):
    """Catmull -> Bezier polyline through the layout knots = tp_geom.py / tunnel_v8.py / the Unity TrackPath construction"""
    K = np.asarray(K, float); pts = []
    for i in range(len(K) - 1):
        p0 = K[max(i - 1, 0)]; p1 = K[i]; p2 = K[i + 1]; p3 = K[min(i + 2, len(K) - 1)]
        b1 = p1 + (p2 - p0) / 6; b2 = p2 - (p3 - p1) / 6
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        pts.append((1 - t) ** 3 * p1 + 3 * (1 - t) ** 2 * t * b1 + 3 * (1 - t) * t * t * b2 + t ** 3 * p2)
    PTS = np.concatenate(pts); CUM = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PTS, axis=0), axis=1))]
    return PTS, CUM


def frames_on_grid(PTS, CUM, sg=SG):
    """tp_geom.tframe evaluated on the grid (same index clamping = straight extrapolation before / after the knots)"""
    i = np.searchsorted(CUM, sg); i = np.clip(i, 1, len(PTS) - 2)
    w = ((sg - CUM[i - 1]) / (CUM[i] - CUM[i - 1] + 1e-9))[:, None]
    P = PTS[i - 1] + (PTS[i] - PTS[i - 1]) * w
    F = PTS[i + 1] - PTS[i - 1]; F[:, 1] = 0; F /= np.linalg.norm(F, axis=1, keepdims=True)
    return P, F


def right_of(F):
    F = np.asarray(F, float); return np.stack([F[..., 2], np.zeros_like(F[..., 0]), -F[..., 0]], -1)


def load_knots(path):
    L = json.load(open(path, encoding="utf-8")); return L, np.array([[p["x"], p["y"], p["z"]] for p in L["track"]["centerline"]])


L6, K6 = load_knots(ROOT + "/Captures/step1_1130/layout/v6/layout.json")
PTS6, CUM6 = bezier_from_knots(K6)
P6, F6 = frames_on_grid(PTS6, CUM6)
R6 = right_of(F6)


def _interp_rows(s, A):
    s = np.asarray(s, float); return np.stack([np.interp(s, SG, A[:, k]) for k in range(A.shape[1])], -1)


class Route:
    """a track = position / forward / right on the grid SG (P, F); built from the bend parameters (from_params) or from layout knots"""

    def __init__(self, P, F, prm=None):
        self.P, self.F, self.R, self.prm = P, F, right_of(F), prm or {}

    @staticmethod
    def from_params(a, b, D1, d=None, D2=0.0):
        d = b if d is None else d
        phi = np.radians(D1) * sstep_v(a, b, SG) + (np.radians(D2) * sstep_v(b, d, SG) if (D2 and d > b) else 0.0)
        dP = np.diff(P6, axis=0); ph = 0.5 * (phi[1:] + phi[:-1]); c, s_ = np.cos(ph), np.sin(ph)
        dR = np.stack([dP[:, 0] * c - dP[:, 2] * s_, dP[:, 1], dP[:, 0] * s_ + dP[:, 2] * c], 1)
        P = np.vstack([P6[:1], P6[:1] + np.cumsum(dR, 0)])
        c, s_ = np.cos(phi), np.sin(phi)
        F = np.stack([F6[:, 0] * c - F6[:, 2] * s_, np.zeros(len(SG)), F6[:, 0] * s_ + F6[:, 2] * c], 1)
        return Route(P, F, dict(a=a, b=b, D1=D1, d=d, D2=D2))

    @staticmethod
    def from_layout(path):
        _, K = load_knots(path); PTS, CUM = bezier_from_knots(K); P, F = frames_on_grid(PTS, CUM); return Route(P, F, dict(layout=path))

    def frame(self, s):
        P = _interp_rows(s, self.P); F = _interp_rows(s, self.F); F = F / np.linalg.norm(F, axis=-1, keepdims=True)
        return P, F, right_of(F)

    def TP(self, s, lat, h):
        P, F, R = self.frame(s); return P + R * np.asarray(lat, float)[..., None] + UP * np.asarray(h, float)[..., None]

    def heading_deg(self):
        return np.degrees(np.arctan2(-self.F[:, 0], self.F[:, 2]))      # LEFT positive (Unity x right, z forward)

    def curvature(self):
        hd = np.unwrap(np.radians(self.heading_deg())); return np.gradient(hd, DS)


V6 = Route(P6, F6, dict(layout="v6"))


def v6_coords(X, iters=8):
    """world points (N,3) -> v6 track coordinates (s, lat, h): nearest foot point on the v6 centreline (Newton along the tangent)"""
    X = np.asarray(X, float).reshape(-1, 3)
    s = np.interp(X[:, 2], P6[:, 2], SG)                    # v6 z grows monotonically with s (heading < 10 deg)
    for _ in range(iters):
        P = _interp_rows(s, P6); F = _interp_rows(s, F6); F /= np.linalg.norm(F, axis=1, keepdims=True)
        s = s + np.einsum("ij,ij->i", X - P, F)
    P = _interp_rows(s, P6); F = _interp_rows(s, F6); F /= np.linalg.norm(F, axis=1, keepdims=True); R = right_of(F)
    D = X - P
    return s, np.einsum("ij,ij->i", D, R), D[:, 1]


def route_coords(X, route, iters=10):
    """world points (N,3) -> (s, lat, h) on ANY route (Newton from the nearest grid sample)"""
    X = np.asarray(X, float).reshape(-1, 3); out = np.zeros((len(X), 3))
    for k, x in enumerate(X):
        i = int(np.argmin((route.P[:, 0] - x[0]) ** 2 + (route.P[:, 2] - x[2]) ** 2)); s = float(SG[i])
        for _ in range(iters):
            P, F, R = route.frame(np.array([s])); s += float((x - P[0]) @ F[0])
        P, F, R = route.frame(np.array([s])); D = x - P[0]
        out[k] = (s, float(D @ R[0]), float(D[1]))
    return out


def deform_points(X, route):
    """v6 world -> v7 world: same (s, lat, h) on the new route"""
    s, lat, h = v6_coords(X); return route.TP(s, lat, h), s


def deform_dirs(N, s, route):
    """rotate direction vectors (normals) at track distance s from the v6 frame into the route frame"""
    N = np.asarray(N, float).reshape(-1, 3)
    F6s = _interp_rows(s, F6); F6s /= np.linalg.norm(F6s, axis=1, keepdims=True); R6s = right_of(F6s)
    _, F7, R7 = route.frame(s)
    return R7 * np.einsum("ij,ij->i", N, R6s)[:, None] + UP * N[:, 1:2] + F7 * np.einsum("ij,ij->i", N, F6s)[:, None]


def cam_basis(route, s_c, lat, h, pitch_deg, yaw_deg=0.0):
    """camera on the route at s_c, looking ALONG the local track tangent (yaw 0 = no camera trick), pitch down positive"""
    P, F, R = route.frame(np.array([s_c])); P, F, R = P[0], F[0], R[0]
    pos = P + R * lat + UP * h
    ya = math.radians(yaw_deg); fy = F * math.cos(ya) + R * math.sin(ya)
    pa = math.radians(pitch_deg); Fw = fy * math.cos(pa) - UP * math.sin(pa); Fw /= np.linalg.norm(Fw)
    RR = np.cross(UP, Fw); RR /= np.linalg.norm(RR); U = np.cross(Fw, RR)
    return pos, Fw, RR, U


def project(X, cam, fpx, iw, ih):
    pos, F, RR, U = cam; D = np.asarray(X, float).reshape(-1, 3) - pos; z = D @ F
    return iw / 2 + fpx * (D @ RR) / z, ih / 2 - fpx * (D @ U) / z, z


def write_layout_v7(route, out_path, note, extra=None):
    """layout v7 = v6 + the bend: knot k keeps its v6 arc length; knots are added every 1.8 m inside the bend so the Catmull -> Bezier
    re-interpolation (builders + Unity TrackPath) reproduces the route"""
    L = json.loads(json.dumps(L6))
    s_k = np.interp(K6[:, 2], P6[:, 2], SG)        # arc length of every v6 knot
    prm = route.prm; a = prm["a"]; e = prm.get("d", prm["b"])
    # lead 12-08: knots added between the v6 knots (uneven 1.3 / 2.3 m spacing) made a curvature spike (R 7 m) in the Catmull -> Bezier
    # re-interpolation; a UNIFORM ~1.2 m spacing from the last v6 knot before the bend to the first one after it keeps the fit (1.2 mm) and
    # a smooth minimum radius; every v6 knot before the bend (the opening) is kept exactly
    a0 = s_k[s_k < a - 1.0].max(); b0 = s_k[s_k > e + 4.0].min(); n = int(round((b0 - a0) / 1.2))
    s_all = np.r_[s_k[s_k < a0 - 1e-6], np.linspace(a0, b0, n + 1), s_k[s_k > b0 + 1e-6]]
    Pk = route.frame(s_all)[0]
    L["version"] = "v7"
    L["note"] = note + " | " + L6.get("note", "")
    L["track"]["centerline"] = [dict(x=round(float(p[0]), 4), y=round(float(p[1]), 4), z=round(float(p[2]), 4)) for p in Pk]
    L["route_v7"] = dict(prm, knots_s=[round(float(x), 3) for x in s_all])
    if extra: L["route_v7"].update(extra)
    json.dump(L, open(out_path, "w", encoding="utf-8"), indent=1)
    # re-interpolation check
    R7k = Route.from_layout(out_path)
    m = (SG > 20) & (SG < 120)
    dev = np.linalg.norm(R7k.P[m] - route.P[m], axis=1)
    return float(dev.max()), R7k
