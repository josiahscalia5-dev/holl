# VR_S1 Pass 1 follow-up, DRUM V3 (lead efa0e00d brief 2026-12-02 ~00:00): the washing-machine drum interior behind the gold door,
# upgraded from drum v2 (Tools/Blender/scripts/vr_s1/drum_v2.py, left unchanged) toward the owner's approved scenery-only frame
# (Captures/vr_s1/scenery_ref/scenery_aligned_1536.png; final authority Reference/approved_opening_screen_1536.png).
#  A. PERFORATION: raised scoop louvres = short hood rising from the wall toward the incoming camera, ending in a rounded dark MOUTH
#     (superellipse arch) that faces the compare / gameplay camera head-on, so the slots read as bold dashes even at grazing angles
#     (r1 tried recessed slots cut into the wall: sub-pixel on the deeper ceiling). Rows 0.5 m apart for s < 35 (section A = the 3
#     left-wall columns measured in the approved), 0.9 m to s 62, 1.3 m to s 78; ceiling 45-135 deg, left wall 150-205 deg (shorter
#     "tall" slots), right wall 335-40 deg; glowing mouths in the ceiling fields (pink section B, blue C / D).
#  B. GOLD BULB RINGS: bold band with a long sloped front face (wall at z -1.0 -> inner face 1.946 m; apparent ~2x v2's tube), 1.46x
#     bulbs (r 0.095), 40 per 360 deg over the arc above the rails, thin magenta neon lips on the outer and inner edge. Ring s / radii
#     as v2 (100 / 61 px).
#  C. SEAM FLANGES: slimmer (20 cm wide, 4 cm proud) with a thin magenta neon crest; none between ring 1 and ring 2 (approved has none).
#  D. COLOUR ZONES nearer the door: violet < 19.73 (seam), blue-violet < 24.79 (seam), indigo < 32, blue-violet (new, measured approved
#     hue 252) to ring 2, cobalt beyond + lit wall fields (magenta: section A upper-left + section B ceiling; blue: C / D ceiling) as new
#     materials VRM_DV3_FieldPink / VRM_DV3_FieldBlue / VRM_DV3_WallBlueViolet; field edges split along cell diagonals (smoother).
#  E. FAR GLOW: same wall patch / centroid as v2, white core ~50 % of v2's area, the tail behind the end cap trimmed.
# KEPT: the door (VR_DrumV2_Door.fbx) and the right machine (VR_DrumV2_RightMachine.fbx) are rebuilt here with v2's code ONLY for the
# matched preview (not exported); the stars are rebuilt with v2's code against a plain wall (positions / sizes identical within mm) and go
# into the v3 shell. Coordinates are UNITY WORLD metres converted with B(); place the FBX at pos 0 / rot 0 / scale 1.
# Run (headless, heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/drum_v3.py drum_v3
#   env DRUMV3_TAG=<name> preview names, DRUMV3_EXPORT=0 preview only, DRUMV3_VIEW2=0 no 3/4 view, DRUMV3_RING_BULBS=<n per 360 deg>
import bpy, bmesh, math, json, os, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
FBX_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumV3"
CAP = ROOT + "/Captures/vr_s1/drum_v3"
LAYOUT = ROOT + "/Captures/step1_1130/layout/v5/layout.json"
EXPORT = os.environ.get("DRUMV3_EXPORT", "1") == "1"
TAG = os.environ.get("DRUMV3_TAG", "v1")
VIEW2 = os.environ.get("DRUMV3_VIEW2", "1") == "1"
RING_BULBS = int(os.environ.get("DRUMV3_RING_BULBS", "40"))
os.makedirs(CAP, exist_ok=True)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


# ================================================================== locked compare camera (Unity world) - identical to v2
CAM_C = Vector((2.2306, 1.0332, 7.8895))
CAM_L = Vector((-2.0254, 1.0332, 16.9385))
FWD = (CAM_L - CAM_C).normalized()
RIGHT = Vector((FWD.z, 0.0, -FWD.x)).normalized()
UPV = Vector((0.0, 1.0, 0.0))
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
FPX = 1536 * FX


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


# ================================================================== gameplay track = Unity spline (AutoSmooth knots) - identical to v2
class Track:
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
        p = self.point(s)
        a, b = self.point(s - 0.25), self.point(s + 0.25)
        t = b - a
        t.y = 0.0
        t.normalize()
        return p, t, Vector((t.z, 0.0, -t.x)).normalized()


TR = Track(LAYOUT)
HAX = 1.0            # drum axis height above the centreline (= gameplay keep-out axis)
R_D = 2.10           # drum wall radius (unchanged: 0.5 m clear of the 1.6 m keep-out circle)
NT = 160             # cells around the drum
THETA = [2 * math.pi * j / NT for j in range(NT + 1)]
_AX = {}


def axis(s):
    key = round(s, 5)
    v = _AX.get(key)
    if v is None:
        p, t, r = TR.frame(s)
        v = (p + UPV * HAX, t, r)
        _AX[key] = v
    return (v[0].copy(), v[1].copy(), v[2].copy())


def s_of_zc(zc_target):
    s = 8.0
    while s < 130:
        if proj(axis(s)[0])[2] >= zc_target:
            return s
        s += 0.02
    return s


def wpt(s, th, d=0.0):
    """Unity point on the drum wall (radius R_D + d) at track distance s, angle th (0 = right wall, 90 deg = ceiling)."""
    A, t, r = axis(s)
    return A + (r * math.cos(th) + UPV * math.sin(th)) * (R_D + d)


# exact drum coordinates of a point (s along the axis, radial distance, angle) - used for clearances and placements
AXP = [p + UPV * HAX for p in TR.P]
KDA = KDTree(len(AXP))
for _i, _p in enumerate(AXP):
    KDA.insert(_p, _i)
KDA.balance()


def axis_coords(P):
    _, idx, _ = KDA.find(P)
    s = TR.S[idx]
    for _ in range(5):
        A, t, r = TR.frame(s)
        A = A + UPV * HAX
        s += (P - A).dot(t)
    A, t, r = TR.frame(s)
    A = A + UPV * HAX
    d = P - A
    d = d - t * d.dot(t)
    return s, d.length, math.degrees(math.atan2(d.dot(UPV), d.dot(r))) % 360.0


