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
# it2 (re-run after the 19:10 cut): the console top is surveyed by a RAY GRID along the top-plane normal (it1 binned the
# lip's top vertices, which only exist at the lip ends -> front / back edges collapsed, negative depth, inside-out towels).
# Placement: each stack's front stands just behind the console's front edge; its left / right ends are solved from the
# approved frame (Reference/approved_opening_screen_1536.png) at the stack's mid height with the matched reference camera.
# Layers counter-roll from the console tilt (13 deg) toward the approved's ~6 deg image slope (soft wedge towels).
# The top-right stack (above the tunnel door) has no study surface under it: it stands on its own lilac shelf on the door
# ring top (VR_TowelShelf_TR); both are separate objects the lead can hide.
#
# Mesh per towel: rounded box with rounding radius = half thickness (the visible long edge is a full fold roll, the ends are
# rolled), pillowy top, fuller front roll, 2 soft creases (tri-fold) pinching the roll, soft lumps, per-towel irregularity.
# Vertex colour "Col" (FLOAT, linear, exported LINEAR so Unity's BWK/Soft _Mode 4 gets the linear albedo):
# towel colour (+ white woven band) x baked hemisphere AO (contact between layers, creases, console top) x tuck shadow.
# UV0: u = along the long edge x 0.25 (stretched fibre noise = horizontal terry ribbing), v = around the roll (Unity metres).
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
U_STRETCH = 0.25                             # UV u compression along the towel (streaky fibre noise = ribbing)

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


# ------------------------------------------------------------------ colours (sRGB albedo, from the approved mid tones)
# approved (Captures/vr_s1/towel_stacks/measure2.py): teal lit #A2EAF8..#C3FAFF, mid #95D7ED..#A7EBF7, shade #65A6CA..#80BCD7;
# pink lit #FBC0E5, mid #FAA9D4, shade #FA8BBF; white #FBE8F3..#FFFAFC; lilac mid #C1A3EF, shade #9591DA; rose top #D179C1
COL = {
    "teal": "#6ED0EC", "teal2": "#63C8E6", "pink": "#F68FC9", "pink2": "#F6A0D2", "white": "#FDF7FB",
    "lilac": "#B697F0", "rose": "#E77FC1",
}

# ------------------------------------------------------------------ stack designs (towels listed bottom -> top)
# u0/u1 = approved image u of the stack's front ends, tv = approved image thickness of each towel (frame heights),
# beta = counter-roll (deg) of each layer boundary bottom -> top relative to the console top (console tilt ~13 deg),
# band = white woven band (fractions of the length from the left end), creases = fold creases (fractions).
STACKS = [
    # the study console top sits ~0.03 frame heights higher than the approved's, so the left stack has room for ONE thick teal
    # towel under the two pink-and-white ones (the approved's lower teal towel falls where the study console front is)
    dict(name="L", u0=0.045, u1=0.148, front_off=0.035, k_tv=0.92, depth_ratio=3.3, beta=[0.0, 6.0, 8.5, 9.5],
         towels=[dict(col="teal", tv=0.033, band=None, creases=[0.39, 0.68]),
                 dict(col="pink", tv=0.024, band=(0.29, 0.71), creases=[0.29, 0.71]),
                 dict(col="pink2", tv=0.022, band=(0.27, 0.70), creases=[0.30, 0.68])]),
    dict(name="R", u0=0.142, u1=0.215, front_off=0.10, k_tv=0.86, depth_ratio=3.0, beta=[0.0, 5.0, 8.0, 9.0, 9.5],
         towels=[dict(col="teal2", tv=0.033, band=None, creases=[0.36, 0.66]),
                 dict(col="teal", tv=0.035, band=None, creases=[0.35, 0.66]),
                 dict(col="lilac", tv=0.031, band=(0.66, 0.80), creases=[0.36, 0.67]),
                 dict(col="rose", tv=0.020, band=(0.62, 0.76), creases=[0.34, 0.66])]),
]
TR = dict(name="TR", u0=0.668, u1=0.728, v_bottom=0.088, tv=0.028, depth_ratio=3.4, slope=-0.25,
          towels=[dict(col="pink", band=None, creases=[0.33, 0.66], len=1.0, dx=0.0),
                  dict(col="teal", band=None, creases=[0.35, 0.65], len=0.78, dx=-0.10),
                  dict(col="pink", band=(0.20, 0.33), creases=[0.34, 0.67], len=1.02, dx=0.02)])

