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
    "VRM_BW1_PanelViolet": (tuple(c * 0.25 for c in C_PANEL), 0.25, 0.45, C_PANEL, 0.72),
    "VRM_BW1_PanelDeep": (tuple(c * 0.25 for c in C_DEEP), 0.25, 0.45, C_DEEP, 0.72),
    "VRM_BW1_Lilac": (tuple(c * 0.3 for c in C_LILAC), 0.2, 0.35, C_LILAC, 0.7),
    "VRM_BW1_Dark": (tuple(c * 0.25 for c in C_DARK), 0.2, 0.55, C_DARK, 0.72),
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
    # neon arch preview = BWK/Emissive look: white-cyan hot core facing the camera, saturated cyan / blue at grazing angles
    m = bpy.data.materials.get(NEON) or bpy.data.materials.new(NEON)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*s2l((0.78, 1.0, 1.0)), 1.0)
    el[1].position, el[1].color = 1.0, (*s2l((0.04, 0.30, 0.92)), 1.0)
    for pos_, col_ in ((0.09, (0.14, 0.88, 1.0)), (0.55, (0.03, 0.62, 1.0))):
        e_ = el.new(pos_)
        e_.color = (*s2l(col_), 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.05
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
# r2: widths re-measured on the post bodies at v .44 (A 46 px, B 34, C 29, D 20; r1 used the collar widths) and A / B moved deeper
# (r1 rail / post A came within 0.32-0.40 m of L2 at s ~9)
POSTS = [("L", -0.05, 4.45, 0.10), ("A", 0.045, 4.75, 0.10), ("B", 0.249, 5.90, 0.094), ("C", 0.438, 7.50, 0.10)]
POST_D = PD + E1D * (-1.885) + ND * (-0.30)         # end post at the door casing (approved u .5586-.5716)
R_POST_D = 0.075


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
            try:
                m.use_nodes = True
            except Exception:
                pass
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


# objects the kit takes the place of (hide_exact in the patch; families expand to every _NNN copy present in the kept study)
MY_HIDE_FIXED = ["VRS_Violet_control_room_wall_004", "VRS_Violet_control_room_wall_005", "VRS_Violet_control_room_wall_006",
                 "VRS_Brass_panel_seam_004", "VRS_Brass_panel_seam_005", "VRS_Brass_panel_seam_006", "VRS_Rear_machinery_wall",
                 "VRS_Overhead_support", "VRS_Curved_teal_service_line", "VRS_Curved_teal_service_line_001",
                 "VRS_Aqua_strip_inside_service_pipe", "VRS_Aqua_strip_inside_service_pipe_001",
                 "VRS_Horizontal_brass_supply_pipe", "VRS_Brass_support_below_cabinet"]
MY_HIDE_FAMILIES = ["VRS_Recessed_service_panel", "VRS_Gilt_panel_conduit", "VRS_Panel_louvre", "VRS_Rear_laundry_pipe",
                    "VRS_Washer_pipe_nut"]
PROTECT_ASSETS = ("VRS_Console", "VR_TowelStacks", "VR_RollerV2")
PVI, DPI, LII, DKI = "VRM_BW1_PanelViolet", "VRM_BW1_PanelDeep", "VRM_BW1_Lilac", "VRM_BW1_Dark"


def lamp(mb, F, w, y, d, mat):
    c = F.p(w, y, d)
    cyl(mb, c + F.n * 0.012, F.n, 0.046, 0.024, GOLD, 18, bevel=0.006)
    cyl(mb, c + F.n * 0.03, F.n, 0.031, 0.016, mat, 18, bevel=0.004)


def build():
    make_materials()
    owner = import_context()
    my_hide = []
    for o in list(bpy.data.objects):
        nm = o.name
        if nm in MY_HIDE_FIXED or any(re.fullmatch(re.escape(f) + r"(_\d{3})?", nm) for f in MY_HIDE_FAMILIES):
            my_hide.append(nm)
            owner.pop(nm, None)
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):                         # bubbles are Pass 3: out of this preview
        if o.name in owner and "bubble" in o.name.lower():
            owner.pop(o.name)
            bpy.data.objects.remove(o, do_unlink=True)
    ctx = [bpy.data.objects[n] for n in owner if n in bpy.data.objects]
    print("CHECK kit replaces %d study objects: %s" % (len(my_hide), sorted(my_hide)))
    cons = [o for o in ctx if owner.get(o.name) in ("VRS_Console", "VR_TowelStacks")]
    cbvh, _ = build_bvh(cons)

    def underside(P):
        hit = cbvh.ray_cast(B(Vector((P.x, -0.4, P.z))), B(UPV), 10.0)
        return U_v(hit[0]).y if hit[0] is not None else None

    rep = {"tag": TAG, "replaced_study_objects": sorted(my_hide)}
    kit = []
    # ------------------------------------------------------------------------------------------------ A. back wall (4 segments)
    mw, mt, mbolt, mlamp, mglow = MB("VRB1_Wall"), MB("VRB1_WallTrim"), MB("VRB1_Bolts"), MB("VRB1_Lamps"), MB("VRB1_GlowStrip")
    segs = [("S1", Q0, Q1, ("free", "col")), ("S2", Q1, Q2, ("col", "col")), ("S3", Q2, Q3, ("col", "col")),
            ("S4", Q3, QE, ("col", "free"))]
    seg_rep = []
    frames = {}
    for (nm, A_, B_, ends) in segs:
        F = Frame(A_, B_)
        frames[nm] = F
        L = F.L
        fbox(mw, F, 0.0, L, WALL_Y[0], WALL_Y[1], -0.30, 0.0, DPI, side=PVI, top=PVI)
        e0 = (COL_R + 0.02) if ends[0] == "col" else 0.0
        e1 = L - ((COL_R + 0.02) if ends[1] == "col" else 0.0)
        first = (0.11, 0.11, "pil") if ends[0] == "free" else (0.0, COL_R, "col")
        last = (L - 0.11, 0.11, "pil") if ends[1] == "free" else (L, COL_R, "col")
        a0, a1 = first[0] + first[1], last[0] - last[1]
        nb = max(1, int(math.ceil((a1 - a0) / 1.30)))
        verts = [first] + [(a0 + (a1 - a0) * k / nb, 0.10, "pil") for k in range(1, nb)] + [last]
        # horizontal bands: plinth (+ pink glow strip), ledge, mid band, cornice
        fbox(mw, F, e0, e1, -0.25, 0.30, 0.0, 0.15, DPI, side=PVI, bevel=0.03, bevel_mat=LII, top=LII)
        fbox(mw, F, e0, e1, 1.10, 1.28, 0.0, 0.19, PVI, side=PVI, bevel=0.03, bevel_mat=LII, top=LII, bottom=DKI)
        fbox(mw, F, e0, e1, 2.60, 2.72, 0.0, 0.08, LII, side=PVI, bevel=0.02, bevel_mat=LII)
        fbox(mw, F, e0, e1, 3.90, 4.06, 0.0, 0.16, LII, side=PVI, bevel=0.03, bevel_mat=LII, bottom=DKI)
        tube_path(mglow, [F.p(e0 + 0.02, 0.318, 0.148), F.p(e1 - 0.02, 0.318, 0.148)], 0.022, "VRM_BW1_GlowBase", sides=8)
        bays = 0
        for (wa, ha, ka), (wb, hb, kb) in zip(verts, verts[1:]):
            x0, x1 = wa + ha + 0.035, wb - hb - 0.035
            if x1 - x0 < 0.25:
                continue
            bays += 1
            fbox(mw, F, x0, x1, 0.34, 1.06, 0.0, 0.03, PVI, bevel=0.015, bevel_mat=LII)               # lower vent bay (approved (171,108,181))
            for i in range(5):
                ys = 0.42 + 0.13 * i
                fbox(mw, F, x0 + 0.06, x1 - 0.06, ys, ys + 0.045, 0.03, 0.07, PVI, side=PVI, top=LII, bottom=DKI)
            fbox(mw, F, x0, x1, 1.32, 2.56, 0.0, 0.045, PVI, bevel=0.022, bevel_mat=LII)              # main framed panel
            fbox(mw, F, x0 + 0.13, x1 - 0.13, 1.46, 2.42, 0.045, 0.052, DPI)                           # its dark inset
            fbox(mw, F, x0, x1, 2.76, 3.86, 0.0, 0.04, DPI, bevel=0.02, bevel_mat=LII)               # upper framed panel
            fbox(mw, F, x0 + 0.13, x1 - 0.13, 2.90, 3.72, 0.04, 0.046, DKI)                          # its darker inset
            if nm != "S3":
                lamp(mlamp, F, 0.5 * (x0 + x1), 1.19, 0.19, "VRM_BW1_LampPink")                       # ledge indicator
            if nm == "S4":
                for i, mat in enumerate(("VRM_BW1_LampPink", "VRM_NeonCyan", "VRM_BW1_LampPink")):
                    lamp(mlamp, F, x1 - 0.22 - 0.17 * i, 3.36, 0.046, mat)
                if x1 - 0.85 > x0 + 0.3:
                    fbox(mw, F, x0 + 0.2, x1 - 0.85, 3.30, 3.42, 0.046, 0.06, "VRM_NeonCyan")          # short cyan status bar
        for (wc, hw, kind) in verts:
            if kind != "pil":
                continue
            fbox(mt, F, wc - 0.10, wc + 0.10, -0.25, 4.06, -0.02, 0.13, LII, side=PVI, bevel=0.03, bevel_mat=LII, top=LII)
            for yb in (0.62, 0.92, 1.55, 1.95, 2.35, 3.15, 3.55):
                sphere(mbolt, F.p(wc, yb, 0.128), 0.021, GOLD, nu=10, nv=5, squash=0.6, axis=F.n)
        seg_rep.append({"seg": nm, "from": [round(A_.x, 3), round(A_.z, 3)], "to": [round(B_.x, 3), round(B_.z, 3)],
                        "length_m": round(L, 3), "bays": bays, "pilasters": [round(v[0], 3) for v in verts if v[2] == "pil"],
                        "img_u_from_to": [round(img_uv_zc(A_)[0], 4), round(img_uv_zc(B_)[0], 4)],
                        "zc_from_to": [round(img_uv_zc(A_)[1], 3), round(img_uv_zc(B_)[1], 3)]})
    for Qc in (Q1, Q2, Q3):                                                                          # corner machine columns
        c = Vector((Qc.x, 0.0, Qc.z))
        cyl(mt, c + UPV * ((WALL_Y[0] + 4.06) / 2), UPV, COL_R, 4.06 - WALL_Y[0], DPI, 28, bevel=0.03)   # final: deep (approved (123,81,164))
        for (y0, y1, rr, mat) in ((1.08, 1.30, COL_R + 0.035, LII), (2.58, 2.74, COL_R + 0.03, LII), (3.88, 4.08, COL_R + 0.04, LII),
                                  (-0.25, 0.32, COL_R + 0.03, DPI), (1.62, 1.70, COL_R + 0.02, GOLD), (3.30, 3.38, COL_R + 0.02, GOLD)):
            cyl(mt, c + UPV * ((y0 + y1) / 2), UPV, rr, y1 - y0, mat, 28, bevel=0.012)
    rep["wall_segments"] = seg_rep
    kit += [mw.finish(), mt.finish(), mbolt.finish(), mlamp.finish(), mglow.finish()]

    # ------------------------------------------------------------------------------------------------ B. machine block (frontal)
    FB = Frame(plan_pt(BLOCK_U[0], ZB), t=RIGHT)
    WB = (BLOCK_U[1] - BLOCK_U[0]) / FX * ZB
    mbk = MB("VRB1_Block")
    fbox(mbk, FB, 0.0, WB, BLOCK_Y[0], BLOCK_Y[1], -BLOCK_DEPTH, 0.0, DPI, side=PVI, top=PVI, bottom=DKI)
    for (w0, w1, y0, y1) in ((0.0, 0.10, BLOCK_Y[0], BLOCK_Y[1]), (WB - 0.10, WB, BLOCK_Y[0], BLOCK_Y[1]),
                             (0.10, WB - 0.10, BLOCK_Y[0], BLOCK_Y[0] + 0.10), (0.10, WB - 0.10, BLOCK_Y[1] - 0.10, BLOCK_Y[1])):
        fbox(mbk, FB, w0, w1, y0, y1, 0.0, 0.05, DPI, bevel=0.022, bevel_mat=LII)       # frame (approved left of the arch (123,81,164))
    fbox(mbk, FB, 0.10, WB - 0.10, 1.98, 2.10, 0.0, 0.07, DPI, side=PVI, bevel=0.02, bevel_mat=LII)      # flange shelf band
    fbox(mbk, FB, 0.13, WB - 0.13, 1.13, 1.95, 0.0, 0.03, DPI, bevel=0.018, bevel_mat=LII)            # lower panel (approved (126,89,174))
    fbox(mbk, FB, 0.13, WB - 0.13, 2.13, BLOCK_Y[1] - 0.13, 0.0, 0.022, DPI, bevel=0.016, bevel_mat=LII)  # upper panel
    for i in range(3):                                                                                # side vents (gameplay views)
        yv = 1.35 + 0.22 * i
        fbox(mbk, Frame(FB.p(WB, 0, 0), t=FWD), 0.35, BLOCK_DEPTH - 0.45, yv, yv + 0.08, 0.0, 0.03, LII, side=PVI)
    FS = Frame(FB.p(WB, 0, 0), t=FWD)                                                                 # side panel + round gauge
    fbox(mbk, FS, 0.25, BLOCK_DEPTH - 0.35, 2.20, 3.15, 0.0, 0.03, PVI, bevel=0.018, bevel_mat=LII)
    fbox(mbk, FS, 0.40, BLOCK_DEPTH - 0.50, 2.34, 3.01, 0.03, 0.037, DPI)
    cyl(mbk, FS.p(0.62, 2.68, 0.05), FS.n, 0.12, 0.04, GOLD, 28, bevel=0.01)
    cyl(mbk, FS.p(0.62, 2.68, 0.075), FS.n, 0.085, 0.02, "VRM_BW1_LampPink", 28, bevel=0.005)
    for i in range(3):
        lamp(mbk, FS, 1.0 + 0.16 * i, 2.68, 0.037, ("VRM_NeonCyan", "VRM_BW1_LampPink", "VRM_NeonCyan")[i])
    kit.append(mbk.finish())
    rep["block"] = {"front_zc": ZB, "img_u": list(BLOCK_U), "y": list(BLOCK_Y), "width_m": round(WB, 3), "depth_m": BLOCK_DEPTH,
                    "front_left_bottom": [round(c, 3) for c in FB.p(0, BLOCK_Y[0], 0)],
                    "front_right_bottom": [round(c, 3) for c in FB.p(WB, BLOCK_Y[0], 0)]}

    # ------------------------------------------------------------------------------------------------ C. cyan arch + gold pipes
    mneon, mag, mcu = MB("VRB1_ArchNeon"), MB("VRB1_ArchGold"), MB("VRB1_ArchCopper")
    r_cy = 17.0 * Z_CYAN / FPX
    arch_px = {"outer": (403.5, 606.7, 7.9, 78.5), "inner": (443.5, 566.7, 47.9, 38.5)}
    for key, (xl, xr, yt, rc) in arch_px.items():
        pts = [px(x, y, Z_CYAN) for (x, y) in rounded_u(xl, xr, yt, rc, 142.5, 182.0, 14)]
        tube_path(mneon, pts, r_cy, NEON, sides=18)
    for (fx, fy, rf, back_) in ((423.5, 142.5, 0.24, 0.0), (586.7, 182.0, 0.17, 0.08)):             # gold flanges at the feet
        c = px(fx, fy, Z_CYAN) + FWD * back_                     # right one (hidden by the hub) smaller + set back: L2 margin
        cyl(mag, c, UPV, rf, 0.065, GOLD, 36, bevel=0.014)
        cyl(mag, c - UPV * 0.055, UPV, rf * 0.68, 0.05, GOLD, 30, bevel=0.01)
        cyl(mag, c + UPV * 0.04, UPV, r_cy * 1.25, 0.03, GOLD, 24, bevel=0.006)
    r_dp = 10.0 * Z_CYAN / FPX
    dp = [px(x, y, Z_CYAN) for (x, y) in ((452, 150), (478, 160), (505, 172), (530, 184), (548, 192), (560, 201), (566, 214),
                                          (568, 236))]
    dp = elbow_into_block(dp, ZB + 0.15, r_bend=0.08)
    tube_path(mag, dp, r_dp, GOLD, sides=14)
    cyl(mag, dp[0], (dp[1] - dp[0]).normalized(), r_dp * 1.4, 0.05, GOLD, 18, bevel=0.006)
    r_g = 8.5 * Z_GOLD / FPX
    gp = [px(x, y, Z_GOLD) for (x, y) in rounded_u(351.0, 659.2, -44.6, 131.0, 150.0, 150.0, 18)]
    le = elbow_into_block([gp[0].copy()], ZB + 0.12, r_bend=0.08)
    re_ = elbow_into_block([gp[-1].copy()], ZB + 0.12, r_bend=0.08)
    tube_path(mag, list(reversed(le))[:-1] + gp + re_[1:], r_g, GOLD, sides=16)
    for c in (gp[0], gp[-1]):
        cyl(mag, c + UPV * 0.03, UPV, r_g * 1.5, 0.05, GOLD, 18, bevel=0.006)
    r_cu = 7.0 * Z_COPPER / FPX
    cp = [px(x, y, Z_COPPER) for (x, y) in rounded_u(485.7, 565.0, 76.0, 28.0, 300.0, 300.0, 10)]
    le = elbow_into_block([cp[0].copy()], ZB + 0.10, r_bend=0.06)
    re_ = elbow_into_block([cp[-1].copy()], ZB + 0.10, r_bend=0.06)
    tube_path(mcu, list(reversed(le))[:-1] + cp + re_[1:], r_cu, GOLD, sides=14)
    for yy in (200.0, 268.0):
        cyl(mcu, px(485.7, yy, Z_COPPER), UPV, r_cu * 1.5, 0.04, GOLD, 16, bevel=0.005)
    kit += [mneon.finish(), mag.finish(), mcu.finish()]
    rep["arch"] = {"plane_zc": {"cyan": Z_CYAN, "gold": Z_GOLD, "copper": Z_COPPER}, "cyan_tube_r_m": round(r_cy, 4),
                   "gold_arch_r_m": round(r_g, 4), "copper_r_m": round(r_cu, 4), "diag_pipe_r_m": round(r_dp, 4),
                   "outer_corner_r_m": round(78.5 * Z_CYAN / FPX, 3), "outer_leg_span_m": round((606.7 - 403.5) * Z_CYAN / FPX, 3),
                   "cyan_top_y": round(px(482, 7.9, Z_CYAN).y, 3), "cyan_foot_y": round(px(403.5, 142.5, Z_CYAN).y, 3),
                   "left_flange_centre": [round(c, 3) for c in px(423.5, 142.5, Z_CYAN)]}

    # ------------------------------------------------------------------------------------------------ D. vertical gold wall pipes
    mp = MB("VRB1_WallPipes")
    pipes_rep = []
    for (nm, seg, u_t, d_off, r_p, y0, y1) in (("far_left", "S1", 0.019, 0.20, 0.062, 1.55, 4.40),
                                                ("right_of_roller", "S4", 0.520, 0.18, 0.058, 1.30, 4.40)):
        F = frames[seg]
        lo, hi = 0.0, F.L
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if img_uv_zc(F.p(mid, 2.6, d_off))[0] < u_t:
                lo = mid
            else:
                hi = mid
        wc = 0.5 * (lo + hi)
        base = F.p(wc, 0.0, d_off)
        tube_path(mp, [base + UPV * y0, base + UPV * y1], r_p, GOLD, sides=16)
        sphere(mp, base + UPV * y1, r_p * 1.05, GOLD, nu=16, nv=8, squash=0.7)
        for yc in (y0 + 0.04, 2.66, 3.30):
            cyl(mp, base + UPV * yc, UPV, r_p * 1.4, 0.05, GOLD, 20, bevel=0.008)
        for yb in (2.25, 3.65):
            fbox(mp, F, wc - 0.035, wc + 0.035, yb - 0.035, yb + 0.035, 0.0, d_off, GOLD)
        pipes_rep.append({"name": nm, "segment": seg, "u_target": u_t, "base": [round(c, 3) for c in base], "r": r_p, "y": [y0, y1]})
    kit.append(mp.finish())
    rep["wall_pipes"] = pipes_rep

    # ------------------------------------------------------------------------------------------------ E. thick gold railing + posts
    post_pts = {nm: plan_pt(u, zc) for (nm, u, zc, r) in POSTS}
    radii = {nm: r for (nm, u, zc, r) in POSTS}
    post_pts["D"], radii["D"] = Vector((POST_D.x, 0.0, POST_D.z)), R_POST_D
    order = ["L", "A", "B", "C", "D"]
    ctrl = []
    for nm in order:
        P = post_pts[nm]
        if nm in ("L", "D"):
            ctrl.append(P.copy())
        else:
            h = Vector((CAM_C.x - P.x, 0.0, CAM_C.z - P.z)).normalized()
            ctrl.append(P + h * (radii[nm] + 0.2 * R_RAIL))
    path = catmull(ctrl, 0.06)
    acc = [0.0]
    for i in range(1, len(path)):
        acc.append(acc[-1] + (path[i] - path[i - 1]).length)
    y_img = []
    for P in path:
        u, zc = img_uv_zc(P)
        y_img.append(y_from_v(interp(RAIL_V, u), zc))
    ys = smooth_list(y_img, acc, 0.45)
    lim = []
    for P in path:
        us = underside(P)
        lim.append(us - R_RAIL - 0.035 if us is not None else 9.0)
    ys = [min(a, b) for a, b in zip(ys, lim)]
    ys = [min(a, b) for a, b in zip(smooth_list(ys, acc, 0.25), lim)]
    rail = [Vector((P.x, y, P.z)) for P, y in zip(path, ys)]
    mrail = MB("VRB1_Rail")
    tube_path(mrail, rail, R_RAIL, GOLD, sides=20)
    kit.append(mrail.finish())
    mpost = MB("VRB1_Posts")
    posts_rep = []
    for nm, cp_ in zip(order, ctrl):
        P, r = post_pts[nm], radii[nm]
        k = min(range(len(path)), key=lambda i: (path[i] - cp_).length)
        yr = ys[k]
        us = underside(P)
        u_img, zc_img = img_uv_zc(P)
        if nm in ("L", "A") and us is not None:
            top = us - 0.01
        elif nm == "B":
            top = max(yr + R_RAIL + 0.10, y_from_v(0.346, zc_img))
        elif nm == "C":
            top = yr + R_RAIL + 0.12
        else:
            top = yr + 0.28
        bot = -0.15
        cyl(mpost, P + UPV * (0.5 * (top + bot)), UPV, r, top - bot, GOLD, 30, bevel=0.015)
        for yc in (yr + R_RAIL + 0.045, yr - R_RAIL - 0.045, 0.32):
            cyl(mpost, P + UPV * yc, UPV, r * 1.24, 0.055, GOLD, 30, bevel=0.01)
        cyl(mpost, P + UPV * (top - 0.03), UPV, r * 1.32, 0.06, GOLD, 30, bevel=0.012)
        if not (nm in ("L", "A") and us is not None):
            sphere(mpost, P + UPV * top, r * 0.82, GOLD, nu=20, nv=10, squash=0.55)
        posts_rep.append({"post": nm, "centre": [round(P.x, 3), round(P.z, 3)], "r": r, "img_u": round(u_img, 4),
                          "zc": round(zc_img, 3), "img_width_px": round(2 * r * FPX / zc_img, 1), "rail_y": round(yr, 3),
                          "top_y": round(top, 3), "console_underside_y": round(us, 3) if us is not None else None})
    kit.append(mpost.finish())
    rail_rep = []
    for i in range(0, len(rail), max(1, len(rail) // 24)):
        u, zc = img_uv_zc(rail[i])
        v = CY - FY * (rail[i].y - CAM_C.y) / zc
        rail_rep.append({"u": round(u, 4), "v_built": round(v, 4), "v_approved": round(interp(RAIL_V, u), 4),
                         "y": round(rail[i].y, 3), "zc": round(zc, 3), "img_thick_px": round(2 * R_RAIL * FPX / zc, 1),
                         "clipped_by_console": lim[i] < 8.0 and ys[i] >= lim[i] - 1e-4})
    rep["posts"], rep["rail_samples"], rep["rail_r_m"] = posts_rep, rail_rep, R_RAIL
    print("CHECK posts", posts_rep)
    print("CHECK rail (u, v built / approved)", [(r["u"], r["v_built"], r["v_approved"]) for r in rail_rep])
    return kit, ctx, owner, rep


def checks(kit, ctx, owner, rep):
    """gameplay clearance (every kit vertex vs slide.edges L2), what the kit hides from the compare camera, triangles."""
    loc = locate_fast_factory()
    worst = None
    lat_max = -99.0
    per_obj = {}
    for ob in kit:
        mwx = ob.matrix_world
        mo = None
        for v in ob.data.vertices:
            P = U_v(mwx @ v.co)
            s, lat = loc(P)
            m = edge_lat("L2", s) - lat
            lat_max = max(lat_max, lat)
            if mo is None or m < mo[0]:
                mo = (m, s, lat, P)
        per_obj[ob.name] = {"min_clear_to_L2_m": round(mo[0], 3), "at_s": round(mo[1], 2), "lateral": round(mo[2], 3),
                            "point": [round(c, 3) for c in mo[3]]}
        if worst is None or mo[0] < worst[0]:
            worst = (mo[0], ob.name)
    rep["clearance"] = {"rule": "every kit vertex lateral <= slide.edges L2(s) - 0.4 m", "min_clear_to_L2_m": round(worst[0], 3),
                        "worst_object": worst[1], "max_lateral_any_vertex": round(lat_max, 3), "per_object": per_obj}
    print("CHECK clearance to L2: min %.3f m (%s), max lateral of any kit vertex %.3f" % (worst[0], worst[1], lat_max))
    kb, kown = build_bvh(kit)
    cb, cown = build_bvh(ctx)
    occl, kit_px, n = {}, 0, 0
    step = 4
    for py in range(0, int(0.52 * H_IMG), step):
        for pxx in range(0, int(0.62 * W_IMG), step):
            u, v = (pxx + 0.5) / W_IMG, (py + 0.5) / H_IMG
            o, d = B(CAM_C), B(ray_dir(u, v))
            hk, hc = kb.ray_cast(o, d, 200.0), cb.ray_cast(o, d, 200.0)
            n += 1
            if hk[0] is None:
                continue
            if hc[0] is None or hk[3] < hc[3] - 1e-3:
                kit_px += 1
                if hc[0] is not None:
                    cn = ctx[cown[hc[2]]].name
                    if owner.get(cn) in PROTECT_ASSETS:
                        occl[cn] = occl.get(cn, 0) + 1
    rep["occlusion"] = {"grid_step_px": step, "samples": n, "kit_first_visible_fraction": round(kit_px / n, 3),
                        "protected_samples_covered_by_kit": occl}
    print("CHECK kit visible in %.1f %% of the region; protected samples covered by the kit: %s" % (100.0 * kit_px / n, occl))
    rep["tris"] = {ob.name: tris(ob) for ob in kit}
    rep["tris_total"] = sum(rep["tris"].values())
    print("CHECK tris", rep["tris_total"], rep["tris"])


def setup_scene_and_render(kit, ctx, rep):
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
    world = bpy.data.worlds.new("BW1_World")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    wnt = world.node_tree
    bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None) or wnt.nodes.new("ShaderNodeBackground")
    wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None) or wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(bg.outputs[0], wout.inputs[0])
    bg.inputs[0].default_value = (*s2l((0.2, 0.1, 0.38)), 1.0)
    bg.inputs[1].default_value = 1.0
    if not CONTEXT:
        for o in ctx:
            o.hide_render = True

    def add_light(name, pu, energy, color, radius=0.3):
        ld = bpy.data.lights.new(name, "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = energy, color, radius
        try:
            ld.use_shadow = False
        except Exception:
            pass
        lo = bpy.data.objects.new(name, ld)
        lo.location = B(pu)
        scene.collection.objects.link(lo)

    # Unity-like hall fills (vr2_config VR_StudyL18 / L19 / L08 positions) + key + the suggested arch / base lights
    add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.5 + RIGHT * 0.8, 220.0, (1.0, 0.9, 0.85), 1.5)
    add_light("L_hall18", Vector((0.576, 3.734, 7.929)), 300.0, (1.0, 0.93, 0.99), 1.0)
    add_light("L_hall19", Vector((2.802, 2.994, 11.021)), 260.0, (1.0, 0.84, 0.67), 1.0)
    add_light("L_hall08", Vector((-1.826, 2.069, 11.297)), 160.0, (0.69, 0.91, 1.0), 1.0)
    for nm, pos, e, col in SUGGESTED_LIGHTS_PREVIEW:
        add_light(nm, pos, e, col, 0.3)
    camd = bpy.data.cameras.new("BW1_Cam")
    camd.sensor_fit = "HORIZONTAL"
    camd.sensor_width, camd.sensor_height, camd.lens = 36.0, 20.25, 25.0
    camd.shift_y = -0.13 * 20.25 / 36.0
    camd.clip_start, camd.clip_end = 0.05, 300.0
    cam = bpy.data.objects.new("BW1_Cam", camd)
    scene.collection.objects.link(cam)
    cam.location = B(CAM_C)
    cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W_IMG, H_IMG, 100
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    ver = []
    for P in (Q2, px(482, 7.9, Z_CYAN), POST_D + UPV * 0.8):
        wc = world_to_camera_view(scene, cam, B(P))
        pu = proj(P)
        ver.append([round(wc.x, 4), round(1 - wc.y, 4), round(pu[0], 4), round(pu[1], 4)])
    print("VERIFY camera (blender u, v | formula u, v):", ver)
    rep["camera_verify"] = ver
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = CAP + "/preview_%s.png" % TAG
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath, "%.0f s" % (time.time() - t0))
    if VIEW2:
        cam2d = bpy.data.cameras.new("BW1_Cam2")
        cam2d.lens, cam2d.clip_start, cam2d.clip_end = 17.0, 0.05, 300.0
        cam2 = bpy.data.objects.new("BW1_Cam2", cam2d)
        scene.collection.objects.link(cam2)
        eye = TR.point(12.6) + UPV * 1.55 + Vector((0.25, 0.0, 0.0))
        look = Vector((-2.75, 1.55, 12.55))
        cam2.location = B(eye)
        cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam2
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        scene.render.filepath = CAP + "/view34_%s.png" % TAG
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", scene.render.filepath)
        rep["view34_camera"] = {"eye": [round(c, 3) for c in eye], "look": [round(c, 3) for c in look], "lens_mm": 17}
        scene.camera = cam


