# VR_S1 opening screen (video 0.00 s) - FOLDED TERRY TOWEL STACKS for the guarded scene BWK_VideoRebuild_S1
# (asset builder "towel_stacks", 2026-12-01). New asset built from scratch; replaces the study's thin flat washcloth plates
# (VRS_Folded_washcloth_*, VRS_Terry_warp_and_folded_hem*, VRS_Woven_edge_stripe*) on top of the pink laundry console.
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/towel_stacks_v1.py towel_stacks_v1
#       env TS_TAG=<name> (render file prefix), TS_RENDER=0 (skip previews), TS_EXPORT=0 (skip FBX)
#
# Works in the STUDY frame: opens the owner's study .blend READ-ONLY (never saved), builds the towels there, exports ONLY
# the new objects with the same FBX settings as study_export.py, so the FBX takes exactly the VRS_Console assembler
# transform (pos [2.2306, 0.0342, 7.8895], rot [0, 154.8085, 0], scale 0.37).
#
# Placement: the console top ("Upper enamel lip") is a tilted plane that the reference camera sees almost exactly edge-on,
# so every stack's bottom lies on the console's top line in the frame. Each stack is solved from the approved frame
# (Reference/approved_opening_screen_1536.png): left / right end u of the stack front, per-towel image thickness; the stack
# stands behind the front lip. Towels counter-roll towards level from the bottom up (soft wedge towels, bottom towel
# flush on the console top), which reproduces the approved's nearly level folds above a lip that falls to the right.
# The top-right stack (above the tunnel door) has no study surface under it: it gets its own lilac shelf (VR_TowelShelf_TR)
# and both are separate objects the lead can hide.
#
# Mesh per towel: rounded box (rounding radius = half thickness -> the visible long edge is a full fold roll, the ends are
# rolled), pillowy top, fuller front roll, 2-3 soft creases (tri-fold) pinching the roll, per-towel irregularity, wedge
# mapping. Vertex colour "Col" (FLOAT, linear, exported LINEAR so Unity's BWK/Soft _Mode 4 gets the linear albedo):
# towel colour (+ white woven band) x baked hemisphere AO (contact between layers, creases, console top) with a cool shadow
# tint. UV0: u = along the long edge, v = across (Unity metres) for the mode-4 fibre noise.
import json
import math
import os
import random
import time

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/josia/thanksgiving"
SRC = ROOT + "/Tools/Blender/work/opening_study_v2_src/BWK_Opening_v2.blend"
CAP = ROOT + "/Captures/vr_s1/towel_stacks"
WORK = ROOT + "/Tools/Blender/work"
FBX_WORK = WORK + "/towel_stacks_VR_TowelStacks_v1.fbx"
TAG = os.environ.get("TS_TAG", "dev")
DO_RENDER = os.environ.get("TS_RENDER", "1") == "1"
DO_EXPORT = os.environ.get("TS_EXPORT", "1") == "1"
U2M = 0.37                                   # study unit -> Unity metre (VRS_Console scale)

# ------------------------------------------------------------------ reference camera (study frame: at (0,0,2.7), looks +Y)
CO = Vector((0.0, 0.0, 2.7))
FMM, SW, SH = 25.0, 36.0, 20.25
SHY = -0.073125 * SW                         # lens shift in mm (vertical)


def proj(p):
    """study-frame point -> normalized pixel (u from the left, v from the top)"""
    y = p[1] - CO[1]
    return (0.5 + FMM * (p[0] - CO[0]) / (SW * y), 0.5 - (FMM * (p[2] - CO[2]) / y - SHY) / SH)


def ray(u, v):
    return Vector(((u - 0.5) * SW, FMM, (0.5 - v) * SH + SHY)).normalized()


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


# ------------------------------------------------------------------ colours (sRGB hex, measured on the approved frame)
COL = {
    "teal": "#8FD2EC", "teal2": "#86CBE8", "pink": "#F6A2D2", "pink2": "#F4B3DA", "white": "#FAF4F9",
    "lilac": "#B9A7EE", "rose": "#F09ACB",
}

