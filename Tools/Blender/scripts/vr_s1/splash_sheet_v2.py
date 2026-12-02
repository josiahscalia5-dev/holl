"""Bubble Wash Kingdom - VR_S1 opening splash v2: THIN, CLEAR water spray with many fingers + white froth (3D asset builder,
2026-12-01). Started from splash_sheet_v1.py (v1 files untouched).

Target = the owner's approved frame Reference/approved_opening_screen_1536.png:
  * LEFT  (SM_FX_SplashSheetV2_L, clear material): a mostly transparent spray rising from the water at his left-rear and
    fanning up-left to about hat-brim height - a thin curved sheet whose upper edge tears into ~20 thin streams of different
    lengths that curl outward-left, each thinning to a neck that ends in a round bead (x 0.10-0.26, y 0.49-0.86).
  * FROTH (SM_FX_SplashFrothV2_L, milk material): a white frothy ragged crest at the waterline from the foot of that spray to
    behind his tail (x 0.15-0.37, y 0.79-0.95) with short jagged fingers + beads, and the thin jet that rises onto his tail.
  * RIGHT (SM_FX_SplashSheetV2_R, milk material): a low white jagged froth fan at his right foot with short fingers pointing
    up-right (x 0.47-0.58, y 0.76-0.85).
Loose round droplets are NOT modelled (the lead's runner_drops); only bead tips on fingers.

Method (as v1, no reference pixels anywhere): hand-measured key points of the approved splash (normalized frame coords in
the DESIGN block) are cast back through the comparison camera (VR_CompareCam_0s expressed in the RUNNER frame) onto carrier
surfaces at the mascot's side / on the water, then pushed along their own view rays for 3D curvature, so the comparison view
keeps the approved outline while every other view sees curved 3D water. Every radius / thickness is given in frame widths
and converted to metres at its own depth, so the comparison-view widths match the approved pixels. Closed shells / tubes,
smooth normals, UV0 + vertex colour "Col".

RUNNER FRAME (v2 change): measured from the saved scene BWK_VideoRebuild_S1.unity (it66): Runner at world
(0.6879, 0.0357, 10.3294), rotation q (0.000131, -0.025321, -0.005182, 0.999666) = yaw -2.90 deg (+0.6 deg roll); the layout
centerline method (px2world world_of + segment direction) gives yaw -6.6 deg and the v1 constants. Validated by projecting
the v1 meshes as placed in it66 onto compare_0s_unity.png (they land on the visible v1 objects).

UNITY IMPORT (v2 change): the assembler sets each runner_fx root's localRotation = Euler(rot), which throws away the FBX
root rotation. With bwk_common.export_fbx + the crown .meta (bakeAxisConversion 1) Unity's mesh-local vertex is
(bx, by, -bz) of the Blender vertex (measured on all three v1 objects in it66: that is why v1 lay on its side, mirrored).
v2 therefore writes Blender vertices (x, y, -z) of the runner frame (minus the origin) -> Unity local = runner frame,
rot [0, 0, 0], scale 1 (height_m = native height).

Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/splash_sheet_v2.py vr_splash_sheet_v2
Env: BWK_SPLASH_NOEXPORT=1 -> previews only;  BWK_SPLASH_NORENDER=1 -> export only.
The geometry part has no bpy dependency (Captures/vr_s1/splash_sheet_v2/tools/check2d.py imports it with plain numpy).
"""
import json
import math
import os
import shutil
import sys
import uuid

import numpy as np

try:
    import bpy
    import bmesh
    from mathutils import Matrix, Vector
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

ROOT = "C:/Users/josia/thanksgiving"
OUT_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX"
WORK_DIR = ROOT + "/Tools/Blender/work"
PV_DIR = ROOT + "/Captures/vr_s1/splash_sheet_v2"
META_TEMPLATE = OUT_DIR + "/SM_FX_SplashSheet_L.fbx.meta"
NAMES = {"L": "SM_FX_SplashSheetV2_L", "F": "SM_FX_SplashFrothV2_L", "R": "SM_FX_SplashSheetV2_R"}


# ================================================================ small maths
def nrm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


# ================================================================ runner frame + comparison camera (Unity conventions)
RUNNER_T = np.array([0.6879071, 0.035658717, 10.329449])          # saved scene it66, Runner transform (parents identity)
RUNNER_Q = (0.0001312559, -0.025321253, -0.005181894, 0.999666)
RUN_R = quat_mat(RUNNER_Q)
CAM_W, LOOK_W = np.array([2.2306, 1.0332, 7.8895]), np.array([-2.0254, 1.0332, 16.9385])
FOCAL_MM, SENSOR_W, SENSOR_H, LENS_SHIFT_Y = 25.0, 36.0, 20.25, -0.13
FX = FOCAL_MM / SENSOR_W           # focal length in image widths
FY = FOCAL_MM / SENSOR_H           # focal length in image heights
CY = 0.5 + LENS_SHIFT_Y            # principal point (from the top)
M_PER_FW = SENSOR_W / FOCAL_MM     # metres per frame width per metre of depth


def w2r(p):
    return RUN_R.T @ (np.asarray(p, float) - RUNNER_T)


def w2r_dir(v):
    return RUN_R.T @ np.asarray(v, float)


_f = nrm(LOOK_W - CAM_W)
CAM_POS = w2r(CAM_W)
CAM_FWD = nrm(w2r_dir(_f))
CAM_RIGHT = nrm(w2r_dir([_f[2], 0.0, -_f[0]]))
CAM_UP = nrm(np.cross(CAM_FWD, CAM_RIGHT))          # cross(fwd, right) = up in these (left-handed) component formulas
# lead's portrait rear view rear_s08_9x16 (vr2_config views: vfov 60, 720 x 1280), preview only
REAR_POS = w2r([0.261, 1.484, 6.906])
REAR_FWD = nrm(w2r_dir(np.array([0.651, 0.734, 13.879]) - np.array([0.261, 1.484, 6.906])))
WORLD_UP_R = w2r_dir([0.0, 1.0, 0.0])               # world up in the runner frame (roll 0.6 deg)


def project(P):
    """runner-frame points -> normalized image coords (x, y from the top-left) of the comparison camera + depth."""
    d = np.asarray(P, float) - CAM_POS
    zc = d @ CAM_FWD
    return np.stack([0.5 + FX * (d @ CAM_RIGHT) / zc, CY - FY * (d @ CAM_UP) / zc], -1), zc


def ray(xy):
    """camera ray through normalized image points; its forward component is 1 (P = C + zc * ray)."""
    xy = np.asarray(xy, float)
    a = (xy[..., 0] - 0.5) / FX
    b = (CY - xy[..., 1]) / FY
    return CAM_FWD + a[..., None] * CAM_RIGHT + b[..., None] * CAM_UP


