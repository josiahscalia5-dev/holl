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