# ================================================================== materials: Blender preview look (Unity names)
# Preview colours mimic the lead's tuned Unity values (it94 vr2_config.json: URP Lit walls, colour mostly from emission = approved wall
# medians in linear; flange dark violet + magenta emission; BWK/Emissive glows) so the hue balance of the preview is comparable.
PV = {  # name: (base rgb sRGB, metallic, roughness, emission rgb sRGB, emission strength)
    "VRM_Gold": ((1.0, 0.74, 0.27), 0.65, 0.3, (1.0, 0.62, 0.18), 0.85),
    "VRM_Bulb": ((1.0, 0.9, 0.7), 0.0, 0.3, (1.0, 0.86, 0.62), 9.0),
    "VRM_DV2_BulbAmber": ((1.0, 0.62, 0.22), 0.0, 0.3, (1.0, 0.6, 0.2), 7.0),
    "VRM_DV2_Gasket": ((0.72, 0.52, 0.92), 0.0, 0.25, (0.55, 0.35, 0.8), 0.5),
    "VRM_DV2_Step": ((0.32, 0.1, 0.58), 0.2, 0.35, (0.3, 0.08, 0.6), 0.9),
    "VRM_DV2_Casing": ((0.72, 0.5, 0.84), 0.0, 0.35, (0.5, 0.3, 0.65), 0.35),
    "VRM_DV2_WallViolet": ((0.11, 0.05, 0.15), 0.2, 0.45, (0.561, 0.244, 0.749), 0.95),
    "VRM_DV2_WallPurple": ((0.06, 0.06, 0.15), 0.2, 0.45, (0.317, 0.298, 0.762), 0.95),
    "VRM_DV2_WallIndigo": ((0.05, 0.06, 0.16), 0.2, 0.45, (0.231, 0.317, 0.781), 0.95),
    "VRM_DV2_WallCobalt": ((0.03, 0.07, 0.16), 0.2, 0.45, (0.169, 0.351, 0.805), 0.95),
    "VRM_DV3_WallBlueViolet": ((0.08, 0.06, 0.16), 0.2, 0.45, (0.408, 0.314, 0.784), 0.95),
    "VRM_DV3_FieldPink": ((0.17, 0.05, 0.18), 0.2, 0.45, (0.85, 0.24, 0.88), 1.0),
    "VRM_DV3_FieldBlue": ((0.07, 0.09, 0.19), 0.2, 0.45, (0.35, 0.46, 0.94), 1.0),
    "VRM_DV2_Flange": ((0.25, 0.06, 0.45), 0.2, 0.35, (0.762, 0.317, 0.696), 0.8),
    "VRM_DV2_SeamNeon": ((1.0, 0.25, 0.75), 0.0, 0.3, (1.0, 0.25, 0.75), 2.5),
    "VRM_DV2_Slot": ((0.05, 0.02, 0.14), 0.0, 0.6, (0.18, 0.06, 0.47), 1.0),     # approved slot interiors (49,2,101)-(49,31,137)
    "VRM_DV2_SlotGlowPink": ((1.0, 0.35, 0.85), 0.0, 0.4, (1.0, 0.35, 0.85), 2.2),
    "VRM_DV2_SlotGlowBlue": ((0.3, 0.55, 1.0), 0.0, 0.4, (0.3, 0.55, 1.0), 2.2),
    "VRM_NeonStarY": ((1.0, 0.8, 0.15), 0.0, 0.3, (1.0, 0.76, 0.08), 12.0),
    "VRM_NeonStarC": ((0.15, 0.75, 1.0), 0.0, 0.3, (0.05, 0.7, 1.0), 12.0),
    "VRM_DV2_StarOrange": ((1.0, 0.6, 0.1), 0.0, 0.3, (1.0, 0.55, 0.06), 12.0),
    "VRM_DV2_FarGlow": ((1.0, 0.9, 0.98), 0.0, 0.3, (1.0, 0.9, 0.98), 5.0),
    "VRM_DV2_FarHalo": ((0.95, 0.75, 1.0), 0.0, 0.3, (0.95, 0.72, 1.0), 2.0),
    "VRM_DV2_FarSpill": ((0.5, 0.55, 1.0), 0.0, 0.3, (0.45, 0.52, 1.0), 1.1),
    "VRM_DV2_EndCap": ((0.25, 0.2, 0.6), 0.0, 0.5, (0.36, 0.3, 0.85), 1.6),
}


def s2l(c):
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


# ================================================================== mesh builder (Unity-space input, per-face material + UV) - v2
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


def revolve(mb, c, e1, e2, n, prof, m, nseg=96, arc=None, smooth=True, cap=False):
    """v2 revolve (normals away from the profile centroid; fine for round / compact profiles)."""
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


def revolve_convex(mb, c, e1, e2, n, prof, m, nseg=96, arc=None, smooth=True, cap=False):
    """revolve a CONVEX closed profile [(r, z)] with exact outward edge normals (long thin profiles: the centroid rule of revolve()
    can flip faces). Arc ends get flat caps (convex polygon -> one n-gon)."""
    area = sum(prof[i][0] * prof[(i + 1) % len(prof)][1] - prof[(i + 1) % len(prof)][0] * prof[i][1] for i in range(len(prof)))
    sgn = 1.0 if area > 0 else -1.0
    full = arc is None
    a0, a1 = (0.0, 360.0) if full else arc
    cnt = nseg if full else nseg + 1
    phis = [math.radians(a0 + (a1 - a0) * k / nseg) for k in range(cnt)]
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z) for ph in phis] for (r, z) in prof]
    npf = len(prof)
    for j in range(npf):
        j2 = (j + 1) % npf
        dr, dz = prof[j2][0] - prof[j][0], prof[j2][1] - prof[j][1]
        nr_, nz_ = dz * sgn, -dr * sgn            # outward normal of the edge in (r, z)
        for k in range(cnt if full else cnt - 1):
            k2 = (k + 1) % cnt
            ph = 0.5 * (phis[k] + phis[k2 if k2 > k else k])
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            out = er * nr_ + n * nz_
            uvs = [(k / nseg * 4, j / npf), (k2 / nseg * 4, j / npf), (k2 / nseg * 4, (j + 1) / npf), (k / nseg * 4, (j + 1) / npf)]
            mb.face((V[j][k], V[j][k2], V[j2][k2], V[j2][k]), m, uvs, out, smooth)
    if not full and cap:
        for k, sg in ((0, -1), (cnt - 1, 1)):
            ph = phis[k]
            tang = (e1 * -math.sin(ph) + e2 * math.cos(ph)) * sg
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
    e1, e2 = basis_from_normal(n)
    prof = [(0.0, -h / 2), (r, -h / 2), (r, h / 2), (0.0, h / 2)]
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
            ref = a_prev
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


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ================================================================== 1. DOOR (v2 code, unchanged; preview only - VR_DrumV2_Door.fbx is kept)
DOOR_ZC = 7.3
DOOR_YAW = -6.0
TGT = {"oL": 0.5808, "oR": 0.9338, "oT": 0.0606, "iL": 0.6124, "iR": 0.8960, "iT": 0.1186}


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
print("CHECK door fit (v2, unchanged): centre img (%.4f, %.4f) Rmid %.3f tube %.3f residual px %s s %.2f"
      % (dcu, dcv, RM, AT, [round(r, 1) for r in dres], s_door))
GOLD, BULB = "VRM_Gold", "VRM_Bulb"
door_objs = []
mb = MB("VRD2_DoorRim")
torus(mb, PD, E1, E2, ND, RM, AT, GOLD, nphi=128, nbeta=24)
N_BULB = 12
APP_BULBS = [0.6, 31.9, 63.5, 98.3, 132.0, 160.6, 184.3, 200.9]
RC_PX = (0.7573 * 1536, 0.3744 * 864)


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
bulb_pts = []
for k in range(N_BULB):
    ph = math.radians(BULB_PHASE + 360.0 * k / N_BULB)
    er = E1 * math.cos(ph) + E2 * math.sin(ph)
    Q = PD + er * RM
    if Q.y < 0.15:
        continue
    disc_cyl(mb, Q - ND * (AT - 0.015), ND, 0.105, 0.07, GOLD, 24)
    bulb_pts.append(Q - ND * (AT + 0.025))
door_objs.append(mb.finish())
mb = MB("VRD2_DoorBulbs")
for c in bulb_pts:
    sphere(mb, c, 0.08, BULB, scale=(1, 1, 0.8), basis=(E1, E2, ND), nu=16, nv=10)
door_objs.append(mb.finish())
R_IN = RM - AT
mb = MB("VRD2_DoorLip")
torus(mb, PD + ND * 0.16, E1, E2, ND, R_IN + 0.035, 0.07, "VRM_DV2_Gasket", nphi=128, nbeta=14)
BORE_R, BORE_Z0, BORE_Z1 = R_IN - 0.005, 0.2, 0.75
phis = [2 * math.pi * k / NT for k in range(NT)]
rows = [[PD + ND * z + (E1 * math.cos(ph) + E2 * math.sin(ph)) * BORE_R for ph in phis] for z in (BORE_Z0, 0.45, BORE_Z1)]
mb.grid(rows, "VRM_DV2_Step", closed_u=True, expect_fn=lambda i, j: -(E1 * math.cos(phis[j]) + E2 * math.sin(phis[j])))
door_objs.append(mb.finish())
mb = MB("VRD2_DoorCasing")