def cast_plane(xy, Q, n):
    """-> points on the plane (Q, n), their depth zc, unit view-ray directions."""
    d = ray(xy)
    t = ((Q - CAM_POS) @ n) / (d @ n)
    return CAM_POS + t[..., None] * d, t, nrm(d)


def cast_water(xy, h=0.0):
    d = ray(xy)
    t = (h - CAM_POS[1]) / d[..., 1]
    return CAM_POS + t[..., None] * d


def depth(P):
    return (np.asarray(P, float) - CAM_POS) @ CAM_FWD


# ================================================================ DESIGN (approved frame, normalized x / y from the top-left)
# Hand-measured on 0.01 grids over 4x zooms of the approved 1536 x 864 frame (tools/z1, z5, z6, z3, z4.png).
# ---- LEFT clear sheet body (Coons patch; u 0 = mascot side -> 1 = outer side, v 0 = base on the water -> 1 = torn top edge)
L_BASE = [(0.258, 0.852), (0.234, 0.860), (0.207, 0.862), (0.182, 0.856)]
L_RIGHT = [(0.258, 0.852), (0.250, 0.805), (0.241, 0.760), (0.231, 0.722), (0.222, 0.693), (0.215, 0.668)]
L_RIM = [(0.215, 0.668), (0.206, 0.662), (0.196, 0.666), (0.187, 0.678), (0.179, 0.695), (0.173, 0.716)]
L_LEFT = [(0.182, 0.856), (0.172, 0.818), (0.166, 0.780), (0.167, 0.745), (0.173, 0.716)]
L_TAU, L_DELTA = 10.0, 0.0        # carrier plane: lean of its top away from the camera / turn about the vertical (deg)
L_CUP = 0.035                     # body bulges toward the camera (m)  (it2: .05 -> .035, it read as a glass bell)
L_TRAIL = 0.10                    # stream ends trail back toward the camera, i.e. behind him (m at the tip)
SHEET_TH_M = (0.006, 0.010)       # sheet thickness: body / rounded edge (m)  (it2: thinner edge, no white bead rim)
L_RIBS = 0.005                    # flow ribs on the sheet (m) -> white streaks under the Fresnel rim
L_NOTCH = (4.0, 0.30)             # it2: torn top edge = 4 notches dipping 30 % of the sheet height between the stream roots
# ---- LEFT streams (it2: 27 ribbons; the 8 long ones start at the base and run up over the sheet as white streaks):
# (name, image points root -> tip, bead radius fw, root radius fw)
L_STREAMS = [
    ("A",  [(0.240, 0.835), (0.228, 0.772), (0.215, 0.705), (0.210, 0.650), (0.204, 0.615), (0.196, 0.583), (0.185, 0.557),
            (0.171, 0.536), (0.154, 0.520), (0.135, 0.507), (0.117, 0.498), (0.104, 0.492)], 0.0048, 0.0040),
    ("B",  [(0.252, 0.840), (0.238, 0.772), (0.222, 0.705), (0.216, 0.662), (0.212, 0.628), (0.209, 0.598), (0.206, 0.574),
            (0.205, 0.553)], 0.0036, 0.0032),
    ("F",  [(0.228, 0.832), (0.218, 0.762), (0.207, 0.695), (0.200, 0.652), (0.192, 0.620), (0.181, 0.594), (0.168, 0.574),
            (0.156, 0.562), (0.146, 0.558)], 0.0038, 0.0034),
    ("C",  [(0.214, 0.838), (0.207, 0.770), (0.199, 0.708), (0.185, 0.678), (0.169, 0.657), (0.152, 0.645), (0.136, 0.636),
            (0.123, 0.629), (0.114, 0.624)], 0.0055, 0.0036),
    ("D",  [(0.202, 0.836), (0.196, 0.765), (0.191, 0.694), (0.179, 0.662), (0.169, 0.634), (0.161, 0.607), (0.155, 0.588)],
     0.0045, 0.0032),
    ("E",  [(0.222, 0.800), (0.197, 0.690), (0.188, 0.661), (0.178, 0.637), (0.169, 0.618)], 0.0040, 0.0026),
    ("G",  [(0.195, 0.836), (0.190, 0.765), (0.183, 0.725), (0.170, 0.706), (0.160, 0.698), (0.150, 0.696)], 0.0045, 0.0030),
    ("K",  [(0.248, 0.800), (0.236, 0.735), (0.228, 0.675), (0.224, 0.635), (0.221, 0.605)], 0.0030, 0.0026),
    ("A1", [(0.133, 0.506), (0.123, 0.509), (0.117, 0.516)], 0.0032, 0.0016),
    ("A2", [(0.151, 0.519), (0.144, 0.527), (0.140, 0.536)], 0.0030, 0.0016),
    ("A3", [(0.165, 0.529), (0.157, 0.543), (0.153, 0.557)], 0.0026, 0.0015),
    ("A4", [(0.183, 0.553), (0.181, 0.536), (0.184, 0.520)], 0.0026, 0.0015),
    ("A5", [(0.190, 0.585), (0.178, 0.552), (0.170, 0.528), (0.164, 0.510)], 0.0034, 0.0018),
    ("C2", [(0.193, 0.716), (0.176, 0.692), (0.159, 0.678), (0.141, 0.669), (0.125, 0.664)], 0.0036, 0.0022),
    ("C3", [(0.171, 0.660), (0.161, 0.652), (0.151, 0.652)], 0.0026, 0.0014),
    ("C4", [(0.140, 0.637), (0.132, 0.646), (0.128, 0.655)], 0.0024, 0.0013),
    ("H1", [(0.183, 0.752), (0.167, 0.740), (0.153, 0.737), (0.143, 0.738)], 0.0034, 0.0020),
    ("H2", [(0.180, 0.784), (0.163, 0.778), (0.151, 0.778), (0.142, 0.782)], 0.0036, 0.0021),
    ("H3", [(0.182, 0.816), (0.166, 0.814), (0.155, 0.819)], 0.0032, 0.0020),
    ("S1", [(0.205, 0.700), (0.199, 0.670)], 0.0026, 0.0016),
    ("S2", [(0.194, 0.706), (0.186, 0.682)], 0.0026, 0.0015),
    ("S3", [(0.185, 0.716), (0.175, 0.698)], 0.0028, 0.0015),
    ("S4", [(0.230, 0.770), (0.226, 0.744), (0.224, 0.726)], 0.0028, 0.0017),
    ("S5", [(0.241, 0.810), (0.237, 0.786)], 0.0026, 0.0017),
    ("S6", [(0.212, 0.712), (0.214, 0.686)], 0.0024, 0.0015),
    ("S7", [(0.176, 0.800), (0.165, 0.797)], 0.0024, 0.0015),
    ("S8", [(0.236, 0.700), (0.233, 0.676), (0.232, 0.660)], 0.0024, 0.0015),
]
STREAM_NECK = 0.5                 # radius at the neck before the bead, fraction of the root radius

