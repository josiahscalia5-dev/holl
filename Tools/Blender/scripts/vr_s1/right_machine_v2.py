# VR_S1 RIGHT PAW MACHINE v2 (owner P4, 2026-12-02). Real editable mesh in Unity world metres (pos 0 / rot 0 / scale 1), replaces
# VR_DrumV2_RightMachine. Painted parts = baked vertex lighting (Cycles COMBINED without glossy -> "Col", sRGB FBX colours).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/right_machine_v2.py right_machine_v2    (RM2_EXPORT=0 -> no FBX)
import bpy, math, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
OUT = ROOT + "/Captures/vr_s1/right_machine_v2"
FBX = ART + "/RightMachineV2/VR_RightMachineV2.fbx"
EXPORT = os.environ.get("RM2_EXPORT", "1") == "1"
ZC = float(os.environ.get("RM2_ZC", "6.5"))          # camera depth of the column axis
AXIS_PX = 1534.0
B = lambda u: Vector((-u[0], -u[2], u[1]))
Uv = lambda b: Vector((-b[0], b[2], -b[1]))
C = Vector((2.2306, 1.0332, 7.8895)); L = Vector((-2.0254, 1.0332, 16.9385))
F = (L - C).normalized(); R = Vector((F.z, 0, -F.x)).normalized(); UP = Vector((0, 1, 0))
FP, CX, CY = 1536 * 25 / 36, 768.0, 864 * 0.37
proj = lambda P: (CX + FP * (P - C).dot(R) / (P - C).dot(F), CY - FP * (P - C).y / (P - C).dot(F), (P - C).dot(F))
ray = lambda x, y: F + R * ((x - CX) / FP) + UP * ((CY - y) / FP)
at = lambda x, y, zc: C + ray(x, y) * zc
smooth = lambda t: max(0.0, min(1.0, t)) ** 2 * (3 - 2 * max(0.0, min(1.0, t)))
s2l = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)

# ---------------------------------------------------------------- mesh helper
class MB:
    def __init__(s, name): s.n, s.v, s.f, s.m, s.mats = name, [], [], [], []
    def grid(s, rows, mat, closed=True, cap0=False, cap1=False, out=None):
        """rows of Unity points -> quads; out(i,j,centre)->Unity dir to orient"""
        if mat not in s.mats: s.mats.append(mat)
        mi = s.mats.index(mat); nc = len(rows[0]); ids = []
        for r in rows:
            ids.append(list(range(len(s.v), len(s.v) + nc))); s.v += [B(p) for p in r]
        def add(q, d):
            a, b, c = (s.v[q[k]] for k in (0, 1, 2)); nrm = (b - a).cross(c - a)
            if nrm.length < 1e-12 and len(q) > 3: nrm = (s.v[q[2]] - s.v[q[0]]).cross(s.v[q[3]] - s.v[q[0]])
            if nrm.dot(B(d)) < 0: q = q[::-1]
            s.f.append(tuple(q)); s.m.append(mi)
        for i in range(len(rows) - 1):
            for j in range(nc if closed else nc - 1):
                k = (j + 1) % nc
                add([ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]], out(i, j))
        for cap, idx, sg in ((cap0, 0, -1), (cap1, -1, 1)):
            if cap:
                r = rows[idx]; cen = sum((Vector(p) for p in r), Vector()) / nc
                d = (cen - sum((Vector(p) for p in rows[idx - 1 if idx else 1]), Vector()) / nc)
                if d.length < 1e-5: d = cap if isinstance(cap, Vector) else UP
                ci = len(s.v); s.v.append(B(cen))
                for j in range(nc): add([ids[idx][j], ids[idx][(j + 1) % nc], ci], cap if isinstance(cap, Vector) else d)
    def finish(s):
        me = bpy.data.meshes.new(s.n); me.from_pydata([tuple(v) for v in s.v], [], s.f)
        for m in s.mats: me.materials.append(MAT[m])
        me.polygons.foreach_set("material_index", s.m); me.polygons.foreach_set("use_smooth", [True] * len(s.f))
        me.update(); o = bpy.data.objects.new(s.n, me); bpy.context.scene.collection.objects.link(o); return o
    def add_weld(s, o):
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); bm.to_mesh(o.data); bm.free(); return o