# suggested Unity point lights (NOT merged by merge(); listed in the patch for the lead) - also used in the Blender preview
ARCH_LIGHT = px(505.0, 95.0, Z_CYAN - 0.45)
SUGGESTED_LIGHTS = [
    {"name": "VR_BW1_ArchCyan", "type": "Point", "color": [0.2, 0.8, 1.0], "intensity": 1.4, "range": 1.8,
     "pos": [round(c, 3) for c in ARCH_LIGHT], "why": "cyan spill of the neon arch on the block face (approved inside-arch wall "
                                                       "(122,135,209) is cyan-lit)"},
    {"name": "VR_BW1_BasePink", "type": "Point", "color": [1.0, 0.45, 0.85], "intensity": 0.9, "range": 2.6,
     "pos": [round(c, 3) for c in Frame(Q1, Q2).p(0.95, 0.55, 0.7)], "why": "pink-lilac glow below the railing (approved "
                                                                             "(170,107,181) -> (241,181,230) toward the foam)"},
    {"name": "VR_BW1_BasePink2", "type": "Point", "color": [1.0, 0.45, 0.85], "intensity": 0.8, "range": 2.4,
     "pos": [round(c, 3) for c in Frame(Q3, QE).p(0.8, 0.55, 0.7)], "why": "same, under the roller toward the door"},
]
SUGGESTED_LIGHTS_PREVIEW = [("L_arch", ARCH_LIGHT, 35.0, (0.2, 0.8, 1.0)),
                            ("L_base1", Vector(SUGGESTED_LIGHTS[1]["pos"]), 45.0, (1.0, 0.45, 0.85)),
                            ("L_base2", Vector(SUGGESTED_LIGHTS[2]["pos"]), 40.0, (1.0, 0.45, 0.85))]