# ---- FROTH churn at the waterline (x along the crest, left -> right): front edge on the water / crest top, same x stations.
# it2: a LOW churned mound (crest plane F_BACK m behind the front edge) instead of the v2-it1 vertical white wall
F_X = [0.160, 0.180, 0.200, 0.220, 0.240, 0.260, 0.280, 0.300, 0.320, 0.340, 0.360, 0.376]
F_BASE_Y = [0.905, 0.928, 0.946, 0.956, 0.962, 0.964, 0.962, 0.956, 0.948, 0.936, 0.922, 0.912]
F_TOP_Y = [0.872, 0.866, 0.874, 0.888, 0.893, 0.892, 0.884, 0.888, 0.893, 0.898, 0.903, 0.905]
F_BACK = 0.10
F_LIP = 0.015                     # lip leans toward the camera (m)
F_TH_M = (0.012, 0.020)           # froth thickness body / rounded top (m)
F_JAG = 0.30                      # random height jitter of the top edge (fraction)
F_LUMPS = 30                      # small froth lumps on the face / top
F_LUMP_R = (0.10, 0.18)           # lump radius, fraction of the local mound height
# fingers: (w along the crest 0..1, tip image xy, bead r fw, root r fw)
F_FINGERS = [
    (0.05, (0.163, 0.850), 0.0028, 0.0020), (0.12, (0.180, 0.845), 0.0030, 0.0020), (0.19, (0.198, 0.848), 0.0032, 0.0021),
    (0.25, (0.212, 0.858), 0.0028, 0.0019), (0.31, (0.228, 0.860), 0.0030, 0.0020), (0.37, (0.242, 0.866), 0.0026, 0.0018),
    (0.43, (0.256, 0.862), 0.0030, 0.0019), (0.49, (0.270, 0.858), 0.0034, 0.0020), (0.55, (0.284, 0.852), 0.0036, 0.0020),
    (0.60, (0.296, 0.846), 0.0032, 0.0019), (0.66, (0.312, 0.858), 0.0034, 0.0019), (0.72, (0.326, 0.872), 0.0030, 0.0018),
    (0.78, (0.340, 0.878), 0.0032, 0.0018), (0.84, (0.355, 0.876), 0.0036, 0.0018), (0.90, (0.368, 0.874), 0.0030, 0.0017),
    (0.96, (0.382, 0.884), 0.0026, 0.0016), (0.08, (0.170, 0.862), 0.0022, 0.0016), (0.28, (0.222, 0.872), 0.0022, 0.0016),
    (0.46, (0.262, 0.874), 0.0022, 0.0016), (0.63, (0.304, 0.870), 0.0024, 0.0016), (0.81, (0.348, 0.888), 0.0022, 0.0015),
]
TAIL_JET = (0.64, [(0.302, 0.885), (0.310, 0.858), (0.320, 0.832), (0.330, 0.812), (0.338, 0.797)], 0.0058, 0.0026, -0.60)

# ---- RIGHT foot froth fan (x stations left -> right); it2: low, with a fan of thin fingers up-right (approved z8 zoom)
R_X = [0.486, 0.498, 0.510, 0.522, 0.534, 0.546, 0.558]
R_BASE_Y = [0.842, 0.845, 0.843, 0.838, 0.832, 0.826, 0.820]
R_TOP_Y = [0.812, 0.800, 0.796, 0.800, 0.804, 0.808, 0.810]
R_BACK = 0.05
R_LIP = 0.010
R_TH_M = (0.010, 0.016)
R_JAG = 0.25
R_LUMPS = 8
R_LUMP_R = (0.10, 0.17)
R_FINGERS = [
    (0.05, (0.495, 0.766), 0.0030, 0.0019), (0.15, (0.504, 0.760), 0.0032, 0.0020), (0.25, (0.512, 0.774), 0.0028, 0.0018),
    (0.35, (0.520, 0.784), 0.0026, 0.0017), (0.47, (0.534, 0.777), 0.0028, 0.0017), (0.58, (0.549, 0.769), 0.0034, 0.0018),
    (0.66, (0.556, 0.755), 0.0034, 0.0016), (0.75, (0.567, 0.776), 0.0030, 0.0016), (0.85, (0.577, 0.786), 0.0026, 0.0015),
    (0.95, (0.588, 0.795), 0.0022, 0.0014), (0.99, (0.574, 0.802), 0.0020, 0.0013),
]