OLD_TOWEL_PARENT = "04 Folded towels"
SUDS_PARENT = "05 Console suds"
HEAVY = ["02  Water flume and moulded rails", "06  Axle and striped wash brush",
         "07  Pink plush mascot and rib-knit bobble hat", "08  Paw medallions and cut gems",
         "09  Foam, spray and iridescent bubbles"]


def frange(a, b, d):
    n = int(math.floor((b - a) / d + 1e-9)) + 1
    return [a + i * d for i in range(n)]


def interp(tab, s):
    if s <= tab[0][0]:
        return tab[0][1]
    for i in range(1, len(tab)):
        if s <= tab[i][0]:
            a, b = tab[i - 1], tab[i]
            return a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0])
    return tab[-1][1]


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


# ------------------------------------------------------------------ console top frame (plane fit + ray-grid survey)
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
    # support BVH: every console mesh except the old towels and the console suds
    skip = set()
    for pn in (OLD_TOWEL_PARENT, SUDS_PARENT):
        par = bpy.data.objects.get(pn)
        if par:
            skip |= {o2.name for o2 in par.children_recursive}
    root = bpy.data.objects["LaundryStation"]
    verts, polys, owner = [], [], []
    for o2 in root.children_recursive:
        if o2.type not in ('MESH', 'CURVE') or o2.name in skip:
            continue
        e2o = o2.evaluated_get(dg)
        try:
            m2 = e2o.to_mesh()
        except Exception:
            continue
        if m2 is None:
            continue
        M2 = o2.matrix_world
        base = len(verts)
        verts += [M2 @ v.co for v in m2.vertices]
        for p in m2.polygons:
            polys.append([base + i for i in p.vertices])
            owner.append(o2.name)
        e2o.to_mesh_clear()
    bvh = BVHTree.FromPolygons(verts, polys)
    S = frange(round(smin - 0.3, 2), round(smax + 0.3, 2), 0.05)
    T = frange(-1.6, 2.2, 0.025)
    grid = {}
    front, back, hgt = [], [], []
    for s in S:
        flags = []
        for t in T:
            p0 = o + e1 * s + e2 * t + n * 3.0
            loc, nrm, idx, dist = bvh.ray_cast(p0, -n, 6.0)
            ok = False
            h = None
            if loc is not None:
                h = (loc - o).dot(n)
                ok = abs(h) < 0.25 and abs(nrm.dot(n)) > 0.85
            grid[(round(s, 3), round(t, 3))] = (h, owner[idx] if loc is not None else None, ok)
            flags.append(ok)
        best = None
        i = 0
        while i < len(flags):
            if flags[i]:
                j = i
                while j + 1 < len(flags) and flags[j + 1]:
                    j += 1
                if best is None or (j - i) > (best[1] - best[0]):
                    best = (i, j)
                i = j + 1
            else:
                i += 1
        if best and best[1] - best[0] >= 4:
            front.append((s, T[best[0]]))
            back.append((s, T[best[1]]))
            hs = [grid[(round(s, 3), round(T[k], 3))][0] for k in range(best[0], best[1] + 1)]
            hgt.append((s, max(hs)))
    F = dict(o=o, e1=e1, e2=e2, n=n, off=off, smin=smin, smax=smax, front=front, back=back, hgt=hgt, grid=grid, S=S, T=T, bvh=bvh)
    print("CHECK console top: n %s off %.4f (camera n.dot %.4f) e1 %s e2 %s s %.2f..%.2f, surveyed columns %d" % (
        tuple(round(v, 4) for v in n), off, n.dot(CO), tuple(round(v, 4) for v in e1), tuple(round(v, 4) for v in e2), smin, smax,
        len(front)))
    print("CHECK console top front/back/hmax t(s):", [(round(s, 2), round(t, 3), round(interp(back, s), 3), round(interp(hgt, s), 3))
                                                    for s, t in front[::6]])
    # profile of a few columns (h along the normal, owner)
    for sv in (-2.0, -1.0, 0.0, 1.0, 2.0):
        sk = min(S, key=lambda x: abs(x - sv))
        row = []
        for t in T[::4]:
            h, own, ok = grid[(round(sk, 3), round(t, 3))]
            row.append("%s%s" % ((own or "-")[:3], "%+.2f" % h if h is not None else "     "))
        print("CHECK profile s %.2f: %s" % (sk, " ".join(row)))
    # image line of the console front edge
    line = []
    for u in frange(0.02, 0.30, 0.02):
        try:
            s = bisect(lambda s: proj(o + e1 * s + e2 * interp(front, s) + n * interp(hgt, s))[0], front[0][0], front[-1][0], u)
            line.append((round(u, 2), round(proj(o + e1 * s + e2 * interp(front, s) + n * interp(hgt, s))[1], 4), round(s, 2)))
        except Exception:
            pass
    print("CHECK console front edge in the image (u, v, s):", line)
    return F


