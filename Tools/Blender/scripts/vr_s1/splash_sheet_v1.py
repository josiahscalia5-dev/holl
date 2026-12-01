"""Bubble Wash Kingdom - VR_S1 opening splash v1: ONE smooth, thin, transparent water SHEET (water / FX artist, 2026-12-01).

Target = the owner's approved opening frame (Reference/approved_opening_screen_1536.png): the splash left of the mascot
(x 0.00-0.40, y 0.40-1.00) and a small crown at his right foot (x 0.50-0.60, y 0.68-0.86). The current Unity splash
(metaball crowns SM_FX_CrownV4_L / V5_L / V4_R + ~100 bead spheres) reads as white "popcorn". The approved splash is a
clear curved sheet that rises at his left-rear and fans up and to the LEFT; its rounded white crest breaks into finger
tips, each ending in a round droplet; the body is see-through (blue water shows through); a lower curled crest wave runs
behind his tail with a thin jet up to the tail. This script builds exactly those parts as real 3D (no textures).

Method - no reference pixels in the mesh: a few HAND-MEASURED key points of the approved splash (normalized image coords,
listed in the DESIGN block) outline the fan in the image. Every grid point of that outline is cast back through the lead's
comparison camera (VR_CompareCam_0s expressed in the runner frame) onto a carrier plane through the splash base on the
water and then moved ALONG ITS OWN VIEW RAY for 3D curvature (cupped body, crest curling away) - the comparison view keeps
the approved outline while every other view sees a curved 3D sheet. Real thickness: a closed shell with a rounded,
thicker rim bead; finger tubes that swell into droplet bulbs (one closed surface each); a curled wake crest.
Deterministic, builds from scratch, --factory-startup safe.

Frames: RUNNER frame (Unity) = x right of travel, y up, z travel direction, origin on the water under the runner root.
Blender: U(x, y, z) = (-x, -z, y) + the bwk_common FBX export (axis_forward -Z, axis_up Y, FBX_SCALE_ALL, same as
build_fx_crown_v4 / v5 / v7) -> Unity reads the runner-frame values back. Each FBX gets a .meta that copies the crowns'
import settings (bakeAxisConversion 1, no animation / cameras / lights) with a path-derived guid (written once, never
overwritten). Mesh origin = bottom-centre of the sheet's base on the water.

Outputs (Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX/): SM_FX_SplashSheet_L.fbx = the main clear sheet + finger tips,
SM_FX_SplashCrest_L.fbx = the lower milky crest + tail jet (separate so it can take the milk material), SM_FX_SplashSheet_R.fbx
= the right-foot crown; previews, SHEET inputs and placement.json (runner_fx entries) in Captures/vr_s1/splash_sheet/. The geometry part has no bpy dependency (design checks import it with plain numpy).
Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/splash_sheet_v1.py vr_splash_sheet_v1
Env: BWK_SPLASH_NOEXPORT=1 -> previews only.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

try:
    import bpy
    import bmesh  # noqa: F401
    from mathutils import Vector
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

ROOT = "C:/Users/josia/thanksgiving"
OUT_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX"
PV_DIR = ROOT + "/Captures/vr_s1/splash_sheet"
CROWN_META = ROOT + "/Assets/BubbleWashKingdom/Art/Models/FX/SM_FX_CrownV4_L.fbx.meta"

# ================================================================ comparison camera (runner frame, Unity conventions)
# VR_CompareCam_0s (vr2_config compare_cam_override: world pos 2.2306/1.0332/7.8895 -> look 16.94 m ahead) converted into the
# runner frame at s 8.69 / lateral -0.16 (track heading (-0.115, 0, 0.993), flat): pos (1.218, 0.999, -2.592), level,
# looking (-0.319, 0, 0.948); physical 25 mm lens, 36 x 20.25 mm gate, horizontal fit, Unity lens shift y -0.13
# (sensor-height units -> principal point 0.37 of the height from the top). Same maths as Captures/step1_1130/tools/px2world.py.
CAM_POS = np.array([1.2182, 0.9992, -2.5915])
CAM_FWD = np.array([-0.31911, 0.0, 0.94771]) / np.linalg.norm([-0.31911, 0.0, 0.94771])
CAM_RIGHT = np.array([CAM_FWD[2], 0.0, -CAM_FWD[0]])
CAM_UP = np.array([0.0, 1.0, 0.0])
FOCAL_MM, SENSOR_W, SENSOR_H, LENS_SHIFT_Y = 25.0, 36.0, 20.25, -0.13
FX = FOCAL_MM / SENSOR_W           # focal length in image widths
FY = FOCAL_MM / SENSOR_H           # focal length in image heights
CY = 0.5 + LENS_SHIFT_Y            # principal point (from the top)

# lead's portrait rear view rear_s08_9x16 (vfov 60, 720 x 1280) in the same runner frame - preview only
REAR_POS = np.array([-0.851, 1.450, -3.343])
REAR_FWD = np.array([1.186, -0.750, 6.882])


def project(P):
    """runner-frame points -> normalized image coords (x, y from the top-left) of the comparison camera + depth."""
    d = np.asarray(P, float) - CAM_POS
    zc = d @ CAM_FWD
    return np.stack([0.5 + FX * (d @ CAM_RIGHT) / zc, CY - FY * (d @ CAM_UP) / zc], -1), zc


def ray(xy):
    """camera ray through normalized image points; the forward component is 1 (P = C + zc * ray)."""
    xy = np.asarray(xy, float)
    a = (xy[..., 0] - 0.5) / FX
    b = (CY - xy[..., 1]) / FY
    return CAM_FWD + a[..., None] * CAM_RIGHT + b[..., None] * CAM_UP


def cast_plane(xy, Q, n):
    d = ray(xy)
    t = ((Q - CAM_POS) @ n) / (d @ n)
    return CAM_POS + t[..., None] * d, d / np.linalg.norm(d, axis=-1, keepdims=True)


def cast_water(xy, h=0.0):
    d = ray(xy)
    t = (h - CAM_POS[1]) / d[..., 1]
    return CAM_POS + t[..., None] * d


# ================================================================ DESIGN (approved frame, normalized x / y from the top-left)
# Hand-measured on 0.01 grids over the approved 1536 x 864 frame (cross-checked on the 4K f_00.00s frame). u runs from the
# mascot side (0) to the outer / left side (1), v from the base on the water (0) to the crest (1).
FAN_BASE = [(0.292, 0.872), (0.262, 0.884), (0.232, 0.890)]
FAN_RIGHT = [(0.292, 0.872), (0.272, 0.820), (0.251, 0.755), (0.236, 0.690), (0.224, 0.625), (0.213, 0.560),
             (0.205, 0.515), (0.200, 0.490)]                       # along his left silhouette, up to the top stream
FAN_RIM = [(0.200, 0.490), (0.177, 0.490), (0.153, 0.500), (0.131, 0.517), (0.112, 0.544), (0.099, 0.580),
           (0.094, 0.620), (0.098, 0.668), (0.109, 0.718), (0.128, 0.772)]   # crest: top -> upper-left -> lower-left
FAN_LEFT = [(0.232, 0.890), (0.200, 0.871), (0.171, 0.846), (0.147, 0.812), (0.128, 0.772)]  # low streams spreading left
# finger tips = droplet centres (image), with the root's u on the crest, droplet radius / tube radius (m)
FAN_FINGERS = [
    (0.03, (0.186, 0.430), 0.024, 0.019),    # the highest finger (the drop chain above the fan)
    (0.11, (0.167, 0.472), 0.019, 0.016),    # stub
    (0.19, (0.146, 0.462), 0.027, 0.021),
    (0.31, (0.116, 0.487), 0.029, 0.022),
    (0.40, (0.100, 0.522), 0.018, 0.015),    # stub
    (0.49, (0.080, 0.548), 0.025, 0.020),
    (0.61, (0.074, 0.603), 0.027, 0.021),    # the round drop left of the fan (0.09, 0.60)
    (0.70, (0.087, 0.640), 0.017, 0.014),    # stub
    (0.79, (0.082, 0.690), 0.023, 0.018),
    (0.92, (0.103, 0.752), 0.020, 0.016),
]
# carrier plane: through the water point under the base midpoint, facing the camera; DELTA (deg) turns it about the vertical
# (> 0 faces more backward = more of its face in the rear gameplay view, < 0 turns it edge-on from behind), TAU leans its
# top away from the camera; then per-point depth offsets along the view rays (the comparison view is unchanged by all three)
FAN_TAU, FAN_DELTA = 15.0, 8.0
FAN_CUP = 0.07         # body bulges toward the camera across u (convex outer face)
FAN_CURL = 0.12        # crest rolls away from the camera (outward, past his left side)
FAN_RIBS = (7.0, 0.013)    # stream ribs (height, m) along the streams that feed the fingers
FAN_NOTCH = 0.19       # crest notches between the finger lobes (fraction of the fan height)
FAN_TH = (0.018, 0.042, 0.026, 0.022)   # thickness: body, rim bead, side streams, base (m)

# lower curled wake crest behind his tail (runner frame, x / z of its base on the water, right end -> back-left end)
CREST_PATH = [(0.17, -0.695), (0.06, -0.755), (-0.06, -0.835), (-0.18, -0.935), (-0.31, -1.070)]
CREST_H = (0.130, 0.205, 0.090)   # crest height at the right end / max / back-left end
CREST_CURL = 0.075                # lip leans toward the camera
CREST_TH = (0.016, 0.034)
CREST_FINGERS = [   # (w along the crest, direction (x, y, z) runner, length, droplet r, tube r)
    (0.05, (0.80, 0.58, -0.05), 0.080, 0.019, 0.014),
    (0.17, (0.45, 0.85, -0.15), 0.062, 0.018, 0.014),
    (0.27, (0.25, 0.92, -0.25), 0.035, 0.015, 0.012),
    (0.37, (0.05, 0.95, -0.30), 0.058, 0.020, 0.015),
    (0.47, (-0.10, 0.95, -0.35), 0.030, 0.014, 0.011),
    (0.57, (-0.25, 0.92, -0.30), 0.050, 0.018, 0.014),
    (0.67, (-0.35, 0.90, -0.30), 0.028, 0.014, 0.011),
    (0.77, (-0.40, 0.88, -0.25), 0.042, 0.016, 0.012),
]
TAIL_JET = ((0.11, 0.80), (0.347, 0.798), 0.30, 0.024, 0.015)   # (w, v) root on the crest, tip image xy, tip height, r_d, r_t

# right-foot crown (small): image outline + fingers
R_BASE = [(0.505, 0.852), (0.493, 0.856), (0.481, 0.858)]
R_RIGHT = [(0.505, 0.852), (0.524, 0.834), (0.543, 0.815), (0.558, 0.801)]
R_RIM = [(0.558, 0.801), (0.544, 0.786), (0.527, 0.777), (0.510, 0.776), (0.497, 0.784), (0.489, 0.798)]
R_LEFT = [(0.481, 0.858), (0.483, 0.835), (0.486, 0.815), (0.489, 0.798)]
R_FINGERS = [
    (0.04, (0.578, 0.789), 0.016, 0.012),
    (0.22, (0.562, 0.768), 0.018, 0.013),
    (0.40, (0.542, 0.757), 0.017, 0.013),
    (0.58, (0.523, 0.754), 0.016, 0.012),
    (0.76, (0.505, 0.759), 0.015, 0.011),
    (0.94, (0.490, 0.772), 0.014, 0.011),
]
R_TAU, R_DELTA, R_CUP, R_CURL = 12.0, -25.0, 0.025, 0.05
R_TH = (0.014, 0.030, 0.020, 0.018)

BODY_TINT = (0.80, 0.93, 1.00, 1.0)   # vertex colour (sRGB) of the clear body; crests / fingers / drops = white
WHITE = (1.0, 1.0, 1.0, 1.0)


# ================================================================ small maths
def nrm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def spline(points, n):
    """Catmull-Rom through the points, resampled to n points evenly spaced along the curve."""
    P = np.asarray(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    dense = []
    for i in range(len(P) - 3):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        for t in np.linspace(0.0, 1.0, 24, endpoint=False):
            t2, t3 = t * t, t * t * t
            dense.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                                + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    dense.append(P[-2])
    dense = np.array(dense)
    acc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    s = np.linspace(0.0, acc[-1], n)
    return np.stack([np.interp(s, acc, dense[:, k]) for k in range(dense.shape[1])], axis=1)


def coons(B, T, L0, L1):
    """Coons patch from 4 boundary curves: B(u) base, T(u) crest, L0(v) side u=0, L1(v) side u=1 -> (nu, nv, dim)."""
    nu, nv = len(B), len(L0)
    u = np.linspace(0.0, 1.0, nu)[:, None, None]
    v = np.linspace(0.0, 1.0, nv)[None, :, None]
    return ((1 - v) * B[:, None, :] + v * T[:, None, :] + (1 - u) * L0[None, :, :] + u * L1[None, :, :]
            - ((1 - u) * (1 - v) * B[0] + u * (1 - v) * B[-1] + (1 - u) * v * T[0] + u * v * T[-1]))


def bezier(p0, p1, p2, p3, t):
    t = np.asarray(t, float)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Mesh:
    """Accumulates verts (runner frame), polygons, per-vertex UV and colour."""

    def __init__(self):
        self.v, self.f, self.uv, self.col, self.parts = [], [], [], [], []
        self.n = 0

    def add(self, verts, faces, uv, col, part):
        verts = np.asarray(verts, float).reshape(-1, 3)
        self.v.append(verts)
        self.uv.append(np.asarray(uv, float).reshape(-1, 2))
        self.col.append(np.asarray(col, float).reshape(-1, 4))
        self.f.extend([tuple(int(i) + self.n for i in fc) for fc in faces])
        self.parts.append((part, len(verts), len(faces)))
        self.n += len(verts)

    def arrays(self):
        return np.concatenate(self.v), self.f, np.concatenate(self.uv), np.concatenate(self.col)

    def tris(self):
        return sum(len(fc) - 2 for fc in self.f)


# ================================================================ closed shell with rounded edges
def grid_normals(P, toward=None):
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    N = nrm(np.cross(du, dv))
    if toward is not None:
        flip = np.sum(N * (toward - P), axis=-1) < 0
        N[flip] *= -1.0
    return N


def shell(mesh, P, N, T, UV, COL, part, K=6, rim_white=True):
    """Thick closed shell around the centre surface P (nu, nv, 3): front = P + N T/2, back = P - N T/2, every boundary
    point joined by a half-circle (radius T/2) bulging outward in the surface plane -> rounded edges, watertight."""
    nu, nv = P.shape[:2]
    F = P + N * (T[..., None] / 2)
    Bk = P - N * (T[..., None] / 2)
    iF = np.arange(nu * nv).reshape(nu, nv)
    iB = iF + nu * nv
    verts = [F.reshape(-1, 3), Bk.reshape(-1, 3)]
    uvs = [UV.reshape(-1, 2), UV.reshape(-1, 2)]
    cols = [COL.reshape(-1, 4), COL.reshape(-1, 4)]
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            faces.append((iF[i, j], iF[i + 1, j], iF[i + 1, j + 1], iF[i, j + 1]))
            faces.append((iB[i, j], iB[i, j + 1], iB[i + 1, j + 1], iB[i + 1, j]))
    loop = ([(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)]
            + [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)])
    nxt = len(verts[0]) * 2
    rings = []
    cap_v, cap_uv, cap_col = [], [], []
    L = len(loop)
    for k, (i, j) in enumerate(loop):
        pi, pj = loop[(k - 1) % L], loop[(k + 1) % L]
        tang = P[pj] - P[pi]
        O = nrm(np.cross(tang, N[i, j]))
        ii = i + (1 if i == 0 else -1 if i == nu - 1 else 0)
        jj = j + (1 if j == 0 else -1 if j == nv - 1 else 0)
        if np.dot(O, P[i, j] - P[ii, jj]) < 0:
            O = -O
        ring = [iF[i, j]]
        for m in range(1, K):
            th = math.pi * m / K
            cap_v.append(P[i, j] + N[i, j] * (T[i, j] / 2) * math.cos(th) + O * (T[i, j] / 2) * math.sin(th))
            uv = UV[i, j].copy()
            if j == nv - 1:
                uv[1] = min(1.0, uv[1] + 0.05 * math.sin(th))
            cap_uv.append(uv)
            cap_col.append(WHITE if (rim_white and j == nv - 1) else COL[i, j])
            ring.append(nxt)
            nxt += 1
        ring.append(iB[i, j])
        rings.append(ring)
    for k in range(L):
        a, b = rings[k], rings[(k + 1) % L]
        for m in range(K):
            faces.append((a[m], b[m], b[m + 1], a[m + 1]))
    verts.append(np.array(cap_v))
    uvs.append(np.array(cap_uv))
    cols.append(np.array(cap_col))
    mesh.add(np.concatenate(verts), faces, np.concatenate(uvs), np.concatenate(cols), part)


# ================================================================ finger tube that swells into a droplet bulb
def bulb_tube(mesh, ctrl, r_tube, r_drop, uv_u, part, K=10, rings=14):
    """One closed surface of revolution: rounded root (buried in the sheet), tapering finger with a slight neck, round
    droplet at the end. ctrl = 4 cubic Bezier control points (root ... droplet centre)."""
    p0, p1, p2, p3 = (np.asarray(c, float) for c in ctrl)
    ts = np.linspace(0.0, 1.0, 120)
    C = bezier(p0, p1, p2, p3, ts)
    tan_end = nrm(C[-1] - C[-3])
    ext = C[-1] + np.outer(np.linspace(0.0, 1.0, 25)[1:], tan_end * r_drop)
    C = np.vstack([C, ext])
    acc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    Lc = acc[120 - 1]                    # arc length root -> droplet centre
    Ltot = acc[-1]
    a = np.linspace(0.0, Ltot, 400)
    rt = r_tube * (1.0 - 0.30 * np.clip(a / Lc, 0, 1))
    rt *= 1.0 - 0.22 * np.exp(-((a - (Lc - 1.25 * r_drop)) / (0.6 * r_drop)) ** 2)
    root = np.sqrt(np.clip(1.0 - ((r_tube - a) / r_tube) ** 2, 0.0, 1.0)) * r_tube
    rt = np.where(a < r_tube, np.minimum(rt, root), rt)
    rt = np.where(a <= Lc, rt, 0.0)
    rd = np.sqrt(np.clip(r_drop ** 2 - (a - Lc) ** 2, 0.0, None))
    r = np.maximum(rt, rd)
    ker = np.exp(-0.5 * (np.linspace(-3, 3, 31)) ** 2)
    ker /= ker.sum()
    rb = np.convolve(np.pad(r, 15, mode='edge'), ker, mode='valid')
    r = np.where(a < Lc, np.maximum(rb, 0.0), rd)                       # exact sphere on the droplet's far half
    r = np.where(a < r_tube, np.minimum(r, root), r)                    # exact rounded root
    # ring stations: cosine spacing (dense at both poles)
    s = Ltot * (0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, rings + 2)[1:-1]))
    cen = np.stack([np.interp(s, acc, C[:, k]) for k in range(3)], 1)
    rad = np.interp(s, a, r)
    tng = nrm(np.stack([np.interp(s + 1e-3, acc, C[:, k]) - np.interp(s - 1e-3, acc, C[:, k]) for k in range(3)], 1))
    ref = np.array([0.0, 1.0, 0.0]) if abs(tng[0][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    n0 = nrm(np.cross(tng[0], ref))
    frames = []
    nn = n0
    for t in tng:
        nn = nrm(nn - np.dot(nn, t) * t)
        frames.append((nn, np.cross(t, nn)))
    verts, uvs = [], []
    phis = np.linspace(0.0, 2 * np.pi, K, endpoint=False)
    for k in range(len(s)):
        nn, bb = frames[k]
        for ph in phis:
            verts.append(cen[k] + rad[k] * (math.cos(ph) * nn + math.sin(ph) * bb))
            uvs.append((uv_u, 0.96 + 0.04 * s[k] / Ltot))
    pole0 = C[0]
    pole1 = C[-1]
    i0 = len(verts)
    verts += [pole0, pole1]
    uvs += [(uv_u, 0.96), (uv_u, 1.0)]
    faces = []
    for k in range(len(s) - 1):
        for m in range(K):
            a0, a1 = k * K + m, k * K + (m + 1) % K
            faces.append((a0, a1, a1 + K, a0 + K))
    last = (len(s) - 1) * K
    for m in range(K):
        faces.append((i0, (m + 1) % K, m))
        faces.append((i0 + 1, last + m, last + (m + 1) % K))
    mesh.add(np.array(verts), faces, np.array(uvs), np.tile(WHITE, (len(verts), 1)), part)


# ================================================================ image-designed fan (main sheet / right crown)
def coons_at(B, T, L0d, L1d, v):
    """Coons patch at the u grid of B / T (nu) and per-column v values (nu, nv); L0d / L1d sampled densely over v."""
    nu = len(B)
    vs = np.linspace(0.0, 1.0, len(L0d))
    L0v = np.stack([np.interp(v, vs, L0d[:, k]) for k in range(2)], -1)
    L1v = np.stack([np.interp(v, vs, L1d[:, k]) for k in range(2)], -1)
    uu = np.linspace(0.0, 1.0, nu)[:, None, None]
    vv = v[..., None]
    return ((1 - vv) * B[:, None, :] + vv * T[:, None, :] + (1 - uu) * L0v + uu * L1v
            - ((1 - uu) * (1 - vv) * B[0] + uu * (1 - vv) * B[-1] + (1 - uu) * vv * T[0] + uu * vv * T[-1]))


def lobes(u, roots, width):
    """1 at the finger roots, 0 between them."""
    u = np.asarray(u, float)
    return np.max(np.exp(-((u[..., None] - np.asarray(roots)[None, :]) / width) ** 2), axis=-1)


def fan_surface(base, right, rim, left, nu, nv, tau, delta, cup, curl, ribs, th, roots=(), notch=0.0, skirt=0.045):
    """-> centre grid P (nu, nv+1, 3) incl. a skirt row under the water, normals, thickness, uv, colour, plane info.
    The crest is scalloped: between the finger roots the sheet ends lower (notch, fraction of the height), so the rim
    breaks into rounded lobes that run out into the fingers."""
    B, T = spline(base, nu), spline(rim, nu)
    L0d, L1d = spline(right, 200), spline(left, 200)
    ug = np.linspace(0.0, 1.0, nu)
    wid = 0.65 / max(1, len(roots))       # overlapping lobes -> a rounded wavy crest, not teeth on a plateau
    sc = 1.0 - notch * (1.0 - lobes(ug, roots, wid)) if len(roots) else np.ones(nu)
    S = coons_at(B, T, L0d, L1d, np.linspace(0.0, 1.0, nv)[None, :] * sc[:, None])   # image grid (nu, nv, 2)
    bm = spline(base, 3)[1]
    Q = cast_water(bm[None, :])[0]                             # plane anchor on the water
    h0 = (CAM_POS - Q) * np.array([1.0, 0.0, 1.0])
    h0 = nrm(h0)
    dl = math.radians(delta)
    h = np.array([h0[0] * math.cos(dl) + h0[2] * math.sin(dl), 0.0, -h0[0] * math.sin(dl) + h0[2] * math.cos(dl)])
    tl = math.radians(tau)
    n = nrm(math.cos(tl) * h + math.sin(tl) * CAM_UP)
    P0, dn = cast_plane(S, Q, n)
    u = np.linspace(0.0, 1.0, nu)[:, None]
    v = np.linspace(0.0, 1.0, nv)[None, :]
    off = -cup * np.sin(np.pi * u) * smoothstep(0.0, 0.5, v) + curl * smoothstep(0.5, 1.0, v) ** 1.5
    P = P0 + off[..., None] * dn
    N = grid_normals(P, toward=CAM_POS)
    if len(roots):     # streams feeding the fingers stand out as ribs, weaker ribs in between
        rib_u = np.maximum(lobes(u, roots, 0.035), 0.45 * lobes(u, 0.5 * (np.asarray(roots)[1:] + np.asarray(roots)[:-1]), 0.03))
    else:
        rib_u = 0.5 - 0.5 * np.cos(2 * np.pi * ribs[0] * u)
    rib = ribs[1] * rib_u * smoothstep(0.08, 0.35, v) * (1 - smoothstep(0.9, 1.0, v))
    P = P + N * rib[..., None]
    # skirt row below the base (hidden under the water): straight down to -skirt
    sk = P[:, :1].copy()
    sk[..., 1] = -skirt
    P = np.concatenate([sk, P], axis=1)
    N = grid_normals(P, toward=CAM_POS)
    vv = np.concatenate([[0.0], np.linspace(0.0, 1.0, nv)])[None, :] * np.ones((nu, 1))
    uu = np.linspace(0.0, 1.0, nu)[:, None] * np.ones((1, nv + 1))
    tb, tr, ts, t0 = th
    side = np.maximum(smoothstep(0.12, 0.0, uu), smoothstep(0.88, 1.0, uu))
    T = tb + (ts - tb) * side + (t0 - tb) * smoothstep(0.15, 0.0, vv)
    T = T + (tr - T) * smoothstep(0.80, 1.0, vv)
    UV = np.stack([uu, vv * 0.95], -1)
    white = np.clip(smoothstep(0.72, 1.0, vv) + 0.6 * side * smoothstep(0.3, 0.8, vv) + 0.45 * smoothstep(0.3, 0.0, vv),
                    0.0, 1.0)
    COL = np.array(BODY_TINT)[None, None, :] * (1 - white[..., None]) + np.array(WHITE)[None, None, :] * white[..., None]
    return dict(P=P, N=N, T=T, UV=UV, COL=COL, Q=Q, n=n, S=S, P0=P0, off=off, sc=sc)


def surf_point(F, u, v):
    """bilinear sample of the (non-skirt) centre grid at (u, v) in 0..1."""
    P = F["P"][:, 1:]
    nu, nv = P.shape[:2]
    x, y = u * (nu - 1), v * (nv - 1)
    i, j = min(int(x), nu - 2), min(int(y), nv - 2)
    fx, fy = x - i, y - j
    return ((1 - fx) * (1 - fy) * P[i, j] + fx * (1 - fy) * P[i + 1, j] + (1 - fx) * fy * P[i, j + 1] + fx * fy * P[i + 1, j + 1])


def fan_fingers(mesh, F, fingers, curl, part, K=10):
    for (u0, tip, r_d, r_t) in fingers:
        R = surf_point(F, u0, 0.80)
        E = surf_point(F, u0, 1.0)
        D, dn = cast_plane(np.array([tip]), F["Q"], F["n"])
        D = D[0] + dn[0] * curl * 1.15                     # the drop rides the same outward roll as the crest
        ln = np.linalg.norm(D - E)
        s1 = E + (E - R) * 0.45
        s2 = D - nrm(D - E) * 0.40 * ln + CAM_UP * 0.22 * ln
        bulb_tube(mesh, (R, s1, s2, D), r_t, r_d, u0, part, K=K)


def build_fan(mesh, base, right, rim, left, fingers, nu, nv, tau, delta, cup, curl, ribs, th, part, notch=0.0, K=6):
    F = fan_surface(base, right, rim, left, nu, nv, tau, delta, cup, curl, ribs, th,
                    roots=[f[0] for f in fingers], notch=notch)
    shell(mesh, F["P"], F["N"], F["T"], F["UV"], F["COL"], part, K=K)
    fan_fingers(mesh, F, fingers, curl, part + "_finger")
    return F


# ================================================================ lower curled wake crest + tail jet
def build_crest(mesh, nw=26, nv=10):
    path = spline(CREST_PATH, nw)                    # (nw, 2) x, z
    tang = np.gradient(path, axis=0)
    tang = nrm(np.stack([tang[:, 0], np.zeros(nw), tang[:, 1]], 1))
    base = np.stack([path[:, 0], np.zeros(nw), path[:, 1]], 1)
    o = nrm(np.cross(CAM_UP[None, :], tang))         # horizontal, perpendicular to the crest
    away = np.sum(o * (base - CAM_POS), axis=1) < 0
    o[away] *= -1.0                                  # o points AWAY from the camera
    w = np.linspace(0.0, 1.0, nw)
    h_r, h_m, h_b = CREST_H
    hw = np.where(w < 0.4, h_r + (h_m - h_r) * smoothstep(0.0, 0.4, w), h_m + (h_b - h_m) * smoothstep(0.4, 1.0, w))
    hw = hw * (1.0 + 0.10 * np.sin(2 * np.pi * 3.5 * w + 0.6))
    hw = 0.035 + (hw - 0.035) * smoothstep(0.0, 0.16, w) * smoothstep(1.0, 0.86, w)
    vv = np.linspace(0.0, 1.0, nv)
    P = np.zeros((nw, nv, 3))
    for i in range(nw):
        h = hw[i]
        c = CREST_CURL * (0.6 + 0.4 * math.sin(math.pi * min(1.0, w[i] * 1.2)))
        b0 = np.array([0.035, -0.045]); b1 = np.array([0.040, 0.55 * h])
        b2 = np.array([0.020 - 0.45 * c, 1.08 * h]); b3 = np.array([0.020 - c, 0.90 * h])
        prof = bezier(b0, b1, b2, b3, vv)
        P[i] = base[i][None, :] + prof[:, :1] * o[i][None, :] + prof[:, 1:2] * CAM_UP[None, :]
    N = grid_normals(P, toward=CAM_POS)
    uu = w[:, None] * np.ones((1, nv))
    v2 = np.ones((nw, 1)) * vv[None, :]
    T = CREST_TH[0] + (CREST_TH[1] - CREST_TH[0]) * smoothstep(0.7, 1.0, v2)
    UV = np.stack([uu, v2 * 0.95], -1)
    white = np.clip(0.65 + smoothstep(0.45, 1.0, v2), 0.0, 1.0)      # the crest is milky foam, unlike the clear fan body
    COL = np.array(BODY_TINT)[None, None, :] * (1 - white[..., None]) + np.array(WHITE)[None, None, :] * white[..., None]
    shell(mesh, P, N, T, UV, COL, "crest")
    mid = spline(CREST_PATH, 3)[1]
    crest = dict(P=P, N=N, w=w, o=o, origin=np.array([mid[0], 0.0, mid[1]]))

    def cpoint(wq, vq):
        x, y = wq * (nw - 1), vq * (nv - 1)
        i, j = min(int(x), nw - 2), min(int(y), nv - 2)
        fx, fy = x - i, y - j
        return ((1 - fx) * (1 - fy) * P[i, j] + fx * (1 - fy) * P[i + 1, j] + (1 - fx) * fy * P[i, j + 1]
                + fx * fy * P[i + 1, j + 1])

    for (wq, dvec, ln, r_d, r_t) in CREST_FINGERS:
        R = cpoint(wq, 0.78)
        E = cpoint(wq, 1.0)
        dvec = nrm(np.array(dvec))
        D = E + dvec * ln
        bulb_tube(mesh, (R, E + (E - R) * 0.3, E + dvec * ln * 0.55, D), r_t, r_d, wq, "crest_finger", K=8, rings=12)
    (wq, vq), tip, h_tip, r_d, r_t = TAIL_JET
    R = cpoint(wq, vq)
    D = cast_water(np.array([tip]), h_tip)[0]
    E = cpoint(wq, 1.0)
    bulb_tube(mesh, (R, E + np.array([0.01, 0.05, -0.01]), D + np.array([-0.035, -0.06, 0.0]), D), r_t, r_d, wq,
              "tail_jet", K=10, rings=16)
    return crest


# ================================================================ assemble
def build_left():
    """main sheet: clear fan + its finger tips / droplets."""
    mesh = Mesh()
    F = build_fan(mesh, FAN_BASE, FAN_RIGHT, FAN_RIM, FAN_LEFT, FAN_FINGERS, 46, 14, FAN_TAU, FAN_DELTA, FAN_CUP,
                  FAN_CURL, FAN_RIBS, FAN_TH, "fan", notch=FAN_NOTCH, K=5)
    return mesh, F


def build_crest_l():
    """lower curled wake crest behind his tail + the thin jet up to the tail (milky, separate object)."""
    mesh = Mesh()
    crest = build_crest(mesh)
    return mesh, crest


def build_right():
    mesh = Mesh()
    F = build_fan(mesh, R_BASE, R_RIGHT, R_RIM, R_LEFT, R_FINGERS, 22, 8, R_TAU, R_DELTA, R_CUP, R_CURL, (4.0, 0.003),
                  R_TH, "crownR", notch=0.22, K=5)
    return mesh, F


def origin_of(F):
    """bottom-centre of the sheet's base on the water (runner frame)."""
    Q = F["Q"]
    return np.array([Q[0], 0.0, Q[2]])