def rrect(r0, r1, z0, z1, rad_front, rad_back, n=5):
    pts = []
    for cx, cz, a0, rad in ((r1 - rad_front, z0 + rad_front, 270, rad_front), (r1 - rad_back, z1 - rad_back, 0, rad_back),
                            (r0 + rad_back, z1 - rad_back, 90, rad_back), (r0 + rad_front * 0.5, z0 + rad_front * 0.5, 180, rad_front * 0.5)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))
    return pts


CAS_R0, CAS_R1 = RM + AT - 0.06, 2.05
revolve(mb, PD, E1, E2, ND, rrect(CAS_R0, CAS_R1, 0.02, 0.95, 0.12, 0.06), "VRM_DV2_Casing", 128, arc=(-70.0, 145.0), cap=True)
POST_LAT, POST_ZL = -1.36, 0.12
pc = PD + E1 * POST_LAT + ND * POST_ZL
pc.y = 0.0
disc_cyl(mb, pc + UPV * 2.44, UPV, 0.19, 0.4, "VRM_DV2_Casing", 28)
disc_cyl(mb, pc + UPV * 2.45, UPV, 0.21, 0.1, GOLD, 28)
disc_cyl(mb, pc + UPV * 2.67, UPV, 0.17, 0.08, GOLD, 28)
disc_cyl(mb, pc + UPV * 3.3, UPV, 0.12, 1.25, GOLD, 24)
door_objs.append(mb.finish())

# ================================================================== 2. layout: s0, rings (v2 positions), seams (v2 minus ring1-ring2)
s0 = s_door + 0.5
while True:
    A_, t_, r_ = axis(s0)
    zmin = min(((A_ + (r_ * math.cos(th) + UPV * math.sin(th)) * R_D) - PD).dot(ND) for th in THETA[::8])
    if zmin >= BORE_Z1 + 0.12:
        break
    s0 += 0.05
s0 = round(s0, 4)
S_END = 95.0
R_REF = R_D - 0.1                                  # v2's ring reference radius (2.0 m): 100 / 61 px
S_RING1 = s_of_zc(R_REF * FPX / 100.0)
S_RING2 = s_of_zc(R_REF * FPX / 61.0)
RING_STEP = S_RING2 - S_RING1
L_SEG = RING_STEP / 3.0
seams_v2 = []
s = S_RING1
while s - L_SEG > s0 + 0.8:
    s -= L_SEG
while s < S_END - 0.5:
    seams_v2.append(round(s, 3))
    s += L_SEG
ring_s = [x for x in seams_v2 if abs(((x - S_RING1) / RING_STEP) - round((x - S_RING1) / RING_STEP)) < 1e-3 and x >= S_RING1 - 1e-3]
SEAMS = [x for x in seams_v2 if all(abs(x - y) > 1e-3 for y in ring_s) and not (ring_s[0] < x < ring_s[1])]
print("CHECK layout: s0 %.2f rings %s seams %s (v2 seams %s)" % (s0, ring_s, SEAMS, seams_v2))
FEATS = sorted([(s0, "start")] + [(x, "seam") for x in SEAMS] + [(x, "ring") for x in ring_s] + [(S_END, "end")])
# colour zones (lead brief: violet < 19, blue-violet < 24, indigo < 32, cobalt beyond; boundaries snapped to the seams where a seam
# flange hides the colour step). r3 measurement: the approved section between ring 1 and ring 2 is blue-violet (median (104, 80, 200),
# hue 252; deeper 266-274) and the lead's far-box target needs violet .39-.43 / blue .24-.27 -> s 32 .. ring 2 = new blue-violet wall.
ZONES = [(SEAMS[0], "VRM_DV2_WallViolet"), (SEAMS[1], "VRM_DV2_WallPurple"), (32.0, "VRM_DV2_WallIndigo"),
         (ring_s[1], "VRM_DV3_WallBlueViolet"), (1e9, "VRM_DV2_WallCobalt")]
FIELDS = [  # lit wall fields (material, s centre, s half-length, theta centre, theta half-width deg) - ellipses in (s, theta)
    # section A upper-left wall behind the rim (approved median (231, 99, 151), hue 336 = magenta class) around the yellow star
    ("VRM_DV3_FieldPink", 17.2, 1.25, 140.0, 20.0),
    # section B ceiling: the magenta-glowing slot field near the mouth (approved median (247, 66, 252), hue 298); its approved cluster
    # sits at u .745-.775, v .15-.175 = s ~19.9-21.9 just past the first seam, slightly left of the top (theta ~100)
    ("VRM_DV3_FieldPink", 20.9, 1.0, 100.0, 18.0),
    # sections C / D ceiling: blue / cyan-lit slot rows (approved C ceiling (83, 80, 214) hue 241, p75 (93, 117, 240))
    ("VRM_DV3_FieldBlue", 0.5 * (SEAMS[1] + ring_s[0]) - 0.45, 1.3, 93.0, 22.0),
    ("VRM_DV3_FieldBlue", 37.4, 2.6, 93.0, 18.0),
]


def field_of(s_, thd):
    for fi, (m, sc, sh, tc, th) in enumerate(FIELDS):
        dt = (thd - tc + 180.0) % 360.0 - 180.0
        if ((s_ - sc) / sh) ** 2 + (dt / th) ** 2 <= 1.0:
            return fi
    return None


def zone_mat(sm):
    for (lim, m) in ZONES:
        if sm < lim:
            return m
    return ZONES[-1][1]


def wall_mat(sm, thd):
    f = field_of(sm, thd)
    return FIELDS[f][0] if f is not None else zone_mat(sm)


# ================================================================== 3. STARS first (v2 code, cast against a PLAIN wall -> same as v2)
def plain_wall_bvh(s_a, s_b, step=0.25):
    bm = bmesh.new()
    rows_ = []
    s_ = s_a
    while s_ <= s_b + 1e-6:
        rows_.append([bm.verts.new(B(wpt(s_, th))) for th in THETA[:-1]])
        s_ += step
    for i in range(len(rows_) - 1):
        for j in range(NT):
            bm.faces.new((rows_[i][j], rows_[i][(j + 1) % NT], rows_[i + 1][(j + 1) % NT], rows_[i + 1][j]))
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


WALL_BVH = plain_wall_bvh(s0, 75.0)


def cast(u, v):
    o, d = B(CAM_C), B(ray_dir(u, v))
    hit = WALL_BVH.ray_cast(o, d, 300.0)
    return hit if hit[0] is not None else None


def star_outline_px(cx, cy, Ro, ratio, squash, rot, iters=2):
    pts = []
    for i in range(10):
        a = math.radians(90.0 + rot + 36.0 * i)
        rr = Ro if i % 2 == 0 else Ro * ratio
        pts.append((cx + rr * math.cos(a) * squash, cy - rr * math.sin(a)))
    for _ in range(iters):
        q = []
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            q.append((0.8 * p0[0] + 0.2 * p1[0], 0.8 * p0[1] + 0.2 * p1[1]))
            q.append((0.2 * p0[0] + 0.8 * p1[0], 0.2 * p0[1] + 0.8 * p1[1]))
        pts = q
    return pts


KD = KDTree(len(TR.P))
for _i, _p in enumerate(TR.P):
    KD.insert(_p, _i)
KD.balance()


def drum_r(P):
    """v2's radial distance (nearest CENTRELINE sample) - kept for the stars / far glow so they come out exactly as in v2."""
    _, idx, _ = KD.find(P)
    A_, t_, r_ = axis(TR.S[idx])
    d_ = P - A_
    return (d_ - t_ * d_.dot(t_)).length