# ------------------------------------------------------------------ stack designs
# u0/u1 = approved image u of the stack's front ends (left / right), tv = image thickness per towel (frame heights),
# beta = roll (deg) of each layer boundary bottom -> top, relative to the support (counter-roll towards level),
# towels: colour, band (fractions of the length from the left end) or None, creases (fractions), jitter seed.
STACKS = [
    dict(name="L", u0=0.045, u1=0.148, tv=0.029, depth_ratio=3.9, back=0.06, beta=[0.0, 5.5, 9.5, 10.5, 11.0],
         towels=[dict(col="teal2", band=None, creases=[0.30, 0.53, 0.79]),
                 dict(col="teal", band=None, creases=[0.31, 0.55, 0.80]),
                 dict(col="pink", band=(0.36, 0.71), creases=[0.34, 0.66]),
                 dict(col="pink2", band=(0.30, 0.62), creases=[0.33, 0.67])]),
    dict(name="R", u0=0.142, u1=0.213, tv=0.030, depth_ratio=3.7, back=0.30, beta=[0.0, 3.5, 6.0, 6.5, 7.0],
         towels=[dict(col="teal2", band=None, creases=[0.34, 0.66]),
                 dict(col="teal", band=None, creases=[0.32, 0.64]),
                 dict(col="lilac", band=(0.64, 0.79), creases=[0.35, 0.68]),
                 dict(col="rose", band=None, creases=[0.33, 0.66])]),
]
TR = dict(name="TR", u0=0.668, u1=0.728, v_bottom=0.088, tv=0.028, depth_ratio=3.6, slope=-0.25,
          towels=[dict(col="pink", band=None, creases=[0.33, 0.66], len=1.0, dx=0.0),
                  dict(col="teal", band=None, creases=[0.35, 0.65], len=0.78, dx=-0.10),
                  dict(col="pink", band=(0.25, 0.37), creases=[0.34, 0.67], len=1.02, dx=0.02)])

OLD_TOWEL_PARENT = "04 Folded towels"
HEAVY = ["02  Water flume and moulded rails", "06  Axle and striped wash brush",
         "07  Pink plush mascot and rib-knit bobble hat", "08  Paw medallions and cut gems",
         "09  Foam, spray and iridescent bubbles"]


# ------------------------------------------------------------------ console top frame
def console_frame():
    ob = bpy.data.objects["Upper enamel lip"]
    dg = bpy.context.evaluated_depsgraph_get()
    eo = ob.evaluated_get(dg)
    me = eo.to_mesh()
    M = ob.matrix_world
    N3 = M.to_3x3().inverted().transposed()
    nsum = Vector()
    pts = []
    for p in me.polygons:
        nw = (N3 @ p.normal).normalized()
        if nw.z > 0.9:
            nsum += nw * p.area
            for vi in p.vertices:
                pts.append(M @ me.vertices[vi].co)
    eo.to_mesh_clear()
    n = nsum.normalized()
    off = sum((n.dot(p) for p in pts), 0.0) / len(pts)
    # long axis = PCA of the top points in the plane
    c = sum(pts, Vector()) / len(pts)
    sxx = sxy = syy = 0.0
    a0 = Vector((1, 0, 0))
    a0 = (a0 - n * a0.dot(n)).normalized()
    b0 = n.cross(a0)
    for p in pts:
        d = p - c
        x, y = d.dot(a0), d.dot(b0)
        sxx += x * x
        sxy += x * y
        syy += y * y
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    e1 = (a0 * math.cos(ang) + b0 * math.sin(ang)).normalized()
    if e1.x < 0:
        e1 = -e1
    e2 = n.cross(e1)
    if e2.y < 0:
        e2 = -e2
        e1 = -e1
    o = c - n * (n.dot(c) - off)
    st = [((p - o).dot(e1), (p - o).dot(e2)) for p in pts]
    smin, smax = min(s for s, t in st), max(s for s, t in st)
    nb = 24
    front, backe = [], []
    for i in range(nb):
        s0 = smin + (smax - smin) * i / nb
        s1 = smin + (smax - smin) * (i + 1) / nb
        ts = [t for s, t in st if s0 <= s <= s1]
        if ts:
            front.append(((s0 + s1) / 2, min(ts)))
            backe.append(((s0 + s1) / 2, max(ts)))
    F = dict(o=o, e1=e1, e2=e2, n=n, off=off, smin=smin, smax=smax, front=front, back=backe)
    print("CHECK console top: n %s off %.4f (camera n.dot %.4f) e1 %s e2 %s s %.2f..%.2f" % (
        tuple(round(v, 4) for v in n), off, n.dot(CO), tuple(round(v, 4) for v in e1), tuple(round(v, 4) for v in e2), smin, smax))
    print("CHECK console front t(s):", [(round(s, 2), round(t, 3)) for s, t in front[::4]], "back:", [(round(s, 2), round(t, 3)) for s, t in backe[::4]])
    return F