BODY_TINT = (0.78, 0.92, 1.00, 1.0)   # vertex colour (sRGB) of the clear body; ribs / beads whiter
STREAM_TINT = (0.90, 0.97, 1.00, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
FROTH_SHADE = (0.80, 0.87, 1.00, 1.0)  # froth near the water (blue-lavender)


# ================================================================ curves
def spline(points, n):
    """Catmull-Rom through the points, resampled to n points evenly spaced along the curve (any dimension)."""
    P = np.asarray(points, float)
    if len(P) == 2:
        P = np.vstack([P[0], (P[0] + P[1]) / 2, P[1]])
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


# ================================================================ closed shell with rounded edges (v1)
def grid_normals(P, toward=None):
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    N = nrm(np.cross(du, dv))
    if toward is not None:
        flip = np.sum(N * (toward - P), axis=-1) < 0
        N[flip] *= -1.0
    return N


def shell(mesh, P, N, T, UV, COL, part, K=5, rim_col=WHITE):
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
            cap_uv.append(UV[i, j].copy())
            cap_col.append(rim_col if j == nv - 1 else COL[i, j])      # the torn top edge is white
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


# ================================================================ stream tube: rounded root, tapering neck, round bead
def stream_tube(mesh, ctrl, r_root, r_neck, r_bead, uv_u, part, K=6, rings=None, col=STREAM_TINT, bead_col=WHITE, flat=0.55):
    """One closed surface of revolution along a smooth 3D path through ctrl (root ... bead centre): rounded root (buried in
    the sheet / crest), stream that thins from r_root to r_neck, a round bead of radius r_bead centred on the last point.
    it2: the stream cross-section is a flat RIBBON (thickness = flat x width) whose broad side faces the comparison camera
    -> clear centre + bright Fresnel edges like the approved water ribbons; it rounds up into the bead."""
    C = spline(ctrl, 160)
    tan_end = nrm(C[-1] - C[-4])
    ext = C[-1] + np.outer(np.linspace(0.0, 1.0, 25)[1:], tan_end * r_bead * 1.02)
    C = np.vstack([C, ext])
    acc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    Lc = acc[159]
    Ltot = acc[-1]
    a = np.linspace(0.0, Ltot, 500)
    fr = np.clip(a / max(Lc - r_bead, 1e-4), 0.0, 1.0)
    rt = r_root + (r_neck - r_root) * fr ** 0.8                       # thinning stream
    root = np.sqrt(np.clip(1.0 - ((r_root - a) / r_root) ** 2, 0.0, 1.0)) * r_root
    rt = np.where(a < r_root, np.minimum(rt, root), rt)
    rt = np.where(a <= Lc, rt, 0.0)
    rd = np.sqrt(np.clip(r_bead ** 2 - (a - Lc) ** 2, 0.0, None))
    r = np.maximum(rt, rd)
    ker = np.exp(-0.5 * (np.linspace(-3, 3, 21)) ** 2)
    ker /= ker.sum()
    rb = np.convolve(np.pad(r, 10, mode='edge'), ker, mode='valid')
    r = np.where(a < Lc, np.maximum(rb, 0.0), rd)                       # exact sphere on the bead's far half
    r = np.where(a < r_root, np.minimum(r, root), r)                    # exact rounded root
    if rings is None:
        rings = int(np.clip(Ltot / max(2.2 * r_neck + 0.6 * r_root, 1e-3), 9, 22))
    # stations: dense near both poles + around the bead
    u = np.linspace(0.0, 1.0, rings + 2)[1:-1]
    s = Ltot * (0.5 - 0.5 * np.cos(np.pi * u))
    s = np.sort(np.concatenate([s, Lc + r_bead * np.array([-0.75, -0.35, 0.3, 0.7])]))
    s = s[(s > 1e-5) & (s < Ltot - 1e-5)]
    cen = np.stack([np.interp(s, acc, C[:, k]) for k in range(3)], 1)
    rad = np.interp(s, a, r)
    tng = nrm(np.stack([np.interp(np.minimum(s + 1e-3, Ltot), acc, C[:, k]) - np.interp(np.maximum(s - 1e-3, 0), acc, C[:, k])
                        for k in range(3)], 1))
    frames = []
    prev = None
    for k, t in enumerate(tng):
        vd = CAM_POS - cen[k]
        a_ = vd - np.dot(vd, t) * t                       # toward the comparison camera, across the stream
        if np.linalg.norm(a_) < 1e-6:
            a_ = prev if prev is not None else nrm(np.cross(t, [0.0, 1.0, 0.0]))
        a_ = nrm(a_)
        prev = a_
        frames.append((a_, np.cross(t, a_)))
    fl = flat + (1.0 - flat) * smoothstep(Lc - 2.2 * r_bead, Lc - 0.6 * r_bead, s)   # ribbon -> round bead
    fl = np.minimum(1.0, fl + (1.0 - flat) * (1.0 - smoothstep(0.0, 1.5 * r_root, s)))  # round root
    verts, uvs, cols = [], [], []
    phis = np.linspace(0.0, 2 * np.pi, K, endpoint=False)
    for k in range(len(s)):
        nn, bb = frames[k]
        in_bead = s[k] > Lc - 0.8 * r_bead
        for ph in phis:
            verts.append(cen[k] + rad[k] * (math.cos(ph) * nn * fl[k] + math.sin(ph) * bb))
            uvs.append((uv_u, 0.9 + 0.1 * s[k] / Ltot))
            cols.append(bead_col if in_bead else col)
    i0 = len(verts)
    verts += [C[0], C[-1]]
    uvs += [(uv_u, 0.9), (uv_u, 1.0)]
    cols += [col, bead_col]
    faces = []
    for k in range(len(s) - 1):
        for m in range(K):
            a0, a1 = k * K + m, k * K + (m + 1) % K
            faces.append((a0, a1, a1 + K, a0 + K))
    last = (len(s) - 1) * K
    for m in range(K):
        faces.append((i0, (m + 1) % K, m))
        faces.append((i0 + 1, last + m, last + (m + 1) % K))
    mesh.add(np.array(verts), faces, np.array(uvs), np.array(cols), part)


def lump(mesh, c, radii, axes, part, seg=8, rings=6, col=WHITE):
    """closed ellipsoid (UV sphere) at c with radii along the orthonormal axes (3 x 3 rows)."""
    verts, uvs, cols = [], [], []
    for j in range(1, rings):
        th = math.pi * j / rings
        for i in range(seg):
            ph = 2 * math.pi * i / seg
            p = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])
            verts.append(c + (p[0] * radii[0]) * axes[0] + (p[1] * radii[1]) * axes[1] + (p[2] * radii[2]) * axes[2])
            uvs.append((i / seg, 1.0 - j / rings))
            cols.append(col)
    top, bot = len(verts), len(verts) + 1
    verts += [c + radii[1] * axes[1], c - radii[1] * axes[1]]
    uvs += [(0.5, 1.0), (0.5, 0.0)]
    cols += [col, col]
    faces = []
    for j in range(rings - 2):
        for i in range(seg):
            a0, a1 = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a0, a1, a1 + seg, a0 + seg))
    for i in range(seg):
        faces.append((top, (i + 1) % seg, i))
        last = (rings - 2) * seg
        faces.append((bot, last + i, last + (i + 1) % seg))
    mesh.add(np.array(verts), faces, np.array(uvs), np.array(cols), part)


# ================================================================ LEFT clear sheet + streams
def coons_img(B, T, L0, L1, nu, nv):
    Bs, Ts = spline(B, nu), spline(T, nu)
    L0s, L1s = spline(L0, nv), spline(L1, nv)
    u = np.linspace(0.0, 1.0, nu)[:, None, None]
    v = np.linspace(0.0, 1.0, nv)[None, :, None]
    return ((1 - v) * Bs[:, None, :] + v * Ts[:, None, :] + (1 - u) * L0s[None, :, :] + u * L1s[None, :, :]
            - ((1 - u) * (1 - v) * Bs[0] + u * (1 - v) * Bs[-1] + (1 - u) * v * Ts[0] + u * v * Ts[-1]))


def left_carrier():
    bm = spline(L_BASE, 3)[1]
    Q = cast_water(bm[None, :])[0]
    h0 = nrm((CAM_POS - Q) * np.array([1.0, 0.0, 1.0]))
    dl = math.radians(L_DELTA)
    h = np.array([h0[0] * math.cos(dl) + h0[2] * math.sin(dl), 0.0, -h0[0] * math.sin(dl) + h0[2] * math.cos(dl)])
    tl = math.radians(L_TAU)
    n = nrm(math.cos(tl) * h + math.sin(tl) * np.array([0.0, 1.0, 0.0]))
    return Q, n