def U_v(bv):
    return Vector((-bv.x, bv.z, -bv.y))


MAX_TILT = 35.0
STARS = [
    ("VRD3_Star_Yellow", "VRM_NeonStarY", (0.6804, 0.2763), 31.0, 0.5, 0.86, 4.0),
    ("VRD3_Star_Cyan", "VRM_NeonStarC", (0.7377, 0.3054), 31.5, 0.5, 0.79, -14.0),
    ("VRD3_Star_Orange", "VRM_DV2_StarOrange", (0.7838, 0.3301), 13.5, 0.5, 0.86, -12.0),
]
star_report = []
star_keep = []          # (centre, radius) -> no slots there (the approved shows the stars on plain wall)
mb_st = MB("VRD3_Stars")
for (nm, mname, (su, sv), Ro, ratio, sq, rot) in STARS:
    hit = cast(su, sv)
    Pc, Nw = U_v(hit[0]), U_v(hit[1])
    vd = ray_dir(su, sv)
    if Nw.dot(vd) > 0:
        Nw = -Nw
    ang = math.degrees(Nw.angle(-vd))
    tilt = min(ang, MAX_TILT)
    n_s = (Quaternion((-vd).cross(Nw).normalized(), math.radians(tilt)) @ (-vd)) if ang > 1e-3 else Nw.copy()
    tr_ = max(0.03, 3.4 * proj(Pc)[2] / FPX)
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
    tube_path(mb_st, P3, tr_, mname, normals=[n_s] * len(P3), closed=True, sides=10)
    c3 = sum(P3, Vector()) / len(P3)
    ext = max((p - c3).length for p in P3)
    pr = proj(c3)
    sv_s = min((abs((TR.point(s) - c3).dot(axis(s)[1])), s) for s in [k * 0.05 for k in range(200, 1200)])[1]
    star_keep.append((c3, ext + 0.3))
    star_report.append({"name": nm, "centre_world": [round(c, 3) for c in c3], "s": round(sv_s, 2), "proj": [round(pr[0], 4), round(pr[1], 4)],
                        "max_extent_m": round(ext, 3), "tube_r": round(tr_, 3), "wall_angle_deg": round(ang, 1), "tilt_deg": round(tilt, 1),
                        "pull_factor": round(f, 3), "min_r_from_axis": round(min(drum_r(p) for p in P3), 3),
                        "max_r_from_axis": round(max(drum_r(p) for p in P3), 3)})
print("CHECK stars", star_report)


# ================================================================== 4. far-glow points (v2 method) + perforation layout = raised scoop louvres
# r1 (recessed scoop slots cut into the wall) showed the hard limit: a hole can never look larger than its opening seen at the camera's
# grazing angle (~0.7 px tall on the ceiling of sections C / D) while the approved shows 3-8 px dashes. Raised louvres solve it: a short
# hood rises from the wall toward the incoming camera and ends in a rounded dark MOUTH (superellipse arch) that faces the compare /
# gameplay camera nearly head-on, so its apparent height = louvre height (5.5-8.5 cm) at any depth; no holes in the wall grid.
GLOW_C, GLOW_A, GLOW_B = (0.8417, 0.3824), 52.0, 34.0
RHOS = [0.0, 0.08, 0.16, 0.25, 0.34, 0.44, 0.55, 0.66, 0.78, 0.89, 1.0]
CORE_RHO, HALO_RHO = 0.25, 0.55
NA_G = 48


def wall_point(u, v):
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


GRID = []
for rho in RHOS:
    row = []
    for m in range(NA_G if rho > 0 else 1):
        a = 2 * math.pi * m / NA_G
        P = wall_point((GLOW_C[0] * 1536 + GLOW_A * rho * math.cos(a)) / 1536, (GLOW_C[1] * 864 + GLOW_B * rho * math.sin(a)) / 864)
        if P is not None:
            _, idx, _ = KD.find(P)
            if P.y - TR.point(TR.S[idx]).y < 0.1:          # at / below the waterline -> no glow geometry
                P = None
            elif TR.S[idx] > S_END - 0.3:                   # behind the end cap (v2 open issue 1: trimmed now)
                P = None
        row.append(P)
    GRID.append(row)
gpts = [p for row in GRID for p in row if p is not None]
KDG = KDTree(max(1, len(gpts)))
for _i, _p in enumerate(gpts):
    KDG.insert(_p, _i)
KDG.balance()


def ray_wall(u, v, Rw=R_D, t0=7.0, t1=60.0, step=0.1):
    """first exit of the pixel ray through the ideal drum wall (inside the drum, s > s0)."""
    d = ray_dir(u, v)
    t, inside = t0, False
    while t < t1:
        s_, rr, _ = axis_coords(CAM_C + d * t)
        if s_ > s0 + 0.05:
            if rr < Rw - 0.01:
                inside = True
            elif inside:
                lo, hi = t - step, t
                for _ in range(25):
                    mid = 0.5 * (lo + hi)
                    if axis_coords(CAM_C + d * mid)[1] >= Rw:
                        hi = mid
                    else:
                        lo = mid
                return CAM_C + d * hi
        t += step
    return None


LV_LEN_S = 0.22                    # hood length along s (mouth at the near end, hood meets the wall at the far end)
LV_P = 3.0                         # superellipse exponent of the mouth arch (rounded-rectangle look)
LV_XS = (-1.0, -0.8, -0.45, 0.0, 0.45, 0.8, 1.0)


def lv_h(s_):
    """louvre (mouth) height: 5.5 cm near the door -> 8.5 cm deep (approved dash heights 5-8 px in B, 4-5 px in C, 3-4 px in D)."""
    return min(0.085, max(0.055, 0.055 + 0.0015 * (s_ - 16.0)))


APPROVED_COLS_U = (0.648, 0.665, 0.677)   # approved left-wall slot columns near the door (dark blob centroids, v 0.34-0.45)
COLS_A = []
for cu_ in APPROVED_COLS_U:
    P_ = ray_wall(cu_, 0.39)
    if P_ is not None:
        COLS_A.append(round(axis_coords(P_)[0], 3))
print("CHECK section A columns (approved u %s) -> mouth s %s" % (APPROVED_COLS_U, COLS_A))


def pitch(c):
    return 0.5 if c < 35.0 else (0.9 if c < 62.0 else 1.3)


SLOT_S_MAX = 78.0
M_AFTER = {"start": 0.02, "seam": 0.18, "ring": 0.36}     # mouth s >= feature + margin
M_BEFORE = {"seam": 0.18, "ring": 1.12, "end": 0.5}       # hood end <= feature - margin (ring front face starts at -1.0)
lv_rows = []                                              # (mouth s, segment index)
for k in range(len(FEATS) - 1):
    (a, ka), (b, kb) = FEATS[k], FEATS[k + 1]
    lo_lim, hi_lim = a + M_AFTER[ka], min(b - M_BEFORE[kb], SLOT_S_MAX)
    if ka == "start":
        cs = [c for c in COLS_A if lo_lim <= c and c + LV_LEN_S <= hi_lim]
    else:
        cs = []
        c = lo_lim
        while c + LV_LEN_S <= hi_lim:
            cs.append(round(c, 4))
            c += pitch(c)
    lv_rows += [(c, k) for c in cs]

LV_ZONES = {"top": (45.0, 135.0, 0.28, 0.09), "left": (150.0, 205.0, 0.20, 0.07), "right": (335.0, 400.0, 0.26, 0.09)}
# deg range (right wraps past 360), mouth length around (m), gap (m); the left wall gets shorter "tall" slots (approved 16-27 px)