def interp(tab, s):
    if s <= tab[0][0]:
        return tab[0][1]
    for i in range(1, len(tab)):
        if s <= tab[i][0]:
            a, b = tab[i - 1], tab[i]
            return a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0])
    return tab[-1][1]


def frame_point(F, s, t, h):
    return F["o"] + F["e1"] * s + F["e2"] * t + F["n"] * h


def bisect(f, lo, hi, target, it=60):
    flo = f(lo) - target
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid) - target
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------ towel mesh
TH = [math.radians(a) for a in (-45, -30, -15, 0, 15, 30, 45)]
OFFS = [0.0, 0.4226, 0.7321, 1.0]           # band offsets (x rho) -> 45 / 60 / 75 / 90 deg on the rounded edge


def samples(h, rho, n_mid, extra=(), back_coarse=False):
    lo = [-h + o * rho for o in OFFS]
    hi = [h - o * rho for o in reversed(OFFS)]
    if back_coarse:
        hi = [h - rho, h - 0.55 * rho, h]
    mid = [(-h + rho) + 2 * (h - rho) * i / (n_mid + 1) for i in range(1, n_mid + 1)]
    for e in extra:
        if -h + rho + 0.02 < e < h - rho - 0.02:
            mid.append(e)
    mid = sorted(mid)
    clean = []
    for m in mid:                                # drop samples too close to each other
        if not clean or m - clean[-1] > 0.035 * h:
            clean.append(m)
    return lo + clean + hi


def rbox(p, a, b, c, r):
    q = (max(-(a - r), min(a - r, p[0])), max(-(b - r), min(b - r, p[1])), max(-(c - r), min(c - r, p[2])))
    d = (p[0] - q[0], p[1] - q[1], p[2] - q[2])
    L = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    if L < 1e-12:
        return p
    return (q[0] + r * d[0] / L, q[1] + r * d[1] / L, q[2] + r * d[2] / L)


def towel_canonical(a, b, c, extra_x):
    """quads of a rounded box (rounding = c) as lists of canonical surface points"""
    r = c
    X = samples(a, r, 11, extra_x)
    Y = samples(b, r, 2, back_coarse=True)
    Z = [c * math.tan(t) for t in TH]
    quads = []

    def grid(U, V, f):
        for i in range(len(U) - 1):
            for j in range(len(V) - 1):
                quads.append([f(U[i], V[j]), f(U[i + 1], V[j]), f(U[i + 1], V[j + 1]), f(U[i], V[j + 1])])

    grid(X, Y, lambda x, y: (x, y, c))
    grid(X, Y, lambda x, y: (x, y, -c))
    grid(X, Z, lambda x, z: (x, -b, z))
    grid(X, Z, lambda x, z: (x, b, z))
    grid(Y, Z, lambda y, z: (-a, y, z))
    grid(Y, Z, lambda y, z: (a, y, z))
    return [[rbox(p, a, b, c, r) for p in q] for q in quads]


def deform(p, P):
    x, y, z = p
    a, b, c = P["a"], P["b"], P["c"]
    wc = 0.0
    for xc, amp in P["creases"]:
        wc += amp * math.exp(-((x - xc) / P["cw"]) ** 2)
    front = smoothstep(-0.15 * b, b, -y)
    fx = max(0.0, 1.0 - (x / a) ** 4)
    fy = max(0.0, 1.0 - (y / b) ** 4)
    zc = z / c
    if z > 0:
        z += P["pillow"] * c * fx * fy * zc
    else:
        z += 0.35 * P["pillow"] * c * fx * fy * zc
    z *= 1.0 + P["roll"] * front * (1.0 - 0.6 * min(1.0, wc))
    y += P["cr_y"] * c * wc * front
    z *= 1.0 - P["cr_z"] * min(1.0, wc) * (0.35 + 0.65 * front)
    z += P["sag"] * c * math.sin(math.pi * x / a * P["sag_f"] + P["ph1"])
    y += P["wav"] * c * math.sin(math.pi * x / a * 2.3 + P["ph2"]) * front
    z *= 1.0 + P["thk"] * math.sin(math.pi * x / a * 0.7 + P["ph3"])
    ang = P["twist"] * (x / a)
    cy, sy = math.cos(ang), math.sin(ang)
    y, z = y * cy - z * sy, y * sy + z * cy
    return (x, y, z), wc, front


