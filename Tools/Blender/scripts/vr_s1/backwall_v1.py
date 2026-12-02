# VR_S1 BACK-WALL MACHINERY V1 (lead efa0e00d brief 2026-12-02 ~05:50; owner: "focus on the deep violet machinery, thick gold railing,
# gold pipes and glowing cyan arch behind the roller and console"). Isolated Blender builder: the scenery BEHIND the fluffy roller and
# the pink console (upper-left half of the opening frame, image region u 0-0.62 / v 0-0.52) as genuine editable 3D, matched to the
# owner's approved scenery-only frame (Captures/vr_s1/scenery_ref/scenery_aligned_1536.png; final authority
# Reference/approved_opening_screen_1536.png). Unity is never opened here; the lead integrates VR_BackWallV1.fbx + unity_patch.json.
# Coordinates are UNITY WORLD metres converted with B() (same convention as drum_v2 / drum_v3 / roller_v2): place at pos 0 / rot 0 /
# scale 1.
# Run (headless, heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/backwall_v1.py backwall_v1
#   env BWALL_MODE=inventory  read-only measurement of the kept study scenery (no build, no export)
#       BWALL_TAG=<name>      preview names        BWALL_EXPORT=0  preview only (no FBX / patch)
#       BWALL_VIEW2=0         no 3/4 view          BWALL_CONTEXT=0 preview without the study context
import bpy, bmesh, math, json, os, re, time
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
FBX_DIR = ART + "/BackWallV1"
CAP = ROOT + "/Captures/vr_s1/backwall_v1"
CFG_PATH = ROOT + "/Captures/step1_1130/build/vr2_config.json"      # read only
MODE = os.environ.get("BWALL_MODE", "build")
EXPORT = os.environ.get("BWALL_EXPORT", "1") == "1"
TAG = os.environ.get("BWALL_TAG", "v1")
VIEW2 = os.environ.get("BWALL_VIEW2", "1") == "1"
CONTEXT = os.environ.get("BWALL_CONTEXT", "1") == "1"
os.makedirs(CAP + "/work", exist_ok=True)
CFG = json.load(open(CFG_PATH, encoding="utf-8"))


def B(u):
    return Vector((-u[0], -u[2], u[1]))


def U_v(bv):
    return Vector((-bv.x, bv.z, -bv.y))


# ================================================================== locked compare camera (Unity world) - identical to drum v2 / v3
CAM_C = Vector((2.2306, 1.0332, 7.8895))
CAM_L = Vector((-2.0254, 1.0332, 16.9385))
FWD = (CAM_L - CAM_C).normalized()
RIGHT = Vector((FWD.z, 0.0, -FWD.x)).normalized()
UPV = Vector((0.0, 1.0, 0.0))
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
W_IMG, H_IMG = 1536, 864
FPX = W_IMG * FX


def proj(P):
    d = Vector(P) - CAM_C
    zc = d.dot(FWD)
    return (0.5 + FX * d.dot(RIGHT) / zc, CY - FY * d.dot(UPV) / zc, zc)


def ray_dir(u, v):
    return (FWD + RIGHT * ((u - 0.5) / FX) + UPV * ((CY - v) / FY)).normalized()


def back(u, v, zc):
    """Unity point at image (u, v) and camera depth zc (along FWD)."""
    return CAM_C + FWD * zc + RIGHT * ((u - 0.5) / FX * zc) + UPV * ((CY - v) / FY * zc)


# ================================================================== gameplay track = Unity spline (AutoSmooth knots) - as drum v3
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

    def locate(self, P, s_lo=0.0, s_hi=60.0, step=0.05):
        """(s, lateral, height above the centreline) of a Unity point (nearest centreline sample in the xz plane)."""
        best = None
        s = s_lo
        while s <= s_hi:
            q = self.point(s)
            d = (P.x - q.x) ** 2 + (P.z - q.z) ** 2
            if best is None or d < best[0]:
                best = (d, s)
            s += step
        s = best[1]
        p, t, r = self.frame(s)
        d = P - p
        return s, d.dot(r), P.y - p.y


TR = Track(CFG["layout"])