def slot_mat(z, thc, sm):
    if z == "top" and 66.0 <= thc <= 120.0:
        if SEAMS[0] < sm < SEAMS[0] + 2.7:
            return "VRM_DV2_SlotGlowPink" if thc >= 78.0 else "VRM_DV2_Slot"   # section B magenta field near the mouth only
        if sm < SEAMS[1]:
            return "VRM_DV2_Slot"
        if SEAMS[1] < sm < 60.0:
            return "VRM_DV2_SlotGlowBlue"            # deeper ceiling fields: blue / cyan-lit slot rows
    return "VRM_DV2_Slot"


louvres = []
skipped_star = skipped_glow = 0
for ri, (c, seg) in enumerate(lv_rows):
    for z, (a0, a1, L, gap) in LV_ZONES.items():
        span = math.radians(a1 - a0) * R_D
        pm = L + gap
        n_ = int((span - L) / pm) + 1
        start = math.radians(a0) * R_D + 0.5 * (span - (n_ - 1) * pm)
        off = 0.0 if ri % 2 == 0 else 0.5 * pm
        for q in range(n_):
            arc = start + off + q * pm
            if arc + 0.5 * L > math.radians(a1) * R_D + 1e-6:
                continue
            thc = arc / R_D
            cen = wpt(c + 0.5 * LV_LEN_S, thc)
            if any((cen - sc).length < sr for sc, sr in star_keep):
                skipped_star += 1
                continue
            if gpts and KDG.find(cen)[2] < 0.45:
                skipped_glow += 1
                continue
            thd = math.degrees(thc) % 360.0
            louvres.append({"s": c, "th": thc, "L": L, "h": lv_h(c), "z": z, "seg": seg,
                            "mat": slot_mat(z, thd, c + 0.5 * LV_LEN_S), "hood": wall_mat(c + 0.5 * LV_LEN_S, thd)})
print("CHECK louvres: rows %d louvres %d (skipped near stars %d, on the far glow %d) by zone %s glow pink %d blue %d"
      % (len(lv_rows), len(louvres), skipped_star, skipped_glow, {z: sum(1 for x in louvres if x["z"] == z) for z in LV_ZONES},
         sum(1 for x in louvres if x["mat"].endswith("Pink")), sum(1 for x in louvres if x["mat"].endswith("Blue"))))

# ================================================================== 5. SHELL walls (uniform rows, no holes) + louvres (chunked)
breaks = set(round(x, 4) for x, _ in FEATS)


def wall_step(s_):
    return 0.3 if s_ < 45.0 else (0.6 if s_ < 62.0 else 1.2)


pts_ = sorted(breaks)
for i in range(len(pts_) - 1):
    lo, hi = pts_[i], pts_[i + 1]
    n_ = max(1, int(math.ceil((hi - lo) / wall_step(lo) - 1e-9)))
    for q in range(1, n_):
        breaks.add(round(lo + (hi - lo) * q / n_, 4))
S_LIST = sorted(breaks)
RINGPTS = [[wpt(s_, th) for th in THETA[:-1]] for s_ in S_LIST]
CHUNKS = [s0, 24.0, 32.0, 42.0, 56.0, 72.0]
CH_IDX = [0] + [min(i for i, s_ in enumerate(S_LIST) if s_ >= c - 1e-6) for c in CHUNKS[1:]] + [len(S_LIST) - 1]
TH = lambda jj: 2 * math.pi * jj / NT


def uv_of(s_, th_):
    return (th_ / (2 * math.pi) * 16.0, s_ / 2.0)


def louvre(mb, lv):
    s_m, thc, L, h = lv["s"], lv["th"], lv["L"], lv["h"]
    half = 0.5 * L / R_D
    s_f = s_m + LV_LEN_S
    A_m, t_m, r_m = axis(s_m)
    ths = [thc + x * half for x in LV_XS]
    hs = [h * (1.0 - abs(x) ** LV_P) ** (1.0 / LV_P) if abs(x) < 1.0 else 0.0 for x in LV_XS]
    n = len(LV_XS)
    e0, e1 = mb.v(wpt(s_m, ths[0], 0.002)), mb.v(wpt(s_m, ths[-1], 0.002))
    near = [e0] + [mb.v(wpt(s_m, ths[k], 0.002 - hs[k])) for k in range(1, n - 1)] + [e1]
    base = [e0] + [mb.v(wpt(s_m, ths[k], 0.002)) for k in range(1, n - 1)] + [e1]
    far = [mb.v(wpt(s_f, ths[k], 0.002)) for k in range(n)]
    A_c = axis(s_m + 0.5 * LV_LEN_S)[0]
    for k in range(n - 1):                                   # hood (wall material), faces the drum axis
        pc_ = (wpt(s_m, ths[k], -hs[k]) + wpt(s_f, ths[k + 1])) * 0.5
        mb.face((near[k], near[k + 1], far[k + 1], far[k]), lv["hood"],
                [uv_of(s_m, ths[k]), uv_of(s_m, ths[k + 1]), uv_of(s_f, ths[k + 1]), uv_of(s_f, ths[k])], A_c - pc_, True)
    for k in range(n - 1):                                   # mouth (dark / glowing), faces the incoming camera (-t)
        if k == 0:
            mb.face((base[0], base[1], near[1]), lv["mat"], [(0, 0), (0.1, 0), (0.1, 1)], -t_m, False)
        elif k == n - 2:
            mb.face((base[k], base[k + 1], near[k]), lv["mat"], [(0.9, 0), (1, 0), (0.9, 1)], -t_m, False)
        else:
            mb.face((base[k], base[k + 1], near[k + 1], near[k]), lv["mat"],
                    [(k / (n - 1), 0), ((k + 1) / (n - 1), 0), ((k + 1) / (n - 1), 1), (k / (n - 1), 1)], -t_m, False)


shell_objs = []
for ci in range(len(CH_IDX) - 1):
    i0, i1 = CH_IDX[ci], CH_IDX[ci + 1]
    mb = MB("VRD3_Shell_%d" % ci)
    VV = {}

    def VX(i, j):
        key = (i, j % NT)
        if key not in VV:
            VV[key] = mb.v(RINGPTS[i][j % NT])
        return VV[key]

    for i in range(i0, i1):
        sa, sb = S_LIST[i], S_LIST[i + 1]
        A = (axis(sa)[0] + axis(sb)[0]) * 0.5
        sm = 0.5 * (sa + sb)
        zm = zone_mat(sm)
        for j in range(NT):
            ta, tb = j * 360.0 / NT, (j + 1) * 360.0 / NT
            fc = [field_of(sa, ta), field_of(sa, tb), field_of(sb, tb), field_of(sb, ta)]      # corners v00 v01 v11 v10
            fm = field_of(sm, 0.5 * (ta + tb))
            vq = (VX(i, j), VX(i, j + 1), VX(i + 1, j + 1), VX(i + 1, j))
            st = [(sa, TH(j)), (sa, TH(j + 1)), (sb, TH(j + 1)), (sb, TH(j))]
            c = (RINGPTS[i][j] + RINGPTS[i + 1][(j + 1) % NT]) * 0.5
            if fc[0] == fc[1] == fc[2] == fc[3] == fm:
                mb.face(vq, FIELDS[fm][0] if fm is not None else zm, [uv_of(*x) for x in st], A - c, True)
                continue
            # field boundary cell: split along the diagonal that isolates the odd corner (3-1 split), else v00-v11, and give each
            # triangle the material at its centroid -> diagonal (smoother) field edges instead of cell stair-steps
            odd = [k for k in range(4) if sum(1 for q in range(4) if fc[q] == fc[k]) == 1]
            tri_idx = ((0, 1, 3), (1, 2, 3)) if (len(odd) == 1 and odd[0] in (0, 2)) else ((0, 1, 2), (0, 2, 3))
            for tri in tri_idx:
                f = field_of(sum(st[k][0] for k in tri) / 3.0, math.degrees(sum(st[k][1] for k in tri) / 3.0))
                mb.face(tuple(vq[k] for k in tri), FIELDS[f][0] if f is not None else zm, [uv_of(*st[k]) for k in tri], A - c, True)
    for lv in louvres:
        if S_LIST[i0] <= lv["s"] < S_LIST[i1]:
            louvre(mb, lv)
    shell_objs.append(mb.finish())
