# VR_S1 opening screen - LAUNDRY CABINET v3 (owner P4). Continues console_v2 (plane fit, camera, export frame).
# Rounded cabinet (thin lip, big bevels, corner straps, lower lip), framed display + thin neon shirt, raised buttons, foam drape,
# folded terry towels. Painted / cloth surfaces carry BAKED vertex lighting (Cycles COMBINED without glossy -> "Col", BWK/VRBaked).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/console_v3.py console_v3
import json, math, os, random, time
import statistics as stt
import bpy, bmesh
from mathutils import Matrix, Vector, noise

ROOT = "C:/Users/josia/thanksgiving"
CAP = ROOT + "/Captures/vr_s1/console_v3"
FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/ConsoleV3/VR_ConsoleV3.fbx"
SAMPLES = int(os.environ.get("C3_SAMPLES", "64"))
W, H = 1536, 864
CO = Vector((0.0, 0.0, 2.7)); FMM, SW, SH = 25.0, 36.0, 20.25; SHY = -0.073125 * SW
N0 = Vector((0.18032333, -0.98176861, 0.0601157)); C0 = Vector((-6.17345978, 10.84938152, 4.87096957))
NF = (Matrix.Rotation(math.radians(40.0), 3, 'Z') @ N0).normalized()
E1 = (-NF.cross(Vector((0, 0, 1)))).normalized(); E2 = NF.cross(E1).normalized()


def ray(x, y):
    return Vector(((x / W - 0.5) * SW, FMM, (0.5 - y / H) * SH + SHY)).normalized()


_d = ray(0.191 * W, 0.221 * H)
A = CO + _d * ((C0 - CO).dot(N0) / _d.dot(N0))
BDIR = Vector((-NF.x, -NF.y, 0.0)).normalized()      # straight back: the right end wall stays hidden behind the rounded corner


def P3(s, t, h=0.0):
    return A + E1 * s + E2 * t + NF * h


def cast(x, y, h=0.0):
    d = ray(x, y)
    return CO + d * ((A + NF * h - CO).dot(NF) / d.dot(NF))


def st(x, y, h=0.0):
    q = cast(x, y, h) - A
    return (q.dot(E1), q.dot(E2))


def px(p):
    y = p[1] - CO[1]
    return ((0.5 + FMM * (p[0] - CO[0]) / (SW * y)) * W, (0.5 - (FMM * (p[2] - CO[2]) / y - SHY) / SH) * H)


def ppu(x, y, h=0.0):
    p = cast(x, y, h)
    a, b = px(p - E2 * 0.05), px(p + E2 * 0.05)
    return math.hypot(a[0] - b[0], a[1] - b[1]) / 0.1