def edge_lat(name, s):
    pts = CFG["slide"]["edges"][name]
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, l0), (s1, l1) in zip(pts, pts[1:]):
        if s0 <= s <= s1:
            return l0 + (l1 - l0) * (s - s0) / max(1e-9, s1 - s0)
    return pts[-1][1]


# ================================================================== read-only import of the kept scenery (study transform etc.)
STUDY_T, STUDY_YAW, STUDY_S = (2.2306, 0.0342, 7.8895), math.radians(154.8085), 0.37
_c, _s = math.cos(STUDY_YAW), math.sin(STUDY_YAW)
M_U = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))          # imported Blender -> Unity local
M_B = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))          # Unity world -> Blender working (B())
M_STUDY = (M_B @ Matrix.Translation(STUDY_T) @ Matrix(((_c, 0, _s, 0), (0, 1, 0, 0), (-_s, 0, _c, 0), (0, 0, 0, 1)))
           @ Matrix.Diagonal((STUDY_S, STUDY_S, STUDY_S, 1.0)) @ M_U)
CONTEXT_FBX = [  # (asset name in vr2_config, fbx path, transform kind)
    ("VRS_Flume", ART + "/OpeningStudy_v2/VRS_Flume.fbx", "study"),
    ("VRS_Console", ART + "/OpeningStudy_v2/VRS_Console.fbx", "study"),
    ("VRS_Hall", ART + "/OpeningStudy_v2/VRS_Hall.fbx", "study"),
    ("VRS_Medallions", ART + "/OpeningStudy_v2/VRS_Medallions.fbx", "study"),
    ("VRS_FoamBubbles", ART + "/OpeningStudy_v2/VRS_FoamBubbles.fbx", "study"),
    ("VR_TowelStacks", ART + "/Console/VR_TowelStacks_v1.fbx", "study"),
    ("VR_RollerV2", ART + "/RollerV2/VR_RollerV2.fbx", "world"),
    ("VR_DrumV2_Door", ART + "/DrumV2/VR_DrumV2_Door.fbx", "world"),
    ("VR_DrumV2_RightMachine", ART + "/DrumV2/VR_DrumV2_RightMachine.fbx", "world"),
    ("VR_DrumV3_Shell", ART + "/DrumV3/VR_DrumV3_Shell.fbx", "world"),
]
HIDE_PREFIXES = list(CFG.get("hide_prefixes", []))
HIDE_EXACT = set(CFG.get("hide_exact", []))


def import_context(skip_big=False):
    """Import the kept scenery read-only (never exported) and delete what the it99 config hides. Returns {object: asset}."""
    owner = {}
    for (aname, path, kind) in CONTEXT_FBX:
        if not os.path.exists(path):
            print("CHECK context missing", path)
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.parent is None:
                if kind == "study":
                    o.matrix_world = M_STUDY @ o.matrix_world
            owner[o.name] = aname
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):                  # keep world transforms when parent empties are removed below
        if o.type == "MESH" and o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
    bpy.context.view_layer.update()
    hidden = []
    for o in list(bpy.data.objects):
        nm = o.name
        if o.type == "MESH" and (nm in HIDE_EXACT or any(nm.startswith(p) for p in HIDE_PREFIXES)):
            hidden.append(nm)
            owner.pop(nm, None)
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):                  # empties / armatures etc. are not needed
        if o.type != "MESH":
            owner.pop(o.name, None)
            bpy.data.objects.remove(o, do_unlink=True)
    print("CHECK context imported: %d mesh objects, %d hidden by the it99 config" % (len(owner), len(hidden)))
    return owner


def world_tris(o):
    """evaluated world-space triangles of a mesh object (Blender working coordinates)."""
    me = o.data
    me.calc_loop_triangles()
    mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]
    return V, [tuple(t.vertices) for t in me.loop_triangles]


def build_bvh(objs):
    verts, polys, owner = [], [], []
    for oi, o in enumerate(objs):
        V, T = world_tris(o)
        base = len(verts)
        verts += V
        for t in T:
            polys.append((t[0] + base, t[1] + base, t[2] + base))
            owner.append(oi)
    return BVHTree.FromPolygons(verts, polys, all_triangles=True), owner