SHEET_C = np.array([0.205, 0.765])     # image centre of the sheet body (cup bump)


def sheet_off(xy):
    xy = np.asarray(xy, float)
    g = np.exp(-(((xy[..., 0] - SHEET_C[0]) / 0.040) ** 2) - (((xy[..., 1] - SHEET_C[1]) / 0.085) ** 2))
    return -L_CUP * g                                     # negative = toward the camera


def build_left():
    mesh = Mesh()
    Q, n = left_carrier()
    nu, nv = 26, 13
    S = coons_img(L_BASE, L_RIM, L_RIGHT, L_LEFT, nu, nv)            # (nu, nv, 2) image grid
    # it2: torn top edge - each column ends lower between the stream roots (notches), so no smooth bell outline
    u1 = np.linspace(0.0, 1.0, nu)
    vtop = 1.0 - L_NOTCH[1] * ((1.0 - np.cos(2 * np.pi * L_NOTCH[0] * u1)) / 2.0) ** 1.5
    vg = np.linspace(0.0, 1.0, nv)
    S2 = np.empty_like(S)
    for i in range(nu):
        for c in range(2):
            S2[i, :, c] = np.interp(vg * vtop[i], vg, S[i, :, c])
    S = S2
    P0, zc, dn = cast_plane(S, Q, n)
    P = P0 + sheet_off(S)[..., None] * dn
    N = grid_normals(P, toward=CAM_POS)
    u = np.linspace(0.0, 1.0, nu)[:, None] * np.ones((1, nv))
    v = np.ones((nu, 1)) * np.linspace(0.0, 1.0, nv)[None, :]
    # flow ribs: streaks running from the base toward the stream roots (white under the Fresnel rim)
    rib = L_RIBS * (0.5 + 0.5 * np.cos(2 * np.pi * (u * 4.5 + 0.35 * v))) ** 3 * smoothstep(0.1, 0.4, v) * (1 - smoothstep(0.85, 1.0, v))
    P = P + N * rib[..., None]
    # skirt row under the water
    sk = P[:, :1].copy()
    sk[..., 1] = -0.04
    P = np.concatenate([sk, P], axis=1)
    N = grid_normals(P, toward=CAM_POS)
    vv = np.concatenate([np.zeros((nu, 1)), v], axis=1)
    uu = np.concatenate([u[:, :1], u], axis=1)
    side = np.maximum(smoothstep(0.10, 0.0, uu), smoothstep(0.90, 1.0, uu))
    T = SHEET_TH_M[0] + (SHEET_TH_M[1] - SHEET_TH_M[0]) * np.maximum(side, smoothstep(0.82, 1.0, vv))
    UV = np.stack([uu, vv * 0.9], -1)
    white = np.clip(0.45 * smoothstep(0.85, 1.0, vv) + 0.3 * side + 0.8 * (np.concatenate([np.zeros((nu, 1)), rib], 1) / L_RIBS) ** 2,
                    0.0, 1.0)
    COL = np.array(BODY_TINT)[None, None, :] * (1 - white[..., None]) + np.array(STREAM_TINT)[None, None, :] * white[..., None]
    shell(mesh, P, N, T, UV, COL, "sheet", K=5, rim_col=STREAM_TINT)
    # streams
    ytop = 0.71                        # image height where the long streams leave the sheet
    for k, (name, pts, r_bead, r_root) in enumerate(L_STREAMS):
        xy = np.array(pts, float)
        Pc, zs, ds = cast_plane(xy, Q, n)
        seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
        if xy[0, 1] > ytop + 0.03 and xy[:, 1].min() < ytop - 0.03:      # long stream: trail only above the sheet
            g = np.clip((ytop - xy[:, 1]) / (ytop - xy[:, 1].min()), 0.0, 1.0)
            ln = ytop - xy[:, 1].min()
        else:
            g = seg / max(seg[-1], 1e-6)
            ln = seg[-1]
        off = sheet_off(xy) - L_TRAIL * (g * min(1.0, ln / 0.12)) ** 1.3
        Pc = Pc + off[:, None] * ds
        z_root, z_tip = depth(Pc[0]), depth(Pc[-1])
        stream_tube(mesh, Pc, r_root * M_PER_FW * z_root, max(r_root * STREAM_NECK, 0.0009) * M_PER_FW * z_tip,
                    r_bead * M_PER_FW * z_tip, (k + 0.5) / len(L_STREAMS), "stream_" + name, K=6)
    return mesh, dict(Q=Q, n=n)


