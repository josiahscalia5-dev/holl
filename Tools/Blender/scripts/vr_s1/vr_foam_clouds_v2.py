# VR_S1 opening screen (video 0.00 s) - FOAM CLOUD BANKS v2 for the guarded scene BWK_VideoRebuild_S1 (agent 2 / 3D art, 2026-12-01).
# New asset built from scratch (nothing copied from bezi01 / Level01 / old installers). Replaces the look of the flat grey-white
# foam mass right of the slide with big, clearly separate round soap puffs: cauliflower clusters, bright tops, deep creases.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/vr_foam_clouds_v2.py vr_foam_clouds_v2
#
# Conventions copied from vr_entrance_v1.py: coordinates are written in UNITY-local metres (x right, y up, z forward) and
# converted with B(); the FBX export (axis_forward -Z, axis_up Y, FBX_SCALE_ALL, colors_type SRGB) brings them back to exactly
# these values. Bank local frame: x = OUTWARD from the slide (x ~ 0 = slide-side front), y = up (flat bottom at y = 0),
# z = along the track. Placed with an assembler "anchor" and rot (0, 0, 0) on the RIGHT of the track, rot (0, 180, 0) on the left.
#
# Mesh: one object per bank, every puff = a closed equal-angle cube-sphere shell (exact radial custom normals, so silhouettes
# and shading stay perfectly round at low cost); faces buried inside another puff, deep inside the heap or below the ground
# are deleted; flat bottom = bisect at y = 0.
# Vertex colour (material "VRM_Suds" -> BWK/Soft mode 5): R = BAKED crevice occlusion (1 open .. 0 deep crease) = hemisphere
# ray-cast AO against the bank itself + the ground, times a narrow contact-crease term where puffs meet; G = per-puff random
# tint; B = 1; A = 1. The values are written to color_srgb, which is exactly what the SRGB FBX export writes and what Unity's
# shader reads (vr_entrance_v1 wrote linear values, so its R was lifted to ~0.77-1.0 on export -> almost no creases).
#
# The layout part (gen_puffs, PLACEMENTS) has no bpy dependency: Captures/vr_s1/foam_v2/check_place.py imports it to project
# the proposed placements into the approved frame with the matched comparison camera (same maths as px2world.py).
import json
import math
import os
import random
import sys
import time

try:
    import bpy
    import bmesh
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
except ImportError:      # imported by the projection checker outside Blender
    bpy = None

ROOT = "C:/Users/josia/thanksgiving"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
CAP = ROOT + "/Captures/vr_s1/foam_v2"
LAYOUT = ROOT + "/Captures/step1_1130/layout/v5/layout.json"

# ------------------------------------------------------------------------------------------------ bank designs (Unity-local m)
# lobes = half-ellipsoids standing on y = 0: (x, z, rx, height, rz) -> the large-scale heap silhouette (rises outward, x+).
# r_big = radius range of the main puffs, r_fill = crease / gap puffs, cauli = (top fraction, children per puff, child r range).
VARIANTS = {
    "A": dict(   # near, long and low (bottom-right foreground): big smooth round puffs, smaller puffs in the creases
        seed=11201, lobes=[(0.42, -0.95, 0.48, 0.40, 0.45), (0.50, -0.30, 0.52, 0.46, 0.48), (0.46, 0.35, 0.52, 0.44, 0.48),
                           (0.42, 0.98, 0.46, 0.38, 0.42), (0.86, -0.62, 0.50, 0.60, 0.55), (0.90, 0.22, 0.50, 0.66, 0.58),
                           (0.80, 0.98, 0.44, 0.54, 0.44)],
        r_big=(0.13, 0.22), r_fill=(0.06, 0.11), sink=0.50, spacing=0.80, cauli=(0.80, 3, (0.06, 0.09)), cauli_frac=0.25),
    "B": dict(   # taller back bank (right frame edge, up to ~1 m): big puffs below, knobbly cauliflower tops
        seed=11202, lobes=[(0.44, -0.80, 0.46, 0.52, 0.44), (0.50, 0.00, 0.50, 0.60, 0.48), (0.44, 0.80, 0.46, 0.50, 0.44),
                           (0.86, -0.42, 0.50, 0.86, 0.55), (0.92, 0.40, 0.50, 0.94, 0.55)],
        r_big=(0.13, 0.24), r_fill=(0.06, 0.11), sink=0.50, spacing=0.80, cauli=(0.62, 4, (0.06, 0.11)), cauli_frac=0.55),
    "C": dict(   # compact cauliflower cluster (mid-distance along the slide wall, left bank): smaller puffs, many children
        seed=11203, lobes=[(0.34, -0.62, 0.40, 0.44, 0.40), (0.40, 0.04, 0.44, 0.56, 0.44), (0.34, 0.66, 0.40, 0.46, 0.40),
                           (0.70, -0.26, 0.40, 0.66, 0.44), (0.70, 0.44, 0.38, 0.60, 0.40)],
        r_big=(0.09, 0.17), r_fill=(0.045, 0.08), sink=0.50, spacing=0.80, cauli=(0.50, 4, (0.045, 0.08)), cauli_frac=0.6),
}