def mat(name, col, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*[float(x) for x in s2l(col)], 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m
MAT = {"VRM_RM2_Enamel": mat("VRM_RM2_Enamel", (.86, .66, .92)), "VRM_RM2_Medal": mat("VRM_RM2_Medal", (.95, .78, .4)),
       "VRM_Gold": mat("VRM_Gold", (1.0, .72, .25), 1.0, .22), "CTX": mat("CTX", (.75, .55, .85)), "CTXG": mat("CTXG", (1, .7, .25), 1, .3)}

# ---------------------------------------------------------------- context (read-only): door casing + door v3
def imp(path, pick=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); out = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != "MESH" or (pick and not pick(o.name)): bpy.data.objects.remove(o); continue
        mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world.identity()
        for i, m in enumerate(o.data.materials): o.data.materials[i] = MAT["CTXG"] if m and "Gold" in m.name else MAT["CTX"]
        out.append(o)
    return out
ctx = imp(ART + "/DrumV2/VR_DrumV2_Door.fbx", lambda n: "Casing" in n) + imp(ART + "/DoorV3/VR_DoorV3.fbx")
BV = []
for o in ctx:
    BV.append((o.name, BVHTree.FromPolygons([tuple(v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])))
def ctx_hit(x, y):
    best = None; d = B(ray(x, y)); 
    for n, t in BV:
        h = t.ray_cast(B(C), d.normalized())
        if h[0] is not None:
            z = proj(Uv(h[0]))[2]
            if best is None or z < best[0]: best = (z, n)
    return best
for p in ((1384, 118), (1392, 100), (1430, 200), (1428, 310), (1445, 360), (1445, 440), (1458, 360)): print("CHECK ctx", p, ctx_hit(*p))

# ---------------------------------------------------------------- column in px -> revolve with sheared rings
AX = at(AXIS_PX, CY, ZC); AX.y = 0
w = Vector((AX.x - C.x, 0, AX.z - C.z)); D = w.length; w.normalize(); lat = Vector((w.z, 0, -w.x))      # lat = right of the axis direction
if lat.dot(R) < 0: lat = -lat
def ring(xl, yl):
    """silhouette point (px) -> (radius, height) of the horizontal ring whose left tangent it is"""
    d = ray(xl, CY); d.y = 0; n = d.length; c = d.normalized(); co = c.dot(w); th = math.acos(max(-1, min(1, co)))
    r = D * math.sin(th); tz = D * math.cos(th) / n
    return r, C.y + (CY - yl) / FP * tz
SH = ((-2.0, .06), (-.55, .09), (.2, .105), (1.15, -.085), (1.5, -.085), (2.0, -.05))                # front-edge height shear (approved perspective)
def shear(h):
    h -= C.y
    for (a, va), (b, vb) in zip(SH, SH[1:]):
        if h <= b: return va + (vb - va) * smooth((h - a) / (b - a))
    return SH[-1][1]
NF, NBK = 64, 12
PHI = [math.radians(-98 + 158 * k / NF) for k in range(NF + 1)] + [math.radians(60 + 202 * k / NBK) for k in range(1, NBK)]   # 0 = to the camera
def cpt(r, h, phi, rs=1.0):
    c = math.cos(phi)
    return Vector((AX.x, 0, AX.z)) + (-w * c + lat * math.sin(phi)) * r + UP * (h + shear(h) * max(0, c) ** 2 * rs)
def radial(phi): return -w * math.cos(phi) + lat * math.sin(phi)
def subdiv(prof, step):
    out = [prof[0]]
    for a, b in zip(prof, prof[1:]):
        n = max(1, int(math.ceil(math.hypot(a[0] - b[0], a[1] - b[1]) / step)))
        out += [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(len(a))) for i in range(1, n + 1)]
    return out
def lathe(mb, prof, m, shear_by_r=False):
    rows = [[cpt(p[0], p[1], ph, 1.0) for ph in PHI] for p in prof]
    def out(i, j):
        a, b = prof[i], prof[i + 1]; n2 = Vector((-(b[1] - a[1]), b[0] - a[0]))      # profile runs top -> bottom: outward = (+,..)
        return radial(PHI[j]) * n2.x + UP * n2.y
    mb.grid(rows, m, True, out=out)
body = MB("VRRM2_Body")
px = [(1417.5, 83, 1.06), (1415.2, 86, 1.08), (1414.3, 89.5, 1.04), (1414.8, 93, .98), (1417, 95, .78), (1419.5, 97, .72), (1420.2, 101, .86),
      (1420.8, 112, .93), (1421.2, 118, .84), (1420.6, 121, .78), (1419, 122.5, 1.0), (1418, 125, 1.06), (1418.4, 129, 1.0),
      (1425, 200, 1.0), (1432, 285, 1.0), (1432.6, 300, .9), (1433, 331, .9), (1437, 335, .8), (1447, 337, .8), (1451.5, 339.5, .95), (1452.5, 343, 1.0), (1455, 420, 1.0), (1456, 470, 1.0)]
prof = []
r0, h0 = ring(1417.5, 83)
for (f, dh) in ((.02, .20), (.2, .195), (.4, .175), (.6, .135), (.78, .08), (.9, .035), (.97, .01)): prof.append((r0 * f, h0 + dh, 1.0))
prof += [(*ring(x, y), s) for x, y, s in px]
prof.append((prof[-1][0], 0.05, 1.0))
prof = subdiv(prof, .058)
lathe(body, prof, "VRM_RM2_Enamel")
# lavender cove pillar in the shadow gap between door rim and lower body (real half round against the casing)
zcove = min([z[0] for z in (ctx_hit(1441, y) for y in (350, 390, 430, 465)) if z] + [6.95])
cr = []
for k in range(15):
    y = 333 + (474 - 333) * k / 14; c0 = at(1444, y, zcove + .02)
    cr.append([c0 + R * (.06 * math.cos(a)) - F * (.06 * math.sin(a)) for a in [math.pi * q / 10 for q in range(11)]])
body.grid(cr, "VRM_RM2_Enamel", False, out=lambda i, j: R * math.cos(math.pi * (j + .5) / 10) - F * math.sin(math.pi * (j + .5) / 10))
NBODY = len(body.v)
obody = body.finish(); MB.add_weld(body, obody)

gold = MB("VRRM2_Gold")
def band(pts): lathe(gold, subdiv([(*ring(x, y),) for x, y in pts], .07), "VRM_Gold")
band([(1438, 287.5), (1430, 288), (1426.3, 288.6), (1424.6, 290), (1424.3, 292), (1425.2, 294), (1425.6, 297), (1424.6, 303), (1424.1, 310), (1424.3, 318), (1425, 325), (1426.2, 328.8), (1428.5, 331), (1433, 332), (1442, 332)])
band([(1460, 399), (1453, 399.3), (1450.6, 400.5), (1449.8, 403), (1449.4, 412), (1449.8, 421), (1451, 424.5), (1454, 426), (1460, 426)])
def tube(mb, pts, rad, m, sides=24, cap=False):
    rows = []; e = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        e = (R if e is None else e); e = (e - t * e.dot(t)).normalized(); f = t.cross(e)
        rr = rad(i) if callable(rad) else rad
        rows.append([p + (e * math.cos(a) + f * math.sin(a)) * rr for a in [2 * math.pi * k / sides for k in range(sides)]])
    cs = [sum(r, Vector()) / len(r) for r in rows]
    mb.grid(rows, m, True, cap0=cap, cap1=cap, out=lambda i, j: (rows[i][j] + rows[i][(j + 1) % sides]) / 2 - cs[i] + 0.0 * UP)
def crom(P, n):
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [P[-1]]
fl = ctx_hit(1384, 122); zf = (fl[0] if fl else 6.95)
print("CHECK flange lands on", fl)
zf = max(zf, 6.9)
pp = crom([(1640, 6, 5.95), (1580, 13, 5.95), (1536, 20, 6.0), (1500, 26, 6.12), (1466, 35, 6.3), (1437, 47.5, 6.5), (1413, 64, 6.67), (1397.5, 85, 6.8), (1389, 105, zf - .05), (1385, 121, zf), (1383, 132, zf + .04)], 4)
P3 = [at(*p) for p in pp]; tube(gold, P3, lambda i: 22.0 * pp[i][2] / FP, "VRM_Gold", 22)
# flange collar: lathe around the local pipe axis
i0 = min(range(len(pp)), key=lambda i: abs(pp[i][1] - 117)); ax = (P3[i0 + 2] - P3[i0 - 2]).normalized(); c0 = P3[i0]; rs = pp[i0][2] / FP
cp = [(20.5, -13), (22.5, -13.6), (23.4, -12.8), (23.9, -11), (24.0, -8), (24.0, 2), (24.0, 11), (23.5, 13.6), (22.5, 15), (12, 15.4)]
e = (R - ax * R.dot(ax)).normalized(); f = ax.cross(e)
rows = [[c0 + ax * (z * rs) + (e * math.cos(a) + f * math.sin(a)) * (r * rs) for a in [2 * math.pi * k / 36 for k in range(36)]] for r, z in cp]
gold.grid(rows, "VRM_Gold", True, out=lambda i, j: (rows[i][j] + rows[i + 1][j]) / 2 - c0)
zp = zcove - .085
tube(gold, [at(1449.5, y, zp) for y in np.linspace(334, 476, 16)], 3.1 * zp / FP, "VRM_Gold", 10)
ogold = gold.finish(); MB.add_weld(gold, ogold)

# ---------------------------------------------------------------- medallion (px outlines -> plane through the mount)
def col_hit(x, y):
    d = ray(x, y); t = BVHTree.FromObject(obody, bpy.context.evaluated_depsgraph_get()).ray_cast(B(C), B(d).normalized())
    return Uv(t[0])
bpy.context.view_layer.update()
MX, MY = 1498.0, 169.0
MC = col_hit(MX, MY); nr = Vector((MC.x - AX.x, 0, MC.z - AX.z)).normalized()
tc = C - MC; tc.y = 0; nM = (nr * .8 + tc.normalized() * .2).normalized()
def plane(x, y, h, c0=MC, n=nM):
    d = ray(x, y); t = (c0 + n * h - C).dot(n) / d.dot(n); return C + d * t
med = MB("VRRM2_Medal"); PART = []
def solid(outl, levels, part, c0=MC, n=nM, hfn=None):
    """outl px points around centroid; levels (scale, height) from back to front centre"""
    cx, cy = sum(p[0] for p in outl) / len(outl), sum(p[1] for p in outl) / len(outl); n0 = len(med.v); rows = []
    for (s, h) in levels:
        rows.append([plane(cx + (x - cx) * s, cy + (y - cy) * s, h + (hfn((x - cx) * s, (y - cy) * s) if hfn else 0), c0, n) for x, y in outl])
    cen = plane(cx, cy, 0, c0, n)
    def out(i, j):
        (s0, a), (s1, b) = levels[i], levels[i + 1]
        p = (rows[i][j] + rows[i + 1][j]) / 2; o = p - cen; o -= n * o.dot(n)
        if o.length > 1e-6: o.normalize()
        ds = (s0 - s1) * .33; dh = b - a
        return o * dh + n * ds
    med.grid(rows, "VRM_RM2_Medal", True, cap1=n, out=out); PART.append((n0, len(med.v), part, levels, len(outl)))
ell = lambda cx, cy, rx, ry, n, rot=0: [(cx + rx * math.cos(a) * math.cos(rot) - ry * math.sin(a) * math.sin(rot), cy + rx * math.cos(a) * math.sin(rot) + ry * math.sin(a) * math.cos(rot)) for a in [2 * math.pi * k / n for k in range(n)]]
T = .07                                                    # clearance of the disc face above the mount point
solid(ell(MX, MY, 58.5, 60, 72), [(.94, -.26), (.97, -.14), (1, -.06), (1, T - .035), (.994, T - .012), (.975, T + .004), (.95, T + .01), (.90, T + .012), (.85, T + .011), (.825, T + .004),
      (.81, T - .01), (.80, T - .034), (.785, T - .042), (.76, T - .043), (.66, T - .043), (.54, T - .043), (.42, T - .043), (.3, T - .043), (.18, T - .043), (.07, T - .043)], "disc")
BT = T - .046; TOP = [(1, BT), (1, BT + .012), (1.0, BT + .022), (.975, BT + .033), (.92, BT + .039), (.82, BT + .041), (.6, BT + .041), (.35, BT + .041), (.15, BT + .041)]
z2 = lambda l: [(1370 + a / 3.0, b / 3.0) for a, b in l]
for (a, b, rx, ry, rot) in ((299, 500, 8.2, 9.8, -.35), (339, 449, 7.2, 10, -.12), (399, 438, 7.6, 10.2, .12), (446, 473, 7.6, 10.2, .33)):
    (cx, cy), = z2([(a, b)]); solid(ell(cx, cy, rx, ry, 22, rot), TOP, "paw")
mp = z2([(380, 474), (405, 480), (424, 505), (437, 530), (441, 555), (434, 573), (417, 581), (398, 576), (380, 573), (362, 578), (345, 591), (328, 597), (315, 586), (310, 562), (315, 538), (326, 520), (340, 502), (357, 481)])
mp2 = crom(mp + [mp[0]], 3)[:-1]; solid(mp2, TOP, "paw")
# leaf clasp, standing on the lower band
LC = col_hit(1500, 386); ln = Vector((LC.x - AX.x, 0, LC.z - AX.z)).normalized()
leaf = [(math.sin(t) * 12.6 * (1 + .34 * math.cos(t)), -math.cos(t) * 18) for t in [2 * math.pi * k / 28 for k in range(28)]]
ca, sa = math.cos(.30), math.sin(.30); leaf = [(1508 + x * ca - y * sa, 373 + x * sa + y * ca) for x, y in leaf]
solid(leaf, [(.92, -.06), (1, -.02), (1, .03), (.96, .042), (.85, .05), (.68, .056), (.5, .06), (.3, .062), (.12, .062)], "leaf", LC, ln,
      lambda x, y: -.016 * math.exp(-((x * ca + y * sa) / 2.2) ** 2) if abs(y * ca - x * sa) < 15 else 0)
omed = med.finish(); NMV = len(med.v)

# ---------------------------------------------------------------- light + bake
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 96; sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "Standard"
wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .45, .8, 1); bg.inputs[1].default_value = .5
def area(pos, tgt, e, col, size):
    l = bpy.data.lights.new("A", "AREA"); l.energy = e; l.color = col; l.size = size
    o = bpy.data.objects.new("A", l); sc.collection.objects.link(o); o.location = B(pos); o.rotation_euler = (B(tgt) - B(pos)).to_track_quat("-Z", "Y").to_euler()