def export_and_patch(kit, rep):
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in kit:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kit[0]
    path = FBX_DIR + "/VR_BackWallV1.fbx"
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(kit), "tris", sum(tris(o) for o in kit))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bad = []
    for o in new:
        src = bpy.data.objects.get(re.sub(r"\.\d{3}$", "", o.name))
        if src is None:
            bad.append(o.name)
            continue
        st_ = max(1, len(o.data.vertices) // 50)
        a_ = [o.matrix_world @ o.data.vertices[i].co for i in range(0, len(o.data.vertices), st_)]
        b_ = [src.matrix_world @ src.data.vertices[i].co for i in range(0, len(src.data.vertices), st_)] if len(src.data.vertices) == len(o.data.vertices) else []
        if not b_:
            bad.append(o.name + " (vertex count)")
            continue
        if max((x - y).length for x, y in zip(a_, b_)) > 1e-3:
            bad.append(o.name)
    rep["fbx_reimport_check"] = {"objects": len(new), "names": sorted(re.sub(r"\.\d{3}$", "", o.name) for o in new), "mismatch": bad}
    print("CHECK FBX re-import: %d mesh objects, mismatches %s" % (len(new), bad))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    used = sorted({m.name for ob in kit for m in ob.data.materials})
    lit = {"_Smoothness": 0.35, "_Metallic": 0.3, "_EnvironmentReflections": 0.0, "_SpecularHighlights": 0.0}
    kw = ["_EMISSION", "_ENVIRONMENTREFLECTIONS_OFF", "_SPECULARHIGHLIGHTS_OFF"]

    def wall_mat(c, base_k=0.25, em_k=0.85):
        e = [round(x * em_k, 4) for x in s2l(c)]
        base_k = base_k / em_k
        return {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [round(x * base_k, 4) for x in e] + [1],
                                                                      "_EmissionColor": e + [1]},
                "floats": dict(lit), "keywords": list(kw)}
    mats = {"VRM_BW1_PanelViolet": wall_mat(C_PANEL), "VRM_BW1_PanelDeep": wall_mat(C_DEEP), "VRM_BW1_Lilac": wall_mat(C_LILAC),
            "VRM_BW1_Dark": wall_mat(C_DARK),
            "VRM_BW1_GlowBase": {"shader": "BWK/Emissive", "colors": {"_Color": [1.0, 0.42, 0.86, 1]},
                                 "floats": {"_Intensity": 1.6, "_CoreWhite": 0.0, "_PulseAmount": 0.0, "_HaloBoost": 0.8}},
            "VRM_BW1_LampPink": {"shader": "BWK/Emissive", "colors": {"_Color": [1.0, 0.3, 0.72, 1], "_CoreColor": [1.0, 0.9, 0.97, 1]},
                                 "floats": {"_Intensity": 4.0, "_CoreWhite": 0.35, "_PulseAmount": 0.1, "_HaloBoost": 1.0}},
            NEON: {"shader": "BWK/Emissive", "colors": {"_Color": [0.06, 0.72, 1.0, 1], "_CoreColor": [0.85, 1.0, 1.0, 1]},
                   "floats": {"_Intensity": 4.5, "_CoreWhite": 0.4, "_CorePower": 4.0, "_HaloBoost": 1.2, "_EdgeSaturate": 0.5,
                              "_PulseAmount": 0.0}}}
    patch = {
        "assets": [{"name": "VR_BackWallV1", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/BackWallV1/VR_BackWallV1.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": {k: v for k, v in mats.items() if k in used},
        "materials_kept_from_unity": [m for m in used if not m.startswith("VRM_BW1_")],
        "hide_prefixes": [],
        "hide_exact": rep["replaced_study_objects"],
        "drop_assets": [],
        "suggested_lights_not_merged": SUGGESTED_LIGHTS,
        "notes": ("Back-wall machinery v1 (deep violet panelled machinery wall in 4 segments + frontal machine block carrying the double "
                  "cyan neon arch, outer gold pipe arch, inner copper-gold arch, gold flanges + feed pipe; thick gold railing on 5 posts; "
                  "2 vertical gold wall pipes; pink / cyan indicator lamps; pink base glow strip). Vertices in Unity world metres -> "
                  "pos 0 / rot 0 / scale 1, %d objects VRB1_*, %d tris. Only the new VRM_BW1_* materials are defined (URP Lit walls = "
                  "colour from emission (approved medians in linear), base 0.3x so the hall fills do not wash them pale; BWK/Emissive "
                  "glows); VRM_Gold / VRM_NeonCyan keep their Unity values. hide_exact = the study pieces this kit takes the place of "
                  "(merge() ignores hide_exact: extend cfg['hide_exact'] like it96). The lavender far wall stays as a backdrop (fully "
                  "behind the new wall in the compare frame). Numbers: Captures/vr_s1/backwall_v1/NOTES.md."
                  % (len(kit), sum(tris(o) for o in kit)))}
    with open(CAP + "/unity_patch.json", "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
    print("EXPORTED", CAP + "/unity_patch.json")


if MODE == "build":
    KIT, CTX, OWNER, REP = build()
    styled = ctx_style(CTX)
    print("CHECK context styled: %d preview materials, %d objects, %.0f s" % (styled, len(CTX), time.time() - T0))
    checks(KIT, CTX, OWNER, REP)
    setup_scene_and_render(KIT, CTX, REP)
    if EXPORT:
        export_and_patch(KIT, REP)
    with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
        json.dump(REP, f, indent=1)
    print("DONE backwall_v1 %s in %.0f s" % (TAG, time.time() - T0))
