# VR_S1 Pass 1, owner P0-A (2026-12-01 21:50): GOLD DOORWAY + WASHING-MACHINE DRUM + INNER LIGHT RINGS + WALL STAR OUTLINES
# + RIGHT MACHINE HOUSING for the guarded scene BWK_VideoRebuild_S1. Helper build (lead session 73b9a8ae integrates in Unity;
# written by the builder of lead 09a3e935, first run + 3 corrections 2026-12-01 22:45-23:06, review numbers in NOTES.md).
# New geometry from scratch (nothing copied from bezi01 / old installers); real editable meshes, no image planes.
# Coordinates are authored in UNITY WORLD metres (x right, y up, z forward) and converted with B(); the FBX export uses the
# settings of vr_entrance_v1.export(), so the lead places every FBX at pos 0 / rot 0 / scale 1.
# Approved-frame measurements: Captures/vr_s1/drum_v2/meas/approved_measure.json; numbers + gaps: Captures/vr_s1/drum_v2/NOTES.md
# Run (headless, under the heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/drum_v2.py drum_v2
#   env DRUMV2_EXPORT=0 -> preview only (no FBX), DRUMV2_TAG=<name> -> preview file names, DRUMV2_VIEW2=1 -> extra 3/4 view.
import bpy, bmesh, math, json, os, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)      # no default cube / light / camera in previews
ROOT = "C:/Users/josia/thanksgiving"
FBX_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumV2"
CAP = ROOT + "/Captures/vr_s1/drum_v2"
LAYOUT = ROOT + "/Captures/step1_1130/layout/v5/layout.json"
EXPORT = os.environ.get("DRUMV2_EXPORT", "1") == "1"
TAG = os.environ.get("DRUMV2_TAG", "v1")
VIEW2 = os.environ.get("DRUMV2_VIEW2", "1") == "1"
CHECKS = os.environ.get("DRUMV2_CHECKS", "1") == "1"     # occluder check against the kept study FBX (read-only import)
# The delivered FBX (run "final", 2026-12-01 23:06) was built with GLOW_CLIP off: VRD2_FarGlowWall then runs s 42-101 and its
# s > 95 tail sits behind the end cap (invisible from inside the drum). DRUMV2_GLOW_CLIP=1 trims that tail on the next build.
GLOW_CLIP = os.environ.get("DRUMV2_GLOW_CLIP", "0") == "1"
os.makedirs(CAP, exist_ok=True)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


# ================================================================== locked compare camera (Unity world)
CAM_C = Vector((2.2306, 1.0332, 7.8895))
CAM_L = Vector((-2.0254, 1.0332, 16.9385))
FWD = (CAM_L - CAM_C).normalized()
RIGHT = Vector((FWD.z, 0.0, -FWD.x)).normalized()
UPV = Vector((0.0, 1.0, 0.0))
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
FPX = 1536 * FX            # focal length in pixels (1066.67, square pixels)


def proj(P):
    d = Vector(P) - CAM_C
    zc = d.dot(FWD)
    return (0.5 + FX * d.dot(RIGHT) / zc, CY - FY * d.dot(UPV) / zc, zc)


def ray_dir(u, v):
    return (FWD + RIGHT * ((u - 0.5) / FX) + UPV * ((CY - v) / FY)).normalized()


def back(u, v, zc):
    return CAM_C + FWD * zc + RIGHT * ((u - 0.5) / FX * zc) + UPV * ((CY - v) / FY * zc)