def build_towel(name, spec, P, place, mat):
    """place(x, y, z_canon, s_canon_frac) -> study-frame Vector. Returns (object, per-vertex data)."""
    a, b, c = P["a"], P["b"], P["c"]
    extra = []
    if spec.get("band"):
        for f in spec["band"]:
            xb = -a + 2 * a * f
            extra += [xb - 0.018 * a, xb + 0.018 * a]
    quads = towel_canonical(a, b, c, extra)
    bm = bmesh.new()
    vmap = {}
    vdata = []
    for q in quads:
        vs = []
        for p in q:
            k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
            if k not in vmap:
                d, wc, front = deform(p, P)
                wpos = place(d[0], d[1], d[2])
                bv = bm.verts.new(wpos)
                vmap[k] = bv
                vdata.append(dict(xc=p[0], yc=p[1], zc=p[2], wc=wc, front=front))
                bv.index = len(vdata) - 1
            vs.append(vmap[k])
        if len(set(vs)) == 4:
            try:
                bm.faces.new(vs)
            except ValueError:
                pass
    bm.verts.index_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, vdata


def localize(ob, R):
    """move the object origin to its centroid with rotation R (columns e1, e2, n); vertices stay where they are"""
    me = ob.data
    cen = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    Rt = R.transposed()
    for v in me.vertices:
        v.co = Rt @ (v.co - cen)
    M = R.to_4x4()
    M.translation = cen
    ob.matrix_world = M
    me.update()


# ------------------------------------------------------------------ AO + colours + UVs
def hemi_dirs(K):
    ga = math.pi * (3.0 - math.sqrt(5.0))
    out = []
    for k in range(K):
        u = (k + 0.5) / K
        rr = math.sqrt(u)
        a = k * ga
        out.append(Vector((rr * math.cos(a), rr * math.sin(a), math.sqrt(max(0.0, 1.0 - u)))))
    return out