# Proposed assembler entries (anchor = track s / lateral / height, rot = extra yaw in the track frame, scale 1 = native metres).
PLACEMENTS = [
    dict(name="VR_FoamCloud_R0", var="A", s=8.45, lat=1.36, h=-0.06, yaw=0.0),
    dict(name="VR_FoamCloud_R1", var="B", s=10.75, lat=1.78, h=-0.06, yaw=0.0),
    dict(name="VR_FoamCloud_R2", var="C", s=12.55, lat=1.38, h=-0.06, yaw=0.0),
    dict(name="VR_FoamCloud_L0", var="C", s=11.6, lat=-2.55, h=-0.04, yaw=180.0),
    dict(name="VR_FoamCloud_L1", var="B", s=13.6, lat=-3.05, h=-0.04, yaw=180.0),
]


# ------------------------------------------------------------------------------------------------ layout (no bpy)
def _ell(p, lb):
    x, z, rx, ry, rz = lb
    return ((p[0] - x) / rx) ** 2 + (p[1] / ry) ** 2 + ((p[2] - z) / rz) ** 2


def env_sdf(p, lobes):
    """Approximate signed distance to the union of half-ellipsoid lobes (negative inside)."""
    best = 1e9
    for x, z, rx, ry, rz in lobes:
        q = (p[0] - x, p[1], p[2] - z)
        k0 = math.sqrt((q[0] / rx) ** 2 + (q[1] / ry) ** 2 + (q[2] / rz) ** 2)
        k1 = math.sqrt((q[0] / rx / rx) ** 2 + (q[1] / ry / ry) ** 2 + (q[2] / rz / rz) ** 2)
        d = k0 * (k0 - 1.0) / max(k1, 1e-6)
        best = min(best, d)
    return best


def env_normal(p, lobes, e=0.004):
    g = [(env_sdf((p[0] + (e if i == 0 else 0), p[1] + (e if i == 1 else 0), p[2] + (e if i == 2 else 0)), lobes)
          - env_sdf((p[0] - (e if i == 0 else 0), p[1] - (e if i == 1 else 0), p[2] - (e if i == 2 else 0)), lobes)) for i in range(3)]
    m = math.sqrt(sum(c * c for c in g)) or 1.0
    return (g[0] / m, g[1] / m, g[2] / m)


def surface_samples(lobes, n_per_m2, rng, ymin=0.015):
    """Roughly area-uniform points (p, n) on the union surface of the lobes, above the ground."""
    pts = []
    for li, (x, z, rx, ry, rz) in enumerate(lobes):
        area = 2.0 * math.pi * ((rx * ry) ** 1.6 + (rx * rz) ** 1.6 + (ry * rz) ** 1.6) ** (1 / 1.6) / 3.0 * 1.0
        want = int(area * n_per_m2) + 8
        smax = max(rx * ry, rx * rz, ry * rz)
        got = 0
        tries = 0
        while got < want and tries < want * 40:
            tries += 1
            u = (rng.gauss(0, 1), abs(rng.gauss(0, 1)), rng.gauss(0, 1))
            m = math.sqrt(sum(c * c for c in u)) or 1.0
            u = (u[0] / m, u[1] / m, u[2] / m)
            # area element of the ellipsoid mapped from the unit sphere (rejection -> ~area-uniform)
            dA = rx * ry * rz * math.sqrt((u[0] / rx) ** 2 + (u[1] / ry) ** 2 + (u[2] / rz) ** 2)
            if rng.random() > dA / smax:
                continue
            p = (x + rx * u[0], ry * u[1], z + rz * u[2])
            if p[1] < ymin:
                continue
            if any(_ell(p, lobes[j]) < 0.995 for j in range(len(lobes)) if j != li):
                continue
            got += 1
            pts.append(p)
    rng.shuffle(pts)
    return [(p, env_normal(p, lobes)) for p in pts]