print("CHECK shell chunks", [(o.name, tris(o)) for o in shell_objs], "%.0f s" % (time.time() - T0))

# --- throat: bore end (door frame) -> first drum ring (v2)
mb = MB("VRD3_Throat")
A0, t0_, r0_ = axis(s0)
rowA = [PD + ND * BORE_Z1 + (E1 * math.cos(th) + E2 * math.sin(th)) * BORE_R for th in THETA[:-1]]
rowB = [A0 + (r0_ * math.cos(th) + UPV * math.sin(th)) * R_D for th in THETA[:-1]]
mb.grid([rowA, rowB], "VRM_DV2_Step", closed_u=True,
        expect_fn=lambda i, j: (PD + ND * BORE_Z1).lerp(A0, 0.5) - (rowA[j] + rowB[j]) * 0.5)
shell_objs.append(mb.finish())

# ================================================================== 6. slim seam flanges + magenta neon crest; bold gold bulb rings
ARC = (-12.0, 192.0)               # arcs stop above the rails (v2)
# slim flange: 24 cm wide (v2 28), 5 cm proud (v2 7.4), rounded crest + magenta neon line on the crest
FL_PROF = [(2.118, -0.12), (2.10, -0.118), (2.082, -0.104), (2.066, -0.072), (2.054, -0.03), (2.052, 0.0), (2.054, 0.03),
           (2.066, 0.072), (2.082, 0.104), (2.10, 0.118), (2.118, 0.12)]


def ring_profile(k=0.11):
    """convex (r, z) band profile: front bevel off the wall at z -1.0, long sloped face r = 2.05 - k (z + 0.93) toward the camera,
    rounded into the inner face r 1.946 (>= the 1.915 m clearance), rounded back to the wall. Apparent band at ring 1 ~97-110 px."""
    cone = lambda z: 2.05 - k * (z + 0.93)
    pts = [(2.12, -1.02), (2.10, -1.0), (2.075, -0.97), (2.05, -0.93)] + [(round(cone(z), 4), z) for z in (-0.6, -0.3, -0.12)]
    z_star = -0.93 + (2.05 - 1.946) / k
    P0, P1, P2 = (cone(-0.12), -0.12), (1.946, z_star), (1.946, z_star + 0.1)
    for t in (0.25, 0.5, 0.75, 1.0):
        pts.append((round((1 - t) ** 2 * P0[0] + 2 * (1 - t) * t * P1[0] + t * t * P2[0], 4),
                    round((1 - t) ** 2 * P0[1] + 2 * (1 - t) * t * P1[1] + t * t * P2[1], 4)))
    Q0, Q1, Q2 = P2, (1.946, P2[1] + 0.17), (2.10, P2[1] + 0.17)
    for t in (0.25, 0.5, 0.75, 1.0):
        pts.append((round((1 - t) ** 2 * Q0[0] + 2 * (1 - t) * t * Q1[0] + t * t * Q2[0], 4),
                    round((1 - t) ** 2 * Q0[1] + 2 * (1 - t) * t * Q1[1] + t * t * Q2[1], 4)))
    pts.append((2.12, round(P2[1] + 0.17, 4)))
    # convexity check: dr/dz must not decrease along the open chain
    sl = [(pts[i + 1][0] - pts[i][0]) / (pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 2)]
    assert all(sl[i + 1] >= sl[i] - 1e-6 for i in range(len(sl) - 1)), ("ring profile not convex", sl)
    return pts


RB_PROF = ring_profile()
BULB_R = 0.095                     # v2 0.065 -> 1.46x
BULB_RZ = (2.031, -0.885)          # sits on the outer part of the band (centre >= 1.915 + r + margin)
LIP_OUT = (2.088, -1.03, 0.024)    # magenta neon: outer edge (where the band leaves the wall) ...
LIP_IN = (1.952, -0.095, 0.018)    # ... and the inner front edge (on the sloped face, half embedded)
mb_f = MB("VRD3_Seams")
mb_r = MB("VRD3_BulbRings")
mb_l = MB("VRD3_RingLips")
mb_rb = MB("VRD3_RingBulbs")
BULB_MIN = 1.93                    # bulb surface >= 1.93 m from the exact curved axis (requirement 1.915)
bulb_pushed = []
ring_report = []
for sk in SEAMS:
    A, t, r = axis(sk)
    nseg = 128 if sk < 40 else 96
    revolve_convex(mb_f, A, r, UPV, t, FL_PROF, "VRM_DV2_Flange", nseg, arc=ARC, cap=True)
    torus(mb_f, A, r, UPV, t, 2.052, 0.011, "VRM_DV2_SeamNeon", nphi=nseg, nbeta=6, arc=ARC)
for sk in ring_s:
    A, t, r = axis(sk)
    revolve_convex(mb_r, A, r, UPV, t, RB_PROF, GOLD, 144, arc=ARC, cap=True)
    torus(mb_l, A + t * LIP_OUT[1], r, UPV, t, LIP_OUT[0], LIP_OUT[2], "VRM_DV2_SeamNeon", nphi=120, nbeta=6, arc=ARC)
    torus(mb_l, A + t * LIP_IN[1], r, UPV, t, LIP_IN[0], LIP_IN[2], "VRM_DV2_SeamNeon", nphi=120, nbeta=6, arc=ARC)
    nb = 0
    for q in range(RING_BULBS):
        th = 2 * math.pi * (q + 0.5) / RING_BULBS
        thd = math.degrees(th) % 360
        if not (thd <= ARC[1] - 4 or thd >= 360 + ARC[0] + 4):
            continue
        er = r * math.cos(th) + UPV * math.sin(th)
        cpos = A + er * BULB_RZ[0] + t * BULB_RZ[1]
        # final-run check: 0.885 m in front of the ring plane the curved track axis can be ~3 cm nearer than the ring frame says
        # (min 1.904 m at the inner side of a bend) -> push each bulb outward along the ring radial until it clears BULB_MIN exactly
        for _ in range(3):
            short = (BULB_MIN + BULB_R) - axis_coords(cpos)[1]
            if short <= 0.0:
                break
            cpos = cpos + er * (short + 0.002)
            bulb_pushed.append(round(short, 4))
        sphere(mb_rb, cpos, BULB_R, "VRM_DV2_BulbAmber", basis=(r, UPV, t), nu=12, nv=7)
        nb += 1
    pr = proj(A)
    zc_ = pr[2]
    ring_report.append({"s": round(sk, 2), "centre_uv": [round(pr[0], 4), round(pr[1], 4)], "radius_px_ref2.0": round(R_REF * FPX / zc_, 1),
                        "band_px_top": [round(1.946 * FPX / (zc_ + 0.06), 1), round(2.10 * FPX / (zc_ - 1.0), 1)], "bulbs": nb})
shell_objs += [mb_f.finish(), mb_r.finish(), mb_l.finish(), mb_rb.finish()]
print("CHECK rings", ring_report, "bulbs pushed outward for the exact-axis clearance: %d (max %.3f m)"
      % (len(bulb_pushed), max(bulb_pushed) if bulb_pushed else 0.0))