CT = Vector((AX.x, 1.6, AX.z))
area(CT - F * 4 - R * 2.0 + UP * 3.2, CT, 420, (1, .92, .97), 2.0)
area(Vector((1.5, 1.6, 14.6)), CT, 60, (1, .72, .4), 1.2)
area(CT - F * 1.8 - R * .6 - UP * 2.2, CT, 60, (.35, .75, 1), 2.0)
def bake(o, name):
    ca = o.data.color_attributes.new(name, "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = ca
    for x in bpy.context.view_layer.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "EMIT"}, target="VERTEX_COLORS")
    a = np.zeros(len(o.data.vertices) * 4, np.float32); o.data.color_attributes[name].data.foreach_get("color", a)
    a = a.reshape(-1, 4)[:, :3].copy(); o.data.color_attributes.remove(o.data.color_attributes[name]); return a
def vsm(o, a, it):
    e = np.zeros(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    for _ in range(it):
        s = a.copy(); n = np.ones(len(a))
        np.add.at(s, e[:, 0], a[e[:, 1]]); np.add.at(s, e[:, 1], a[e[:, 0]]); np.add.at(n, e[:, 0], 1); np.add.at(n, e[:, 1], 1)
        a = s / (n[:, None] if a.ndim > 1 else n)
    return a
LUM = np.array([.2126, .7152, .0722])
ogold.hide_render = omed.hide_render = True; bB = bake(obody, "b0")
ogold.hide_render = omed.hide_render = False; bF = bake(obody, "b1"); bM = bake(omed, "b2")
print("CHECK bakes %.0f s" % (time.time() - T0), "body mean", bF.mean(0), "medal mean", bM.mean(0))

# body colours: approved medians (stations in the frame) x baked contact shadow / spill (full bake / body-only bake)
ROWS = [(60, 1417, [(1418, 140, 70, 120), (1432, 165, 92, 155), (1450, 205, 140, 195), (1464, 228, 178, 222), (1480, 232, 168, 232), (1530, 214, 152, 226)]),
        (85, 1415, [(1418, 148, 71, 120), (1424, 155, 77, 135), (1432, 171, 95, 157), (1440, 193, 115, 180), (1450, 217, 149, 201), (1460, 234, 186, 223), (1470, 245, 186, 245), (1480, 243, 178, 243), (1500, 231, 168, 237), (1530, 225, 163, 236)]),
        (100, 1419, [(1421, 176, 95, 158), (1432, 196, 125, 188), (1440, 238, 171, 234), (1450, 252, 205, 250), (1456, 255, 240, 255), (1465, 255, 246, 255), (1473, 252, 198, 252), (1480, 246, 184, 246), (1500, 236, 171, 237), (1530, 225, 162, 234)]),
        (125, 1419, [(1421, 205, 130, 180), (1425, 252, 184, 240), (1432, 244, 180, 238), (1440, 244, 180, 242), (1450, 253, 203, 249), (1456, 254, 236, 254), (1466, 254, 240, 254), (1474, 250, 200, 250), (1480, 244, 184, 242), (1500, 234, 168, 234), (1530, 224, 161, 232)]),
        (200, 1425, [(1427, 178, 108, 165), (1432, 250, 192, 234), (1440, 239, 171, 230), (1450, 238, 174, 231), (1470, 250, 208, 246), (1482, 244, 188, 242), (1500, 228, 163, 226), (1530, 216, 158, 226)]),
        (255, 1429, [(1432, 156, 91, 149), (1436, 200, 128, 188), (1440, 227, 153, 212), (1450, 215, 150, 213), (1460, 223, 155, 219), (1470, 242, 178, 226), (1480, 251, 203, 245), (1490, 227, 159, 213), (1500, 216, 152, 211), (1515, 209, 152, 211), (1530, 206, 153, 214)]),
        (284, 1432, [(1434, 156, 91, 149), (1442, 226, 152, 211), (1450, 217, 152, 214), (1462, 224, 157, 219), (1472, 243, 180, 228), (1482, 253, 208, 248), (1494, 228, 162, 215), (1504, 219, 155, 213), (1515, 212, 155, 213), (1530, 208, 155, 214)]),
        (318, 1432, [(1434, 120, 60, 105), (1450, 160, 95, 150), (1500, 165, 92, 150), (1530, 160, 95, 155)]),
        (343, 1452, [(1454, 160, 92, 150), (1460, 188, 113, 179), (1470, 200, 127, 196), (1480, 223, 145, 210), (1490, 249, 202, 239), (1500, 217, 143, 210), (1515, 200, 132, 203), (1530, 184, 127, 198)]),
        (360, 1453, [(1455, 178, 108, 172), (1460, 202, 133, 204), (1470, 208, 139, 210), (1480, 226, 153, 218), (1490, 252, 208, 241), (1500, 224, 155, 214), (1515, 205, 138, 205), (1530, 192, 130, 202)]),
        (440, 1455, [(1457, 180, 115, 175), (1460, 204, 144, 202), (1470, 212, 149, 209), (1480, 236, 171, 227), (1490, 250, 205, 240), (1500, 226, 165, 216), (1530, 200, 145, 208)]),
        (480, 1456, [(1458, 165, 108, 168), (1470, 200, 140, 205), (1490, 238, 190, 232), (1530, 190, 140, 205)])]
def rowcol(row, u):                                          # u = 0 at the silhouette, 1 at the column axis (px share)
    st = row[2]; xs = [(p[0] - row[1]) / (AXIS_PX - row[1]) for p in st]
    return np.array([np.interp(u, xs, [p[k] for p in st]) for k in (1, 2, 3)]) / 255
BPROF_SH = [(p[1], p[2]) for p in prof]
def target(P, N, i):
    x, y, z = proj(P); d = P - Vector((AX.x, 0, AX.z)); d.y = 0; ph = math.atan2(d.dot(lat), -d.dot(w)); r = d.length
    # height row: undo the shear so a ring keeps one row (left-silhouette height)
    h = P.y
    for _ in range(6): h = P.y - shear(h) * max(0, math.cos(ph)) ** 2
    th0 = math.asin(min(.99, max(r, .05) / D)); yr = CY - (h - C.y) * FP / (D * math.cos(th0) * (w * math.cos(th0) - lat * math.sin(th0)).dot(F))
    u = (math.atan2(r * math.sin(ph), D - r * math.cos(ph)) + th0) / th0      # 0 silhouette .. 1 axis
    if abs(ph) > math.pi / 2 + .1 and ph < 0: u = 0
    u2 = max(0.0, min(1.0, u)); c = None
    ys = [q[0] for q in ROWS]; k = max(0, min(len(ROWS) - 2, int(np.searchsorted(ys, yr) - 1))); t = smooth((yr - ys[k]) / (ys[k + 1] - ys[k]))
    c = rowcol(ROWS[k], u2) * (1 - t) + rowcol(ROWS[k + 1], u2) * t
    if u > 1: c = c * (1 - .16 * min(1, (u - 1)))            # right flank turns a little darker
    if abs(ph) > 1.75: c = c * max(.62, 1 - .45 * (abs(ph) - 1.75))
    sh = min(BPROF_SH, key=lambda q: abs(q[0] - h) + 0)[1] if h < h0 + .01 else 1.0
    return c, sh
vs = [Uv(v.co) for v in obody.data.vertices]
ratio = np.clip((bF @ LUM + 1e-3) / (bB @ LUM + 1e-3), .3, 1.05); ratio = np.clip(vsm(obody, ratio, 2) / np.percentile(ratio, 60), .3, 1.0)
warm = np.clip((bF + 1e-3) / (bB + 1e-3), .6, 1.15); warm /= (warm @ LUM)[:, None]; warm = vsm(obody, warm, 3)
fin = np.zeros((len(vs), 4), np.float32); fin[:, 3] = 1; cove = set()
for i, P in enumerate(vs):
    d = P - Vector((AX.x, 0, AX.z)); d.y = 0; x, y, z = proj(P)
    if x < 1452 and y > 330 and z > ZC + .25 and d.length > prof[-1][0] + .03 and P.y < C.y:
        cove.add(i); t = smooth((y - 335) / 110); cc = np.array([183, 94, 130]) * (1 - t) + np.array([125, 72, 115]) * t
        fin[i, :3] = s2l(np.clip(cc / 255, 0, 1)); continue
    c, sh = target(P, None, i); fin[i, :3] = np.clip(s2l(np.clip(c, 0, 1)) * (sh ** .7) * (ratio[i] ** .28) * warm[i] ** .3, 0, 1)
print("CHECK cove verts", len(cove), "ratio min %.2f median %.2f" % (ratio.min(), np.median(ratio)))
def put(o, a):
    ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", a.astype(np.float32).ravel()); o.data.color_attributes.active_color = ca
put(obody, fin)
# medal colours per part / level
lum = vsm(omed, bM @ LUM, 1); fm = np.ones((NMV, 4), np.float32)
for (a, b, part, lv, n) in PART:
    L0 = np.percentile(lum[a:b][lum[a:b] > 0], 75)
    for q in range(a, b):
        li = min((q - a) // n, len(lv) - 1); s, h = lv[li]; x, y, z = proj(Uv(omed.data.vertices[q].co)); g = smooth((y - MY + 60) / 120)
        if part == "disc":
            if h < T - .04 and s > .9: cc = (196, 118, 60)
            elif s > .97: cc = (222, 150, 62)
            elif s > .82: cc = np.array((254, 216, 146)) * (1 - g) + np.array((251, 200, 118)) * g
            elif s > .785: cc = (214, 138, 32)
            else: cc = np.array((246, 176, 42)) * (1 - g) + np.array((250, 184, 56)) * g; dx, dy = x - MX, y - MY; q_ = .95 * smooth((s - .6) / .2) * max(0, -(.75 * dx + 1.1 * dy) / (1.33 * max(1, math.hypot(dx, dy)))) ** 1.5; cc = cc * (1 - q_) + np.array((216, 136, 28)) * q_
        elif part == "paw": cc = (228, 152, 38) if li < 2 else ((246, 208, 92) if li == 2 else (254, 247, 160))
        else: cc = (235, 165, 70) if li < 2 else (253, 238, 152)
        if part == "leaf" and li >= 3 and abs((x - 1508) * ca + (y - 373) * sa) < 1.6: cc = (243, 190, 96)
        k = min(1.04, max(.55, lum[q] / L0)) ** (.28 if part == "disc" else .25)
        fm[q, :3] = np.clip(s2l(np.clip(np.array(cc) / 255, 0, 1)) * k, 0, 1)
put(omed, fm); MB.add_weld(med, omed); put(ogold, np.ones((len(ogold.data.vertices), 4)))
for o in (obody, omed, ogold):
    for x in bpy.context.view_layer.objects: x.select_set(False)
objs = [obody, omed, ogold]; tri = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
P = [Uv(v.co) for o in objs for v in o.data.vertices]
mn = [round(min(p[k] for p in P), 3) for k in range(3)]; mx = [round(max(p[k] for p in P), 3) for k in range(3)]
print("CHECK tris", sum(tri.values()), tri, "bounds", mn, mx, "axis", AX, "R top %.3f band %.3f low %.3f" % (ring(1415, 92)[0], ring(1425, 310)[0], ring(1453, 360)[0]))
PD, E1 = Vector((1.478, 1.109, 15.603)), Vector((.98, 0, .201)); latm = min((p - PD).dot(E1) for p in P)
print("CHECK min lateral from door centre %.3f" % latm, "casing occludes band-left?", ctx_hit(1428, 310), "body tangent zc %.2f" % (proj(cpt(ring(1425, 200)[0], 1.8, -1.2))[2]))

# ---------------------------------------------------------------- previews (vertex colour through emission)
for mm in ("VRM_RM2_Enamel", "VRM_RM2_Medal"):
    nt = MAT[mm].node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); em = nt.nodes.new("ShaderNodeEmission"); at_ = nt.nodes.new("ShaderNodeVertexColor"); at_.layer_name = "Col"
    nt.links.new(at_.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
sc.cycles.samples = 64; sc.cycles.use_denoising = False
cd = bpy.data.cameras.new("c"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36; cd.lens = 25; cd.shift_y = -.13 * 20.25 / 36; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam)
cam.location = B(C); cam.rotation_euler = (B(L) - B(C)).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1536, 864, 100; r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 1290 / 1536, 1, 1 - 490 / 864, 1
r.image_settings.file_format = "PNG"; r.filepath = OUT + "/prev_crop.png"; bpy.ops.render.render(write_still=True); print("PREVIEW", r.filepath)
for o in ctx: o.hide_render = True
r.use_border = False; r.resolution_x, r.resolution_y = 560, 640; cd.shift_y = 0; cd.lens = 34
for nm, off in (("view34", -R * 3.4 - F * 2.0 + UP * 1.1), ("view34b", -F * 3.6 + R * 1.5 + UP * .9)):
    e_ = CT + off; cam.location = B(e_); cam.rotation_euler = (B(CT) - B(e_)).to_track_quat("-Z", "Y").to_euler()
    r.filepath = OUT + "/%s.png" % nm; bpy.ops.render.render(write_still=True); print("PREVIEW", r.filepath)
if EXPORT:
    os.makedirs(os.path.dirname(FBX), exist_ok=True)
    for x in bpy.context.view_layer.objects: x.select_set(x in objs)
    bpy.context.view_layer.objects.active = obody
    bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", FBX, os.path.getsize(FBX))
print("DONE %.0f s" % (time.time() - T0))