def bake_colours(objs, datas, specs, planes, Tlen, rng):
    """objs: towel objects of ONE stack (+ optional extra occluders at the end of objs with spec None)"""
    verts, polys = [], []
    for ob in objs:
        M = ob.matrix_world
        base = len(verts)
        verts += [M @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    H = hemi_dirs(36)
    DMAX = 1.6 * Tlen
    for ob, vd, spec in zip(objs, datas, specs):
        if spec is None:
            continue
        me = ob.data
        M = ob.matrix_world
        N3 = M.to_3x3()
        a = spec["_a"]
        base_c = lin(COL[spec["col"]])
        white = lin(COL["white"])
        jit = [1.0 + rng.uniform(-0.025, 0.025) for _ in range(3)]
        cols = []
        for i, v in enumerate(me.vertices):
            p = M @ v.co
            nrm = (N3 @ v.normal).normalized()
            rot = nrm.to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation(rng.random() * 6.283, 3, 'Z')
            o = p + nrm * 0.004
            occ = 0.0
            for h in H:
                d = rot @ h
                t = None
                hit = bvh.ray_cast(o, d, DMAX)
                if hit[0] is not None:
                    t = hit[3]
                for (pn, poff) in planes:
                    dn = d.dot(pn)
                    if dn < -1e-4:
                        tg = (poff - o.dot(pn)) / dn
                        if 0 < tg < DMAX and (t is None or tg < t):
                            t = tg
                if t is not None:
                    occ += 1.0 - 0.55 * (t / DMAX)
            ao = min(1.0, max(0.0, (1.0 - occ / len(H)) / 0.80))
            d = vd[i]
            f = (d["xc"] + a) / (2 * a)
            colr = list(base_c)
            if spec.get("band"):
                f0, f1 = spec["band"]
                e = 0.012
                w = smoothstep(f0 - e, f0 + e, f) * (1.0 - smoothstep(f1 - e, f1 + e, f))
                colr = [colr[k] * (1 - w) + white[k] * w for k in range(3)]
            colr = [colr[k] * jit[k] for k in range(3)]
            sh = 0.38 + 0.62 * ao ** 1.15
            crease = 1.0 - 0.20 * min(1.0, d["wc"]) * (0.4 + 0.6 * d["front"])
            cool = (1.0 - 0.05 * (1 - ao), 1.0 - 0.01 * (1 - ao), 1.0 + 0.10 * (1 - ao))
            cols.append([min(1.0, colr[k] * sh * crease * cool[k]) for k in range(3)])
        attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
        data = []
        for lp in me.loops:
            cc = cols[lp.vertex_index]
            data.extend((cc[0], cc[1], cc[2], 1.0))
        attr.data.foreach_set("color", data)
        me.color_attributes.active_color = attr
        try:
            me.color_attributes.render_color_index = me.color_attributes.active_color_index
        except Exception:
            pass
        # UV0: u along the long edge, v across (Unity metres)
        uv = me.uv_layers.new(name="UVMap")
        ud = []
        for lp in me.loops:
            dd = vd[lp.vertex_index]
            ud.extend((U2M * (dd["xc"] + a) * spec["_scale"], U2M * (dd["zc"] - dd["yc"]) * spec["_scale"]))
        uv.data.foreach_set("uv", ud)
        me.update()


# ------------------------------------------------------------------ stacks
def towel_params(L, D, T, rng, creases):
    a, b, c = L / 2, D / 2, T / 2
    return dict(a=a, b=b, c=c, cw=0.055 * L, creases=[(-a + 2 * a * f + rng.uniform(-0.02, 0.02) * L, rng.uniform(0.8, 1.0)) for f in creases],
                pillow=rng.uniform(0.10, 0.16), roll=rng.uniform(0.05, 0.09), cr_y=rng.uniform(0.40, 0.55), cr_z=rng.uniform(0.10, 0.15),
                sag=rng.uniform(0.02, 0.05), sag_f=rng.uniform(0.8, 1.6), ph1=rng.uniform(0, 6.28), wav=rng.uniform(0.04, 0.08),
                ph2=rng.uniform(0, 6.28), thk=rng.uniform(0.03, 0.06), ph3=rng.uniform(0, 6.28), twist=math.radians(rng.uniform(-2.0, 2.0)))


def build_console_stack(S, F, mat, rng):
    e1, e2, n = F["e1"], F["e2"], F["n"]
    # stack front at t_front + back offset; ends solved from the approved u at mid stack height
    sv = [s for s, t in F["front"]]
    s_lo, s_hi = sv[0], sv[-1]
    t_front = lambda s: interp(F["front"], s)
    # first guess of T from the image thickness at the stack middle
    s_mid = bisect(lambda s: proj(frame_point(F, s, t_front(s) + S["back"], 0.0))[0], s_lo, s_hi, 0.5 * (S["u0"] + S["u1"]))
    P0 = frame_point(F, s_mid, t_front(s_mid) + S["back"], 0.0)
    dv = abs(proj(P0 + n * 1.0)[1] - proj(P0)[1])
    T = S["tv"] / dv
    hmid = 1.6 * T
    s_l = bisect(lambda s: proj(frame_point(F, s, t_front(s) + S["back"], hmid))[0], s_lo, s_hi, S["u0"])
    s_r = bisect(lambda s: proj(frame_point(F, s, t_front(s) + S["back"], hmid))[0], s_lo, s_hi, S["u1"])
    if S.get("min_s") is not None and s_l < S["min_s"]:       # never interpenetrate the neighbour stack in 3D
        print("CHECK stack %s: left end moved from s %.3f to %.3f (neighbour)" % (S["name"], s_l, S["min_s"]))
        s_l = S["min_s"]
    L = s_r - s_l
    s_c = 0.5 * (s_l + s_r)
    D = S["depth_ratio"] * T
    t_c = t_front(s_c) + S["back"] + 0.5 * D
    t_back = interp(F["back"], s_c)
    if t_c + 0.5 * D > t_back - 0.03:
        print("CHECK stack %s: depth clipped by the console back (t_c %.3f D %.3f back %.3f)" % (S["name"], t_c, D, t_back))
        D = min(D, 2 * (t_back - 0.03 - t_c))
    O = frame_point(F, s_c, t_c, 0.0)
    R = Matrix((e1, e2, n)).transposed()
    betas = [math.tan(math.radians(bd)) for bd in S["beta"]]
    ov = 0.06
    Hs = [k * T * (1 - ov) for k in range(len(S["towels"]) + 1)]
    objs, datas, specs = [], [], []
    for k, tw in enumerate(S["towels"]):
        Lk = L * rng.uniform(0.95, 1.02)
        Dk = D * rng.uniform(0.94, 1.03)
        P = towel_params(Lk, Dk, T, rng, tw["creases"])
        psi = math.radians(rng.uniform(-2.5, 2.5))
        dx = rng.uniform(-0.03, 0.03) * L
        dy = rng.uniform(-0.04, 0.03) * D + (0.5 * (D - Dk))
        cps, sps = math.cos(psi), math.sin(psi)
        c = P["c"]

        def place(x, y, z, k=k, cps=cps, sps=sps, dx=dx, dy=dy, c=c):
            xs = x * cps - y * sps + dx
            ys = x * sps + y * cps + dy
            h0 = Hs[k] + betas[k] * xs
            h1 = Hs[k + 1] + T * ov + betas[k + 1] * xs
            if k == 0:
                h0 = max(h0, 0.0)
            zz = h0 + (z + c) / (2 * c) * (h1 - h0)
            return O + e1 * xs + e2 * ys + n * zz

        nm = "VR_Towel_%s_%d" % (S["name"], k + 1)
        ob, vd = build_towel(nm, tw, P, place, mat)
        spec = dict(tw, _a=P["a"], _scale=1.0)
        objs.append(ob)
        datas.append(vd)
        specs.append(spec)
    # bottom towel flush on the console top: any vertex below the plane (wedge rounding) is lifted onto it
    for ob in objs[:1]:
        for v in ob.data.vertices:
            h = (v.co - O).dot(n)
            if h < -0.002:
                v.co += n * (-h - 0.002)
    S["_s_r"] = s_r
    info = dict(name=S["name"], L=round(L, 4), D=round(D, 4), T=round(T, 4), s_c=round(s_c, 4), t_c=round(t_c, 4),
                O=[round(v, 4) for v in O], u_check=[round(proj(frame_point(F, s_l, t_front(s_l) + S["back"], hmid))[0], 4),
                                                    round(proj(frame_point(F, s_r, t_front(s_r) + S["back"], hmid))[0], 4)],
                bottom_v_mid=round(proj(frame_point(F, s_c, t_front(s_c) + S["back"], 0.0))[1], 4))
    print("CHECK stack %s: L %.3f D %.3f T %.3f (Unity %.3f x %.3f x %.3f m) centre s %.3f t %.3f, bottom v at mid %.4f" % (
        S["name"], L, D, T, L * U2M, D * U2M, T * U2M, s_c, t_c, info["bottom_v_mid"]))
    planes = [(n, n.dot(O))]
    return objs, datas, specs, planes, T, R, info


def build_tr_stack(S, mat, shelf_mat, rng):
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene
    # depth: the portal fascia just right of the stack (the approved stack stands on the door housing top)
    depth = None
    for (u, v) in [(0.745, 0.075), (0.75, 0.08), (0.74, 0.085), (0.76, 0.07)]:
        ok, loc, nrm, idx, ob, mat_ = sc.ray_cast(dg, CO, ray(u, v), distance=200.0)
        if ok and "Portal" in ob.name:
            depth = loc.y
            print("CHECK TR depth from %s at (%.3f, %.3f): %s" % (ob.name, u, v, tuple(round(x, 3) for x in loc)))
            break
    if depth is None:
        depth = 18.0
    def at(u, v):
        d = ray(u, v)
        return CO + d * ((depth - CO.y) / d.y)
    Pb = at(0.5 * (S["u0"] + S["u1"]), S["v_bottom"])
    n = Vector((0, 0, 1))
    # yaw so that the long edge rises to the right like the approved (image slope ~ -0.25)
    best = None
    for yd in range(-60, 61):
        yaw = math.radians(yd)
        w = Vector((Pb.x, Pb.y, 0)).normalized()
        e1 = Vector((w.y, -w.x, 0))
        e1 = Matrix.Rotation(yaw, 3, 'Z') @ e1
        p0, p1 = proj(Pb - e1 * 0.5), proj(Pb + e1 * 0.5)
        sl = (p1[1] - p0[1]) / (p1[0] - p0[0])
        if best is None or abs(sl - S["slope"]) < best[0]:
            best = (abs(sl - S["slope"]), yd, e1.copy(), sl)
    _, yd, e1, sl = best
    e2 = n.cross(e1)
    print("CHECK TR yaw %d deg, image slope %.3f" % (yd, sl))
    dv = abs(proj(Pb + n)[1] - proj(Pb)[1])
    T = S["tv"] / dv
    hmid = 1.5 * T
    f = lambda s: proj(Pb + e1 * s + n * hmid)[0]
    s_l = bisect(f, -6, 6, S["u0"])
    s_r = bisect(f, -6, 6, S["u1"])
    L = s_r - s_l
    s_c = 0.5 * (s_l + s_r)
    D = S["depth_ratio"] * T
    O = Pb + e1 * s_c + e2 * (0.5 * D)
    R = Matrix((e1, e2, n)).transposed()
    objs, datas, specs = [], [], []
    hb = 0.0
    for k, tw in enumerate(S["towels"]):
        Lk = L * tw["len"]
        Tk = T * (0.75 if tw["col"] == "teal" else 1.0)
        P = towel_params(Lk, D * rng.uniform(0.92, 1.0), Tk, rng, tw["creases"])
        psi = math.radians(rng.uniform(-3, 3))
        dx = tw["dx"] * L
        cps, sps = math.cos(psi), math.sin(psi)
        c = P["c"]
        h0k = hb

        def place(x, y, z, cps=cps, sps=sps, dx=dx, c=c, h0k=h0k, Tk=Tk):
            xs = x * cps - y * sps + dx
            ys = x * sps + y * cps
            zz = h0k + (z + c) / (2 * c) * Tk
            return O + e1 * xs + e2 * ys + n * zz

        hb += Tk * 0.94
        nm = "VR_Towel_TR_%d" % (k + 1)
        ob, vd = build_towel(nm, tw, P, place, mat)
        objs.append(ob)
        datas.append(vd)
        specs.append(dict(tw, _a=P["a"], _scale=1.0))
    # lilac shelf under the stack (the approved shows the door housing's lilac top here), reaching into the portal fascia
    Ls, Ds, Ts = L * 2.3, D * 1.45, T * 1.1
    Ps = dict(a=Ls / 2, b=Ds / 2, c=Ts / 2, cw=1.0, creases=[], pillow=0.0, roll=0.0, cr_y=0.0, cr_z=0.0, sag=0.0, sag_f=1.0, ph1=0.0,
              wav=0.0, ph2=0.0, thk=0.0, ph3=0.0, twist=0.0)
    Os = O + e1 * (0.18 * L) + e2 * (0.10 * D) - n * (0.5 * Ts)

    def place_s(x, y, z):
        return Os + e1 * x + e2 * y + n * z

    sh, svd = build_towel("VR_TowelShelf_TR", dict(col="lilac", band=None), Ps, place_s, shelf_mat)
    for v in sh.data.vertices:             # flatter rounding: squash the round edge a little
        pass
    print("CHECK stack TR: L %.3f D %.3f T %.3f (Unity %.3f x %.3f x %.3f m) depth y %.2f" % (L, D, T, L * U2M, D * U2M, T * U2M, depth))
    info = dict(name="TR", L=round(L, 4), D=round(D, 4), T=round(T, 4), O=[round(v, 4) for v in O], yaw=yd, depth=round(depth, 3))
    return objs, datas, specs, sh, svd, Ps, T, R, info


def shelf_colour(sh, vd, Ps):
    me = sh.data
    base = lin("#CDB6EE")
    attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    data = []
    for lp in me.loops:
        d = vd[lp.vertex_index]
        top = smoothstep(-0.2, 1.0, d["zc"] / Ps["c"])
        k = 0.78 + 0.22 * top
        data.extend((base[0] * k, base[1] * k, base[2] * k, 1.0))
    attr.data.foreach_set("color", data)
    me.color_attributes.active_color = attr
    uv = me.uv_layers.new(name="UVMap")
    ud = []
    for lp in me.loops:
        d = vd[lp.vertex_index]
        ud.extend((U2M * d["xc"], U2M * (d["zc"] - d["yc"])))
    uv.data.foreach_set("uv", ud)
    me.update()


# ------------------------------------------------------------------ preview materials (EEVEE approximation of BWK/Soft mode 4)
def preview_terry(m):
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 60.0
    nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.9
    mr.inputs["To Max"].default_value = 1.05
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(at.outputs["Color"], mul.inputs[6])
    nt.links.new(mr.outputs["Result"], mul.inputs[7])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mul.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.82
    for k, v in (("Sheen Weight", 0.6), ("Sheen Roughness", 0.45)):
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    nt.links.new(bs.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=SRC)                 # READ-ONLY: this file is never saved
    rng = random.Random(20261201)
    F = console_frame()
    mat = bpy.data.materials.new("VRM_TowelTerry")
    shelf_mat = bpy.data.materials.new("VRM_TowelShelf")
    stacks_info = []
    all_objs = []
    tri = {}
    for i, S in enumerate(STACKS):
        if i > 0:
            S["min_s"] = STACKS[i - 1]["_s_r"] + 0.12
        objs, datas, specs, planes, T, R, info = build_console_stack(S, F, mat, rng)
        bake_colours(objs, datas, specs, planes, T, rng)
        for ob in objs:
            localize(ob, R)
        all_objs += objs
        stacks_info.append(info)
    objs, datas, specs, sh, svd, Ps, T, R, info = build_tr_stack(TR, mat, shelf_mat, rng)
    bake_colours(objs + [sh], datas + [svd], specs + [None], [], T, rng)
    shelf_colour(sh, svd, Ps)
    for ob in objs + [sh]:
        localize(ob, R)
    all_objs += objs + [sh]
    stacks_info.append(info)
    for ob in all_objs:
        tri[ob.name] = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("CHECK tris per object:", tri, "total", sum(tri.values()))
    bpy.context.view_layer.update()

    # ---- FBX (only the new objects)
    if DO_EXPORT:
        bpy.ops.object.select_all(action='DESELECT')
        for o in all_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = all_objs[0]
        kw = dict(filepath=FBX_WORK, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                  apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False,
                  use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False,
                  path_mode='AUTO', embed_textures=False, colors_type='LINEAR')
        try:
            bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
        except TypeError:
            bpy.ops.export_scene.fbx(**kw)
        print("EXPORTED", FBX_WORK, "objects", len(all_objs), "tris", sum(tri.values()))

    # ---- previews (EEVEE, study lights; old towels hidden)
    if DO_RENDER:
        preview_terry(mat)
        preview_terry(shelf_mat)
        old = bpy.data.objects.get(OLD_TOWEL_PARENT)
        nh = 0
        if old:
            for o in old.children_recursive:
                o.hide_render = True
                nh += 1
        vl = bpy.context.view_layer
        for lc in vl.layer_collection.children:
            if lc.name in HEAVY:
                lc.exclude = True
        sc = bpy.context.scene
        for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                sc.render.engine = eng
                break
            except TypeError:
                continue
        try:
            sc.eevee.taa_render_samples = 24
        except Exception:
            pass
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 864, 100
        sc.render.film_transparent = False
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        cam = bpy.data.objects["Opening • reference camera"]
        print("CHECK hidden old towel objects:", nh, "engine", sc.render.engine, "view", sc.view_settings.view_transform, sc.view_settings.look)

        def render(cobj, path, w, h):
            sc.camera = cobj
            sc.render.resolution_x, sc.render.resolution_y = w, h
            sc.render.filepath = path
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            print("PREVIEW %s (%.1f s)" % (path, time.time() - t1))

        render(cam, CAP + "/%s_ref.png" % TAG, 1536, 864)

        def mkcam(name, loc, tgt, lens):
            cd = bpy.data.cameras.new(name)
            cd.lens = lens
            cd.sensor_width = 36.0
            co = bpy.data.objects.new(name, cd)
            sc.collection.objects.link(co)
            co.location = loc
            co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            return co

        cen = sum((o.matrix_world.translation for o in all_objs[:8]), Vector()) / 8.0
        c3 = mkcam("TS_ThreeQuarter", cen + Vector((4.2, -6.2, 3.4)), cen + Vector((0, 0, 0.2)), 40.0)
        render(c3, CAP + "/%s_3q.png" % TAG, 1280, 720)
        c4 = mkcam("TS_Low", cen + Vector((2.8, -7.5, -2.2)), cen + Vector((0, 0, 0.3)), 40.0)
        render(c4, CAP + "/%s_low.png" % TAG, 1280, 720)
        trc = sum((o.matrix_world.translation for o in objs), Vector()) / len(objs)
        c5 = mkcam("TS_TR", trc + Vector((-3.5, -6.0, 2.6)), trc, 40.0)
        render(c5, CAP + "/%s_tr3q.png" % TAG, 1280, 720)
    json.dump(dict(tag=TAG, stacks=stacks_info, tris=tri, frame=dict(n=list(F["n"]), off=F["off"], e1=list(F["e1"]), e2=list(F["e2"]))),
              open(CAP + "/%s_info.json" % TAG, "w"), indent=1)
    print("DONE towel_stacks_v1 (%.1f s)" % (time.time() - t0))


main()