def foot_h(F, s_l, s_r, tf, D):
    """highest console-top point (along n) under a stack footprint (front tf(s) .. tf(s) + D)"""
    hm = None
    for s in F["S"]:
        if s_l - 0.03 <= s <= s_r + 0.03:
            for t in F["T"]:
                if tf(s) - 0.02 <= t <= tf(s) + D + 0.02:
                    h, own, ok = F["grid"][(round(s, 3), round(t, 3))]
                    if ok and (hm is None or h > hm):
                        hm = h
    return hm if hm is not None else 0.0


def frame_point(F, s, t, h):
    return F["o"] + F["e1"] * s + F["e2"] * t + F["n"] * h


# ------------------------------------------------------------------ towel mesh
TH = [math.radians(a) for a in (-50, -33, -16, 0, 16, 33, 50)]
OFFS = [0.0, 0.40, 0.75, 1.0]                # band offsets (x rho) on the rounded edge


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


def towel_canonical(a, b, c, extra_x, n_mid=8):
    """quads of a rounded box (rounding = c on every edge) as lists of canonical surface points"""
    r = c
    X = samples(a, r, n_mid, extra_x)
    Y = samples(b, r, 1, back_coarse=True)
    Z = [c * math.tan(t) / math.tan(TH[-1]) for t in TH]
    quads = []

    def grid(U, V, f, flip):
        for i in range(len(U) - 1):
            for j in range(len(V) - 1):
                q = [f(U[i], V[j]), f(U[i + 1], V[j]), f(U[i + 1], V[j + 1]), f(U[i], V[j + 1])]
                quads.append(q[::-1] if flip else q)

    grid(X, Y, lambda x, y: (x, y, c), False)
    grid(X, Y, lambda x, y: (x, y, -c), True)
    grid(X, Z, lambda x, z: (x, -b, z), False)
    grid(X, Z, lambda x, z: (x, b, z), True)
    grid(Y, Z, lambda y, z: (-a, y, z), False)
    grid(Y, Z, lambda y, z: (a, y, z), True)
    return [[rbox(p, a, b, c, r) for p in q] for q in quads]


def lump(x, y, ph):
    return (math.sin(x * 7.1 + ph) * math.sin(y * 5.3 + 1.7 * ph) + 0.6 * math.sin(x * 13.7 + 2.3 * ph + y * 3.1)) / 1.6