def placement(name, fbx, verts, material="VRM_Splash"):
    lo, hi = verts.min(0), verts.max(0)
    c = (lo + hi) / 2
    return {"name": name, "fbx": fbx, "material": material,
            "pos": [round(float(c[0]), 3), round(float(lo[1]), 3), round(float(c[2]), 3)],
            "height_m": round(float(hi[1] - lo[1]), 3), "stretch": [1.0, 1.0, 1.0], "rot": [0.0, 0.0, 0.0]}


# ================================================================ Blender part
def U(x, y, z):
    return Vector((-x, -z, y))


def to_blender(P):
    P = np.asarray(P, float)
    return np.stack([-P[:, 0], -P[:, 2], P[:, 1]], 1)


def make_object(name, mesh, origin, mat):
    V, faces, UVv, COLv = mesh.arrays()
    Vb = to_blender(V - origin[None, :])
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in Vb], [], [list(f) for f in faces])
    me.validate(clean_customdata=False)
    me.update()
    li = np.zeros(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", li)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", UVv[li].astype(np.float32).ravel())
    ca = me.color_attributes.new(name="Col", type='BYTE_COLOR', domain='POINT')
    ca.data.foreach_set("color_srgb", COLv.astype(np.float32).ravel())
    try:
        me.shade_smooth()
    except AttributeError:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # outward normals for every closed part (shell, tubes)
    import bmesh as _bm
    bm = _bm.new()
    bm.from_mesh(me)
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return ob