# --- far end: closed cap + glow disc + halo (v2, hidden from the compare camera behind the right bend)
def build_far(name, s_far, r_glow=1.6, r_halo=2.05):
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


far_obj, A_far = build_far("VRD3_FarEnd", S_END)
shell_objs.append(far_obj)
_o = B(CAM_C)
_d = B(A_far) - _o
_h = WALL_BVH.ray_cast(_o, _d.normalized(), 400.0)
far_visible = _h[0] is None or _h[3] > _d.length - 0.3
print("CHECK far end visible from the compare camera:", far_visible)

# --- far glow: v2 wall patch where the compare view of the tunnel ends; v3 = white core rho < 0.25 (v2 0.36 -> 48 % of the area),
# pink-lilac halo to 0.55, blue spill to 1.0; the part behind the end cap is trimmed (v2 open issue 1)
gmb = MB("VRD3_FarGlowWall")


def glow_mat(rho_mid):
    return "VRM_DV2_FarGlow" if rho_mid < CORE_RHO else ("VRM_DV2_FarHalo" if rho_mid < HALO_RHO else "VRM_DV2_FarSpill")


cP = GRID[0][0]
if cP is not None:
    cv_ = gmb.v(cP)
    vrow = [gmb.v(p) if p is not None else None for p in GRID[1]]
    for m in range(NA_G):
        a_, b_ = vrow[m], vrow[(m + 1) % NA_G]
        if a_ is not None and b_ is not None:
            gmb.face((cv_, a_, b_), glow_mat(0.04), None, CAM_C - cP, True)
prev_v = [gmb.v(p) if p is not None else None for p in GRID[1]]
for k in range(1, len(RHOS) - 1):
    cur_v = [gmb.v(p) if p is not None else None for p in GRID[k + 1]]
    for m in range(NA_G):
        q = (prev_v[m], prev_v[(m + 1) % NA_G], cur_v[(m + 1) % NA_G], cur_v[m])
        if all(x is not None for x in q):
            gmb.face(q, glow_mat(0.5 * (RHOS[k] + RHOS[k + 1])), None, CAM_C - GRID[k][m], True)
    prev_v = cur_v
glow_obj = gmb.finish()
glow_s = sorted(TR.S[KD.find(p)[1]] for p in gpts) if gpts else [0, 0]
print("CHECK far glow wall patch: %d points, s %.1f..%.1f, tris %d" % (len(gpts), glow_s[0], glow_s[-1], tris(glow_obj)))
shell_objs.append(mb_st.finish())
shell_objs.append(glow_obj)

# ================================================================== 7. RIGHT MACHINE (v2 code, unchanged; preview only)
mach = MB("VRD2_Machine")
COL_LAT, COL_ZL, COL_R, COL_Y0, COL_Y1 = 2.42, 0.3, 0.6, 0.05, 2.85
cc = PD + E1 * COL_LAT + ND * COL_ZL
cc.y = 0.0
prof = [(0.0, COL_Y0), (COL_R - 0.08, COL_Y0), (COL_R, COL_Y0 + 0.08), (COL_R, COL_Y1 - 0.12), (COL_R - 0.12, COL_Y1), (0.0, COL_Y1)]
ex, ez = Vector((1, 0, 0)), Vector((0, 0, 1))
revolve(mach, cc, ex, ez, UPV, prof, "VRM_DV2_Casing", 64)
for (y0, y1, dr) in ((1.03, 1.33, 0.06), (0.45, 0.70, 0.05), (2.70, 2.80, 0.035)):
    bprof = [(COL_R - 0.02, y0), (COL_R + dr - 0.02, y0), (COL_R + dr, y0 + 0.02), (COL_R + dr, y1 - 0.02), (COL_R + dr - 0.02, y1), (COL_R - 0.02, y1)]
    revolve(mach, cc, ex, ez, UPV, bprof, GOLD, 64)


def dp(lat, y, zl):
    p = PD + E1 * lat + ND * zl
    return Vector((p.x, y, p.z))


PIPE_LAT, PIPE_Y, PIPE_RB = 1.5, 3.05, 0.34
path = [dp(3.9, PIPE_Y, 0.25), dp(3.0, PIPE_Y, 0.25), dp(PIPE_LAT + PIPE_RB, PIPE_Y, 0.25)]
for k in range(1, 10):
    a = math.radians(90.0 + 90.0 * k / 9)
    path.append(dp(PIPE_LAT + PIPE_RB + PIPE_RB * math.cos(a), PIPE_Y - PIPE_RB + PIPE_RB * math.sin(a), 0.25))
path += [dp(PIPE_LAT, 2.55, 0.25), dp(PIPE_LAT, 2.36, 0.25)]
tube_path(mach, path, 0.095, GOLD, sides=16)
disc_cyl(mach, dp(PIPE_LAT, 2.46, 0.25), UPV, 0.145, 0.1, GOLD, 24)
disc_cyl(mach, dp(PIPE_LAT + PIPE_RB * 2.2, PIPE_Y, 0.25), E1, 0.14, 0.09, GOLD, 24)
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

# ================================================================== 8. checks: exact radial clearances, triangles, report
dg = bpy.context.evaluated_depsgraph_get()


def radial_stats(ob, every=1):
    vs = ob.data.vertices
    rr = []
    for k in range(0, len(vs), every):
        P = U_v(ob.matrix_world @ vs[k].co)
        s_, r_, th_ = axis_coords(P)
        rr.append(r_)
    return round(min(rr), 4), round(max(rr), 4)


clear = {}
for ob in shell_objs:
    if ob.name in ("VRD3_Seams", "VRD3_BulbRings", "VRD3_RingLips", "VRD3_RingBulbs", "VRD3_Stars", "VRD3_FarGlowWall"):
        clear[ob.name] = {"min_r": radial_stats(ob, 1 if len(ob.data.vertices) < 60000 else 2)[0],
                          "drum_r_v2_metric_min": round(min(drum_r(U_v(ob.matrix_world @ v.co)) for v in ob.data.vertices), 4)}
chunk_min = min(radial_stats(ob, 7)[0] for ob in shell_objs if ob.name.startswith("VRD3_Shell_"))
clear["VRD3_Shell_* (walls + louvres)"] = {"min_r": chunk_min}
print("CHECK clearances (exact axis distance, m)", clear)

report = {"tag": TAG, "s0": s0, "s_end": S_END, "rings": ring_report, "ring_s": ring_s, "seams": SEAMS, "seams_v2": seams_v2,
          "zones": [[round(a, 3), m] for a, m in ZONES[:-1]] + [["inf", ZONES[-1][1]]],
          "fields": [[m, round(sc, 2), round(sh, 2), tc, th] for (m, sc, sh, tc, th) in FIELDS],
          "louvres": {"count": len(louvres), "rows": len(lv_rows), "by_zone": {z: sum(1 for x in louvres if x["z"] == z) for z in LV_ZONES},
                      "glow_pink": sum(1 for x in louvres if x["mat"].endswith("Pink")),
                      "glow_blue": sum(1 for x in louvres if x["mat"].endswith("Blue")),
                      "in_s_lt_35": sum(1 for x in louvres if x["s"] < 35.0), "skipped_near_stars": skipped_star,
                      "skipped_on_far_glow": skipped_glow, "mouth_s_rows": [c for c, _ in lv_rows], "section_A_cols_s": COLS_A,
                      "hood_len_s": LV_LEN_S, "height_m": [round(lv_h(16.0), 3), round(lv_h(78.0), 3)], "arch_exponent": LV_P,
                      "zones_deg_len_gap_m": LV_ZONES, "wall_rows": len(S_LIST)},
          "ring_geometry": {"profile_r_z": RB_PROF, "bulb_r": BULB_R, "bulb_centre_r_z": BULB_RZ, "bulbs_per_360": RING_BULBS,
                            "lip_outer_r_z_tube": LIP_OUT, "lip_inner_r_z_tube": LIP_IN, "arc_deg": ARC},
          "flange_profile_r_z": FL_PROF, "stars": star_report, "clearances": clear,
          "far_glow_wall": {"points": len(gpts), "s_range": [round(glow_s[0], 2), round(glow_s[-1], 2)], "core_rho": CORE_RHO, "halo_rho": HALO_RHO},
          "far_end_visible": far_visible, "bulbs_pushed_outward": {"count": len(bulb_pushed), "max_m": max(bulb_pushed) if bulb_pushed else 0.0,
                                                                   "bulb_min_target_m": BULB_MIN}}