def layered_hits(bvh, owner, objs, u, v, layers=3, max_iter=60):
    o, d = B(CAM_C), B(ray_dir(u, v))
    out, t_acc, start, last = [], 0.0, o.copy(), None
    for _ in range(max_iter):
        hit = bvh.ray_cast(start, d, 200.0)
        if hit[0] is None:
            break
        t_acc = (hit[0] - o).length
        oi = owner[hit[2]]
        if oi != last:
            out.append((objs[oi].name, round(t_acc, 3), [round(c, 3) for c in U_v(hit[0])]))
            last = oi
            if len(out) >= layers:
                break
        start = hit[0] + d * 0.002
    return out


# ================================================================== INVENTORY MODE (read-only measurement, nothing exported)
if MODE == "inventory":
    owner = import_context()
    objs = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) > 0]
    inv = {}
    for o in objs:
        mw = o.matrix_world
        P = [U_v(mw @ v.co) for v in o.data.vertices]
        mn = [min(p[i] for p in P) for i in range(3)]
        mx = [max(p[i] for p in P) for i in range(3)]
        pr = [proj(p) for p in P[:: max(1, len(P) // 4000)]]
        pr = [q for q in pr if q[2] > 0.2]
        box = None
        if pr:
            box = [round(min(q[0] for q in pr), 4), round(min(q[1] for q in pr), 4), round(max(q[0] for q in pr), 4),
                   round(max(q[1] for q in pr), 4), round(min(q[2] for q in pr), 3), round(max(q[2] for q in pr), 3)]
        c = Vector([(mn[i] + mx[i]) * 0.5 for i in range(3)])
        s_, lat_, h_ = TR.locate(c)
        inv[o.name] = {"asset": owner.get(o.name), "mats": [m.name for m in o.data.materials if m],
                       "tris": sum(len(p.vertices) - 2 for p in o.data.polygons), "min": [round(x, 3) for x in mn],
                       "max": [round(x, 3) for x in mx], "img_box_u0v0u1v1_zc0zc1": box,
                       "track_s_lat_h_of_centre": [round(s_, 2), round(lat_, 3), round(h_, 3)]}
    print("CHECK inventory objects", len(inv), "%.0f s" % (time.time() - T0))
    bvh, own = build_bvh(objs)
    print("CHECK bvh built %.0f s" % (time.time() - T0))
    grid = []
    step = 6
    for py in range(0, int(0.56 * H_IMG), step):
        for px in range(0, int(0.66 * W_IMG), step):
            u, v = (px + 0.5) / W_IMG, (py + 0.5) / H_IMG
            grid.append([round(u, 4), round(v, 4), layered_hits(bvh, own, objs, u, v)])
    print("CHECK ray grid %d samples %.0f s" % (len(grid), time.time() - T0))
    # slide edges in the world (left bank) for the clearance rule
    edges = []
    for k in range(0, 61):
        s = 4.0 + 0.4 * k
        p, t, r = TR.frame(s)
        row = {"s": round(s, 2), "centre": [round(c, 3) for c in p], "tangent": [round(c, 4) for c in t]}
        for nm in ("L", "L2", "R"):
            lat = edge_lat(nm, s)
            q = p + r * lat
            row[nm] = [round(lat, 3), [round(c, 3) for c in q], [round(c, 4) for c in proj(q + UPV * 0.15)]]
        edges.append(row)
    with open(CAP + "/work/inventory.json", "w", encoding="utf-8") as f:
        json.dump({"objects": inv, "grid_step_px": step, "grid": grid, "edges": edges,
                   "hide_prefixes": HIDE_PREFIXES, "hide_exact": sorted(HIDE_EXACT)}, f)
    print("DONE inventory", CAP + "/work/inventory.json", "%.0f s" % (time.time() - T0))


# ====================================================================================================================================
# BUILD MODE
# ====================================================================================================================================
def s2l(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def rgb(r, g, b):
    return (r / 255.0, g / 255.0, b / 255.0)


# measured approved colours (Captures/vr_s1/backwall_v1/work/approved_meas2.json + column profiles, NOTES.md)
C_PANEL = rgb(160, 98, 186)      # mid violet wall field (approved u .30-.32 v .22-.38: (166,102,190); under-rail (160,108,164))
C_DEEP = rgb(112, 78, 165)       # deep blue-violet (approved left of the arch (123,86,174), top right of the arm (132,78,153))
C_LILAC = rgb(198, 142, 216)     # lavender edge highlights (approved top right (196,139,214), above the rail (177,120,193))
C_DARK = rgb(64, 42, 110)        # recess / slot interiors (approved darkest wall band (85,75,143) in shadow)
PV = {  # name: (base sRGB, metallic, roughness, emission sRGB, strength) - Blender preview look, Unity names
    "VRM_BW1_PanelViolet": (tuple(c * 0.35 for c in C_PANEL), 0.25, 0.45, C_PANEL, 0.82),
    "VRM_BW1_PanelDeep": (tuple(c * 0.35 for c in C_DEEP), 0.25, 0.45, C_DEEP, 0.82),
    "VRM_BW1_Lilac": (tuple(c * 0.45 for c in C_LILAC), 0.2, 0.35, C_LILAC, 0.78),
    "VRM_BW1_Dark": (tuple(c * 0.3 for c in C_DARK), 0.2, 0.55, C_DARK, 0.8),
    "VRM_BW1_GlowBase": ((1.0, 0.5, 0.9), 0.0, 0.4, (1.0, 0.45, 0.88), 3.0),
    "VRM_BW1_LampPink": ((1.0, 0.35, 0.75), 0.0, 0.3, (1.0, 0.32, 0.72), 7.0),
    "VRM_NeonCyan": ((0.1, 0.75, 1.0), 0.0, 0.3, (0.05, 0.75, 1.0), 7.0),
    "VRM_Gold": ((1.0, 0.74, 0.27), 0.65, 0.3, (1.0, 0.62, 0.18), 0.85),
}
NEON = "VRM_BW1_NeonArch"
GOLD = "VRM_Gold"


def make_materials():
    for name, (base, met, rough, em, es) in PV.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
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
    # neon arch preview = BWK/Emissive look: white-cyan hot core facing the camera, saturated cyan / blue at grazing angles
    m = bpy.data.materials.get(NEON) or bpy.data.materials.new(NEON)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*s2l((0.86, 1.0, 1.0)), 1.0)
    el[1].position, el[1].color = 1.0, (*s2l((0.02, 0.36, 0.95)), 1.0)
    mid = el.new(0.42)
    mid.color = (*s2l((0.1, 0.86, 1.0)), 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 2.6
    nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (0.2, 0.85, 1.0, 1.0)


# ================================================================== mesh builder (Unity-space input, per-face material + UV) - drum v3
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


def revolve(mb, c, e1, e2, n, prof, m, nseg=32, smooth=True):
    """closed revolve of a profile [(r, z)] around axis n through c (normals away from the profile centroid)."""
    phis = [2 * math.pi * k / nseg for k in range(nseg)]
    pc = (sum(p[0] for p in prof) / len(prof), sum(p[1] for p in prof) / len(prof))
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z) for ph in phis] for (r, z) in prof]
    npf = len(prof)
    for j in range(npf):
        j2 = (j + 1) % npf
        for k in range(nseg):
            k2 = (k + 1) % nseg
            ph = 0.5 * (phis[k] + (phis[k2] if k2 else 2 * math.pi))
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            mid = ((prof[j][0] + prof[j2][0]) * 0.5, (prof[j][1] + prof[j2][1]) * 0.5)
            out = er * (mid[0] - pc[0]) + n * (mid[1] - pc[1])
            if out.length < 1e-6:
                out = n * (1 if mid[1] >= pc[1] else -1)
            uvs = [(k / nseg, j / npf), ((k + 1) / nseg, j / npf), ((k + 1) / nseg, (j + 1) / npf), (k / nseg, (j + 1) / npf)]
            mb.face((V[j][k], V[j][k2], V[j2][k2], V[j2][k]), m, uvs, out, smooth)
    return V


def basis_from_normal(n):
    n = n.normalized()
    ref = UPV if abs(n.y) < 0.9 else Vector((1, 0, 0))
    e1 = ref.cross(n).normalized()
    e2 = n.cross(e1).normalized()
    return e1, e2


def cyl(mb, c, n, r, h, m, nseg=24, smooth=True, bevel=0.0):
    """closed cylinder (axis n, centred at c); optional small edge bevel."""
    e1, e2 = basis_from_normal(n)
    if bevel > 0:
        prof = [(0.0, -h / 2), (r - bevel, -h / 2), (r, -h / 2 + bevel), (r, h / 2 - bevel), (r - bevel, h / 2), (0.0, h / 2)]
    else:
        prof = [(0.0, -h / 2), (r, -h / 2), (r, h / 2), (0.0, h / 2)]
    return revolve(mb, c, e1, e2, n, prof, m, nseg, smooth)


def sphere(mb, c, r, m, nu=12, nv=7, squash=1.0, axis=None):
    n = axis.normalized() if axis is not None else UPV
    e1, e2 = basis_from_normal(n)
    prof = [(r * math.sin(math.pi * i / nv), -r * squash * math.cos(math.pi * i / nv)) for i in range(nv + 1)]
    prof[0] = (0.0, prof[0][1])
    prof[-1] = (0.0, prof[-1][1])
    return revolve(mb, c, e1, e2, n, prof, m, nu, True)


def tube_path(mb, pts, radius, m, sides=16, caps=True, radii=None):
    n = len(pts)
    rings, a_prev = [], None
    for i in range(n):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if a_prev is None:
            ref = UPV if abs(t.y) < 0.9 else Vector((1, 0, 0))
        else:
            ref = a_prev
        a = (ref - t * ref.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        rr = radii[i] if radii else radius
        rings.append([pts[i] + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * rr for k in range(sides)])
    V = [[mb.v(p) for p in r] for r in rings]
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            out = (rings[i][k] + rings[i + 1][k]) * 0.5 - (pts[i] + pts[i + 1]) * 0.5
            mb.face((V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]), m,
                    [(k / sides, acc[i]), ((k + 1) / sides, acc[i]), ((k + 1) / sides, acc[i + 1]), (k / sides, acc[i + 1])], out, True)
    if caps:
        mb.face(V[0], m, None, (pts[0] - pts[1]).normalized(), False)
        mb.face(V[-1], m, None, (pts[-1] - pts[-2]).normalized(), False)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ================================================================== frames: wall segments + the frontal machine block
def plan_pt(u, zc):
    P = CAM_C + FWD * zc + RIGHT * ((u - 0.5) / FX * zc)
    return Vector((P.x, 0.0, P.z))


class Frame:
    """local wall frame: w along t (left -> right as seen from the camera), absolute Unity height y, d along n (toward the camera)."""

    def __init__(self, P0, P1=None, t=None):
        self.P0 = Vector((P0.x, 0.0, P0.z))
        if P1 is not None:
            d = Vector((P1.x - P0.x, 0.0, P1.z - P0.z))
            self.L = d.length
            self.t = d / self.L
        else:
            self.t = Vector((t.x, 0.0, t.z)).normalized()
            self.L = 0.0
        n = Vector((self.t.z, 0.0, -self.t.x))
        if (CAM_C - self.P0).dot(n) < 0:
            n = -n
        self.n = n

    def p(self, w, y, d):
        return self.P0 + self.t * w + self.n * d + UPV * y


def fbox(mb, F, w0, w1, y0, y1, d0, d1, front, side=None, bevel=0.0, bevel_mat=None, top=None, bottom=None, back=False,
         ends=True):
    """box in a wall frame; the front face (d1) can carry a 45-degree chamfer of width `bevel` on all four edges."""
    side = side or front
    bevel_mat = bevel_mat or front
    top = top or side
    bottom = bottom or side
    b = min(bevel, 0.45 * (w1 - w0), 0.45 * (y1 - y0), 0.9 * (d1 - d0))
    t, n = F.t, F.n
    P = lambda w, y, d: F.p(w, y, d)
    bk = [mb.v(P(w0, y0, d0)), mb.v(P(w1, y0, d0)), mb.v(P(w1, y1, d0)), mb.v(P(w0, y1, d0))]
    md = [mb.v(P(w0, y0, d1 - b)), mb.v(P(w1, y0, d1 - b)), mb.v(P(w1, y1, d1 - b)), mb.v(P(w0, y1, d1 - b))] if b > 0 else None
    fr = [mb.v(P(w0 + b, y0 + b, d1)), mb.v(P(w1 - b, y0 + b, d1)), mb.v(P(w1 - b, y1 - b, d1)), mb.v(P(w0 + b, y1 - b, d1))]
    uvf = [(w0, y0), (w1, y0), (w1, y1), (w0, y1)]
    mb.face(fr, front, uvf, n, False)
    ring = md if b > 0 else fr
    if b > 0:
        for (i, j, nn) in ((0, 1, n - UPV), (1, 2, n + t), (2, 3, n + UPV), (3, 0, n - t)):
            mb.face((md[i], md[j], fr[j], fr[i]), bevel_mat, [(0, 0), (1, 0), (1, b), (0, b)], nn, False)
    dd = d1 - b - d0
    mb.face((bk[0], bk[1], ring[1], ring[0]), bottom, [(w0, 0), (w1, 0), (w1, dd), (w0, dd)], -UPV, False)
    mb.face((bk[2], bk[3], ring[3], ring[2]), top, [(w1, 0), (w0, 0), (w0, dd), (w1, dd)], UPV, False)
    if ends:
        mb.face((bk[1], bk[2], ring[2], ring[1]), side, [(y0, 0), (y1, 0), (y1, dd), (y0, dd)], t, False)
        mb.face((bk[3], bk[0], ring[0], ring[3]), side, [(y1, 0), (y0, 0), (y0, dd), (y1, dd)], -t, False)
    if back:
        mb.face((bk[0], bk[3], bk[2], bk[1]), side, None, -n, False)


# ================================================================== layout from the measured approved image positions
# compare camera depth zc along FWD; u / v normalized image coordinates (1536 x 864, from the top-left)
ZB = 6.40                    # front face of the machine block (frontal to the compare camera) that carries the arch assembly
BLOCK_U = (0.205, 0.445)     # left edge = the lighter violet edge left of the gold arch in the approved; right part behind the roller
BLOCK_Y = (1.0, 3.40)        # bottom just above the railing (approved violet down to v .376 at u .30-.36), top above the frame
BLOCK_DEPTH = 1.9
Z_CYAN, Z_GOLD, Z_COPPER = 6.15, 6.25, 6.33
# back wall plan polyline (u, zc): S1 frontal left part, S2 receding behind the console, S3 nearly frontal behind the block,
# S4 receding to the door casing (ends at the gold rim's outer left edge u .581)
Q1 = plan_pt(0.075, 5.45)
Q0 = Q1 - RIGHT * 2.5
Q2 = plan_pt(0.20, 7.30)
Q3 = plan_pt(0.46, 8.00)
QE = plan_pt(0.581, 8.75)
WALL_Y = (-0.25, 4.60)
COL_R = 0.16                 # corner columns at Q1 / Q2 / Q3
# door (drum v2 fit, NOTES: centre / axis / mid radius) - only for the railing end post
PD = Vector((1.478, 1.109, 15.603))
ND = Vector((-0.201, 0.0, 0.980)).normalized()
E1D = Vector((ND.z, 0.0, -ND.x)).normalized()
# railing: approved centre-line v per u (gold-mask runs, Captures/vr_s1/backwall_v1/work/approved_meas2.json; u > .39 from the
# 2x crop where the rail is in the roller's shadow)
RAIL_V = [(-0.12, 0.322), (0.0, 0.336), (0.025, 0.344), (0.075, 0.350), (0.105, 0.357), (0.145, 0.367), (0.195, 0.380),
          (0.225, 0.392), (0.265, 0.396), (0.305, 0.399), (0.335, 0.4045), (0.365, 0.409), (0.385, 0.411), (0.44, 0.415),
          (0.50, 0.414), (0.555, 0.413), (0.62, 0.412)]
R_RAIL = 0.066
# posts: (name, u, zc, radius); widths from the approved gold runs (A 61 px, B 46, C 29, D ~31) at depths that keep >= 0.4 m
# outside slide.edges L2; L = end post just outside the left frame edge
POSTS = [("L", -0.05, 4.30, 0.115), ("A", 0.045, 4.55, 0.13), ("B", 0.247, 5.70, 0.12), ("C", 0.436, 7.50, 0.10)]
POST_D = PD + E1D * (-1.95) + ND * (-0.30)          # end post at the door casing (u ~.559)


def interp(tab, x):
    if x <= tab[0][0]:
        (x0, y0), (x1, y1) = tab[0], tab[1]
    elif x >= tab[-1][0]:
        (x0, y0), (x1, y1) = tab[-2], tab[-1]
    else:
        for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
            if x0 <= x <= x1:
                break
    return y0 + (y1 - y0) * (x - x0) / max(1e-9, x1 - x0)


def y_from_v(v, zc):
    return CAM_C.y + (CY - v) * zc / FY


def px(x, y, zc):
    """Unity point from image pixel (1536 x 864) at camera depth zc."""
    return back(x / W_IMG, y / H_IMG, zc)


def rounded_u(xl, xr, ytop, rc, yfl, yfr, narc=12):
    """inverted-U centre-line in image pixels: left leg up from yfl, corner radius rc, top at ytop, right leg down to yfr."""
    pts = [(xl, yfl), (xl, ytop + rc)]
    for k in range(1, narc + 1):
        a = math.pi - (math.pi / 2) * k / narc
        pts.append((xl + rc + rc * math.cos(a), ytop + rc - rc * math.sin(a)))
    if xr - rc > xl + rc + 0.5:
        pts.append((xr - rc, ytop))
    for k in range(1, narc + 1):
        a = math.pi / 2 - (math.pi / 2) * k / narc
        pts.append((xr - rc + rc * math.cos(a), ytop + rc - rc * math.sin(a)))
    pts.append((xr, yfr))
    return pts


def catmull(pts, step=0.06):
    """centripetal Catmull-Rom through plan points (Vectors, y ignored), resampled about every `step` metres."""
    P = [Vector((p.x, 0.0, p.z)) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(1e-4, (p1 - p0).length ** 0.5)
        t2 = t1 + max(1e-4, (p2 - p1).length ** 0.5)
        t3 = t2 + max(1e-4, (p3 - p2).length ** 0.5)
        n = max(2, int(math.ceil((p2 - p1).length / step)))
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
            b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
            out.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
    out.append(P[-2].copy())
    return out


def img_uv_zc(P):
    d = Vector(P) - CAM_C
    zc = d.dot(FWD)
    return 0.5 + FX * d.dot(RIGHT) / zc, zc


def smooth_list(vals, acc, half=0.4):
    out = []
    for i in range(len(vals)):
        num = den = 0.0
        for j in range(len(vals)):
            dd = abs(acc[j] - acc[i])
            if dd <= half:
                wgt = 1.0 - dd / (half + 1e-9)
                num += vals[j] * wgt
                den += wgt
        out.append(num / den)
    return out


def elbow_into_block(pts, depth_to, r_bend=0.09, nb=5):
    """append a downward-then-backward elbow to a vertical leg ending at pts[-1]: the pipe turns into the block (+FWD)."""
    end = pts[-1]
    c = end + FWD * r_bend
    for k in range(1, nb + 1):
        a = (math.pi / 2) * k / nb
        pts.append(c - FWD * (r_bend * math.cos(a)) - UPV * (r_bend * math.sin(a)))
    last = pts[-1]
    zc_last = (last - CAM_C).dot(FWD)
    if depth_to > zc_last:
        pts.append(last + FWD * (depth_to - zc_last))
    return pts


def ctx_style(objs):
    """Unity-like preview colours for the read-only context (config values where the name maps, else name hints / FBX colour)."""
    M = CFG["materials"]
    cache = {}
    hints = [(("brass", "gold", "gilt", "gilded"), "gold"), (("foam", "suds", "sud", "soap", "milk", "froth"), "foam"),
             (("neon", "ice-blue", "turquoise strip", "aqua strip"), "cyan"), (("golden yellow",), "yellow"), (("lagoon",), "blue")]
    for o in objs:
        me = o.data
        ca = me.color_attributes[0].name if len(me.color_attributes) else None
        for slot in o.material_slots:
            m0 = slot.material
            if m0 is None:
                continue
            base = re.sub(r"\.\d{3}$", "", m0.name)
            key = (base, ca)
            if key in cache:
                slot.material = cache[key]
                continue
            cfgk = base if base in M else ("VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_"))
            ent = M.get(cfgk)
            kind, col, emc, es, met, rough = "lit", None, None, 0.0, 0.0, 0.5
            if ent is not None:
                sh = ent.get("shader", "")
                cc = ent.get("colors", {})
                if sh == "BWK/Gold":
                    kind = "gold"
                elif sh == "BWK/Emissive":
                    kind, emc = "emit", cc.get("_Color", [1, 1, 1])[:3]
                    es = min(6.0, ent.get("floats", {}).get("_Intensity", 3.0)) * 0.6
                elif sh.startswith("Universal"):
                    col = cc.get("_BaseColor", [0.8, 0.8, 0.8])[:3]
                    emc = cc.get("_EmissionColor", [0, 0, 0])[:3]
                    es, rough = 1.0, 1.0 - ent.get("floats", {}).get("_Smoothness", 0.5) * 0.6
                else:
                    col = cc.get("_ColorA", [0.9, 0.9, 0.9])[:3]
                    col = [min(1.0, c) for c in col]
                    emc, es = col, 0.45
            else:
                low = base.lower()
                hint = next((h for (keys, h) in hints if any(k in low for k in keys)), None)
                if hint == "gold":
                    kind = "gold"
                elif hint == "foam":
                    col, emc, es = (0.95, 0.93, 1.0), (0.95, 0.93, 1.0), 0.55
                elif hint == "cyan":
                    kind, emc, es = "emit", (0.1, 0.8, 1.0), 4.0
                elif hint == "yellow":
                    col, emc, es = (1.0, 0.82, 0.1), (1.0, 0.75, 0.1), 0.5
                elif hint == "blue":
                    col, emc, es = (0.15, 0.45, 1.0), (0.12, 0.4, 1.0), 0.5
                else:
                    bsdf = next((n for n in m0.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m0.use_nodes else None
                    c = list(bsdf.inputs["Base Color"].default_value)[:3] if bsdf else list(m0.diffuse_color)[:3]
                    col = [x ** (1 / 2.2) for x in c]      # FBX colours come in linear -> treat like the config's sRGB values
                    emc, es = col, 0.4
            nm = "CTX_" + base + ("_vc" if ca else "")
            m = bpy.data.materials.new(nm)
            m.use_nodes = True
            nt = m.node_tree
            for nd in list(nt.nodes):
                nt.nodes.remove(nd)
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            if kind == "gold":
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Base Color"].default_value = (*s2l((1.0, 0.74, 0.27)), 1)
                bsdf.inputs["Metallic"].default_value = 0.65
                bsdf.inputs["Roughness"].default_value = 0.3
                bsdf.inputs["Emission Color"].default_value = (*s2l((1.0, 0.62, 0.18)), 1)
                bsdf.inputs["Emission Strength"].default_value = 0.85
                nt.links.new(bsdf.outputs[0], out.inputs[0])
            elif kind == "emit":
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Color"].default_value = (*s2l(emc), 1)
                em.inputs["Strength"].default_value = es
                nt.links.new(em.outputs[0], out.inputs[0])
            else:
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Base Color"].default_value = (*s2l(col), 1)
                bsdf.inputs["Roughness"].default_value = max(0.15, min(0.9, rough))
                bsdf.inputs["Emission Color"].default_value = (*s2l([max(a, 0.42 * b) for a, b in zip(emc, col)]), 1)
                bsdf.inputs["Emission Strength"].default_value = max(es, 0.42)
                if ca:
                    at = nt.nodes.new("ShaderNodeVertexColor")
                    at.layer_name = ca
                    nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
                    nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = 0.55
                nt.links.new(bsdf.outputs[0], out.inputs[0])
            cache[key] = m
            slot.material = m
    return len(cache)


def locate_fast_factory():
    kd = KDTree(len(TR.P))
    for i, p in enumerate(TR.P):
        kd.insert(Vector((p.x, 0.0, p.z)), i)
    kd.balance()

    def loc(P):
        _, idx, _ = kd.find(Vector((P.x, 0.0, P.z)))
        s = TR.S[idx]
        for _ in range(3):
            p, t, r = TR.frame(s)
            s += Vector((P.x - p.x, 0.0, P.z - p.z)).dot(t)
        p, t, r = TR.frame(s)
        d = Vector((P.x - p.x, 0.0, P.z - p.z))
        return s, d.dot(r)
    return loc