def write_meta(fbx_path):
    meta = fbx_path + ".meta"
    if os.path.exists(meta):
        print("CHECK meta kept (exists):", meta)
        return
    rel = fbx_path.replace(ROOT + "/", "")
    guid = hashlib.md5(("bwk-vr-s1-fx:" + rel).encode()).hexdigest()
    with open(CROWN_META, encoding="utf-8") as fh:
        txt = fh.read()
    lines = txt.splitlines()
    out, skip = [], False
    for ln in lines:
        if ln.startswith("guid:"):
            out.append("guid: " + guid)
            continue
        if ln.startswith("  externalObjects:"):
            out.append("  externalObjects: {}")
            skip = True
            continue
        if skip:
            if ln.startswith("    ") or ln.startswith("  - "):
                continue
            skip = False
        out.append(ln)
    with open(meta, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    print("CHECK meta written (crown import settings, guid %s): %s" % (guid, meta))


def write_folder_meta(folder):
    meta = folder.rstrip("/") + ".meta"
    if os.path.exists(meta):
        return
    rel = folder.replace(ROOT + "/", "")
    guid = hashlib.md5(("bwk-vr-s1-folder:" + rel).encode()).hexdigest()
    with open(meta, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n"
                 "  userData: \n  assetBundleName: \n  assetBundleVariant: \n" % guid)
    print("CHECK folder meta written:", meta)


def preview_splash_material(m, floor=0.09, white_gain=0.55):
    """Preview look only (the FBX keeps the plain 'Splash' slot): see-through light-aqua body, white where the surface turns
    away from the view (rounded rims, fingers, drops) or where the vertex colour marks crest / finger white."""
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    gm = nt.nodes.new("ShaderNodeGamma"); gm.inputs[1].default_value = 1.0 / 2.2
    nt.links.new(at.outputs["Color"], gm.inputs[0])
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(gm.outputs[0], sp.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value = 0.80; mr.inputs["From Max"].default_value = 1.0
    nt.links.new(sp.outputs["Red"], mr.inputs["Value"])
    wm = nt.nodes.new("ShaderNodeMath"); wm.operation = 'MULTIPLY'; wm.inputs[1].default_value = white_gain
    nt.links.new(mr.outputs["Result"], wm.inputs[0])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'
    nt.links.new(pw.outputs[0], mx.inputs[0]); nt.links.new(wm.outputs[0], mx.inputs[1])
    op = nt.nodes.new("ShaderNodeMath"); op.operation = 'MAXIMUM'; op.inputs[1].default_value = floor
    nt.links.new(mx.outputs[0], op.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.70, 0.90, 1.0, 1.0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (0.93, 0.97, 1.0, 1.0)
    bs.inputs["Roughness"].default_value = 0.07
    if "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (0.85, 0.93, 1.0, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.2
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(op.outputs[0], ms.inputs[0])
    nt.links.new(tr.outputs[0], ms.inputs[1])
    nt.links.new(bs.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m.use_backface_culling = True
    try:
        m.use_transparency_overlap = False
    except Exception:
        pass


def flat_material(name, rgba, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = rgba
    bs.inputs["Roughness"].default_value = rough
    if emit is not None and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = emit
        bs.inputs["Emission Strength"].default_value = strength
    return m


def make_cam(name, pos_r, fwd_r, lens=None, vfov=None, shift_y=0.0):
    cd = bpy.data.cameras.new(name)
    if vfov is not None:
        cd.sensor_fit = 'VERTICAL'
        cd.angle_y = math.radians(vfov)
    else:
        cd.sensor_fit = 'HORIZONTAL'
        cd.sensor_width, cd.sensor_height = SENSOR_W, SENSOR_H
        cd.lens = lens
    cd.shift_y = shift_y
    cd.clip_start, cd.clip_end = 0.05, 200.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = U(*pos_r)
    co.rotation_euler = U(*fwd_r).to_track_quat('-Z', 'Y').to_euler()
    return co


def set_engine(scene):
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng
            return eng
        except TypeError:
            continue
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    return 'CYCLES'


def render(scene, cam, path, w, h, transparent=False):
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    os.makedirs(PV_DIR, exist_ok=True)
    noexport = os.environ.get("BWK_SPLASH_NOEXPORT", "") == "1"

    meshL, FL = build_left()
    meshC, CR = build_crest_l()
    meshR, FR = build_right()
    VL, VC, VR = meshL.arrays()[0], meshC.arrays()[0], meshR.arrays()[0]
    oL, oC, oR = origin_of(FL), CR["origin"], origin_of(FR)
    for tag, m, V, o in (("sheet L", meshL, VL, oL), ("crest L", meshC, VC, oC), ("crown R", meshR, VR, oR)):
        print("CHECK %s: %d verts, %d tris, bounds (runner) min %s max %s, origin %s" % (
            tag, len(V), m.tris(), np.round(V.min(0), 3), np.round(V.max(0), 3), np.round(o, 3)))

    splash = bpy.data.materials.new("Splash")
    splash.diffuse_color = (0.9, 0.97, 1.0, 1.0)
    obL = make_object("SM_FX_SplashSheet_L", meshL, oL, splash)
    obC = make_object("SM_FX_SplashCrest_L", meshC, oC, splash)
    obR = make_object("SM_FX_SplashSheet_R", meshR, oR, splash)
    fbxL = OUT_DIR + "/SM_FX_SplashSheet_L.fbx"
    fbxC = OUT_DIR + "/SM_FX_SplashCrest_L.fbx"
    fbxR = OUT_DIR + "/SM_FX_SplashSheet_R.fbx"
    if not noexport:
        os.makedirs(OUT_DIR, exist_ok=True)
        write_folder_meta(OUT_DIR)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import bwk_common as C
        for ob, path in ((obL, fbxL), (obC, fbxC), (obR, fbxR)):
            C.export_fbx([ob], path)          # identical settings to build_fx_crown_v7 (bwk_common.export_fbx)
            write_meta(path)
    plc = {
        "runner_fx": [placement("VR_SplashSheetL", fbxL.replace(ROOT + "/", ""), VL, "VRM_Splash"),
                      placement("VR_SplashCrestL", fbxC.replace(ROOT + "/", ""), VC, "VRM_Milk"),
                      placement("VR_SplashSheetR", fbxR.replace(ROOT + "/", ""), VR, "VRM_Milk")],
        "tris": {"sheet_L": meshL.tris(), "crest_L": meshC.tris(), "crown_R": meshR.tris()},
        "origin_runner": {"sheet_L": [round(float(x), 3) for x in oL], "crest_L": [round(float(x), 3) for x in oC],
                          "crown_R": [round(float(x), 3) for x in oR]},
    }
    with open(PV_DIR + "/placement.json", "w", encoding="utf-8") as fh:
        json.dump(plc, fh, indent=1)
    print("CHECK placement", json.dumps(plc))

    # ------------------------------------------------------------ preview scene (runner-frame placement)
    obL.location = U(*oL)
    obC.location = U(*oC)
    obR.location = U(*oR)
    preview_splash_material(splash)
    milk = bpy.data.materials.new("PV_Milk")
    preview_splash_material(milk, floor=0.62, white_gain=0.9)
    obC.data.materials[0] = milk
    obR.data.materials[0] = milk
    eng = set_engine(scene)
    try:
        scene.eevee.taa_render_samples = 48
    except Exception:
        pass
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new("PV_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.20, 0.10, 0.42, 1.0)
    bg.inputs[1].default_value = 0.9
    scene.world = world
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    water = bpy.context.active_object
    water.name = "PV_Water"
    water.data.materials.append(flat_material("PV_Water", (0.02, 0.28, 0.75, 1.0), 0.4, (0.03, 0.30, 0.80, 1.0), 0.35))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.325, location=U(0.0, 0.33, 0.0), segments=48, ring_count=24)
    masc = bpy.context.active_object
    masc.name = "PV_MascotStandIn"
    masc.data.materials.append(flat_material("PV_Pink", (0.85, 0.22, 0.48, 1.0), 0.7))
    bpy.ops.object.shade_smooth()
    sun = bpy.data.lights.new("PV_Sun", 'SUN')
    sun.energy = 3.0
    sun.angle = math.radians(8.0)
    so = bpy.data.objects.new("PV_Sun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = U(0.35, -1.0, 0.55).to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.lights.new("PV_Fill", 'AREA')
    fill.energy = 120.0
    fill.size = 3.0
    fill.color = (0.75, 0.85, 1.0)
    fo = bpy.data.objects.new("PV_Fill", fill)
    scene.collection.objects.link(fo)
    fo.location = U(1.5, 1.8, -2.5)
    fo.rotation_euler = (U(-0.4, 0.3, -0.6) - U(1.5, 1.8, -2.5)).to_track_quat('-Z', 'Y').to_euler()

    shift_b = LENS_SHIFT_Y * SENSOR_H / SENSOR_W           # Unity shift (sensor-height units) -> Blender (sensor-width units)
    cam = make_cam("PV_CompareCam", tuple(CAM_POS), tuple(CAM_FWD), lens=FOCAL_MM, shift_y=shift_b)
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    from bpy_extras.object_utils import world_to_camera_view
    test = np.array([[0.0, 0.0, 0.0], [-0.5, 0.6, -0.8], [0.4, 0.2, -0.15]])
    px, _ = project(test)
    bpy.context.view_layer.update()
    for p, q in zip(test, px):
        b = world_to_camera_view(scene, cam, U(*p))
        print("CHECK cam match runner %s -> numpy (%.4f, %.4f) blender (%.4f, %.4f)" % (p, q[0], q[1], b.x, 1.0 - b.y))
    rear = make_cam("PV_RearCam", tuple(REAR_POS), tuple(REAR_FWD), vfov=60.0)
    tq = make_cam("PV_ThreeQuarter", (-2.45, 1.55, -2.25), tuple(np.array([-0.40, 0.38, -0.72]) - np.array([-2.45, 1.55, -2.25])),
                  lens=32.0)
    side = make_cam("PV_SideFront", (-2.6, 0.75, 0.9), tuple(np.array([-0.45, 0.35, -0.70]) - np.array([-2.6, 0.75, 0.9])),
                    lens=35.0)
    print("CHECK engine", eng)
    render(scene, cam, PV_DIR + "/a_compare_view.png", 960, 540)
    render(scene, tq, PV_DIR + "/b_three_quarter.png", 960, 540)
    render(scene, side, PV_DIR + "/b2_side_front.png", 960, 540)
    render(scene, rear, PV_DIR + "/d_rear_gameplay_view.png", 304, 540)
    water.hide_render = True
    masc.hide_render = True
    render(scene, cam, PV_DIR + "/a_compare_view_splash_only_rgba.png", 960, 540, transparent=True)
    print("DONE splash sheet v1")


if IN_BLENDER and __name__ == "__main__":
    main()