report["tris"] = {ob.name: tris(ob) for ob in shell_objs}
report["tris_shell_total"] = sum(report["tris"].values())
print("CHECK tris shell total", report["tris_shell_total"], report["tris"])

# ================================================================== 9. matched-camera EEVEE preview (door + shell + machine) + interior 3/4 view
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
world = bpy.data.worlds.new("DV3_World")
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


add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.2 + RIGHT * 0.6, 260.0, (1.0, 0.85, 0.75), 1.5)
add_light("L_door", PD - ND * 1.2 + UPV * 0.5, 160.0, (1.0, 0.8, 0.6), 1.0)
add_light("L_mach", cc - E1 * 0.2 - ND * 2.5 + UPV * 2.0, 160.0, (1.0, 0.9, 0.95), 1.0)
for sk in ring_s:
    A, t, r = axis(sk)
    add_light("L_ring_%.0f" % sk, A - t * 1.2, 90.0, (1.0, 0.7, 0.4), 0.5)
for sk in SEAMS:
    A, t, r = axis(sk)
    add_light("L_seam_%.0f" % sk, A - t * 0.6, 35.0, (0.75, 0.4, 1.0), 0.5)

camd = bpy.data.cameras.new("DV3_Cam")
camd.sensor_fit = "HORIZONTAL"
camd.sensor_width = 36.0
camd.sensor_height = 20.25
camd.lens = 25.0
camd.shift_y = -0.13 * 20.25 / 36.0
camd.clip_start, camd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("DV3_Cam", camd)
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
tr0 = time.time()
bpy.ops.render.render(write_still=True)
print("PREVIEW", prev, "%.0f s" % (time.time() - tr0))
if VIEW2:
    # second 3D angle INSIDE the drum (gameplay-like height, looking forward-left at ring 1 / 2, slots, flanges, fields)
    cam2d = bpy.data.cameras.new("DV3_Cam2")
    cam2d.lens = 16.0
    cam2d.clip_start, cam2d.clip_end = 0.05, 300.0
    cam2 = bpy.data.objects.new("DV3_Cam2", cam2d)
    scene.collection.objects.link(cam2)
    Ae, te, re_ = axis(18.2)
    Al, tl, rl = axis(28.5)
    eye = Ae + re_ * 0.95 - UPV * 0.25
    look = Al - rl * 1.05 + UPV * 0.75
    cam2.location = B(eye)
    cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam2
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = CAP + "/view34_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    scene.camera = cam
    report["view34_camera"] = {"eye": [round(c, 3) for c in eye], "look": [round(c, 3) for c in look], "lens_mm": 16}


# ================================================================== 10. FBX export (v2 settings) + unity_patch.json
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
    export(shell_objs, "VR_DrumV3_Shell.fbx")
    used = sorted({m.name for ob in shell_objs for m in ob.data.materials})
    v2p = json.load(open(ROOT + "/Captures/vr_s1/drum_v2/unity_patch.json", encoding="utf-8"))
    lit = {"_Smoothness": 0.3, "_Metallic": 0.3, "_EnvironmentReflections": 0.0, "_SpecularHighlights": 0.0}
    kw = ["_EMISSION", "_ENVIRONMENTREFLECTIONS_OFF", "_SPECULARHIGHLIGHTS_OFF"]
    patch = {
        "assets": [{"name": "VR_DrumV3_Shell", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumV3/VR_DrumV3_Shell.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": {
            "VRM_DV3_FieldPink": {"shader": "Universal Render Pipeline/Lit",
                                  "colors": {"_BaseColor": [0.35, 0.022, 0.375, 1], "_EmissionColor": [0.70, 0.044, 0.75, 1]},
                                  "floats": dict(lit), "keywords": list(kw)},
            "VRM_DV3_FieldBlue": {"shader": "Universal Render Pipeline/Lit",
                                  "colors": {"_BaseColor": [0.05, 0.09, 0.435, 1], "_EmissionColor": [0.10, 0.18, 0.87, 1]},
                                  "floats": dict(lit), "keywords": list(kw)},
            "VRM_DV3_WallBlueViolet": {"shader": "Universal Render Pipeline/Lit",
                                       "colors": {"_BaseColor": [0.069, 0.04, 0.289, 1], "_EmissionColor": [0.138, 0.08, 0.578, 1]},
                                       "floats": dict(lit), "keywords": list(kw)}},
        "materials_kept_from_unity": [m for m in used if not m.startswith("VRM_DV3_")],
        "suggested_values_not_merged": {
            "VRM_DV2_Slot": {"why": "louvre mouths: the approved slot interiors are deep saturated violet / indigo, not black "
                                    "(left wall (49, 2, 101) V 0.40, ceiling dashes (49, 31, 137) V 0.54; darkest 1 % of the opening V 0.46). "
                                    "Unity now: base [0.05, 0.02, 0.12], emission [0.02, 0.005, 0.06] (near black).",
                             "colors": {"_BaseColor": [0.015, 0.0025, 0.095, 1], "_EmissionColor": [0.03, 0.005, 0.19, 1]}},
            "VRM_DV2_WallCobalt": {"why": "approved walls beyond ring 2 measure hue 266-274 (lavender-violet, glow-lit), not cobalt 232; "
                                          "only if the far-box numbers in Unity stay too blue",
                                   "colors": {"_BaseColor": [0.19, 0.08, 0.45, 1], "_EmissionColor": [0.38, 0.16, 0.9, 1]}}},
        "hide_prefixes": v2p.get("hide_prefixes", []),
        "hide_exact": v2p.get("hide_exact", []),
        "drop_assets": ["VR_DrumV2_Shell"] + [a for a in v2p.get("drop_assets", []) if a != "VR_DrumV2_Shell"],
        "keep_assets": ["VR_DrumV2_Door", "VR_DrumV2_RightMachine"],
        "notes": ("Drum v3 shell (replaces VR_DrumV2_Shell; door + right machine FBX unchanged). Vertices in Unity world metres -> pos 0 / "
                  "rot 0 / scale 1, objects VRD3_* (%d objects, %d tris). Only the three NEW materials are defined here: every VRM_DV2_* / "
                  "VRM_Gold / VRM_NeonStar* material keeps the values Unity already holds (lead it94 tuning) - merge() would otherwise "
                  "overwrite them (two optional value suggestions are listed separately, not merged). VRM_DV3_FieldPink / FieldBlue = lit "
                  "wall fields, VRM_DV3_WallBlueViolet = wall from s 32 to ring 2 (URP Lit like the walls: base 0.5 x emission, emission = "
                  "approved median in linear). hide / drop lists = v2's (same drum volume) + VR_DrumV2_Shell dropped. "
                  "Numbers: Captures/vr_s1/drum_v3/NOTES.md." % (len(shell_objs), report["tris_shell_total"]))}
    with open(CAP + "/unity_patch.json", "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
    print("EXPORTED", CAP + "/unity_patch.json")
with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=1)
print("DONE drum_v3 %s in %.0f s" % (TAG, time.time() - T0))