class Grid:
    def __init__(self, cell):
        self.c = cell
        self.d = {}

    def key(self, p):
        return (int(math.floor(p[0] / self.c)), int(math.floor(p[1] / self.c)), int(math.floor(p[2] / self.c)))

    def add(self, i, p):
        self.d.setdefault(self.key(p), []).append(i)

    def near(self, p, rad=1):
        kx, ky, kz = self.key(p)
        for a in range(-rad, rad + 1):
            for b in range(-rad, rad + 1):
                for c in range(-rad, rad + 1):
                    yield from self.d.get((kx + a, ky + b, kz + c), ())


def gen_puffs(var):
    """Returns (puffs, info): puffs = [(cx, cy, cz, r, kind, tint)] in Unity-local metres; kind 0 big, 1 fill, 2 cauliflower."""
    V = VARIANTS[var]
    rng = random.Random(V["seed"])
    lobes = V["lobes"]
    hmax = max(lb[3] for lb in lobes)
    rb0, rb1 = V["r_big"]
    rf0, rf1 = V["r_fill"]
    sink, spacing = V["sink"], V["spacing"]
    puffs = []
    grid = Grid(2.0 * rb1)

    def fits(c, r, fac):
        for j in grid.near(c):
            q = puffs[j]
            if math.dist(c, q[:3]) < fac * (r + q[3]):
                return False
        return True

    def add(c, r, kind):
        puffs.append((c[0], c[1], c[2], r, kind, rng.random()))
        grid.add(len(puffs) - 1, c)

    # 1. main puffs: Poisson-like packing on the heap surface, centres sunk ~0.5 r below it; bigger + rounder low and in front
    for p, n in surface_samples(lobes, 260.0, rng):
        hf = p[1] / hmax
        r = rng.uniform(rb0, rb1) * (1.12 - 0.30 * hf) * (1.0 - 0.12 * max(0.0, p[0] - 0.9))
        r = max(rb0 * 0.85, r)
        c = (p[0] - n[0] * sink * r, p[1] - n[1] * sink * r, p[2] - n[2] * sink * r)
        if fits(c, r, spacing):
            add(c, r, 0)
    n_big = len(puffs)
    # 2. coverage: every heap-surface point must lie inside a puff (8 % margin) -> no see-through gaps; gap fillers are the
    #    smaller puffs that sit in the creases between three big puffs (popping out less deep: sink 0.3)
    for p, n in surface_samples(lobes, 1400.0, rng):
        covered = False
        for j in grid.near(p):
            q = puffs[j]
            if math.dist(p, q[:3]) <= 0.92 * q[3]:
                covered = True
                break
        if covered:
            continue
        r = rng.uniform(rf0, rf1)
        add((p[0] - n[0] * 0.3 * r, p[1] - n[1] * 0.3 * r, p[2] - n[2] * 0.3 * r), r, 1)
    n_fill = len(puffs) - n_big
    # 3. cauliflower tops: knobbly child puffs on the upper / outer hemisphere of the highest main puffs
    top_frac, n_child, (rc0, rc1) = V["cauli"]
    for i in range(n_big):
        cx, cy, cz, r, kind, _ = puffs[i]
        if cy + r < top_frac * hmax or rng.random() > V["cauli_frac"]:
            continue
        en = env_normal((cx, cy + r * 0.5, cz), lobes)
        for k in range(n_child + rng.randint(-1, 1)):
            for _t in range(12):
                d = (en[0] + rng.gauss(0, 0.75), abs(en[1]) + 0.35 + rng.gauss(0, 0.55), en[2] + rng.gauss(0, 0.75))
                m = math.sqrt(sum(c * c for c in d)) or 1.0
                d = (d[0] / m, d[1] / m, d[2] / m)
                if d[1] < 0.05:
                    continue
                rc = rng.uniform(rc0, rc1)
                c = (cx + d[0] * r * 0.80, cy + d[1] * r * 0.80, cz + d[2] * r * 0.80)
                # visible knob: not swallowed by another big puff, not overlapping other knobs too much
                ok = True
                for j in grid.near(c):
                    q = puffs[j]
                    if j == i:
                        continue
                    dd = math.dist(c, q[:3])
                    if q[4] == 2 and dd < 0.9 * (rc + q[3]):
                        ok = False
                        break
                    if q[4] != 2 and dd < q[3] - 0.25 * rc:
                        ok = False
                        break
                if ok:
                    add(c, rc, 2)
                    break
    info = dict(var=var, big=n_big, fill=n_fill, cauli=len(puffs) - n_big - n_fill, hmax=hmax,
                x=(min(p[0] - p[3] for p in puffs), max(p[0] + p[3] for p in puffs)),
                y=(0.0, max(p[1] + p[3] for p in puffs)),
                z=(min(p[2] - p[3] for p in puffs), max(p[2] + p[3] for p in puffs)))
    return puffs, info