def yaw(v, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return Vector((v.x * c + v.z * s, v.y, -v.x * s + v.z * c))


# ================================================================== gameplay track = Unity spline (AutoSmooth knots)
class Track:
    """Bezier spline through the layout knots with Unity Splines AutoSmooth tangents (+ the straight 4 m extension knots the
    assembler adds), arc-length parameterised like TrackPath.Evaluate(distance)."""

    def __init__(self, path, extend_to=140.0, sub=48):
        pts = [Vector((p["x"], p["y"], p["z"])) for p in json.load(open(path, encoding="utf-8"))["track"]["centerline"]]
        L = sum((pts[i] - pts[i - 1]).length for i in range(1, len(pts)))
        d = (pts[-1] - pts[-2]).normalized()
        while L < extend_to:
            pts.append(pts[-1] + d * 4.0)
            L += 4.0
        n = len(pts)
        tan = []
        for i in range(n):
            prev = pts[i - 1] if i > 0 else pts[i]
            nxt = pts[i + 1] if i < n - 1 else pts[i]
            tan.append(self.auto_tangent(prev, pts[i], nxt))
        self.P, self.S = [pts[0].copy()], [0.0]
        for i in range(n - 1):
            p0, p3 = pts[i], pts[i + 1]
            p1, p2 = p0 + tan[i], p3 - tan[i + 1]
            for k in range(1, sub + 1):
                t = k / sub
                q = p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3
                self.S.append(self.S[-1] + (q - self.P[-1]).length)
                self.P.append(q)
        self.length = self.S[-1]

    @staticmethod
    def auto_tangent(prev, cur, nxt, tension=1.0 / 3.0):
        d1, d2 = (cur - prev).length, (nxt - cur).length
        if d1 < 1e-6:
            return (nxt - cur) * 0.1
        if d2 < 1e-6:
            return (cur - prev) * 0.1
        a = tension
        d1a, d2a, d12, d22 = d1 ** a, d2 ** a, d1 ** (2 * a), d2 ** (2 * a)
        return (nxt * d12 - prev * d22 + cur * (d22 - d12)) / (3.0 * d1a * (d1a + d2a))

    def _idx(self, s):
        lo, hi = 0, len(self.S) - 1
        s = max(0.0, min(self.length, s))
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.S[m] <= s:
                lo = m
            else:
                hi = m
        return lo, s

    def point(self, s):
        i, s = self._idx(s)
        t = (s - self.S[i]) / max(1e-9, self.S[i + 1] - self.S[i])
        return self.P[i].lerp(self.P[i + 1], t)

    def frame(self, s):
        """(centreline point, flat unit tangent, flat unit right) at distance s."""
        p = self.point(s)
        a, b = self.point(s - 0.25), self.point(s + 0.25)
        t = b - a
        t.y = 0.0
        t.normalize()
        return p, t, Vector((t.z, 0.0, -t.x)).normalized()


TR = Track(LAYOUT)
HAX = 1.0            # drum axis height above the centreline (= gameplay keep-out axis)
R_D = 2.10           # drum wall radius: clears the keep-out circle (1.6), the water sweep and both rail tubes
NT = 160             # cells around the drum
THETA = [2 * math.pi * j / NT for j in range(NT + 1)]


def axis(s):
    p, t, r = TR.frame(s)
    return p + UPV * HAX, t, r


def s_of_zc(zc_target):
    s = 8.0
    while s < 130:
        if proj(axis(s)[0])[2] >= zc_target:
            return s
        s += 0.02
    return s


# ================================================================== materials: Blender preview look, Unity names (unity_patch.json)
PV = {  # name: (base rgb, metallic, roughness, emission rgb, emission strength)
    "VRM_Gold": ((1.0, 0.74, 0.27), 0.65, 0.3, (1.0, 0.62, 0.18), 0.55),
    "VRM_Bulb": ((1.0, 0.9, 0.7), 0.0, 0.3, (1.0, 0.86, 0.62), 9.0),
    "VRM_DV2_BulbAmber": ((1.0, 0.6, 0.2), 0.0, 0.3, (1.0, 0.58, 0.16), 9.0),
    "VRM_DV2_Gasket": ((0.72, 0.52, 0.92), 0.0, 0.25, (0.55, 0.35, 0.8), 0.5),
    "VRM_DV2_Step": ((0.32, 0.1, 0.58), 0.2, 0.35, (0.3, 0.08, 0.6), 0.9),
    "VRM_DV2_Casing": ((0.72, 0.5, 0.84), 0.0, 0.35, (0.5, 0.3, 0.65), 0.35),
    "VRM_DV2_WallViolet": ((0.55, 0.2, 0.85), 0.3, 0.4, (0.42, 0.1, 0.7), 0.9),
    "VRM_DV2_WallPurple": ((0.42, 0.2, 0.88), 0.3, 0.4, (0.32, 0.12, 0.75), 0.9),
    "VRM_DV2_WallIndigo": ((0.3, 0.25, 0.92), 0.3, 0.4, (0.2, 0.2, 0.8), 1.0),
    "VRM_DV2_WallCobalt": ((0.18, 0.32, 0.98), 0.3, 0.4, (0.12, 0.28, 0.95), 1.1),
    "VRM_DV2_Flange": ((0.62, 0.38, 0.95), 0.2, 0.3, (0.55, 0.28, 0.92), 1.0),
    "VRM_DV2_SeamNeon": ((0.92, 0.32, 1.0), 0.0, 0.3, (0.95, 0.3, 1.0), 6.0),
    "VRM_DV2_Slot": ((0.04, 0.015, 0.1), 0.0, 0.6, (0.03, 0.01, 0.08), 0.3),
    "VRM_DV2_SlotGlowPink": ((1.0, 0.35, 0.85), 0.0, 0.4, (1.0, 0.3, 0.85), 4.0),
    "VRM_DV2_SlotGlowBlue": ((0.3, 0.55, 1.0), 0.0, 0.4, (0.25, 0.55, 1.0), 3.5),
    "VRM_NeonStarY": ((1.0, 0.8, 0.15), 0.0, 0.3, (1.0, 0.76, 0.08), 12.0),
    "VRM_NeonStarC": ((0.15, 0.75, 1.0), 0.0, 0.3, (0.05, 0.7, 1.0), 12.0),
    "VRM_DV2_StarOrange": ((1.0, 0.6, 0.1), 0.0, 0.3, (1.0, 0.55, 0.06), 12.0),
    "VRM_DV2_FarGlow": ((1.0, 0.9, 0.98), 0.0, 0.3, (1.0, 0.88, 0.98), 10.0),
    "VRM_DV2_FarHalo": ((0.95, 0.75, 1.0), 0.0, 0.3, (0.95, 0.72, 1.0), 6.0),
    "VRM_DV2_FarSpill": ((0.62, 0.6, 1.0), 0.0, 0.3, (0.6, 0.6, 1.0), 3.0),
    "VRM_DV2_EndCap": ((0.25, 0.2, 0.6), 0.0, 0.5, (0.36, 0.3, 0.85), 1.6),
}


def s2l(c):
    """sRGB 0-1 -> linear (the PV colours are written as sRGB, like the Unity colours in unity_patch.json)."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def make_materials():
    for name, (base, met, rough, em, es) in PV.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
        bsdf.inputs["Base Color"].default_value = (*s2l(base), 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Emission Color"].default_value = (*s2l(em), 1.0)
        bsdf.inputs["Emission Strength"].default_value = es
        m.diffuse_color = (*base, 1.0)


# ================================================================== mesh builder (Unity-space input, per-face material + UV)
class MB:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def v(self, pu):
        return self.bm.verts.new(B(pu))

    def face(self, verts, m, uvs=None, expect=None, smooth=True):
        f = self.bm.faces.new(verts)
        f.material_index = self.mi(m)
        f.smooth = smooth
        if uvs is not None:
            for l, uv in zip(f.loops, uvs):
                l[self.uv].uv = uv
        if expect is not None:
            f.normal_update()
            if f.normal.dot(B(expect)) < 0:
                f.normal_flip()
        return f

    def grid(self, rows, m, closed_u=False, expect_fn=None, uv_scale=(1.0, 1.0), smooth=True):
        """rows = list of lists of Unity points (same length); quads between consecutive rows; expect_fn(i, j) -> Unity dir."""
        V = [[self.v(p) for p in row] for row in rows]
        nr, nc = len(V), len(V[0])
        cols = nc if closed_u else nc - 1
        for i in range(nr - 1):
            for j in range(cols):
                j2 = (j + 1) % nc
                q = (V[i][j], V[i][j2], V[i + 1][j2], V[i + 1][j])
                uvs = [(j / cols * uv_scale[0], i / max(1, nr - 1) * uv_scale[1]),
                       ((j + 1) / cols * uv_scale[0], i / max(1, nr - 1) * uv_scale[1]),
                       ((j + 1) / cols * uv_scale[0], (i + 1) / max(1, nr - 1) * uv_scale[1]),
                       (j / cols * uv_scale[0], (i + 1) / max(1, nr - 1) * uv_scale[1])]
                self.face(q, m, uvs, expect_fn(i, j) if expect_fn else None, smooth)
        return V

    def finish(self):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(bpy.data.materials[mn])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def frame_pts(c, e1, e2, n, prof, phis):
    """revolve a closed profile [(r, z), ...] (z along n) around axis n through c; returns rows per profile point."""
    rows = []
    for (r, z) in prof:
        rows.append([c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z for ph in phis])
    return rows


def revolve(mb, c, e1, e2, n, prof, m, nseg=96, arc=None, smooth=True, cap=False):
    """closed profile revolved (full circle or arc=(deg0, deg1) with flat end caps); normals point away from the profile centre."""
    full = arc is None
    a0, a1 = (0.0, 360.0) if full else arc
    cnt = nseg if full else nseg + 1
    phis = [math.radians(a0 + (a1 - a0) * k / nseg) for k in range(cnt)]
    pc = (sum(p[0] for p in prof) / len(prof), sum(p[1] for p in prof) / len(prof))
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z) for ph in phis] for (r, z) in prof]
    npf = len(prof)
    for j in range(npf):
        j2 = (j + 1) % npf
        for k in range(cnt if full else cnt - 1):
            k2 = (k + 1) % cnt
            ph = 0.5 * (phis[k] + phis[k2 if k2 > k else k])
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            mid = ((prof[j][0] + prof[j2][0]) * 0.5, (prof[j][1] + prof[j2][1]) * 0.5)
            out = er * (mid[0] - pc[0]) + n * (mid[1] - pc[1])
            uvs = [(k / nseg * 4, j / npf), (k2 / nseg * 4, j / npf), (k2 / nseg * 4, (j + 1) / npf), (k / nseg * 4, (j + 1) / npf)]
            mb.face((V[j][k], V[j][k2], V[j2][k2], V[j2][k]), m, uvs, out, smooth)
    if not full and cap:
        for k, sgn in ((0, -1), (cnt - 1, 1)):
            ph = phis[k]
            tang = (e1 * -math.sin(ph) + e2 * math.cos(ph)) * sgn
            mb.face([V[j][k] for j in range(npf)], m, None, tang, False)
    return V


def torus(mb, c, e1, e2, n, R, a, m, nphi=96, nbeta=16, arc=None, cap=True, squash=1.0):
    prof = [(R + a * math.cos(2 * math.pi * k / nbeta), a * squash * math.sin(2 * math.pi * k / nbeta)) for k in range(nbeta)]
    return revolve(mb, c, e1, e2, n, prof, m, nphi, arc, True, cap)


def basis_from_normal(n):
    n = n.normalized()
    ref = UPV if abs(n.y) < 0.9 else Vector((1, 0, 0))
    e1 = ref.cross(n).normalized()
    e2 = n.cross(e1).normalized()
    return e1, e2


def disc_cyl(mb, c, n, r, h, m, nseg=32, smooth=True):
    """closed cylinder (axis n, centred at c, height h)."""
    e1, e2 = basis_from_normal(n)
    prof = [(0.0, -h / 2), (r, -h / 2), (r, h / 2), (0.0, h / 2)]
    # side + caps via a revolved closed profile (r=0 points collapse to the axis; remove_doubles welds them)
    return revolve(mb, c, e1, e2, n, prof, m, nseg, None, smooth)


def sphere(mb, c, r, m, scale=(1, 1, 1), basis=None, nu=16, nv=10):
    e1, e2, n = basis if basis else (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    rows = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rows.append([c + e1 * (r * scale[0] * math.sin(th) * math.cos(2 * math.pi * k / nu))
                     + e2 * (r * scale[1] * math.sin(th) * math.sin(2 * math.pi * k / nu))
                     + n * (r * scale[2] * math.cos(th)) for k in range(nu)])
    V = mb.grid(rows, m, closed_u=True, expect_fn=lambda i, j: (rows[i][j] - c))
    top, bot = mb.v(c + n * r * scale[2]), mb.v(c - n * r * scale[2])
    for k in range(nu):
        k2 = (k + 1) % nu
        mb.face((top, V[0][k], V[0][k2]), m, None, n, True)
        mb.face((bot, V[-1][k2], V[-1][k]), m, None, -n, True)


def tube_path(mb, pts, radius, m, normals=None, closed=False, sides=10, caps=True):
    """circular tube along a polyline of Unity points; normals = optional reference vectors per point."""
    n = len(pts)
    rings = []
    a_prev = None
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if normals:
            ref = normals[i]
        elif a_prev is None:
            ref = UPV if abs(t.y) < 0.9 else Vector((1, 0, 0))
        else:
            ref = a_prev                        # parallel transport: no twist where the pipe turns vertical
        a = (ref - t * ref.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        rings.append([pts[i] + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * radius
                      for k in range(sides)])
    if closed:
        rings.append(rings[0])
    V = [[mb.v(p) for p in r] for r in rings]
    if closed:
        V[-1] = V[0]
    for i in range(len(V) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            out = (rings[i][k] + rings[i + 1][k]) * 0.5 - (pts[i] + pts[(i + 1) % n]) * 0.5
            mb.face((V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]), m,
                    [(k / sides, i / n), ((k + 1) / sides, i / n), ((k + 1) / sides, (i + 1) / n), (k / sides, (i + 1) / n)], out, True)
    if caps and not closed:
        t0 = (pts[0] - pts[1]).normalized()
        t1 = (pts[-1] - pts[-2]).normalized()
        mb.face(V[0], m, None, t0, False)
        mb.face(V[-1], m, None, t1, False)


# ================================================================== 1. DOOR: fit the gold rim torus to the approved silhouette
DOOR_ZC = 7.3          # chosen camera depth of the door centre (s ~14.1: centre within 0.1 m of the track centreline)
DOOR_YAW = -6.0        # door axis = view ray rotated 6 deg left: shows the left side of the bore (layered lip) as approved
TGT = {"oL": 0.5808, "oR": 0.9338, "oT": 0.0606, "iL": 0.6124, "iR": 0.8960, "iT": 0.1186}   # approved scenery-only fit


def door_basis(cu, cv):
    P = back(cu, cv, DOOR_ZC)
    w = P - CAM_C
    w.y = 0.0
    n = yaw(w.normalized(), DOOR_YAW).normalized()
    e1 = Vector((n.z, 0.0, -n.x)).normalized()
    return P, n, e1, UPV.copy()


def torus_extremes(P, n, e1, e2, Rm, a, N=360):
    ou, iu = [], []
    for k in range(N):
        ph = 2 * math.pi * k / N
        er = e1 * math.cos(ph) + e2 * math.sin(ph)
        Q = P + er * Rm
        w = Q - CAM_C
        b0 = math.atan2(-er.dot(w), n.dot(w))
        for b in (b0, b0 + math.pi):
            X = Q + (er * math.cos(b) + n * math.sin(b)) * a
            (ou if math.cos(b) > 0 else iu).append(proj(X))
    return (min(p[0] for p in ou), max(p[0] for p in ou), min(p[1] for p in ou),
            min(p[0] for p in iu), max(p[0] for p in iu), min(p[1] for p in iu))


def fit_door():
    sc = DOOR_ZC / FPX
    x = [0.75575, 0.37255, (271.2 + 217.8) / 2 * sc, (271.2 - 217.8) / 2 * sc]
    tg = [TGT["oL"] * 1536, TGT["oR"] * 1536, TGT["oT"] * 864, TGT["iL"] * 1536, TGT["iR"] * 1536, TGT["iT"] * 864]

    def res(x):
        P, n, e1, e2 = door_basis(x[0], x[1])
        e = torus_extremes(P, n, e1, e2, x[2], x[3])
        r = [e[0] * 1536, e[1] * 1536, e[2] * 864, e[3] * 1536, e[4] * 1536, e[5] * 864]
        return [r[i] - tg[i] for i in range(6)]

    for it in range(7):
        r0 = res(x)
        J = []
        for k, h in enumerate((2e-4, 2e-4, 2e-3, 2e-3)):
            x2 = list(x)
            x2[k] += h
            r1 = res(x2)
            J.append([(r1[i] - r0[i]) / h for i in range(6)])
        A = Matrix([[sum(J[a][i] * J[b][i] for i in range(6)) + (1e-3 if a == b else 0) for b in range(4)] for a in range(4)])
        g = Vector([-sum(J[a][i] * r0[i] for i in range(6)) for a in range(4)])
        dx = A.inverted() @ g
        x = [x[k] + dx[k] for k in range(4)]
    return x, res(x)


make_materials()
(dcu, dcv, RM, AT), dres = fit_door()
PD, ND, E1, E2 = door_basis(dcu, dcv)
s_door = min((abs((TR.point(s) - PD).dot(ND)), s) for s in [k * 0.02 for k in range(200, 1000)])[1]
print("CHECK door fit: centre img (%.4f, %.4f) world %s  Rmid %.3f tube %.3f (inner %.3f outer %.3f)  residual px %s  s %.2f  axis %s"
      % (dcu, dcv, [round(c, 3) for c in PD], RM, AT, RM - AT, RM + AT, [round(r, 1) for r in dres], s_door, [round(c, 3) for c in ND]))

GOLD, BULB = "VRM_Gold", "VRM_Bulb"
door_objs = []

# --- gold rim: round-section torus (the owner's thick polished rim), 12 warm bulbs set into its front face in gold sockets
mb = MB("VRD2_DoorRim")
torus(mb, PD, E1, E2, ND, RM, AT, GOLD, nphi=128, nbeta=24)
N_BULB = 12
APP_BULBS = [0.6, 31.9, 63.5, 98.3, 132.0, 160.6, 184.3, 200.9]   # approved bulb blobs (meas/approved_measure.json, n > 300)
RC_PX = (0.7573 * 1536, 0.3744 * 864)                           # approved rim centre (px)


def img_ang(P):
    pu = proj(P)
    return math.degrees(math.atan2(RC_PX[1] - pu[1] * 864, pu[0] * 1536 - RC_PX[0])) % 360


def bulb_angles(ph0):
    return [img_ang(PD + (E1 * math.cos(math.radians(ph0 + 30.0 * k)) + E2 * math.sin(math.radians(ph0 + 30.0 * k))) * RM
                    - ND * (AT + 0.025)) for k in range(N_BULB)]


def phase_cost(ph0):
    angs = bulb_angles(ph0)
    return sum(min(((a - b + 180) % 360 - 180) ** 2 for b in angs) for a in APP_BULBS)


BULB_PHASE = min((phase_cost(p * 0.5), p * 0.5) for p in range(60))[1]
print("CHECK bulb phase %.1f deg, rms image-angle error %.1f deg" % (BULB_PHASE, math.sqrt(phase_cost(BULB_PHASE) / len(APP_BULBS))))
bulb_pts = []
for k in range(N_BULB):
    ph = math.radians(BULB_PHASE + 360.0 * k / N_BULB)
    er = E1 * math.cos(ph) + E2 * math.sin(ph)
    Q = PD + er * RM
    if Q.y < 0.15:                      # below the water: no bulb
        continue
    disc_cyl(mb, Q - ND * (AT - 0.015), ND, 0.105, 0.07, GOLD, 24)         # socket cup on the front of the tube
    bulb_pts.append(Q - ND * (AT + 0.025))
door_objs.append(mb.finish())
mb = MB("VRD2_DoorBulbs")
for c in bulb_pts:                     # approved bulbs ~20-22 px across at the door depth -> r ~0.08 m
    sphere(mb, c, 0.08, BULB, scale=(1, 1, 0.8), basis=(E1, E2, ND), nu=16, nv=10)
door_objs.append(mb.finish())

# --- layered lip: lavender gasket torus, darker violet bore (step)
R_IN = RM - AT
mb = MB("VRD2_DoorLip")
torus(mb, PD + ND * 0.16, E1, E2, ND, R_IN + 0.035, 0.07, "VRM_DV2_Gasket", nphi=128, nbeta=14)
BORE_R, BORE_Z0, BORE_Z1 = R_IN - 0.005, 0.2, 0.75
phis = [2 * math.pi * k / NT for k in range(NT)]
rows = [[PD + ND * z + (E1 * math.cos(ph) + E2 * math.sin(ph)) * BORE_R for ph in phis] for z in (BORE_Z0, 0.45, BORE_Z1)]
mb.grid(rows, "VRM_DV2_Step", closed_u=True, expect_fn=lambda i, j: -(E1 * math.cos(phis[j]) + E2 * math.sin(phis[j])))
door_objs.append(mb.finish())

# --- lavender casing (housing ring around the gold, merges with the right machine) + top-left post
mb = MB("VRD2_DoorCasing")


def rrect(r0, r1, z0, z1, rad_front, rad_back, n=5):
    pts = []
    for cx, cz, a0, rad in ((r1 - rad_front, z0 + rad_front, 270, rad_front), (r1 - rad_back, z1 - rad_back, 0, rad_back),
                            (r0 + rad_back, z1 - rad_back, 90, rad_back), (r0 + rad_front * 0.5, z0 + rad_front * 0.5, 180, rad_front * 0.5)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))
    return pts


# r1 review: a 0.6 m casing all round read as a big pale disc where the approved shows roller / background on the left.
# Approved lavender only shows right of the rim (towards the column) and at the top-left post -> narrower band, arc -25..145 deg.
CAS_R0, CAS_R1 = RM + AT - 0.06, 2.05
# r2: below -25 deg the drum shell's outside showed as a dark wedge right of the rim's lower part -> casing down to -40 deg
# r3: a dark sliver of shell exterior still showed below -40 deg -> down to -70 deg (under the water there; the slide incl.
# rails at the door spans -0.79..+1.10 m from the door centre = inside the casing's inner radius 1.69 m, so nothing is blocked)
revolve(mb, PD, E1, E2, ND, rrect(CAS_R0, CAS_R1, 0.02, 0.95, 0.12, 0.06), "VRM_DV2_Casing", 128, arc=(-70.0, 145.0), cap=True)
POST_LAT, POST_ZL = -1.36, 0.12        # r1: post projected u 0.633, approved vertical gold pipe at u ~0.617
pc = PD + E1 * POST_LAT + ND * POST_ZL
pc.y = 0.0
disc_cyl(mb, pc + UPV * 2.44, UPV, 0.19, 0.4, "VRM_DV2_Casing", 28)       # lavender stub y 2.24..2.64
disc_cyl(mb, pc + UPV * 2.45, UPV, 0.21, 0.1, GOLD, 28)                  # gold band
disc_cyl(mb, pc + UPV * 2.67, UPV, 0.17, 0.08, GOLD, 28)                 # collar
disc_cyl(mb, pc + UPV * 3.3, UPV, 0.12, 1.25, GOLD, 24)                  # gold pipe up out of frame
door_objs.append(mb.finish())

# ================================================================== 2. DRUM SHELL (bends with the track), slots, seams, rings, far end
# throat start: first drum ring entirely behind the bore end plane
s0 = s_door + 0.5
while True:
    A, t, r = axis(s0)
    zmin = min(((A + (r * math.cos(th) + UPV * math.sin(th)) * R_D) - PD).dot(ND) for th in THETA[::8])
    if zmin >= BORE_Z1 + 0.12:
        break
    s0 += 0.05
S_END = 95.0
R_RING = R_D - 0.1
S_RING1 = s_of_zc(R_RING * FPX / 100.0)        # approved ring 1 apparent radius ~100 px
S_RING2 = s_of_zc(R_RING * FPX / 61.0)         # approved ring 2 ~61 px
RING_STEP = S_RING2 - S_RING1
L_SEG = RING_STEP / 3.0
seams = []
s = S_RING1
while s - L_SEG > s0 + 0.8:
    s -= L_SEG
while s < S_END - 0.5:
    seams.append(round(s, 3))
    s += L_SEG
ring_s = [x for x in seams if abs(((x - S_RING1) / RING_STEP) - round((x - S_RING1) / RING_STEP)) < 1e-3 and x >= S_RING1 - 1e-3]
print("CHECK drum: s0 %.2f  seams %s  rings %s  L_seg %.2f" % (s0, seams, ring_s, L_SEG))

# segment boundaries and slot bands
bounds = [s0] + seams + [S_END]
SLOT_ROWS = (-1.0, 0.0, 1.0)     # r1: 5 rows 0.3 m apart merged into one band; approved shows dash columns ~0.9-1 m apart
SLOT_CELLS, SLOT_PITCH = 2, 3     # r1: 3-cell (0.25 m, ~28 px) dashes; approved dashes ~15-18 px -> 2 cells (0.165 m), 1-cell gap
SLOT_HALF = 0.05
SLOT_DEPTH = 0.07
SLOT_MAX_S = 62.0
breaks = set()
slot_rows = []          # (s_lo, s_hi, seg, row_idx)
for k in range(len(bounds) - 1):
    a, b = bounds[k], bounds[k + 1]
    mid = 0.5 * (a + b) if k > 0 else min(b - 1.4, a + 1.9)
    rows_here = []
    if mid < SLOT_MAX_S:
        for ri, dr in enumerate(SLOT_ROWS):
            lo, hi = mid + dr - SLOT_HALF, mid + dr + SLOT_HALF
            if lo > a + 0.25 and hi < b - 0.25:
                rows_here.append((lo, hi, k, ri))
    slot_rows += rows_here
    pts = [a, b] + [x for rr in rows_here for x in rr[:2]]
    pts.sort()
    for i in range(len(pts) - 1):
        lo, hi = pts[i], pts[i + 1]
        nstep = max(1, int(math.ceil((hi - lo) / (0.6 if lo < 60 else 1.2))))
        for q in range(nstep + 1):
            breaks.add(round(lo + (hi - lo) * q / nstep, 4))
S_LIST = sorted(breaks)


def seg_of(s):
    for k in range(len(bounds) - 1):
        if s < bounds[k + 1]:
            return k
    return len(bounds) - 2


def wall_mat(seg):
    # approved: violet / magenta only at the mouth, blue-violet around the cyan star, cobalt from the first bulb ring on
    # r2 measured blue 0.435 / violet 0.49 inside the opening vs approved 0.25 / 0.41 -> cobalt one ring deeper
    sm = 0.5 * (bounds[seg] + bounds[seg + 1])
    if sm < seams[1]:
        return "VRM_DV2_WallViolet"
    if sm < S_RING1:
        return "VRM_DV2_WallPurple"
    if sm < S_RING1 + RING_STEP:
        return "VRM_DV2_WallIndigo"
    return "VRM_DV2_WallCobalt"


def zone_of(thdeg):
    if 56.0 <= thdeg <= 124.0:          # r2: approved glowing ceiling band is wider than 64-116 deg
        return "top"
    if 160.0 <= thdeg <= 200.0:
        return "left"
    if thdeg >= 344.0 or thdeg <= 14.0:
        return "right"
    return None


def slot_mat(seg, zone):
    if zone == "top" and seg in (0, 1, 2):
        return "VRM_DV2_SlotGlowPink"
    if zone == "top" and seg in (3, 4, 6):
        return "VRM_DV2_SlotGlowBlue"
    return "VRM_DV2_Slot"


# slot cells: (row index in S_LIST, cell j) -> slot key ; slot = 3 cells around, 1 gap, staggered rows
slot_cells = {}
slots = []
row_of_s = {s: i for i, s in enumerate(S_LIST)}
for (lo, hi, seg, ri) in slot_rows:
    i = row_of_s[round(lo, 4)]
    assert S_LIST[i + 1] == round(hi, 4), (lo, hi)
    off = 0 if ri % 2 == 0 else 2
    j = off
    while j + SLOT_CELLS <= NT:
        thc = math.degrees(THETA[j] + 0.5 * SLOT_CELLS * (THETA[1] - THETA[0]))
        z = zone_of(thc)
        if z is not None and all(zone_of(math.degrees(THETA[j + q] + 0.5 * (THETA[1] - THETA[0]))) == z for q in range(SLOT_CELLS)):
            key = len(slots)
            slots.append((i, j, seg, z))
            for q in range(SLOT_CELLS):
                slot_cells[(i, j + q)] = key
        j += SLOT_PITCH
print("CHECK slots: rows %d slots %d breaks %d" % (len(slot_rows), len(slots), len(S_LIST)))

RINGPTS = []
for s in S_LIST:
    A, t, r = axis(s)
    RINGPTS.append((A, t, r, [A + (r * math.cos(th) + UPV * math.sin(th)) * R_D for th in THETA[:-1]],
                    [A + (r * math.cos(th) + UPV * math.sin(th)) * (R_D + SLOT_DEPTH) for th in THETA[:-1]]))

CHUNKS = [s0, 26.0, 40.0, 56.0, 72.0]
# consecutive row ranges (no shared rows between chunks -> no duplicated faces)
CH_IDX = [0] + [min(i for i, s in enumerate(S_LIST) if s >= c - 1e-6) for c in CHUNKS[1:]] + [len(S_LIST) - 1]
shell_objs = []
for ci in range(len(CH_IDX) - 1):
    i0, i1 = CH_IDX[ci], CH_IDX[ci + 1]
    mb = MB("VRD2_Shell_%d" % ci)
    VV = {}

    def VX(i, j):
        key = (i, j % NT)
        if key not in VV:
            VV[key] = mb.v(RINGPTS[i][3][j % NT])
        return VV[key]

    DV = {}

    def DX(i, j):
        key = (i, j % NT)
        if key not in DV:
            DV[key] = mb.v(RINGPTS[i][4][j % NT])
        return DV[key]

    for i in range(i0, i1):
        A = (RINGPTS[i][0] + RINGPTS[i + 1][0]) * 0.5
        sm = 0.5 * (S_LIST[i] + S_LIST[i + 1])
        wm = wall_mat(seg_of(sm))
        for j in range(NT):
            if (i, j) in slot_cells:
                continue
            c = (RINGPTS[i][3][j] + RINGPTS[i + 1][3][(j + 1) % NT]) * 0.5
            uvs = [(j / NT * 16, S_LIST[i] / 2.0), ((j + 1) / NT * 16, S_LIST[i] / 2.0),
                   ((j + 1) / NT * 16, S_LIST[i + 1] / 2.0), (j / NT * 16, S_LIST[i + 1] / 2.0)]
            mb.face((VX(i, j), VX(i, j + 1), VX(i + 1, j + 1), VX(i + 1, j)), wm, uvs, A - c, True)
    for (i, j, seg, z) in slots:
        if not (i0 <= i < i1):
            continue
        sm = slot_mat(seg, z)
        A = (RINGPTS[i][0] + RINGPTS[i + 1][0]) * 0.5
        loop = [(i, j + q) for q in range(SLOT_CELLS + 1)] + [(i + 1, j + q) for q in reversed(range(SLOT_CELLS + 1))]
        nl = len(loop)
        cen = sum((RINGPTS[a][3][b % NT] for a, b in loop), Vector()) / nl
        cen_d = sum((RINGPTS[a][4][b % NT] for a, b in loop), Vector()) / nl
        mid = (cen + cen_d) * 0.5
        for q in range(nl):
            a, b = loop[q], loop[(q + 1) % nl]
            wc = (RINGPTS[a[0]][3][a[1] % NT] + RINGPTS[b[0]][4][b[1] % NT]) * 0.5
            mb.face((VX(*a), VX(*b), DX(*b), DX(*a)), sm, [(0, 0), (1, 0), (1, 1), (0, 1)], mid - wc, False)
        for q in range(SLOT_CELLS):
            mb.face((DX(i, j + q), DX(i, j + q + 1), DX(i + 1, j + q + 1), DX(i + 1, j + q)), sm,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], A - cen_d, False)
    shell_objs.append(mb.finish())

# --- throat: bore end (door frame) -> first drum ring (hidden behind the opening from the compare camera)
mb = MB("VRD2_Throat")
A0, t0, r0 = axis(s0)
rowA = [PD + ND * BORE_Z1 + (E1 * math.cos(th) + E2 * math.sin(th)) * BORE_R for th in THETA[:-1]]
rowB = [A0 + (r0 * math.cos(th) + UPV * math.sin(th)) * R_D for th in THETA[:-1]]
mb.grid([rowA, rowB], "VRM_DV2_Step", closed_u=True,
        expect_fn=lambda i, j: (PD + ND * BORE_Z1).lerp(A0, 0.5) - (rowA[j] + rowB[j]) * 0.5)
shell_objs.append(mb.finish())

# --- seam flanges (raised lilac band) + thin magenta-violet neon; gold bulb rings at the ring seams. Arcs stop above the rails.
ARC = (-12.0, 192.0)
mb_f = MB("VRD2_Seams")
mb_r = MB("VRD2_BulbRings")
mb_rb = MB("VRD2_RingBulbs")
ring_report = []
for sk in seams:
    A, t, r = axis(sk)
    prof = [(R_D + 0.012, -0.14), (R_D - 0.03, -0.11), (R_D - 0.055, -0.06), (R_D - 0.062, 0.0), (R_D - 0.055, 0.06),
            (R_D - 0.03, 0.11), (R_D + 0.012, 0.14), (R_D + 0.03, 0.0)]
    revolve(mb_f, A, r, UPV, t, prof, "VRM_DV2_Flange", 128, arc=ARC, cap=True)
    is_ring = any(abs(sk - x) < 1e-3 for x in ring_s)
    if is_ring:
        torus(mb_r, A - t * 0.02, r, UPV, t, R_RING, 0.06, GOLD, nphi=128, nbeta=12, arc=ARC)
        nb = 36                          # approved rings read as rows of many small bulbs (every 10 deg)
        for q in range(nb):
            th = 2 * math.pi * (q + 0.5) / nb
            thd = math.degrees(th) % 360
            if not (thd <= ARC[1] - 4 or thd >= 360 + ARC[0] + 4):
                continue
            er = r * math.cos(th) + UPV * math.sin(th)
            sphere(mb_rb, A + er * R_RING - t * 0.08, 0.065, "VRM_DV2_BulbAmber", basis=(r, UPV, t), nu=10, nv=6)
        pr = proj(A)
        ring_report.append({"s": round(sk, 2), "centre_uv": [round(pr[0], 4), round(pr[1], 4)], "radius_px": round(R_RING * FPX / pr[2], 1)})
    else:
        torus(mb_f, A - t * 0.0, r, UPV, t, R_D - 0.085, 0.024, "VRM_DV2_SeamNeon", nphi=128, nbeta=8, arc=ARC)
shell_objs += [mb_f.finish(), mb_r.finish(), mb_rb.finish()]
print("CHECK rings", ring_report)

# --- far end: closed cap + emissive far glow disc + lilac halo (geometry, s = S_END)
def build_far(name, s_far, r_glow=1.6, r_halo=2.05):
    """closed end: cap + emissive white-pink glow disc + lilac halo ring (geometry, faces the incoming camera)."""
    mb = MB(name)
    A, t, r = axis(s_far)
    cA = mb.v(A)
    rim = [mb.v(A + (r * math.cos(th) + UPV * math.sin(th)) * R_D) for th in THETA[:-1]]
    for j in range(NT):
        mb.face((cA, rim[j], rim[(j + 1) % NT]), "VRM_DV2_EndCap", None, -t, False)
    for (r0_, r1_, mname, dz) in ((0.0, r_glow, "VRM_DV2_FarGlow", 0.08), (r_glow, r_halo, "VRM_DV2_FarHalo", 0.05)):
        rows = [[A - t * dz + (r * math.cos(th) + UPV * math.sin(th)) * rr for th in THETA[:-1]] for rr in (max(0.01, r0_), r1_)]
        mb.grid(rows, mname, closed_u=True, expect_fn=lambda i, j: -t)
    return mb.finish(), A


far_obj, A_far = build_far("VRD2_FarEnd", S_END)
shell_objs.append(far_obj)
far_uv = proj(A_far)
print("CHECK far end s %.1f projects (%.4f, %.4f) glow radius_px %.1f" % (S_END, far_uv[0], far_uv[1], 1.6 * FPX / far_uv[2]))
# OPTIONAL alternative (separate FBX, NOT in the main group): the track bends right, so the drum end at s 95 projects at u ~0.877
# while the approved far glow sits at u ~0.842 = where the drum axis is at s ~60. This glow cap closes the drum there instead
# (image match for the opening shot; the runner would reach it ~50 m into the run) - the lead decides whether to use it.
S_ALT = min((abs(proj(axis(s_)[0])[0] - 0.8417), s_) for s_ in [45.0 + 0.1 * k for k in range(300)])[1]
alt_obj, A_alt = build_far("VRD2_FarGlowAlt", S_ALT)
alt_uv = proj(A_alt)
print("CHECK far glow ALT s %.1f projects (%.4f, %.4f) glow radius_px %.1f" % (S_ALT, alt_uv[0], alt_uv[1], 1.6 * FPX / alt_uv[2]))

# ================================================================== 3. STARS: neon outlines on the drum wall (shape set in the compare view)
dg = bpy.context.evaluated_depsgraph_get()
wall_bvh = []
for ob in shell_objs:
    if ob.name.startswith("VRD2_Shell_"):
        wall_bvh.append(BVHTree.FromObject(ob, dg))


def cast(u, v):
    o, d = B(CAM_C), B(ray_dir(u, v))
    best = None
    for bvh in wall_bvh:
        hit = bvh.ray_cast(o, d, 300.0)
        if hit[0] is not None and (best is None or hit[3] < best[3]):
            best = hit
    return best


def star_outline_px(cx, cy, Ro, ratio, squash, rot, iters=2):
    pts = []
    for i in range(10):
        a = math.radians(90.0 + rot + 36.0 * i)
        rr = Ro if i % 2 == 0 else Ro * ratio
        pts.append((cx + rr * math.cos(a) * squash, cy - rr * math.sin(a)))
    for _ in range(iters):                          # Chaikin: rounded neon corners
        q = []
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            q.append((0.8 * p0[0] + 0.2 * p1[0], 0.8 * p0[1] + 0.2 * p1[1]))
            q.append((0.2 * p0[0] + 0.8 * p1[0], 0.2 * p0[1] + 0.8 * p1[1]))
        pts = q
    return pts


from mathutils import Quaternion
from mathutils.kdtree import KDTree
KD = KDTree(len(TR.P))
for _i, _p in enumerate(TR.P):
    KD.insert(_p, _i)
KD.balance()


def drum_r(P):
    """radial distance of a Unity point from the local drum axis (nearest centreline sample)."""
    _, idx, _ = KD.find(P)
    A_, t_, r_ = axis(TR.S[idx])
    d_ = P - A_
    return (d_ - t_ * d_.dot(t_)).length


def U_v(bv):
    return Vector((-bv.x, bv.z, -bv.y))


# r1: ray-cast (fully conforming) outlines stretched 2x (yellow), 4x (cyan) and broke (orange, 10 m) in depth because the
# camera sees those wall patches at grazing angles. Now: each star is a flat neon outline mounted at its wall point; its plane
# normal is the reversed view ray turned towards the wall normal by min(angle, 35 deg) (= flush with the wall where the wall is
# within 35 deg of facing the camera, else <= 1.22x stretch); outline points = exact pixel rays (screen shape kept), then
# pulled along their rays until the tube clears the wall by 2 cm (the star touches the wall at its outer edge).
MAX_TILT = 35.0
STARS = [  # name, material, centre (u, v) approved, Ro px (tube centreline), inner ratio, squash, rotation deg
    ("VRD2_Star_Yellow", "VRM_NeonStarY", (0.6804, 0.2763), 31.0, 0.5, 0.86, 4.0),
    ("VRD2_Star_Cyan", "VRM_NeonStarC", (0.7377, 0.3054), 31.5, 0.5, 0.79, -14.0),
    ("VRD2_Star_Orange", "VRM_DV2_StarOrange", (0.7838, 0.3301), 13.5, 0.5, 0.86, -12.0),
]
star_report = []
mb = MB("VRD2_Stars")
for (nm, mname, (su, sv), Ro, ratio, sq, rot) in STARS:
    hit = cast(su, sv)
    Pc, Nw = U_v(hit[0]), U_v(hit[1])
    vd = ray_dir(su, sv)
    if Nw.dot(vd) > 0:
        Nw = -Nw
    ang = math.degrees(Nw.angle(-vd))
    tilt = min(ang, MAX_TILT)
    n_s = (Quaternion((-vd).cross(Nw).normalized(), math.radians(tilt)) @ (-vd)) if ang > 1e-3 else Nw.copy()
    tr_ = max(0.03, 3.4 * proj(Pc)[2] / FPX)                 # neon tube ~7 px thick at any depth
    outline = star_outline_px(su * 1536, sv * 864, Ro, ratio, sq, rot)
    pts = []
    for (x, y) in outline:
        rd = ray_dir(x / 1536, y / 864)
        pts.append(CAM_C + rd * ((Pc - CAM_C).dot(n_s) / rd.dot(n_s)))
    lim = R_D - tr_ - 0.02
    f = 1.0
    if max(drum_r(p) for p in pts) > lim:
        lo, hi = 0.5, 1.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if max(drum_r(CAM_C + (p - CAM_C) * mid) for p in pts) <= lim:
                lo = mid
            else:
                hi = mid
        f = lo
    P3 = [CAM_C + (p - CAM_C) * f for p in pts]
    tube_path(mb, P3, tr_, mname, normals=[n_s] * len(P3), closed=True, sides=10)
    c3 = sum(P3, Vector()) / len(P3)
    ext = max((p - c3).length for p in P3)
    pr = proj(c3)
    sv_s = min((abs((TR.point(s) - c3).dot(axis(s)[1])), s) for s in [k * 0.05 for k in range(200, 1200)])[1]
    star_report.append({"name": nm, "centre_world": [round(c, 3) for c in c3], "s": round(sv_s, 2), "proj": [round(pr[0], 4), round(pr[1], 4)],
                        "max_extent_m": round(ext, 3), "tube_r": round(tr_, 3), "wall_angle_deg": round(ang, 1), "tilt_deg": round(tilt, 1),
                        "pull_factor": round(f, 3), "min_r_from_axis": round(min(drum_r(p) for p in P3), 3),
                        "max_r_from_axis": round(max(drum_r(p) for p in P3), 3)})
shell_objs.append(mb.finish())
print("CHECK stars", star_report)
# is the far end visible from the compare camera, or hidden behind the inner wall of the right bend?
_o = B(CAM_C)
_d = B(A_far) - _o
_dist = _d.length
_h = min((bv.ray_cast(_o, _d.normalized(), 400.0) for bv in wall_bvh), key=lambda h: h[3] if h[0] is not None else 1e9)
far_visible = _h[0] is None or _h[3] > _dist - 0.3
print("CHECK far end centre visible from the compare camera:", far_visible, "(wall hit at %.1f m, far end at %.1f m)" % (_h[3] if _h[0] is not None else -1, _dist))

# r3: the s 95 end is hidden behind the inner wall of the right bend (line of sight ends on the wall at ~36 m), so the approved
# far glow needs geometry where the opening camera's view of the tunnel ends: an emissive patch ON that wall (2 cm inside the
# ideal wall radius, in front of the slots), shaped by the approved glow ellipse (centre (0.8417, 0.3824), measured bbox
# 93 x 52 px -> semi-axes 52 x 34 px incl. the halo), clipped at the waterline. Gameplay-safe: wall-mounted, never over the water.
GLOW_C, GLOW_A, GLOW_B = (0.8417, 0.3824), 52.0, 34.0
RHOS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.52, 0.64, 0.76, 0.88, 1.0]
NA_G = 48


def wall_point(u, v):
    """first crossing of the pixel ray with the ideal drum wall (radius R_D - 0.02), ray-marched from inside the drum."""
    d = ray_dir(u, v)
    t = 12.0
    if drum_r(CAM_C + d * t) >= R_D - 0.02:
        return None
    while t < 140.0:
        t2 = t + 0.4
        if drum_r(CAM_C + d * t2) >= R_D - 0.02:
            lo, hi = t, t2
            for _ in range(22):
                mid = 0.5 * (lo + hi)
                if drum_r(CAM_C + d * mid) >= R_D - 0.02:
                    hi = mid
                else:
                    lo = mid
            return CAM_C + d * lo
        t = t2
    return None


gmb = MB("VRD2_FarGlowWall")
GRID = []
for rho in RHOS:
    row = []
    for m in range(NA_G if rho > 0 else 1):
        a = 2 * math.pi * m / NA_G
        P = wall_point((GLOW_C[0] * 1536 + GLOW_A * rho * math.cos(a)) / 1536, (GLOW_C[1] * 864 + GLOW_B * rho * math.sin(a)) / 864)
        if P is not None:
            _, idx, _ = KD.find(P)
            if P.y - TR.point(TR.S[idx]).y < 0.1:          # below / at the waterline -> no glow geometry
                P = None
            elif GLOW_CLIP and TR.S[idx] > S_END - 0.3:     # part behind the end cap (hidden from inside the drum)
                P = None
        row.append(P)
    GRID.append(row)


def glow_mat(rho_mid):
    return "VRM_DV2_FarGlow" if rho_mid < 0.36 else ("VRM_DV2_FarHalo" if rho_mid < 0.7 else "VRM_DV2_FarSpill")


cP = GRID[0][0]
if cP is not None:
    cv_ = gmb.v(cP)
    vrow = [gmb.v(p) if p is not None else None for p in GRID[1]]
    for m in range(NA_G):
        a_, b_ = vrow[m], vrow[(m + 1) % NA_G]
        if a_ is not None and b_ is not None:
            gmb.face((cv_, a_, b_), glow_mat(0.05), None, CAM_C - cP, True)
prev_v = [gmb.v(p) if p is not None else None for p in GRID[1]]
for k in range(1, len(RHOS) - 1):
    cur_v = [gmb.v(p) if p is not None else None for p in GRID[k + 1]]
    for m in range(NA_G):
        q = (prev_v[m], prev_v[(m + 1) % NA_G], cur_v[(m + 1) % NA_G], cur_v[m])
        if all(x is not None for x in q):
            gmb.face(q, glow_mat(0.5 * (RHOS[k] + RHOS[k + 1])), None, CAM_C - GRID[k][m], True)
    prev_v = cur_v
glow_obj = gmb.finish()
gpts = [p for row in GRID for p in row if p is not None]
glow_s = sorted(TR.S[KD.find(p)[1]] for p in gpts) if gpts else [0, 0]
print("CHECK far glow wall patch: %d/%d points on the wall, s %.1f..%.1f, tris %d" % (len(gpts), 1 + NA_G * (len(RHOS) - 1), glow_s[0], glow_s[-1],
      sum(len(p.vertices) - 2 for p in glow_obj.data.polygons)))
shell_objs.append(glow_obj)

# ================================================================== 4. RIGHT MACHINE: lavender column + gold bands + elbow pipe + paw medallion
mach = MB("VRD2_Machine")
COL_LAT, COL_ZL, COL_R, COL_Y0, COL_Y1 = 2.42, 0.3, 0.6, 0.05, 2.85     # r1: left edge u 0.939 vs approved 0.927-0.936;
# r2: column ended at v 0.46, approved body continues down into the foam (~v 0.55-0.6) -> base at the water level
cc = PD + E1 * COL_LAT + ND * COL_ZL
cc.y = 0.0
prof = [(0.0, COL_Y0), (COL_R - 0.08, COL_Y0), (COL_R, COL_Y0 + 0.08), (COL_R, COL_Y1 - 0.12), (COL_R - 0.12, COL_Y1), (0.0, COL_Y1)]
ex, ez = Vector((1, 0, 0)), Vector((0, 0, 1))
revolve(mach, cc, ex, ez, UPV, prof, "VRM_DV2_Casing", 64)
for (y0, y1, dr) in ((1.03, 1.33, 0.06), (0.45, 0.70, 0.05), (2.70, 2.80, 0.035)):
    bprof = [(COL_R - 0.02, y0), (COL_R + dr - 0.02, y0), (COL_R + dr, y0 + 0.02), (COL_R + dr, y1 - 0.02), (COL_R + dr - 0.02, y1), (COL_R - 0.02, y1)]
    revolve(mach, cc, ex, ez, UPV, bprof, GOLD, 64)
# elbow pipe: from beyond the right frame edge, over the column top, bending down into the casing's top-right
def dp(lat, y, zl):
    p = PD + E1 * lat + ND * zl
    return Vector((p.x, y, p.z))


# r1: the vertical leg projected at u 0.950; approved elbow comes down at u ~0.90 onto the casing top-right (v ~0.13-0.16)
PIPE_LAT, PIPE_Y, PIPE_RB = 1.5, 3.05, 0.34
path = [dp(3.9, PIPE_Y, 0.25), dp(3.0, PIPE_Y, 0.25), dp(PIPE_LAT + PIPE_RB, PIPE_Y, 0.25)]
for k in range(1, 10):
    a = math.radians(90.0 + 90.0 * k / 9)
    path.append(dp(PIPE_LAT + PIPE_RB + PIPE_RB * math.cos(a), PIPE_Y - PIPE_RB + PIPE_RB * math.sin(a), 0.25))
path += [dp(PIPE_LAT, 2.55, 0.25), dp(PIPE_LAT, 2.36, 0.25)]
tube_path(mach, path, 0.095, GOLD, sides=16)
disc_cyl(mach, dp(PIPE_LAT, 2.46, 0.25), UPV, 0.145, 0.1, GOLD, 24)
disc_cyl(mach, dp(PIPE_LAT + PIPE_RB * 2.2, PIPE_Y, 0.25), E1, 0.14, 0.09, GOLD, 24)   # flange on the horizontal run
# medallion on the column front where the approved shows it
mu, mv, mr_px = 0.974, 0.195, 55.0
o, d = CAM_C, ray_dir(mu, mv)
oc = Vector((o.x - cc.x, 0, o.z - cc.z))
dh = Vector((d.x, 0, d.z))
qa, qb, qc = dh.dot(dh), 2 * oc.dot(dh), oc.dot(oc) - COL_R ** 2
tt = (-qb - math.sqrt(max(0.0, qb * qb - 4 * qa * qc))) / (2 * qa)
MC = o + d * tt
radial = Vector((MC.x - cc.x, 0, MC.z - cc.z)).normalized()
tocam = (CAM_C - MC)
tocam.y = 0
mn = (radial + tocam.normalized()).normalized()
MR = mr_px * proj(MC)[2] / FPX
MC = MC + mn * 0.06
me1, me2 = basis_from_normal(mn)
disc_cyl(mach, MC, mn, MR, 0.1, GOLD, 48)
torus(mach, MC + mn * 0.05, me1, me2, mn, MR - 0.035, 0.035, GOLD, nphi=64, nbeta=10)
sphere(mach, MC + mn * 0.05 - me2 * MR * 0.16, MR * 0.36, GOLD, scale=(1.15, 0.92, 0.32), basis=(me1, me2, mn), nu=20, nv=10)
for (tx, ty) in ((-0.42, 0.2), (-0.15, 0.42), (0.15, 0.42), (0.42, 0.2)):
    sphere(mach, MC + mn * 0.05 + me1 * MR * tx + me2 * MR * ty, MR * 0.13, GOLD, scale=(1, 1.2, 0.45), basis=(me1, me2, mn), nu=12, nv=8)
mach_obj = mach.finish()
med_proj = proj(MC)
print("CHECK medallion world %s r %.3f proj (%.4f, %.4f) r_px %.1f" % ([round(c, 3) for c in MC], MR, med_proj[0], med_proj[1], MR * FPX / med_proj[2]))

# ================================================================== 5. checks: projections, gameplay clearance, triangle counts
all_objs = door_objs + shell_objs + [mach_obj]


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def U_of(bv):
    return Vector((-bv.x, bv.z, -bv.y))


report = {"door": {"centre_img": [round(dcu, 4), round(dcv, 4)], "centre_world": [round(c, 4) for c in PD], "axis": [round(c, 4) for c in ND],
                   "R_mid": round(RM, 4), "tube_radius": round(AT, 4), "inner_r": round(RM - AT, 4), "outer_r": round(RM + AT, 4),
                   "s": round(s_door, 2), "residual_px": [round(r, 1) for r in dres]},
          "approved_targets": TGT}
e = torus_extremes(PD, ND, E1, E2, RM, AT)
report["door"]["projected"] = {"oL": round(e[0], 4), "oR": round(e[1], 4), "oT": round(e[2], 4), "iL": round(e[3], 4), "iR": round(e[4], 4), "iT": round(e[5], 4)}
report["door"]["bulbs"] = [[round(c, 4) for c in proj(p)[:2]] for p in bulb_pts]
# gameplay: opening clearance at the water and min radius of drum walls from the keep-out axis
h = PD.y - 0.034
report["door"]["opening_half_width_at_water_m"] = round(math.sqrt(max(0.0, (RM - AT) ** 2 - h * h)), 3)
pc_, tc_, rc_ = TR.frame(s_door)
report["door"]["centre_lateral_vs_track_m"] = round((PD - pc_).dot(rc_), 3)
# exact keep-out check on the wall rings (analytic: every shell vertex sits at R_D or R_D + depth from the axis)
report["drum"] = {"R": R_D, "axis_height": HAX, "s0": round(s0, 2), "s_end": S_END, "seams": seams, "rings": ring_report,
                  "slots": len(slots), "wall_clear_of_keepout_m": round(R_D - 1.6, 3),
                  "wall_lateral_at_water_m": round(math.sqrt(R_D ** 2 - HAX ** 2), 3),
                  "rail_clearance_m": {"left": round(R_D - (math.hypot(1.74, 0.6) + 0.2), 3), "right": round(R_D - (math.hypot(1.74, 0.74) + 0.15), 3)},
                  "far_end_proj": [round(far_uv[0], 4), round(far_uv[1], 4)], "far_end_visible": far_visible,
                  "far_glow_alt": {"s": round(S_ALT, 2), "proj": [round(alt_uv[0], 4), round(alt_uv[1], 4)],
                                   "glow_radius_px": round(1.6 * FPX / alt_uv[2], 1), "tris": tris(alt_obj)}}
report["stars"] = star_report
if gpts:
    _pp = [proj(p) for p in gpts]
    report["far_glow_wall"] = {"points": len(gpts), "s_range": [round(glow_s[0], 2), round(glow_s[-1], 2)],
                               "proj_bbox": [round(min(p[0] for p in _pp), 4), round(max(p[0] for p in _pp), 4),
                                             round(min(p[1] for p in _pp), 4), round(max(p[1] for p in _pp), 4)],
                               "min_r_from_axis": round(min(drum_r(p) for p in gpts), 3), "tris": tris(glow_obj)}
report["machine"] = {"medallion_world": [round(c, 3) for c in MC], "medallion_r": round(MR, 3), "medallion_proj": [round(med_proj[0], 4), round(med_proj[1], 4)],
                     "medallion_r_px": round(MR * FPX / med_proj[2], 1), "column_centre": [round(cc.x, 3), round(cc.z, 3)], "column_r": COL_R,
                     "column_left_proj": round(proj(Vector((cc.x, 1.5, cc.z)) - E1 * COL_R)[0], 4),
                     "pipe_vertical_proj": [round(c, 4) for c in proj(dp(PIPE_LAT, 2.6, 0.25))[:2]]}
report["tris"] = {ob.name: tris(ob) for ob in all_objs}
report["tris_total"] = sum(report["tris"].values())
print("CHECK tris total", report["tris_total"], report["tris"])
report["post_top_proj"] = [round(c, 4) for c in proj(pc + UPV * 2.64)[:2]]
report["post_pipe_top_proj"] = [round(c, 4) for c in proj(pc + UPV * 3.9)[:2]]
report["column_top_proj_v"] = round(proj(Vector((cc.x, COL_Y1, cc.z)) - E1 * COL_R)[1], 4)
report["seam_px_radius"] = [[round(sk, 2), round(R_D * FPX / proj(axis(sk)[0])[2], 1)] for sk in seams]
with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=1)

# ================================================================== 6. matched-camera EEVEE preview (asset group only, dark violet world)
scene = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
try:
    scene.eevee.taa_render_samples = 16
except Exception:
    pass
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("DV2_World")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wnt = world.node_tree
bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None) or wnt.nodes.new("ShaderNodeBackground")
wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None) or wnt.nodes.new("ShaderNodeOutputWorld")
wnt.links.new(bg.outputs[0], wout.inputs[0])
bg.inputs[0].default_value = (0.05, 0.025, 0.1, 1.0)
bg.inputs[1].default_value = 1.0


def add_light(name, pu, energy, color, radius=0.3):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    try:
        ld.use_shadow = False
    except Exception:
        pass
    lo = bpy.data.objects.new(name, ld)
    lo.location = B(pu)
    scene.collection.objects.link(lo)
    return lo


# r1 preview was blown out (casing / gasket white, walls pale pink): ~1/3 of the r1 light energy
add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.2 + RIGHT * 0.6, 260.0, (1.0, 0.85, 0.75), 1.5)
add_light("L_door", PD - ND * 1.2 + UPV * 0.5, 160.0, (1.0, 0.8, 0.6), 1.0)
add_light("L_mach", cc - E1 * 0.2 - ND * 2.5 + UPV * 2.0, 160.0, (1.0, 0.9, 0.95), 1.0)
for sk in seams:
    A, t, r = axis(sk)
    is_ring = any(abs(sk - x) < 1e-3 for x in ring_s)
    add_light("L_seam_%.0f" % sk, A - t * 0.6, 110.0 if is_ring else 70.0, (1.0, 0.7, 0.4) if is_ring else (0.75, 0.4, 1.0), 0.5)

camd = bpy.data.cameras.new("DV2_Cam")
camd.sensor_fit = "HORIZONTAL"
camd.sensor_width = 36.0
camd.sensor_height = 20.25
camd.lens = 25.0
camd.shift_y = -0.13 * 20.25 / 36.0
camd.clip_start, camd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("DV2_Cam", camd)
scene.collection.objects.link(cam)
cam.location = B(CAM_C)
cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 864, 100
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
ver = []
for P in (PD, axis(30.0)[0], MC):
    wc = world_to_camera_view(scene, cam, B(P))
    pu = proj(P)
    ver.append([round(wc.x, 4), round(1 - wc.y, 4), round(pu[0], 4), round(pu[1], 4)])
print("VERIFY camera (blender u, v | formula u, v):", ver)
report["camera_verify"] = ver

scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
prev = CAP + "/preview_%s.png" % TAG
scene.render.filepath = prev
alt_obj.hide_render = True
tr0 = time.time()
bpy.ops.render.render(write_still=True)
print("PREVIEW", prev, "%.0f s" % (time.time() - tr0))
alt_obj.hide_render = False                          # variant with the optional far glow cap at s ~60
scene.render.filepath = CAP + "/preview_%s_altglow.png" % TAG
bpy.ops.render.render(write_still=True)
print("PREVIEW", scene.render.filepath)
alt_obj.hide_render = True
if VIEW2:
    cam2d = bpy.data.cameras.new("DV2_Cam2")
    cam2d.lens = 20.0
    cam2d.clip_start, cam2d.clip_end = 0.05, 300.0
    cam2 = bpy.data.objects.new("DV2_Cam2", cam2d)
    scene.collection.objects.link(cam2)
    eye = Vector((-4.5, 5.2, 9.5))
    look = Vector((2.2, 1.0, 19.0))
    cam2.location = B(eye)
    cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam2
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = CAP + "/view34_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    scene.camera = cam

# ================================================================== 7. FBX export (vr_entrance_v1.export settings) + unity_patch.json
def export(objs, fname):
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = FBX_DIR + "/" + fname
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(objs), "tris", sum(tris(o) for o in objs))
    return path


if EXPORT:
    export(door_objs, "VR_DrumV2_Door.fbx")
    export(shell_objs, "VR_DrumV2_Shell.fbx")
    export([mach_obj], "VR_DrumV2_RightMachine.fbx")
    export([alt_obj], "VR_DrumV2_FarGlowAlt.fbx")       # optional, see the far end note above
print("TIME after export %.0f s" % (time.time() - T0))

# ================================================================== 8. occluder check (read-only import of the kept study FBX, study transform)
# Which kept objects would sit INSIDE the new drum air volume (above the water zone), inside the door casing ring, or inside the
# right machine column -> candidates for hide_prefixes / hide_exact in unity_patch.json.
if CHECKS:
    from mathutils.kdtree import KDTree
    ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
    SYAW = math.radians(154.8085)
    SS, ST = 0.37, (2.2306, 0.0342, 7.8895)

    def Wst(bv):
        ux, uy, uz = -bv.x * SS, bv.z * SS, -bv.y * SS
        c, s_ = math.cos(SYAW), math.sin(SYAW)
        return Vector((ux * c + uz * s_ + ST[0], uy + ST[1], -ux * s_ + uz * c + ST[2]))

    kd = KDTree(len(TR.P))
    for i, p in enumerate(TR.P):
        kd.insert(p, i)
    kd.balance()
    occl = []
    for fname in ("VRS_Flume.fbx", "VRS_Hall.fbx", "VRS_Console.fbx", "VRS_Roller.fbx", "VRS_FoamBubbles.fbx", "VRS_Medallions.fbx"):
        before = set(bpy.data.objects.keys())
        try:
            bpy.ops.import_scene.fbx(filepath=ART + "/OpeningStudy_v2/" + fname)
        except Exception as ex:
            print("CHECK import failed", fname, ex)
            continue
        for o in [o for o in bpy.data.objects if o.name not in before]:
            if o.type != "MESH" or not o.data.vertices:
                continue
            mw, vs = o.matrix_world, o.data.vertices
            step = max(1, len(vs) // 300)
            Ps = [Wst(mw @ vs[k].co) for k in range(0, len(vs), step)]
            cnt = {"drum": 0, "door": 0, "machine": 0}
            for P in Ps:
                _, idx, _ = kd.find(P)
                s = TR.S[idx]
                if s0 + 0.3 < s < S_END:
                    A, t, r = axis(s)
                    d = P - A
                    d = d - t * d.dot(t)
                    if d.length < R_D - 0.05 and P.y - TR.point(s).y > 0.3:
                        cnt["drum"] += 1
                z = (P - PD).dot(ND)
                if -0.4 < z < 1.2:
                    rr = ((P - PD) - ND * z).length
                    if R_IN - 0.05 < rr < CAS_R1 + 0.25 and P.y > 0.3:
                        cnt["door"] += 1
                if math.hypot(P.x - cc.x, P.z - cc.z) < COL_R + 0.25 and COL_Y0 - 0.2 < P.y < COL_Y1 + 0.6:
                    cnt["machine"] += 1
            if any(cnt.values()):
                mn = [round(min(P[k] for P in Ps), 2) for k in range(3)]
                mx = [round(max(P[k] for P in Ps), 2) for k in range(3)]
                occl.append({"fbx": fname, "name": o.name, "samples": len(Ps), **cnt, "min": mn, "max": mx})
                print("CHECK occluder", fname, o.name, cnt, "of", len(Ps), "min", mn, "max", mx)
    report["occluders"] = occl
    print("TIME after checks %.0f s" % (time.time() - T0))

with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=1)
print("DONE drum_v2 %s in %.0f s" % (TAG, time.time() - T0))