# ================================================================ froth ridges (left crest behind the tail, right foot)
def ridge(mesh, xs, base_y, top_y, lip, th, jag, n_lumps, fingers, seed, part, nw=34, nv=9, jet=None, back=0.0,
          lump_r=(0.16, 0.30)):
    rng = np.random.default_rng(seed)
    base_img = spline(np.stack([xs, base_y], 1), nw)
    top_img = np.stack([base_img[:, 0], np.interp(base_img[:, 0], xs, top_y)], 1)
    B = cast_water(base_img, 0.0)
    nh = nrm(CAM_FWD * np.array([1.0, 0.0, 1.0]))
    # each top point on the camera-facing vertical plane `back` m behind its own base point (it2: a low sloped mound)
    d = ray(top_img)
    t = np.sum((B + back * nh - CAM_POS) * nh, axis=1) / (d @ nh)
    T = CAM_POS + t[:, None] * d
    w = np.linspace(0.0, 1.0, nw)
    j = rng.uniform(-1.0, 1.0, nw)
    j = np.convolve(np.pad(j, 1, mode='edge'), [0.25, 0.5, 0.25], mode='valid')
    H = (T - B) * (1.0 + jag * j)[:, None]
    vv = np.linspace(0.0, 1.0, nv)
    P = np.zeros((nw, nv, 3))
    toward = -nh
    for i in range(nw):
        for jv, v in enumerate(vv):
            bulge = lip * (math.sin(math.pi * min(1.0, v * 1.1)) * 0.6 + smoothstep(0.55, 1.0, v) * 0.7)
            P[i, jv] = B[i] + H[i] * (v * (1.0 + 0.06 * math.sin(math.pi * v))) + toward * bulge
    P[:, 0, 1] = -0.035                                          # skirt under the water
    N = grid_normals(P, toward=CAM_POS)
    uu = w[:, None] * np.ones((1, nv))
    v2 = np.ones((nw, 1)) * vv[None, :]
    T_th = th[0] + (th[1] - th[0]) * smoothstep(0.65, 1.0, v2)
    UV = np.stack([uu, v2 * 0.9], -1)
    shade = smoothstep(0.45, 0.0, v2)
    COL = np.array(WHITE)[None, None, :] * (1 - shade[..., None]) + np.array(FROTH_SHADE)[None, None, :] * shade[..., None]
    shell(mesh, P, N, T_th, UV, COL, part, K=5)

    def rp(wq, vq):
        x, y = wq * (nw - 1), vq * (nv - 1)
        i, jj = min(int(x), nw - 2), min(int(y), nv - 2)
        fx, fy = x - i, y - jj
        return ((1 - fx) * (1 - fy) * P[i, jj] + fx * (1 - fy) * P[i + 1, jj] + (1 - fx) * fy * P[i, jj + 1]
                + fx * fy * P[i + 1, jj + 1])

    # froth lumps: churned water on the face and along the top
    for k in range(n_lumps):
        wq = (k + rng.uniform(0.1, 0.9)) / n_lumps
        vq = rng.uniform(0.25, 0.95)
        c = rp(wq, vq)
        hgt = np.linalg.norm(rp(wq, 1.0) - rp(wq, 0.0))
        r = hgt * rng.uniform(*lump_r)
        c = c + toward * r * 0.35
        ax0 = nrm(rp(min(wq + 0.02, 1), vq) - rp(max(wq - 0.02, 0), vq))
        ax1 = nrm(np.cross(toward, ax0))
        if ax1[1] < 0:
            ax1 = -ax1
        ax2 = nrm(np.cross(ax0, ax1))
        lump(mesh, c, (r * rng.uniform(1.0, 1.5), r * rng.uniform(0.7, 1.0), r * rng.uniform(0.7, 1.0)), (ax0, ax1, ax2),
             part + "_lump", seg=7, rings=5, col=WHITE)
    # jagged fingers + beads
    for k, (wq, tip, r_bead, r_root) in enumerate(fingers):
        R0 = rp(wq, 0.72)
        E = rp(wq, 1.0)
        bi = int(round(wq * (nw - 1)))
        dtp = ray(np.array(tip))
        tt = np.dot(B[bi] + back * nh - CAM_POS, nh) / np.dot(dtp, nh)       # tip on the crest plane
        D = CAM_POS + tt * dtp + toward * lip * 0.9
        zr, zt2 = depth(R0), depth(D)
        mid = E + (D - E) * 0.45 + (E - R0) * 0.25
        stream_tube(mesh, np.array([R0, E, mid, D]), r_root * M_PER_FW * zr, max(r_root * 0.5, 0.0009) * M_PER_FW * zt2,
                    r_bead * M_PER_FW * zt2, wq, part + "_finger", K=6, rings=9, col=WHITE, bead_col=WHITE)
    if jet is not None:
        wq, pts, r_bead, r_root, zplane = jet
        R0 = rp(wq, 0.7)
        xy = np.array(pts, float)
        # tip on the plane z = zplane (just behind his tail), the path in between on the crest's camera-facing plane
        bi = int(round(wq * (nw - 1)))
        dd = ray(xy)
        t_c = np.dot(B[bi] + back * nh - CAM_POS, nh) / (dd @ nh)  # depths on the crest's camera-facing plane
        t_end = (zplane - CAM_POS[2]) / dd[-1][2]                 # tip depth on the plane z = zplane
        g = np.linspace(0.0, 1.0, len(xy)) ** 1.5
        tq = t_c * (1 - g) + t_end * g
        Pc = CAM_POS + tq[:, None] * dd + (toward * lip)[None, :] * (1 - g)[:, None]
        ctrl = np.vstack([R0, Pc])
        stream_tube(mesh, ctrl, r_root * M_PER_FW * depth(R0), r_root * 0.45 * M_PER_FW * depth(Pc[-1]),
                    r_bead * M_PER_FW * depth(Pc[-1]), wq, part + "_tailjet", K=7, rings=18, col=WHITE, bead_col=WHITE)
    return dict(B=B, T=T, P=P)


def build_froth():
    mesh = Mesh()
    info = ridge(mesh, F_X, F_BASE_Y, F_TOP_Y, F_LIP, F_TH_M, F_JAG, F_LUMPS, F_FINGERS, 7, "froth", nw=36, nv=9,
                 jet=TAIL_JET, back=F_BACK, lump_r=F_LUMP_R)
    return mesh, info


def build_right():
    mesh = Mesh()
    info = ridge(mesh, R_X, R_BASE_Y, R_TOP_Y, R_LIP, R_TH_M, R_JAG, R_LUMPS, R_FINGERS, 19, "foot", nw=24, nv=8,
                 back=R_BACK, lump_r=R_LUMP_R)
    return mesh, info


def build_all():
    out = {}
    for key, fn in (("L", build_left), ("F", build_froth), ("R", build_right)):
        m, info = fn()
        V = m.arrays()[0]
        lo, hi = V.min(0), V.max(0)
        origin = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])   # bounds bottom-centre (runner frame)
        out[key] = dict(mesh=m, info=info, V=V, lo=lo, hi=hi, origin=origin)
    return out


def runner_fx_entry(name, fbx_rel, material, lo, hi):
    """pos / height_m so the assembler lands the mesh exactly where designed at scale 1.000 in the it66 runner pose:
    it scales by height_m / world-AABB height and moves the world-AABB bottom-centre onto holder.TransformPoint(pos)."""
    c = (lo + hi) / 2
    h = (hi - lo) / 2
    hy_w = float(np.abs(RUN_R[1]) @ h)                         # world half height of the rotated local box (roll 0.6 deg)
    pos = c - hy_w * WORLD_UP_R
    return {"name": name, "fbx": fbx_rel, "material": material,
            "pos": [round(float(pos[0]), 4), round(float(pos[1]), 4), round(float(pos[2]), 4)],
            "height_m": round(2 * hy_w, 4), "stretch": [1.0, 1.0, 1.0], "rot": [0.0, 0.0, 0.0]}


# ================================================================ Blender part
def U(x, y, z):
    """runner frame -> Blender PREVIEW space (proper physical layout: up = +Z; same as v1)."""
    return Vector((-x, -z, y))


def to_preview(P):
    P = np.asarray(P, float)
    return np.stack([-P[:, 0], -P[:, 2], P[:, 1]], 1)


def to_export(P):
    """runner frame -> Blender vertices for the FBX: Unity reads (bx, by, -bz) once the assembler resets the root rotation."""
    P = np.asarray(P, float)
    return np.stack([P[:, 0], P[:, 1], -P[:, 2]], 1)