# ------------------------------------------------------------------------------------------------ track frame (as px2world.py)
def load_track():
    pts = [(p["x"], p["y"], p["z"]) for p in json.load(open(LAYOUT, encoding="utf-8"))["track"]["centerline"]]
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + math.dist(pts[i - 1], pts[i]))
    return pts, acc


def track_frame(s, track):
    """(origin at s on the centerline, yaw degrees of the flat tangent) - piecewise linear like px2world.world_of."""
    pts, acc = track
    for i in range(1, len(pts)):
        if acc[i] >= s or i == len(pts) - 1:
            a, b = pts[i - 1], pts[i]
            seg = acc[i] - acc[i - 1]
            t = (s - acc[i - 1]) / max(1e-9, seg)
            dx, dz = (b[0] - a[0]) / seg, (b[2] - a[2]) / seg
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t), math.degrees(math.atan2(dx, dz)), (dx, dz)


def place_point(pl, local, track):
    """Unity world position of a bank-local point for a placement (FlatPoint + FlatRotation * Euler(0, yaw, 0))."""
    o, yaw_t, (dx, dz) = track_frame(pl["s"], track)
    rx, rz = dz, -dx                                    # right of travel
    base = (o[0] + rx * pl["lat"], o[1] + pl["h"], o[2] + rz * pl["lat"])
    a = math.radians(yaw_t + pl["yaw"])
    x, y, z = local
    k = pl.get("scale", 1.0)
    return (base[0] + k * (x * math.cos(a) + z * math.sin(a)), base[1] + k * y, base[2] + k * (-x * math.sin(a) + z * math.cos(a)))


def asset_entries(fbx_dir="Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Foam"):
    return [{"name": pl["name"], "fbx": "%s/VR_FoamCloud%s_v2.fbx" % (fbx_dir, pl["var"]),
             "anchor": {"s": pl["s"], "lateral": pl["lat"], "height": pl["h"]}, "rot": [0, pl["yaw"], 0],
             "scale": pl.get("scale", 1.0), "materials": {"*": "VRM_Suds"}} for pl in PLACEMENTS]