def lin1(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def lin(c):
    return [lin1(v / 255.0) for v in c]


# ---------------------------------------------------------------- 2D helpers
def rounded(poly, radii, k=8):
    out = []
    n = len(poly)
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        d = min(r, 0.47 * (p1 - p0).length, 0.47 * (p2 - p1).length)
        a, b = p1 + (p0 - p1).normalized() * d, p1 + (p2 - p1).normalized() * d
        for j in range(k + 1):
            u = j / k
            q = a * (1 - u) ** 2 + p1 * 2 * (1 - u) * u + b * u * u
            out.append((q.x, q.y))
    return out


def ccw(p):
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    return p if a > 0 else p[::-1]


def inset(poly, d):
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        a, b = (p1 - p0).normalized(), (p2 - p1).normalized()
        na = Vector((-a.y, a.x))
        m = na + Vector((-b.y, b.x))
        if m.length < 1e-6:
            m = na.copy()
        m.normalize()
        q = p1 + m * (d / max(0.5, m.dot(na)))
        out.append((q.x, q.y))
    return out


def loft(bm, rings, cap0=False, cap1=True):
    R = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(R[0])
    for a, b in zip(R[:-1], R[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap0:
        bm.faces.new(R[0][::-1])
    if cap1:
        bm.faces.new(R[-1])
    return R


def plate_rings(pts, h0, h1, r, k=5):
    out = [[P3(s, t, h0) for s, t in pts]]
    for j in range(k + 1):
        a = 0.5 * math.pi * j / k
        q = inset(pts, r * (1 - math.cos(a)))
        out.append([P3(s, t, h1 - r + r * math.sin(a)) for s, t in q])
    return out


def bisect_grid(bm, axis, lo, hi, step):
    x = lo + step
    while x < hi - 1e-4:
        g = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=A + axis * x, plane_no=axis, dist=1e-5)
        x += step


def face_out(bm):
    for f in bm.faces:
        f.normal_update()
        if f.normal.dot(NF) < 0:
            f.normal_flip()


GROUPS = {}          # grp -> target sRGB
OBJS, BAKED = [], []


def mesh_obj(name, bm, mat, colfn=None, cols=None, recalc=True, baked=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    if colfn or cols:
        a = me.color_attributes.new("Base", 'FLOAT_COLOR', 'POINT')
        me.attributes.new("grp", 'INT', 'POINT')
        a, g = me.color_attributes["Base"], me.attributes["grp"]
        for i, v in enumerate(me.vertices):
            c, k = cols[i] if cols else colfn(v.co, v.normal)
            a.data[i].color = lin(c) + [1.0]
            g.data[i].value = k
    OBJS.append(ob)
    if baked:
        BAKED.append(ob)
    return ob


def grp(target):
    k = len(GROUPS)
    GROUPS[k] = target
    return k


def bmat(name, base_attr=True, color=(255, 255, 255), emit=0.0, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Base Color"].default_value = lin(color) + [1]
    if base_attr:
        n = nt.nodes.new("ShaderNodeVertexColor")
        n.layer_name = "Base"
        nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = lin(color) + [1]
        b.inputs["Emission Strength"].default_value = emit
    return m


def smoothstep(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# ================================================================ build
t00 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
M_EN, M_SOFT = bmat("VRM_C3_Enamel"), bmat("VRM_C3_Soft", rough=0.95)
M_GLASS = bmat("VRM_C3_Screen", False, (60, 97, 140))
M_NEON = bmat("VRM_C3_ShirtNeon", False, (40, 200, 255), 3.0)
M_GOLD = bmat("VRM_Gold", False, (245, 170, 40), 0.0, 1.0, 0.3)


def line(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


# approved silhouette lines (px)
TOPA, TOPB = (28, 48), (436, 163)
BOTA, BOTB = (112, 274), (436, 313)
XR = 466.0
TL_, TR_ = st(-110, line(TOPA, TOPB, -110)), st(XR, line(TOPA, TOPB, XR))
BL_, BR_ = st(-110, line(BOTA, BOTB, -110)), st(XR, line(BOTA, BOTB, XR))
seamL, seamR = st(48, 231), st(397, 277)


def tt(s):
    return TL_[1] + (TR_[1] - TL_[1]) * (s - TL_[0]) / (TR_[0] - TL_[0])


def tb(s):
    return BL_[1] + (BR_[1] - BL_[1]) * (s - BL_[0]) / (BR_[0] - BL_[0])


def tsm(s):
    return seamL[1] + (seamR[1] - seamL[1]) * (s - seamL[0]) / (seamR[0] - seamL[0])


def lipbulge(s, t):
    """lower lip: rounded outward bulge under the seam"""
    u = tsm(s) - t
    return 0.06 * smoothstep(0.03, 0.16, u) * smoothstep(0.0, 0.3, t - tb(s) + 0.02) if u > 0.03 and s < seamR[0] + .5 else 0.0


print("CHECK corners", [tuple(round(v, 3) for v in q) for q in (TL_, TR_, BL_, BR_)], "ppu", round(ppu(293, 191), 1), round(ppu(60, 120), 1), round(ppu(430, 220), 1))
RB = 0.26
DEPTH = 2.1
# ---- cabinet body
G_FACE, G_LIP, G_LOW = grp((253, 147, 212)), grp((252, 165, 228)), grp((250, 134, 200))
pts = ccw(rounded([BL_, BR_, TR_, TL_], [0.3, 0.36, 0.34, 0.3], 10))
rings = [[P3(s, t, 0) + BDIR * DEPTH for s, t in inset(pts, 0.12)], [P3(s, t, 0) + BDIR * (DEPTH - .25) for s, t in pts]]
rings += plate_rings(pts, -RB - 0.02, 0.0, RB, 7)
bm = bmesh.new()
loft(bm, rings, True, True)
bisect_grid(bm, E1, TL_[0] + 0.3, TR_[0], 0.11)
bisect_grid(bm, E2, BR_[1] - 0.2, TL_[1], 0.085)
for v in bm.verts:
    q = v.co - A
    if q.dot(NF) > -0.5:
        v.co += NF * lipbulge(q.dot(E1), q.dot(E2))


def c_cab(co, n):
    q = co - A
    s, t = q.dot(E1), q.dot(E2)
    w = (t - tsm(s)) / max(0.2, tt(s) - tsm(s))
    if t > tt(s) - 0.15:
        return mix((255, 160, 224), (255, 178, 238), smoothstep(tt(s) - 0.15, tt(s), t)), G_LIP
    if w < 0:
        return (248, 122, 190), G_LOW
    k = smoothstep(20, 300, px(co)[0])
    return mix(mix((252, 98, 178), (252, 122, 194), k), mix((255, 118, 196), (255, 158, 222), k), smoothstep(-0.1, 1.0, w)), G_FACE


CAB = mesh_obj("VRC3_Cabinet", bm, M_EN, c_cab)

# ---- panel seam (thin dark line + light edge)
G_SEAM, G_SEAML = grp((224, 92, 172)), grp((255, 190, 238))
pq = ccw(rounded([st(44, 72), st(48, 231), st(397, 277), st(394, 168)], 0.14, 8))


def ribbon(name, o, i, h, c, g):
    bm = bmesh.new()
    po, pi_ = inset(pq, o), inset(pq, i)
    po2, pi2 = [], []
    for k in range(len(po)):
        a, b = Vector(po[k]), Vector(po[(k + 1) % len(po)])
        a2, b2 = Vector(pi_[k]), Vector(pi_[(k + 1) % len(po)])
        m = max(1, int((b - a).length / 0.1))
        for j in range(m):
            po2.append(a.lerp(b, j / m))
            pi2.append(a2.lerp(b2, j / m))
    loft(bm, [[P3(p[0], p[1], h + lipbulge(p[0], p[1])) for p in r] for r in (po2, pi2)], False, False)
    face_out(bm)
    return mesh_obj(name, bm, M_EN, lambda co, n: (c, g), recalc=False)


ribbon("VRC3_Seam", 0.0, 0.024, 0.014, (225, 85, 165), G_SEAM)
ribbon("VRC3_SeamLight", 0.024, 0.038, 0.014, (255, 190, 236), G_SEAML)

# ---- straps / corner guards wrapped over the top edge
G_STR = grp((252, 196, 243))


def strap(name, xl, xr, yref, yt_end):
    s0, s1 = st(xl, yref)[0], st(xr, yref)[0]
    sm = 0.5 * (s0 + s1)
    tend = st(0.5 * (xl + xr), yt_end)[1]
    path = []
    t1 = tt(sm) - RB
    for j in range(9):
        path.append((tend + (t1 - tend) * j / 8, 0.0, 0.0, 1.0))
    for j in range(1, 8):
        a = 0.5 * math.pi * j / 7
        path.append((t1 + RB * math.sin(a), -RB + RB * math.cos(a), math.sin(a), math.cos(a)))
    path.append((tt(sm), -RB - 0.25, 1.0, 0.0))
    bm = bmesh.new()
    NA = 14
    grid = []
    for i, (t, h, nt_, nh) in enumerate(path):
        e = min(1.0, max(0.0, (t - tend) / 0.12)) if h == 0.0 else 1.0
        w = 0.75 + 0.25 * math.sqrt(max(0.0, 1 - (1 - e) ** 2))
        row = []
        for j in range(NA + 1):
            x = -1 + 2 * j / NA
            s = sm + 0.5 * (s1 - s0) * x * w
            off = 0.065 * max(0.0, 1 - abs(x) ** 4) ** 0.5 - 0.012
            if i == 0:
                off = -0.012
            row.append(bm.verts.new(P3(s, t + (tt(s) - tt(sm)), h) + E2 * nt_ * off + NF * nh * off))
        grid.append(row)
    for a, b in zip(grid[:-1], grid[1:]):
        for j in range(NA):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    for f in bm.faces:
        f.normal_update()
    if sum(f.normal.dot(NF) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    hi = tend + 0.35 * (tt(sm) - tend) + 0.15
    mesh_obj(name, bm, M_EN, lambda co, n: (mix((252, 168, 226), (253, 212, 250), smoothstep(tend, hi, (co - A).dot(E2))), G_STR), recalc=False)


strap("VRC3_StrapR", 390, 423, 175, 196)
strap("VRC3_StrapL", 4, 37, 120, 168)


def sphere(bm, c, r):
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r, matrix=Matrix.Translation(c))


G_KNOB = grp((250, 172, 230))
bm = bmesh.new()
for x, y, r in ((22, 115, 8), (20, 137, 13), (36, 135, 8)):
    sphere(bm, cast(x, y, 0.06), r / ppu(x, y))
mesh_obj("VRC3_KnobL", bm, M_EN, lambda co, n: ((252, 170, 228), G_KNOB))

# ---- latch: raised stadium ring, recessed floor, two domes
G_LAT, G_LATF = grp((253, 165, 226)), grp((243, 128, 198))
xa, xb, ya, yb = 396, 432, 193, 283
lo = ccw(rounded([st(xa, ya), st(xb, ya + 4), st(xb, yb), st(xa, yb - 4)], 0.17, 8))
hw = 0.055
bm = bmesh.new()
sec = []
for j in range(9):
    a = math.pi * j / 8
    sec.append([P3(s, t, 0.045 * math.sin(a) - 0.004) for s, t in inset(lo, hw * (1 - math.cos(a)) / 2)])
loft(bm, sec, False, False)
face_out(bm)
mesh_obj("VRC3_Latch", bm, M_EN, lambda co, n: ((255, 172, 232), G_LAT), recalc=False)
bm = bmesh.new()
fl = inset(lo, hw * 0.8)
c0 = sum((Vector(p) for p in fl), Vector((0, 0))) / len(fl)
loft(bm, [[P3(c0.x + (s - c0.x) * k, c0.y + (t - c0.y) * k, 0.006) for s, t in fl] for k in (1.0, .66, .33)], False, True)
face_out(bm)
mesh_obj("VRC3_LatchFloor", bm, M_EN, lambda co, n: ((246, 130, 200), G_LATF), recalc=False)
bm = bmesh.new()
for x, y, r in ((411, 210, 9.5), (414, 265, 9)):
    sphere(bm, cast(x, y, 0.0), r / ppu(x, y))
mesh_obj("VRC3_LatchDomes", bm, M_EN, lambda co, n: ((250, 168, 226), G_LAT))

# ---- display frame (gold), screen, neon shirt
HF = 0.33
oq = ccw(rounded([st(86, 85, HF), st(252, 138, HF), st(247, 246, HF), st(91, 214, HF)], 0.30, 9))
iq = ccw(rounded([st(101, 99, HF), st(237, 142, HF), st(234, 231, HF), st(104, 203, HF)], 0.17, 9))


def lerp2(k):
    return [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(oq, iq)]


bm = bmesh.new()
rr = [[P3(s, t, -0.03) for s, t in oq]]
for j in range(6):
    a = 0.5 * math.pi * j / 5
    rr.append([P3(s, t, HF - 0.07 + 0.07 * math.sin(a)) for s, t in lerp2(0.20 * (1 - math.cos(a)))])
for j in range(1, 6):
    a = 0.5 * math.pi * j / 5
    rr.append([P3(s, t, HF - 0.06 + 0.06 * math.cos(a)) for s, t in lerp2(0.84 + 0.16 * math.sin(a))])
rr.append([P3(s, t, 0.12) for s, t in iq])
loft(bm, rr, False, False)
mesh_obj("VRC3_DisplayFrame", bm, M_GOLD, baked=False)
HS = 0.17
shirt = [(152, 127)]
for u in (.14, .28, .43, .57, .72, .86):
    shirt.append(((1 - u) ** 2 * 152 + 2 * u * (1 - u) * 170 + u * u * 188, (1 - u) ** 2 * 127 + 2 * u * (1 - u) * 158 + u * u * 137))
shirt += [(188, 137), (217, 163), (210, 177), (197, 168), (198, 204), (148, 195), (146, 153), (129, 159), (120, 140)]
HN = HS + 0.025
shP = [cast(x, y, HN) for x, y in shirt]
bm = bmesh.new()
gl = inset(iq, -0.02)
bm.faces.new([bm.verts.new(P3(s, t, HS)) for s, t in gl])
gs, gt = [p[0] for p in gl], [p[1] for p in gl]
bisect_grid(bm, E1, min(gs), max(gs), 0.045)
bisect_grid(bm, E2, min(gt), max(gt), 0.045)
face_out(bm)


def c_gl(co, n):
    d = 9.0
    for i in range(len(shP)):
        a, b = shP[i - 1], shP[i]
        u = min(1, max(0, (co - a).dot(b - a) / (b - a).length_squared))
        d = min(d, (co - (a + (b - a) * u)).length)
    e = smoothstep(min(gt), max(gt), (co - A).dot(E2))
    return mix(mix((66, 104, 146), (48, 84, 128), e), (40, 165, 225), 0.62 * math.exp(-d / 0.06)), 0


SCR = mesh_obj("VRC3_Screen", bm, M_GLASS, c_gl, recalc=False, baked=False)
cu = bpy.data.curves.new("n", 'CURVE')
cu.dimensions = '3D'
cu.bevel_depth = 1.8 / ppu(170, 165, HN)
cu.bevel_resolution = 2
sp = cu.splines.new('POLY')
sp.points.add(len(shP) - 1)
sp.use_cyclic_u = True
for i, p in enumerate(shP):
    sp.points[i].co = list(p) + [1]
co_ = bpy.data.objects.new("n", cu)
sc.collection.objects.link(co_)
bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(co_.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(co_)
me.name = "VRC3_ShirtNeon"
me.materials.clear()
me.materials.append(M_NEON)
for p in me.polygons:
    p.use_smooth = True
NEON = bpy.data.objects.new("VRC3_ShirtNeon", me)
sc.collection.objects.link(NEON)
OBJS.append(NEON)


# ---- buttons: pink seat, cylinder wall, softly domed cap
def lathe(bm, cs, ct, prof, seg):
    R = []
    for r, h in prof:
        if r > 1e-6:
            R.append([bm.verts.new(P3(cs + r * math.cos(2 * math.pi * i / seg), ct + r * math.sin(2 * math.pi * i / seg), h)) for i in range(seg)])
        else:
            R.append([bm.verts.new(P3(cs, ct, h))])
    for a, b in zip(R[:-1], R[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i]))


G_SEAT = grp((250, 138, 205))
for nm, cx, cy, rpx, HB, wall, cap, g in (("Yellow", 298, 190, 22.5, 0.27, (252, 140, 8), (254, 212, 18), grp((253, 214, 20))),
                                          ("Blue", 362, 204, 19.5, 0.25, (14, 100, 220), (30, 150, 240), grp((28, 168, 248)))):
    cs, ct = st(cx, cy, HB)
    r = rpx / ppu(cx, cy, HB)
    prof = [(r, -0.01)] + [(r, HB * k) for k in (.25, .45, .6)]
    for j in range(6):
        a = 0.5 * math.pi * j / 5
        prof.append((r * (0.80 + 0.20 * math.cos(a)), HB * (0.68 + 0.2 * math.sin(a))))
    for k in (.6, .4, .2, 0):
        prof.append((r * k, HB * (0.88 + 0.12 * (1 - (k / .8) ** 2))))
    bm = bmesh.new()
    lathe(bm, cs, ct, prof, 36)
    mesh_obj("VRC3_Button" + nm, bm, M_EN, (lambda co, n, w=wall, c=cap, g=g, hb=HB: (mix(w, c, smoothstep(.62, .86, (co - A).dot(NF) / hb)), g)))
    bm = bmesh.new()
    lathe(bm, cs, ct, [(1.17 * r, -0.01), (1.165 * r, .02), (1.14 * r, .04), (1.10 * r, .048), (1.05 * r, .04), (1.0 * r, 0.01)], 36)
    mesh_obj("VRC3_Seat" + nm, bm, M_EN, lambda co, n: ((250, 135, 202), G_SEAT))

# ---- foam drape (px x, y, r, height over the face plane)
G_FOAM = grp((239, 215, 247))
FO = [(253, 93, 35, -.12), (331, 118, 28, -.10), (374, 141, 20, -.06), (230, 110, 16, .18), (217, 100, 13, .06), (207, 97, 13, .05), (198, 93, 11, .03),
      (247, 111, 17, .24), (246, 127, 13, .36), (240, 133, 8, .38), (222, 117, 11, .20), (236, 121, 13, .30), (258, 122, 11, .28), (270, 106, 19, .12), (268, 117, 13, .18), (295, 109, 18, .04), (304, 121, 12, .12),
      (318, 125, 13, .12), (289, 129, 9, .12), (295, 137, 7, .10), (302, 131, 7, .10), (332, 138, 9, .08), (345, 135, 13, .08), (355, 143, 14, .10),
      (367, 155, 11, .10), (367, 165, 7, .08), (353, 152, 6, .08), (381, 151, 13, .08), (390, 158, 8, .06), (282, 98, 15, 0), (310, 108, 14, -.02), (354, 127, 13, -.02)]
bm = bmesh.new()
for x, y, r, h in FO:
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r / ppu(x, y, h), matrix=Matrix.Translation(cast(x, y, h)))
me = bpy.data.meshes.new("f")
bm.to_mesh(me)
bm.free()
fo = bpy.data.objects.new("f", me)
sc.collection.objects.link(fo)
m = fo.modifiers.new("r", 'REMESH')
m.mode = 'VOXEL'
m.voxel_size = 0.013
m = fo.modifiers.new("s", 'SMOOTH')
m.iterations = 1
m.factor = 0.5
m = fo.modifiers.new("d", 'DECIMATE')
m.ratio = 1.0
bpy.context.view_layer.update()
n = len(fo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
m.ratio = min(1.0, 9600 / (2.0 * n))
bpy.context.view_layer.update()
bm = bmesh.new()
bm.from_mesh(fo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
bpy.data.objects.remove(fo)
mesh_obj("VRC3_Foam", bm, M_SOFT, lambda co, n: ((250, 238, 253), G_FOAM))

# ---- towels
AQ, PK, WP, LV, CY = (110, 203, 228), (245, 130, 182), (250, 215, 236), (190, 140, 236), (150, 225, 248)
G_AQ, G_PK, G_WP, G_LV, G_CY = grp((102, 184, 224)), grp((248, 140, 202)), grp((228, 192, 226)), grp((172, 130, 240)), grp((150, 214, 246))


def towel(name, pl, pr, hl, hr, hpx, depth, bands, seed, seams):
    """pl / pr = px of the bottom-left / bottom-right end of the long front face (cast at heights hl / hr)"""
    a, b = cast(*pl, hl), cast(*pr, hr)
    X = (b - a).normalized()
    LEN = (b - a).length
    Y = -(NF - X * NF.dot(X)).normalized()
    Z = X.cross(Y)
    Z = Z if Z.z > 0 else -Z
    ht = hpx / ppu(*pl, hl)
    bm = bmesh.new()
    cols = []

    def colour(u):
        for lim, c, g in bands:
            if u <= lim:
                return c, g
        return bands[-1][1:]

    def strip(hh, zc, th, d0, d1, x0, x1, nr, na, nback):
        path = []
        for j in range(7 if nr > 10 else 0):               # back fold: rounded, closes the outer layer into a roll
            t = math.pi * j / 7
            path.append((d1 + hh * math.sin(t), zc - hh * math.cos(t), math.sin(t), -math.cos(t)))
        for j in range(nback):
            path.append((d1 + (d0 + hh - d1) * j / nback, zc + hh, 0, 1))
        for j in range(na + 1):
            t = math.pi * j / na
            path.append((d0 + hh - hh * math.sin(t), zc + hh * math.cos(t), -math.sin(t), math.cos(t)))
        for j in range(1, nback + 1):
            path.append((d0 + hh + (d1 - d0 - hh) * j / nback, zc - hh, 0, -1))
        us = [0.0, 0.25, 0.55]
        ex = 0.9 * th / (x1 - x0)
        ul = [u * ex for u in us] + [ex + (1 - 2 * ex) * i / nr for i in range(nr + 1)] + [1 - u * ex for u in us[::-1]]
        if nr > 10:
            ul = sorted([u for u in ul if all(abs(u - c) > 0.03 for c in seams)] + [c + k for c in seams for k in (-.026, -.011, 0, .011, .026)])
        R = []
        for u in ul:
            xx = x0 + (x1 - x0) * u
            e = min(1.0, min(u, 1 - u) / ex)
            f = math.sqrt(max(0.03, 1 - (1 - e) ** 2))
            crease = sum(math.exp(-((xx / LEN - c) / 0.014) ** 2) for c in seams)
            sag = -0.02 * math.sin(math.pi * xx / LEN)
            ro, ri = [], []
            for (d, z, nd, nz) in path:
                p = Vector((xx, d, z)) * 5.0 + Vector((seed * 3.1, 0, 0))
                o = th * 0.5 * f + (0.028 * noise.noise(p) + 0.030 * noise.noise(p * 2.4) - 0.032 * crease) * f
                ro.append((xx, d + nd * o, z + nz * o + sag))
                ri.append((xx, d - nd * th * 0.5 * f, z - nz * th * 0.5 * f + sag))
            row = []
            for x, d, z in ro + ri[::-1]:
                row.append(bm.verts.new(a + X * x + Y * d + Z * z))
                cols.append(colour(x / LEN))
            R.append(row)
        n = len(R[0])
        for r0, r1 in zip(R[:-1], R[1:]):
            for i in range(n):
                bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
        bm.faces.new(R[0][::-1])
        bm.faces.new(R[-1])

    th = ht * 0.26
    strip(ht * 0.5 - th * 0.5, ht * 0.5, th, 0.0, depth - ht * 0.37, 0.0, LEN, 18, 8, 2)
    strip(ht * 0.12, ht * 0.5 + 0.004, ht * 0.21, th * 1.15, depth - ht * 0.3, 0.03, LEN - 0.03, 4, 6, 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_obj(name, bm, M_SOFT, cols=cols, recalc=False)
    return a, X, Y, Z, ht, LEN


PINKB = [(0.16, PK, G_PK), (0.60, WP, G_WP), (1.0, PK, G_PK)]
PINKT = [(0.10, PK, G_PK), (0.52, WP, G_WP), (1.0, PK, G_PK)]
LAVB = [(0.50, LV, G_LV), (0.60, WP, G_WP), (0.68, CY, G_CY), (1.0, LV, G_LV)]
AQB = [(1.0, AQ, G_AQ)]
T = {}
T["L1"] = towel("VRC3_Towel_L1", (110, 64), (219, 90), -.30, -.30, 37, 0.95, AQB, 1, (.30, .62, .88))
T["L2"] = towel("VRC3_Towel_L2", (113, 28), (226, 53), -.32, -.32, 25, 0.95, PINKB, 2, (.38, .72))
T["L3"] = towel("VRC3_Towel_L3", (113, 4), (228, 29), -.30, -.30, 25, 0.95, PINKT, 3, (.42, .78))
T["R0"] = towel("VRC3_Towel_R0", (247, 74), (316, 99), -.45, -.62, 26, 0.9, AQB, 4, (.5,))
T["R1"] = towel("VRC3_Towel_R1", (243, 52), (325, 86), -.45, -.68, 33, 0.9, AQB, 5, (.35, .68))
T["R2"] = towel("VRC3_Towel_R2", (243, 20), (328, 52), -.45, -.68, 32, 0.9, LAVB, 6, (.48, .70))
for k, (a, X, Y, Z, ht, LEN) in T.items():
    print("CHECK towel", k, "len %.2f ht %.2f" % (LEN, ht), "end-back px", [tuple(round(v) for v in px(a + Y * d + Z * z)) for d, z in ((0.95, 0), (0.95, ht), (0, ht))], "right top", tuple(round(v) for v in px(a + X * LEN + Z * ht)))


# ================================================================ bake
def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


stats = {o.name: tris(o) for o in OBJS}
print("CHECK tris", sum(stats.values()), stats)
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.55, 0.45, 0.8, 1)
bg.inputs[1].default_value = 0.5
CEN = cast(240, 170)


def area(off, size, power, col):
    l = bpy.data.lights.new("a", 'AREA')
    l.size = size
    l.energy = power
    l.color = col
    o = bpy.data.objects.new("a", l)
    sc.collection.objects.link(o)
    o.location = CEN + Vector(off)
    o.rotation_euler = (CEN - o.location).to_track_quat('-Z', 'Y').to_euler()


area((-1.0, -5.5, 6.0), 3.0, 900, (1.0, 0.93, 0.97))
area((6.0, 0.5, 1.0), 2.5, 160, (1.0, 0.72, 0.42))
area((3.5, -3.0, -5.0), 4.0, 170, (0.45, 0.78, 1.0))
for o in bpy.data.objects:
    o.select_set(False)
for o in BAKED:
    o.data.color_attributes.new("BK", 'FLOAT_COLOR', 'POINT')
    idx = [a.name for a in o.data.color_attributes].index("BK")
    o.data.color_attributes.active_color_index = idx
    o.data.color_attributes.render_color_index = idx
    o.select_set(True)
bpy.context.view_layer.objects.active = BAKED[0]
t1 = time.time()
bpy.ops.object.bake(type='COMBINED', pass_filter={'DIRECT', 'INDIRECT', 'DIFFUSE', 'EMIT'}, target='VERTEX_COLORS')
print("CHECK bake %.0f s" % (time.time() - t1))
# per colour group calibration: median of the camera-facing baked vertices -> approved median (one gain per group)
acc = {k: [] for k in GROUPS}
raw = {}
for o in BAKED:
    bk, gi = o.data.color_attributes["BK"], o.data.attributes["grp"]
    raw[o.name] = [tuple(d.color[:3]) for d in bk.data]
    for i, v in enumerate(o.data.vertices):
        if v.normal.dot((CO - v.co).normalized()) > 0.25 and -20 < px(v.co)[0] < 470 and (o is not CAB or (v.co - A).dot(NF) > -0.4):
            acc[gi.data[i].value].append(raw[o.name][i])
gain = {}
for k, L in acc.items():
    if not L:
        continue
    lum = sorted(L, key=sum)
    L = lum[len(lum) // 4:] if len(lum) > 40 else lum      # drop the occluded quarter
    med = [max(1e-4, stt.median([c[i] for c in L])) for i in range(3)]
    tg = lin(GROUPS[k])
    gain[k] = [tg[i] / med[i] for i in range(3)]
print("CHECK gains", {k: [round(x, 2) for x in g] for k, g in gain.items()})


def shoulder(x):
    return x if x < 0.92 else 0.92 + 0.08 * (1 - math.exp(-(x - 0.92) / 0.08))


for o in BAKED:
    gi = [d.value for d in o.data.attributes["grp"].data]
    out = []
    cloth = o.name.startswith(("VRC3_Towel", "VRC3_Foam"))
    gam = 0.55 if o is CAB else 0.5 if "Strap" in o.name else 0.95 if o.name.startswith("VRC3_Towel") else 0.8
    flat = {"VRC3_Seam": (226, 96, 168), "VRC3_SeamLight": (255, 186, 234)}.get(o.name)
    for i, c in enumerate(raw[o.name]):
        g, tg = gain.get(gi[i], [1, 1, 1]), lin(GROUPS[gi[i]])
        v = [c[j] * g[j] for j in range(3)]
        lum = max(1e-3, sum(v) / max(1e-5, sum(tg)))
        nl = max(lum ** gam, 0.66 if o is CAB else 0.40)
        if lum < 0.25:                                     # covered vertices carry no usable hue
            v = [t * lum for t in tg]
        v = [x * nl / lum for x in v]
        if flat:
            v = lin(flat)
        out.append([shoulder(x) for x in v])
    if o is CAB or "Strap" in o.name:                      # light smoothing of the bake noise
        nb = [[] for _ in out]
        for e in o.data.edges:
            nb[e.vertices[0]].append(e.vertices[1])
            nb[e.vertices[1]].append(e.vertices[0])
        for _ in range(3):
            out = [[0.5 * out[i][j] + 0.5 * sum(out[k][j] for k in nb[i]) / len(nb[i]) if nb[i] else out[i][j] for j in range(3)] for i in range(len(out))]
    for n in [a.name for a in o.data.color_attributes]:
        o.data.color_attributes.remove(o.data.color_attributes[n])
    o.data.attributes.remove(o.data.attributes["grp"])
    at = o.data.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
    for i, c in enumerate(out):
        at.data[i].color = (c[0], c[1], c[2], 1)
    o.data.color_attributes.active_color_index = 0
cc = [tuple(d.color) for d in SCR.data.color_attributes["Base"].data]
SCR.data.color_attributes.remove(SCR.data.color_attributes["Base"])
SCR.data.attributes.remove(SCR.data.attributes["grp"])
at = SCR.data.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
for i, c in enumerate(cc):
    at.data[i].color = c
SCR.data.color_attributes.active_color_index = 0

# ================================================================ export
os.makedirs(os.path.dirname(FBX), exist_ok=True)
for o in bpy.data.objects:
    o.select_set(o in OBJS)
bpy.context.view_layer.objects.active = OBJS[0]
bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                         axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
                         add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
boxes = {}
for o in OBJS:
    pp = [px(v.co) for v in o.data.vertices]
    boxes[o.name] = [round(min(p[0] for p in pp)), round(min(p[1] for p in pp)), round(max(p[0] for p in pp)), round(max(p[1] for p in pp))]
json.dump(dict(tris=stats, total=sum(stats.values()), px_box=boxes), open(CAP + "/info.json", "w"), indent=1)

# ================================================================ preview: colour attribute alone (emission, Standard)
for m in (M_EN, M_SOFT, M_GLASS, M_NEON):
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    if m is M_NEON:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs[0].default_value = 0.35
        mx = nt.nodes.new("ShaderNodeMixRGB")
        mx.inputs[1].default_value = (0.75, 1, 1, 1)
        mx.inputs[2].default_value = lin((40, 200, 255)) + [1]
        nt.links.new(lw.outputs["Facing"], mx.inputs[0])
        nt.links.new(mx.outputs[0], em.inputs[0])
    else:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
cd = bpy.data.cameras.new("c")
cd.lens = FMM
cd.sensor_width = SW
cd.shift_y = -0.073125
c = bpy.data.objects.new("c", cd)
sc.collection.objects.link(c)
c.location = CO
c.rotation_euler = (math.radians(90), 0, 0)
sc.view_settings.view_transform = 'Standard'
sc.cycles.samples = 24
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = True
sc.render.image_settings.color_mode = 'RGBA'


def shot(cam, path, w, h, border=None):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.use_border = bool(border)
    sc.render.use_crop_to_border = bool(border)
    if border:
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = border
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


shot(c, CAP + "/preview.png", W, H, (0, 560 / W, 1 - 400 / H, 1))
cd2 = bpy.data.cameras.new("c2")
cd2.lens = 35
c2 = bpy.data.objects.new("c2", cd2)
sc.collection.objects.link(c2)
c2.location = CEN + NF * 5.5 + E1 * 2.2 + Vector((0, 0, 2.4))
c2.rotation_euler = (CEN - c2.location).to_track_quat('-Z', 'Y').to_euler()
shot(c2, CAP + "/view34.png", 900, 506)
print("DONE console_v3 %.0f s" % (time.time() - t00))