def make_object(name, mesh, origin, mat, export=False):
    V, faces, UVv, COLv = mesh.arrays()
    Vb = to_export(V - origin[None, :]) if export else to_preview(V - origin[None, :])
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
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)          # outward normals for every closed part
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def write_meta_new(meta_path):
    """NEW FBX: copy of the template .meta with only a fresh guid (its externalObjects is already {})."""
    with open(META_TEMPLATE, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    out, skip = [], False
    guid = uuid.uuid4().hex
    for ln in lines:
        if ln.startswith("guid:"):
            out.append("guid: " + guid)
            continue
        if ln.startswith("  externalObjects:"):
            out.append("  externalObjects: {}")
            skip = not ln.strip().endswith("{}")
            continue
        if skip:
            if ln.startswith("    ") or ln.startswith("  - "):
                continue
            skip = False
        out.append(ln)
    tmp = meta_path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    os.replace(tmp, meta_path)
    print("CHECK meta written (guid %s): %s" % (guid, meta_path))


def export_one(ob, name):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import bwk_common as C
    os.makedirs(WORK_DIR, exist_ok=True)
    tmp = WORK_DIR + "/splash_sheet_v2_" + name + ".fbx"
    C.export_fbx([ob], tmp)
    dst = OUT_DIR + "/" + name + ".fbx"
    if not os.path.exists(dst + ".meta"):
        write_meta_new(dst + ".meta")                      # .meta BEFORE the FBX appears in Assets
    else:
        print("CHECK meta kept (exists):", dst + ".meta")
    os.replace(tmp, dst)                                   # atomic rename (same volume)
    print("CHECK moved", tmp, "->", dst)
    return dst


def preview_clear_material(name, edge_alpha=0.15, rim_power=2.2, bump_scale=9.0, bump_strength=0.45):
    """Preview of BWK/Soft _Mode 6 + _MilkGlass 1 (the recommended VRM_SplashSheetV2): body = rib noise * 0.85 + Fresnel^RimPower
    * 1.1; colour = lerp(water-blue film, milk white, body) x vertex colour; alpha = lerp(_MilkEdgeAlpha, 1, body * 1.15)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    gfr = nt.nodes.new("ShaderNodeMath"); gfr.operation = 'POWER'; gfr.inputs[1].default_value = rim_power
    L(lw.outputs["Facing"], gfr.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (bump_scale, bump_scale, bump_scale * 0.4)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 1.0
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    rb = nt.nodes.new("ShaderNodeMath"); rb.operation = 'MULTIPLY_ADD'; rb.use_clamp = True
    rb.inputs[1].default_value = 3.2; rb.inputs[2].default_value = -1.15
    L(nz.outputs["Fac"], rb.inputs[0])
    rs = nt.nodes.new("ShaderNodeMath"); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = bump_strength * 0.85
    L(rb.outputs[0], rs.inputs[0])
    g2 = nt.nodes.new("ShaderNodeMath"); g2.operation = 'MULTIPLY'; g2.inputs[1].default_value = 1.1
    L(gfr.outputs[0], g2.inputs[0])
    body = nt.nodes.new("ShaderNodeMath"); body.operation = 'ADD'; body.use_clamp = True
    L(rs.outputs[0], body.inputs[0]); L(g2.outputs[0], body.inputs[1])
    al = nt.nodes.new("ShaderNodeMath"); al.operation = 'MULTIPLY_ADD'; al.use_clamp = True
    al.inputs[1].default_value = 1.15 * (1.0 - edge_alpha); al.inputs[2].default_value = edge_alpha
    L(body.outputs[0], al.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (0.62, 0.90, 1.0, 1.0)       # _MilkThin film (x ~1.05 lit)
    mix.inputs["B"].default_value = (0.97, 0.99, 1.0, 1.0)       # _ColorA milk
    L(body.outputs[0], mix.inputs["Factor"])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    L(mix.outputs["Result"], mul.inputs["A"]); L(at.outputs["Color"], mul.inputs["B"])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.08
    L(mul.outputs["Result"], bs.inputs["Base Color"])
    if "Emission Color" in bs.inputs:
        L(mul.outputs["Result"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 0.55
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    L(al.outputs[0], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(bs.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m.use_backface_culling = True
    return m


def preview_milk_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (0.93, 0.95, 1.0, 1.0)
    bs.inputs["Roughness"].default_value = 0.35
    if "Subsurface Weight" in bs.inputs:
        bs.inputs["Subsurface Weight"].default_value = 0.15
    if "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (0.85, 0.9, 1.0, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.25
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])       # white / lavender-blue near the water
    m.use_backface_culling = True
    return m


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


def cam_from_basis(name, pos_r, fwd_r, up_r, lens=None, vfov=None, shift_y=0.0, w=1920, h=1080):
    cd = bpy.data.cameras.new(name)
    if vfov is not None:
        cd.sensor_fit = 'VERTICAL'
        cd.angle_y = math.radians(vfov)
    else:
        cd.sensor_fit = 'HORIZONTAL'
        cd.sensor_width, cd.sensor_height = SENSOR_W, SENSOR_H
        cd.lens = lens
    cd.shift_y = shift_y
    cd.clip_start, cd.clip_end = 0.03, 200.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    f = nrm(fwd_r)
    up = nrm(np.asarray(up_r, float) - np.dot(up_r, f) * f)
    r = nrm(np.cross(up, f))                  # runner-frame component formulas: cross(right, up) = fwd -> right = up x fwd
    rb, ub, bb = U(*r), U(*up), -U(*f)        # U is a reflection, so U(r) x U(up) = -U(fwd) = back: a proper Blender basis
    M = Matrix(((rb.x, ub.x, bb.x), (rb.y, ub.y, bb.y), (rb.z, ub.z, bb.z)))
    co.matrix_world = Matrix.Translation(U(*pos_r)) @ M.to_4x4()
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
    norender = os.environ.get("BWK_SPLASH_NORENDER", "") == "1"
    print("CHECK runner-frame camera pos %s fwd %s right %s up %s" % (np.round(CAM_POS, 4), np.round(CAM_FWD, 5),
                                                                       np.round(CAM_RIGHT, 5), np.round(CAM_UP, 5)))
    parts = build_all()
    for key, p in parts.items():
        print("CHECK %s %s: %d verts, %d tris, bounds min %s max %s (h %.3f)" % (
            key, NAMES[key], len(p["V"]), p["mesh"].tris(), np.round(p["lo"], 3), np.round(p["hi"], 3), p["hi"][1] - p["lo"][1]))
    clear = bpy.data.materials.new("SplashClear")
    milk = bpy.data.materials.new("SplashMilk")
    mats = {"L": clear, "F": milk, "R": milk}
    entries, tris = [], {}
    for key, p in parts.items():
        tris[NAMES[key]] = p["mesh"].tris()
    if not noexport:
        for key, p in parts.items():
            ob = make_object(NAMES[key], p["mesh"], p["origin"], mats[key], export=True)
            dst = export_one(ob, NAMES[key])
            bpy.data.objects.remove(ob, do_unlink=True)
    matkey = {"L": "VRM_SplashSheetV2", "F": "VRM_Milk", "R": "VRM_Milk"}
    rname = {"L": "VR_SplashSheetL", "F": "VR_SplashCrestL", "R": "VR_SplashSheetR"}
    for key, p in parts.items():
        entries.append(runner_fx_entry(rname[key], "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX/" + NAMES[key] + ".fbx",
                                       matkey[key], p["lo"], p["hi"]))
    plc = {"runner_fx": entries, "tris": tris,
           "origin_runner_bounds_bottom_centre": {NAMES[k]: [round(float(x), 4) for x in p["origin"]] for k, p in parts.items()},
           "camera_runner_frame": {"pos": [round(float(x), 5) for x in CAM_POS], "fwd": [round(float(x), 5) for x in CAM_FWD],
                                   "right": [round(float(x), 5) for x in CAM_RIGHT], "up": [round(float(x), 5) for x in CAM_UP]}}
    with open(PV_DIR + "/placement.json", "w", encoding="utf-8") as fh:
        json.dump(plc, fh, indent=1)
    print("CHECK placement", json.dumps(entries))
    if norender:
        print("DONE splash sheet v2 (no render)")
        return

    # ------------------------------------------------------------ preview scene (runner frame -> preview space)
    pv_clear = preview_clear_material("PV_Clear")
    pv_milk = preview_milk_material("PV_Milk")
    obs = {}
    for key, p in parts.items():
        obs[key] = make_object("PV_" + NAMES[key], p["mesh"], p["origin"], pv_clear if key == "L" else pv_milk)
        obs[key].location = U(*p["origin"])
    eng = set_engine(scene)
    try:
        scene.eevee.taa_render_samples = 48
    except Exception:
        pass
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new("PV_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.42, 0.30, 0.62, 1.0)
    bg.inputs[1].default_value = 0.9
    scene.world = world
    sun = bpy.data.lights.new("PV_Sun", 'SUN')
    sun.energy = 3.0
    sun.angle = math.radians(8.0)
    so = bpy.data.objects.new("PV_Sun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = U(0.35, -1.0, 0.55).to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.lights.new("PV_Fill", 'AREA')
    fill.energy = 150.0
    fill.size = 3.0
    fill.color = (0.80, 0.88, 1.0)
    fo = bpy.data.objects.new("PV_Fill", fill)
    scene.collection.objects.link(fo)
    fo.location = U(1.6, 1.8, -2.6)
    fo.rotation_euler = (U(-0.4, 0.3, -0.6) - U(1.6, 1.8, -2.6)).to_track_quat('-Z', 'Y').to_euler()
    shift_b = LENS_SHIFT_Y * SENSOR_H / SENSOR_W
    cam = cam_from_basis("PV_CompareCam", CAM_POS, CAM_FWD, CAM_UP, lens=FOCAL_MM, shift_y=shift_b)
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    test = np.array([[0.0, 0.0, 0.0], [-0.5, 0.6, -0.8], [0.4, 0.2, -0.15]])
    px, _ = project(test)
    for p_, q_ in zip(test, px):
        b = world_to_camera_view(scene, cam, U(*p_))
        print("CHECK cam match runner %s -> numpy (%.4f, %.4f) blender (%.4f, %.4f)" % (p_, q_[0], q_[1], b.x, 1.0 - b.y))
    print("CHECK engine", eng)
    rear = cam_from_basis("PV_RearCam", REAR_POS, REAR_FWD, WORLD_UP_R, vfov=60.0)
    # 1) comparison view + rear gameplay view, splash only (RGBA) for the composites; the water surface (runner y = 0) is a
    #    holdout so the under-water skirts are hidden as in Unity
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    hold = bpy.context.active_object
    hold.name = "PV_WaterHoldout"
    hm = bpy.data.materials.new("PV_Holdout")
    hm.use_nodes = True
    for nd in list(hm.node_tree.nodes):
        hm.node_tree.nodes.remove(nd)
    ho = hm.node_tree.nodes.new("ShaderNodeHoldout")
    hm.node_tree.links.new(ho.outputs[0], hm.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    hold.data.materials.append(hm)
    render(scene, cam, PV_DIR + "/a_compare_rgba.png", 1920, 1080, transparent=True)
    render(scene, rear, PV_DIR + "/c_rear_rgba.png", 720, 1280, transparent=True)
    bpy.data.objects.remove(hold, do_unlink=True)
    # stand-ins for the 3D proof views: water plane + mascot egg (body ~1.05 m wide) + hat ring
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    water = bpy.context.active_object
    water.name = "PV_Water"
    water.data.materials.append(flat_material("PV_WaterM", (0.03, 0.30, 0.80, 1.0), 0.35, (0.03, 0.30, 0.85, 1.0), 0.4))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=U(0.0, 0.42, 0.0), segments=40, ring_count=20)
    masc = bpy.context.active_object
    masc.name = "PV_MascotStandIn"
    masc.scale = (0.52, 0.50, 0.50)
    masc.data.materials.append(flat_material("PV_Pink", (0.88, 0.30, 0.55, 1.0), 0.7))
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.53, depth=0.40, location=U(0.0, 0.95, 0.0), vertices=40)
    hat = bpy.context.active_object
    hat.name = "PV_HatStandIn"
    hat.data.materials.append(flat_material("PV_Purple", (0.40, 0.18, 0.75, 1.0), 0.8))
    tq_pos = np.array([-2.35, 1.45, -1.55])
    tq = cam_from_basis("PV_ThreeQuarter", tq_pos, np.array([-0.30, 0.38, -0.45]) - tq_pos, [0, 1, 0], lens=30.0)
    sd_pos = np.array([-2.4, 0.55, 1.6])
    side = cam_from_basis("PV_SideFront", sd_pos, np.array([-0.15, 0.32, -0.45]) - sd_pos, [0, 1, 0], lens=32.0)
    render(scene, cam, PV_DIR + "/a_compare_standins.png", 960, 540)
    render(scene, tq, PV_DIR + "/b_three_quarter.png", 960, 540)
    render(scene, side, PV_DIR + "/b2_side_front.png", 960, 540)
    render(scene, rear, PV_DIR + "/d_rear_gameplay_view.png", 540, 960)
    print("DONE splash sheet v2")


if IN_BLENDER and __name__ == "__main__":
    main()