# ================================================================================================ Blender part
def B(u):
    return Vector((-u[0], -u[2], u[1]))


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def cube_sphere_dirs(n):
    """Equal-angle cube sphere: unit directions (Blender axes) + quads as index tuples (counter-clockwise seen from outside)."""
    dirs, idx, quads = [], {}, []

    def vid(d):
        k = (round(d[0], 6), round(d[1], 6), round(d[2], 6))
        if k not in idx:
            idx[k] = len(dirs)
            dirs.append(d)
        return idx[k]

    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
             ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    for nrm, ua, va in faces:
        grid = []
        for i in range(n + 1):
            row = []
            for j in range(n + 1):
                a = math.tan((-1 + 2 * i / n) * math.pi / 4)
                b = math.tan((-1 + 2 * j / n) * math.pi / 4)
                d = (nrm[0] + a * ua[0] + b * va[0], nrm[1] + a * ua[1] + b * va[1], nrm[2] + a * ua[2] + b * va[2])
                m = math.sqrt(sum(c * c for c in d))
                row.append(vid((d[0] / m, d[1] / m, d[2] / m)))
            grid.append(row)
        for i in range(n):
            for j in range(n):
                quads.append((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    return dirs, quads


def build_bank(var):
    t0 = time.time()
    V = VARIANTS[var]
    lobes = V["lobes"]
    puffs, info = gen_puffs(var)
    rng = random.Random(V["seed"] + 7)
    # ---- shells (Blender coords), per-vertex puff index
    cache = {}
    verts, vpuff, faces = [], [], []
    for pi, (cx, cy, cz, r, kind, _) in enumerate(puffs):
        n = max(4, min(9, int(round(r / 0.024))))
        if n not in cache:
            cache[n] = cube_sphere_dirs(n)
        dirs, quads = cache[n]
        cb = B((cx, cy, cz))
        base = len(verts)
        for d in dirs:
            verts.append(cb + Vector(d) * r)
            vpuff.append(pi)
        for q in quads:
            faces.append(tuple(base + k for k in q))
    centers = [B((p[0], p[1], p[2])) for p in puffs]
    radii = [p[3] for p in puffs]
    grid = Grid(2.0 * max(radii))
    for i, c in enumerate(centers):
        grid.add(i, tuple(c))

    # ---- hidden-vertex test: buried inside another puff, deep inside the heap, or below the ground
    def buried(i):
        v = verts[i]
        own = vpuff[i]
        for j in grid.near(tuple(v)):
            if j != own and (v - centers[j]).length < radii[j] - 0.004:
                return True
        if v.z < -0.02:
            return True
        u = (-v.x, v.z, -v.y)                           # back to Unity-local for the heap envelope
        return env_sdf(u, lobes) < -(0.55 * radii[own] + 0.05)

    hid = [buried(i) for i in range(len(verts))]
    keep_faces = [f for f in faces if not all(hid[k] for k in f)]
    used = sorted({k for f in keep_faces for k in f})
    remap = {k: i for i, k in enumerate(used)}
    bm = bmesh.new()
    lay = bm.verts.layers.int.new("puff")
    bverts = []
    for k in used:
        bv = bm.verts.new(verts[k])
        bv[lay] = vpuff[k]
        bverts.append(bv)
    for f in keep_faces:
        try:
            bf = bm.faces.new([bverts[remap[k]] for k in f])
        except ValueError:
            continue
        c = sum((bv.co for bv in bf.verts), Vector()) / len(bf.verts)
        bf.normal_update()
        if bf.normal.dot(c - centers[bf.verts[0][lay]]) < 0:
            bf.normal_flip()
    # flat bottom
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.verts.ensure_lookup_table()
    me = bpy.data.meshes.new("VR_FoamCloud" + var)
    bm.to_mesh(me)
    vp = [bv[lay] for bv in bm.verts]
    bm.free()
    me.materials.append(bpy.data.materials.get("VRM_Suds") or bpy.data.materials.new("VRM_Suds"))
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("VR_FoamCloud" + var, me)
    bpy.context.scene.collection.objects.link(ob)
    # exact radial normals (perfectly round shading on few faces)
    vn = [(me.vertices[i].co - centers[vp[i]]).normalized() for i in range(len(me.vertices))]
    me.normals_split_custom_set_from_vertices(vn)

    # ---- AO bake: cosine hemisphere rays against the bank + the ground plane, plus a narrow contact-crease term
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    K, DMAX = 40, 0.55
    ga = math.pi * (3.0 - math.sqrt(5.0))
    hemi = []
    for k in range(K):                                   # cosine-weighted Fibonacci hemisphere around +Z
        u = (k + 0.5) / K
        rr = math.sqrt(u)
        a = k * ga
        hemi.append(Vector((rr * math.cos(a), rr * math.sin(a), math.sqrt(max(0.0, 1.0 - u)))))
    ao, crease = [], []
    for i, v in enumerate(me.vertices):
        n = vn[i]
        rot = n.to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation(rng.random() * 2 * math.pi, 3, 'Z')
        o = v.co + n * 0.003
        occ = 0.0
        for h in hemi:
            d = rot @ h
            t = None
            hit = bvh.ray_cast(o, d, DMAX)
            if hit[0] is not None:
                t = hit[3]
            if d.z < -1e-4:
                tg = -(o.z + 0.0) / d.z
                if tg < DMAX and (t is None or tg < t):
                    t = tg
            if t is not None:
                occ += 1.0 - 0.6 * (t / DMAX)
        ao.append(max(0.0, 1.0 - occ / K))
        own = vp[i]
        dmin = 1e9
        for j in grid.near(tuple(v.co)):
            if j != own:
                dmin = min(dmin, (v.co - centers[j]).length - radii[j])
        crease.append(smoothstep(0.0, 0.32 * radii[own], dmin))
    R = []
    for i in range(len(ao)):
        a = min(1.0, ao[i] / 0.82)                       # an exposed dome on a heap still sees ~20 % of its own hemisphere blocked
        R.append(max(0.06, min(1.0, (a ** 1.35) * (0.28 + 0.72 * crease[i]))))
    col = me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER')
    tint = [puffs[k][5] for k in range(len(puffs))]
    data = []
    for lp in me.loops:
        vi = lp.vertex_index
        data.extend((R[vi], tint[vp[vi]], 1.0, 1.0))
    col.data.foreach_set("color_srgb", data)
    me.color_attributes.active_color = col
    me.update()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    rs = sorted(R)
    info.update(tris=tris, verts=len(me.vertices), puffs=len(puffs), secs=round(time.time() - t0, 1),
                R_p05=round(rs[int(0.05 * len(rs))], 3), R_p50=round(rs[len(rs) // 2], 3), R_p95=round(rs[int(0.95 * len(rs))], 3))
    print("CHECK bank %s: %d puffs (big %d, fill %d, cauli %d), %d tris, %d verts, size x %.2f..%.2f y 0..%.2f z %.2f..%.2f, "
          "R p05/p50/p95 %.2f/%.2f/%.2f (%.1f s)" % (var, len(puffs), info["big"], info["fill"], info["cauli"], tris, len(me.vertices),
                                                     info["x"][0], info["x"][1], info["y"][1], info["z"][0], info["z"][1],
                                                     info["R_p05"], info["R_p50"], info["R_p95"], info["secs"]))
    return ob, puffs, info


def export_fbx(objs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    print("EXPORTED", path, "objects", len(objs), "tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))


# ------------------------------------------------------------------------------------------------ preview (EEVEE, preview only)
def preview_material(m, ao_only=False):
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    gm = nt.nodes.new("ShaderNodeGamma")                 # attribute arrives linearised; back to the stored (shader) value
    gm.inputs[1].default_value = 1.0 / 2.2
    nt.links.new(at.outputs["Color"], gm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(gm.outputs[0], sep.inputs[0])
    if ao_only:
        em = nt.nodes.new("ShaderNodeEmission")
        cr = nt.nodes.new("ShaderNodeCombineColor")
        for k in range(3):
            nt.links.new(sep.outputs[0], cr.inputs[k])
        nt.links.new(cr.outputs[0], em.inputs[0])
        nt.links.new(em.outputs[0], out.inputs[0])
        return
    ramp = nt.nodes.new("ShaderNodeValToRGB")            # VRM_Suds colours: _ShadowColor -> _ColorA (sRGB values)
    ramp.color_ramp.elements[0].color = (0.32, 0.23, 0.79, 1)
    ramp.color_ramp.elements[1].color = (0.92, 0.88, 1.0, 1)
    ramp.color_ramp.elements[0].position = 0.08
    nt.links.new(sep.outputs[0], ramp.inputs[0])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(ramp.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.42
    try:
        bs.inputs["Subsurface Weight"].default_value = 0.12
        bs.inputs["Subsurface Radius"].default_value = (0.25, 0.22, 0.45)
        bs.inputs["Subsurface Scale"].default_value = 0.05
    except KeyError:
        pass
    nt.links.new(bs.outputs[0], out.inputs[0])


def setup_render(w, h, transparent):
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
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    wd = bpy.data.worlds.get("FoamWorld") or bpy.data.worlds.new("FoamWorld")
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.36, 0.27, 0.62, 1)
    bg.inputs[1].default_value = 0.9
    sc.world = wd
    return sc.render.engine


def light(name, kind, energy, color, loc, target, size=2.0):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return lo


def camera(name, loc, target, lens, shift_y=0.0, sensor=(36.0, 20.25)):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width, cd.sensor_height = sensor
    cd.shift_y = shift_y
    cd.clip_start = 0.05
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return co


def render(cam, path):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("PREVIEW %s (%.1f s, engine %s)" % (path, time.time() - t0, sc.render.engine))


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(CAP, exist_ok=True)
    banks, allp, infos = {}, {}, {}
    for var in ("A", "B", "C"):
        ob, puffs, info = build_bank(var)
        banks[var], allp[var], infos[var] = ob, puffs, info
    objs = [banks[v] for v in ("A", "B", "C")]
    export_fbx(objs, OUT + "/Foam/VR_FoamCloud_v2.fbx")                       # all three (each at its own origin)
    for v in ("A", "B", "C"):                                                 # one per variant = what the assembler entries use
        export_fbx([banks[v]], OUT + "/Foam/VR_FoamCloud%s_v2.fbx" % v)
    json.dump({"variants": infos, "puffs": allp, "entries": asset_entries()}, open(CAP + "/foam_v2_info.json", "w"), indent=1)

    # ---------------- previews (Blender EEVEE approximation of BWK/Soft mode 5; NOT a Unity render)
    m = bpy.data.materials["VRM_Suds"]
    eng = setup_render(1600, 900, False)
    # studio: the three banks side by side, seen like the opening camera (from the slide side, slightly above)
    xs = {"A": -3.2, "B": 0.0, "C": 3.0}
    studio = []
    for v in ("A", "B", "C"):
        d = bpy.data.objects.new("S_" + v, banks[v].data)
        bpy.context.scene.collection.objects.link(d)
        d.matrix_world = Matrix.Translation(B((0.0, 0.0, xs[v]))) @ Matrix.Rotation(math.radians(90), 4, 'Z')
        studio.append(d)
    for o in objs:
        o.hide_render = True
    ground = bpy.data.meshes.new("G")
    gb = bmesh.new()
    bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=9.0)
    gb.to_mesh(ground)
    gb.free()
    go = bpy.data.objects.new("Ground", ground)
    bpy.context.scene.collection.objects.link(go)
    gm = bpy.data.materials.new("GroundMat")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.16, 0.45, 1)
    ground.materials.append(gm)
    tgt = B((0.3, 0.35, 0.0))
    cam_s = camera("StudioCam", B((-5.6, 2.6, -1.6)), tgt, 40.0)
    L1 = light("Key", 'AREA', 900, (1.0, 0.95, 0.9), B((-3.5, 5.0, -4.5)), tgt, 4.0)
    L2 = light("Fill", 'AREA', 350, (0.75, 0.8, 1.0), B((-4.0, 1.5, 4.0)), tgt, 5.0)
    L3 = light("Rim", 'AREA', 600, (1.0, 0.7, 0.92), B((4.0, 3.5, 1.0)), tgt, 4.0)
    preview_material(m)
    render(cam_s, CAP + "/studio.png")
    preview_material(m, ao_only=True)
    render(cam_s, CAP + "/studio_ao.png")
    # matched opening camera (VR_CompareCam_0s): banks at the proposed placements, transparent film for the overlay check
    for d in studio:
        d.hide_render = True
    go.hide_render = True
    preview_material(m)
    track = load_track()
    for pl in PLACEMENTS:
        d = bpy.data.objects.new("P_" + pl["name"], banks[pl["var"]].data)
        bpy.context.scene.collection.objects.link(d)
        o, yaw_t, _ = track_frame(pl["s"], track)
        P = place_point(pl, (0.0, 0.0, 0.0), track)
        d.matrix_world = Matrix.Translation(B(P)) @ Matrix.Rotation(-math.radians(yaw_t + pl["yaw"]), 4, 'Z') @ Matrix.Scale(pl.get("scale", 1.0), 4)
    C = (2.2306, 1.0332, 7.8895)
    LK = (-2.0254, 1.0332, 16.9385)
    cam_m = camera("MatchedCam", B(C), B(LK), 25.0, shift_y=-0.13 * 20.25 / 36.0)
    for lo in (L1, L2, L3):
        bpy.data.objects.remove(lo, do_unlink=True)
    light("KeyM", 'AREA', 700, (1.0, 0.96, 0.92), B((0.5, 5.0, 6.5)), B((2.0, 0.3, 11.0)), 5.0)
    light("FillM", 'AREA', 300, (0.8, 0.82, 1.0), B((4.5, 2.0, 8.0)), B((2.0, 0.3, 11.0)), 5.0)
    setup_render(1536, 864, True)
    # projection sanity check vs px2world (same camera): a few bank-local points
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    for pl in PLACEMENTS[:2]:
        P = place_point(pl, (0.0, 0.3, 0.0), track)
        q = world_to_camera_view(bpy.context.scene, cam_m, B(P))
        print("CHECK matched-cam projection %s local (0,0.3,0) -> world (%.2f,%.2f,%.2f) -> pixel (%.3f,%.3f) depth %.2f"
              % (pl["name"], P[0], P[1], P[2], q.x, 1.0 - q.y, q.z))
    render(cam_m, CAP + "/matched_rgba.png")
    print("DONE vr_foam_clouds_v2 (engine %s)" % eng)


if bpy is not None and __name__ == "__main__":
    main()