def deform(p, P):
    """canonical point -> deformed canonical point, crease weight, front weight"""
    x, y, z = p
    a, b, c = P["a"], P["b"], P["c"]
    wc = 0.0
    for xc, amp in P["creases"]:
        wc += amp * math.exp(-((x - xc) / P["cw"]) ** 2)
    wc = min(1.0, wc)
    front = smoothstep(-0.25 * b, b, -y)               # 1 on the front roll, 0 at the back
    fx = max(0.0, 1.0 - (x / a) ** 4)
    fy = max(0.0, 1.0 - (y / b) ** 4)
    zc = z / c
    # pillowy top / bottom (a folded towel is fuller in the middle)
    if z > 0:
        z += P["pillow"] * c * fx * fy * zc
    else:
        z += 0.30 * P["pillow"] * c * fx * fy * zc
    # panel bulge between the creases: the front roll swells, the crease pinches it back and thins it
    z *= 1.0 + P["roll"] * front * (1.0 - wc)
    y -= P["bulge"] * c * front * (1.0 - wc) * fx * max(0.0, 1.0 - zc * zc)
    y += P["cr_y"] * c * wc * front * (0.55 + 0.45 * max(0.0, 1.0 - zc * zc))
    z *= 1.0 - P["cr_z"] * wc * (0.35 + 0.65 * front)
    # soft lumps + gentle sag / waviness (no two towels alike)
    z += P["lmp"] * c * lump(x / a * 2.0, y / b, P["ph1"]) * (0.4 + 0.6 * front)
    z += P["sag"] * c * math.sin(math.pi * x / a * P["sag_f"] + P["ph1"])
    y += P["wav"] * c * math.sin(math.pi * x / a * 2.3 + P["ph2"]) * front
    z *= 1.0 + P["thk"] * math.sin(math.pi * x / a * 0.7 + P["ph3"])
    # rolled ends sit a touch lower / rounder
    endw = smoothstep(0.80 * a, a, abs(x))
    z *= 1.0 - 0.10 * endw
    ang = P["twist"] * (x / a)
    cy, sy = math.cos(ang), math.sin(ang)
    y, z = y * cy - z * sy, y * sy + z * cy
    return (x, y, z), wc, front


def build_towel(name, spec, P, place, mat):
    """place(x, y, z_canon) -> study-frame Vector. Returns (object, per-vertex data)."""
    a, b, c = P["a"], P["b"], P["c"]
    extra = []
    if spec.get("band"):
        for f in spec["band"]:
            xb = -a + 2 * a * f
            extra += [xb - 0.02 * a, xb + 0.02 * a]
    for xc, amp in P["creases"]:
        extra += [xc - 0.6 * P["cw"], xc, xc + 0.6 * P["cw"]]
    quads = towel_canonical(a, b, c, extra, P.get("n_mid", 8))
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


def bake_colours(objs, datas, specs, planes, Tlen, rng, extra_occ=()):
    """objs: towel objects of ONE stack (+ optional extra occluders with spec None)"""
    verts, polys = [], []
    for ob in list(objs) + list(extra_occ):
        M = ob.matrix_world
        base = len(verts)
        verts += [M @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    H = hemi_dirs(48)
    DMAX = 1.1 * Tlen
    for ob, vd, spec in zip(objs, datas, specs):
        if spec is None:
            continue
        me = ob.data
        M = ob.matrix_world
        N3 = M.to_3x3()
        a = spec["_a"]
        c = spec["_c"]
        base_c = lin(COL[spec["col"]])
        white = lin(COL["white"])
        jit = [1.0 + rng.uniform(-0.02, 0.02) for _ in range(3)]
        ph = rng.uniform(0, 6.28)
        cols = []
        for i, v in enumerate(me.vertices):
            p = M @ v.co
            nrm = (N3 @ v.normal).normalized()
            rot = nrm.to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation((i * 2.399963) % 6.2832, 3, 'Z')
            o = p + nrm * 0.006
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
                    occ += (1.0 - t / DMAX) ** 0.7
            ao = min(1.0, max(0.0, 1.0 - occ / len(H) * 1.35))
            d = vd[i]
            f = (d["xc"] + a) / (2 * a)
            colr = list(base_c)
            if spec.get("band"):
                f0, f1 = spec["band"]
                e = 0.014
                w = smoothstep(f0 - e, f0 + e, f) * (1.0 - smoothstep(f1 - e, f1 + e, f))
                colr = [colr[k] * (1 - w) + white[k] * w for k in range(3)]
            mott = 1.0 + 0.035 * math.sin(d["xc"] * 23.0 + ph) * math.sin(d["zc"] * 31.0 + d["yc"] * 11.0 + 2 * ph)
            colr = [colr[k] * jit[k] * mott for k in range(3)]
            zr = d["zc"] / c if c > 0 else 0.0
            tuck = 1.0 - 0.22 * smoothstep(-0.25, -1.0, zr) * (0.5 + 0.5 * d["front"])    # underside of the roll
            sh = (0.52 + 0.48 * ao ** 1.2) * tuck
            crease = 1.0 - 0.24 * d["wc"] * (0.4 + 0.6 * d["front"])
            cool = (1.0 - 0.06 * (1 - sh), 1.0 - 0.02 * (1 - sh), 1.0 + 0.08 * (1 - sh))
            cols.append([max(0.0, min(1.0, colr[k] * sh * crease * cool[k])) for k in range(3)])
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
        # UV0: u along the long edge (compressed -> streaky ribbing noise), v around the roll (Unity metres)
        uv = me.uv_layers.new(name="UVMap")
        ud = []
        for lp in me.loops:
            dd = vd[lp.vertex_index]
            ud.extend((U_STRETCH * U2M * (dd["xc"] + a), U2M * (dd["zc"] - dd["yc"])))
        uv.data.foreach_set("uv", ud)
        me.update()


# ------------------------------------------------------------------ stacks
def towel_params(L, D, T, rng, creases):
    a, b, c = L / 2, D / 2, T / 2
    return dict(a=a, b=b, c=c, cw=0.040 * L,
                creases=[(-a + 2 * a * f + rng.uniform(-0.015, 0.015) * L, rng.uniform(0.85, 1.0)) for f in creases],
                pillow=rng.uniform(0.10, 0.16), roll=rng.uniform(0.07, 0.11), bulge=rng.uniform(0.14, 0.20),
                cr_y=rng.uniform(0.46, 0.58), cr_z=rng.uniform(0.10, 0.14),
                lmp=rng.uniform(0.025, 0.04), sag=rng.uniform(0.015, 0.035), sag_f=rng.uniform(0.8, 1.6), ph1=rng.uniform(0, 6.28),
                wav=rng.uniform(0.03, 0.06), ph2=rng.uniform(0, 6.28), thk=rng.uniform(0.03, 0.05), ph3=rng.uniform(0, 6.28),
                twist=math.radians(rng.uniform(-1.5, 1.5)))


def build_console_stack(S, F, mat, rng, prev=None):
    e1, e2, n = F["e1"], F["e2"], F["n"]
    s_lo, s_hi = F["front"][0][0], F["front"][-1][0]
    tf = lambda s: interp(F["front"], s) + S["front_off"]
    hb = lambda s: max(0.0, interp(F["hgt"], s))
    s_mid = bisect(lambda s: proj(frame_point(F, s, tf(s), hb(s)))[0], s_lo, s_hi, 0.5 * (S["u0"] + S["u1"]))
    P0 = frame_point(F, s_mid, tf(s_mid), hb(s_mid))
    dv = abs(proj(P0 + n * 1.0)[1] - proj(P0)[1])
    Ts = [tw["tv"] * S["k_tv"] / dv for tw in S["towels"]]
    hmid = 0.5 * Ts[0] + 0.5 * Ts[1]
    s_l = bisect(lambda s: proj(frame_point(F, s, tf(s), hb(s) + hmid))[0], s_lo, s_hi, S["u0"])
    s_r = bisect(lambda s: proj(frame_point(F, s, tf(s), hb(s) + hmid))[0], s_lo, s_hi, S["u1"])
    if prev is not None and s_l < prev["s_r"] + 0.05:          # never interpenetrate the neighbour stack in 3D
        print("CHECK stack %s: left end moved from s %.3f to %.3f (neighbour)" % (S["name"], s_l, prev["s_r"] + 0.05))
        s_l = prev["s_r"] + 0.05
    L = s_r - s_l
    s_c = 0.5 * (s_l + s_r)
    Tm = sum(Ts) / len(Ts)
    avail = min(interp(F["back"], s) - tf(s) for s in frange(s_l, s_r, max(0.01, (s_r - s_l) / 10)))
    D = min(S["depth_ratio"] * Tm, avail - 0.03)
    if D < 2.0 * Tm:
        print("CHECK stack %s: WARNING shallow console top (avail %.3f) -> D %.3f" % (S["name"], avail, D))
    t_c = tf(s_c) + 0.5 * D
    h0 = foot_h(F, s_l, s_r, tf, D)
    O = frame_point(F, s_c, t_c, h0)
    R = Matrix((e1, e2, n)).transposed()
    betas = [math.tan(math.radians(bd)) for bd in S["beta"]]
    ov = 0.07
    Hs = [0.0]
    for Tk in Ts:
        Hs.append(Hs[-1] + Tk * (1 - ov))
    objs, datas, specs = [], [], []
    for k, tw in enumerate(S["towels"]):
        Lk = L * rng.uniform(0.96, 1.02)
        Dk = D * rng.uniform(0.95, 1.0)
        P = towel_params(Lk, Dk, Ts[k], rng, tw["creases"])
        psi = math.radians(rng.uniform(-2.0, 2.0))
        dx = rng.uniform(-0.025, 0.025) * L
        dy = -0.5 * (D - Dk) + rng.uniform(-0.03, 0.02) * D
        cps, sps = math.cos(psi), math.sin(psi)
        c = P["c"]

        def place(x, y, z, k=k, cps=cps, sps=sps, dx=dx, dy=dy, c=c):
            xs = x * cps - y * sps + dx
            ys = x * sps + y * cps + dy
            b0 = Hs[k] + betas[k] * xs
            b1 = Hs[k + 1] + Ts[k] * ov + betas[k + 1] * xs
            zz = b0 + (z + c) / (2 * c) * (b1 - b0)
            return O + e1 * xs + e2 * ys + n * zz

        nm = "VR_Towel_%s_%d" % (S["name"], k + 1)
        ob, vd = build_towel(nm, tw, P, place, mat)
        objs.append(ob)
        datas.append(vd)
        specs.append(dict(tw, _a=P["a"], _c=P["c"]))
    # bottom towel: never below the console top (wedge rounding / lumps)
    for v in objs[0].data.vertices:
        h = (v.co - O).dot(n)
        if h < 0.004:
            v.co += n * (0.004 - h)
    info = dict(name=S["name"], L=round(L, 4), D=round(D, 4), T=[round(t, 4) for t in Ts], s_l=round(s_l, 4), s_r=round(s_r, 4),
                t_front=round(tf(s_c), 4), O=[round(v, 4) for v in O],
                u_check=[round(proj(frame_point(F, s_l, tf(s_l), hb(s_l) + hmid))[0], 4),
                         round(proj(frame_point(F, s_r, tf(s_r), hb(s_r) + hmid))[0], 4)],
                bottom_v_mid=round(proj(frame_point(F, s_c, tf(s_c), h0))[1], 4),
                top_v_mid=round(proj(frame_point(F, s_c, tf(s_c), h0 + Hs[-1]))[1], 4))
    print("CHECK stack %s: L %.3f D %.3f T %s (Unity %.3f x %.3f m) s %.3f..%.3f t_front %.3f avail %.3f, image bottom v %.4f top v %.4f u %s" % (
        S["name"], L, D, [round(t, 3) for t in Ts], L * U2M, D * U2M, s_l, s_r, tf(s_c), avail, info["bottom_v_mid"], info["top_v_mid"],
        info["u_check"]))
    planes = [(n, n.dot(O))]
    return objs, datas, specs, planes, Tm, R, info, dict(s_r=s_r)


def build_tr_stack(S, mat, shelf_mat, rng):
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene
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

        hb += Tk * 0.93
        nm = "VR_Towel_TR_%d" % (k + 1)
        ob, vd = build_towel(nm, tw, P, place, mat)
        objs.append(ob)
        datas.append(vd)
        specs.append(dict(tw, _a=P["a"], _c=P["c"]))
    # lilac shelf under the stack (the approved shows the door housing's lilac top here), reaching into the portal fascia
    Ls, Ds, Ts = L * 2.3, D * 1.45, T * 0.9
    Ps = dict(a=Ls / 2, b=Ds / 2, c=Ts / 2, cw=1.0, creases=[], pillow=0.0, roll=0.0, bulge=0.0, cr_y=0.0, cr_z=0.0, lmp=0.0, sag=0.0,
              sag_f=1.0, ph1=0.0, wav=0.0, ph2=0.0, thk=0.0, ph3=0.0, twist=0.0, n_mid=8)
    Os = O + e1 * (0.18 * L) + e2 * (0.10 * D) - n * (0.5 * Ts)

    def place_s(x, y, z):
        return Os + e1 * x + e2 * y + n * z

    sh, svd = build_towel("VR_TowelShelf_TR", dict(col="lilac", band=None), Ps, place_s, shelf_mat)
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
def preview_terry(m, rim=0.30):
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (160.0, 160.0, 1.0)      # = uv * _BumpScale(8) * 20 of BWK/Soft mode 4
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 0.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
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
    bs.inputs["Roughness"].default_value = 0.85
    for k, v in (("Sheen Weight", 0.10), ("Sheen Roughness", 0.5), ("Specular IOR Level", 0.15)):
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    # Unity mode-4 rim: emission += albedo * fresnel^_RimPower * _RimStrength (+ albedo * _Glow)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    ms = nt.nodes.new("ShaderNodeMath")
    ms.operation = 'MULTIPLY_ADD'
    ms.inputs[1].default_value = rim
    ms.inputs[2].default_value = 0.06
    nt.links.new(pw.outputs[0], ms.inputs[0])
    if "Emission Color" in bs.inputs:
        nt.links.new(mul.outputs[2], bs.inputs["Emission Color"])
        nt.links.new(ms.outputs[0], bs.inputs["Emission Strength"])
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
    prev = None
    for i, S in enumerate(STACKS):
        objs, datas, specs, planes, Tm, R, info, prev = build_console_stack(S, F, mat, rng, prev)
        bake_colours(objs, datas, specs, planes, Tm, rng)
        for ob in objs:
            localize(ob, R)
        all_objs += objs
        stacks_info.append(info)
    objs, datas, specs, sh, svd, Ps, T, R, info = build_tr_stack(TR, mat, shelf_mat, rng)
    bake_colours(objs, datas, specs, [], T, rng, extra_occ=[sh])
    shelf_colour(sh, svd, Ps)
    for ob in objs + [sh]:
        localize(ob, R)
    tr_objs = objs + [sh]
    all_objs += tr_objs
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
        preview_terry(shelf_mat, rim=0.1)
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
        for k, v in (("taa_render_samples", 32), ("shadow_resolution_scale", 1.0)):
            try:
                setattr(sc.eevee, k, v)
            except Exception:
                pass
        sc.render.resolution_percentage = 100
        sc.render.film_transparent = False
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        cam = bpy.data.objects["Opening \u2022 reference camera"]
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
        c3 = mkcam("TS_ThreeQuarter", cen + Vector((4.6, -5.2, 2.6)), cen + Vector((0, 0, 0.2)), 40.0)
        render(c3, CAP + "/%s_3q.png" % TAG, 1280, 720)
        c4 = mkcam("TS_Left", cen + Vector((-6.5, -4.0, 1.8)), cen + Vector((0, 0, 0.1)), 40.0)
        render(c4, CAP + "/%s_left.png" % TAG, 1280, 720)
        trc = sum((o.matrix_world.translation for o in tr_objs[:-1]), Vector()) / (len(tr_objs) - 1)
        c5 = mkcam("TS_TR", trc + Vector((-3.5, -6.0, 2.6)), trc, 40.0)
        render(c5, CAP + "/%s_tr3q.png" % TAG, 1280, 720)
    json.dump(dict(tag=TAG, stacks=stacks_info, tris=tri, frame=dict(n=list(F["n"]), off=F["off"], e1=list(F["e1"]), e2=list(F["e2"]))),
              open(CAP + "/%s_info.json" % TAG, "w"), indent=1)
    print("DONE towel_stacks_v1 (%.1f s)" % (time.time() - t0))


main()
