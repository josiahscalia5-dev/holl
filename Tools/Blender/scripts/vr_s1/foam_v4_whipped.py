# VR_S1 opening - ORGANIC WHIPPED FOAM v4 (specialist B2, recon batch 2, lead 4aa64a05; owner 2026-12-06 21:25 / 22:00 "organic foam").
# His foam (approved frame f0000, 1536x864): whipped soap clouds = many overlapping rounded lobes of very different sizes merged into larger
# masses, soft creases, bright white tops, soft LAVENDER shading in creases / undersides, no hard edges, no perfect spheres.
# Construction (procedural, zero credits): per region (R right bank, L left bank, BL bottom-left, D door base) candidate ground points inside the
# footprint of the EXISTING foam objects of that region (it541 config; same footprint so the integrator can swap them) are kept only where HIS foam
# mask covers their ground projection at the locked compare camera; each kept point gets a lobe whose top reaches HIS foam silhouette in that
# screen column (far -> near; nearer points get a natural height once farther lobes already fill the column). Each lobe = 1 main ellipsoid +
# 2-4 smaller surface lobes -> one metaball family per region (smooth merging = soft creases) -> mesh -> decimated (<= ~8k tris per chunk) ->
# vertex colours baked from a soft top-left key, sky term and ray-cast crease AO (white top -> his mid -> his lavender shadow, sampled per region
# from his frame) -> one FBX per chunk (single object at the origin, vertex data = Unity world - pivot; same axis convention as the towels t2c).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/foam_v4_whipped.py foam_v4_<tag>   (env FV4_TAG, FV4_EXPORT=1, FV4_REGIONS=R,L,BL,D)
import bpy, json, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/full_1206/recon_2125/batch2/b"
sys.path.insert(0, W)
import geo  # noqa: E402  (compare-camera projection + track s / lateral -> world, layout v6)
OUT = W + "/foam"; ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FoamV4"
TAG = os.environ.get("FV4_TAG", "f4a"); DO_EXPORT = os.environ.get("FV4_EXPORT", "1") == "1"
REGIONS = os.environ.get("FV4_REGIONS", "R,L,BL,D").split(",")
QTARGET = {"R": [0.16, 0.44, 0.72, 0.94], "L": [0.10, 0.32, 0.60, 0.88], "BL": [0.08, 0.25, 0.5, 0.8], "D": [0.16, 0.44, 0.72, 0.94]}   # closed loop vs his tonal p5 / p50 / p95 (f4j)
QTARGET.update(json.loads(os.environ.get("FV4_QT", "{}")))
SPACE = float(os.environ.get("FV4_SPACE", "1.05"))   # min centre distance in lobe radii (f4k 0.62 = mashed duvet; >= 1 = distinct puffs)
HMUL = json.loads(os.environ.get("FV4_HMUL", "{}"))            # per-region height multiplier (calibration pass)
os.makedirs(OUT, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
rng = np.random.default_rng(1207)
MASK = np.load(W + "/his_foam.npz")["mask"]; HIS = json.load(open(W + "/his_foam.json"))
cfg = json.load(open(ROOT + "/Captures/step1_1130/build/snapshots/cfg_it541.json", encoding="utf-8"))["cfg"]
A = {a["name"]: a for a in cfg["assets"] if isinstance(a, dict) and "name" in a}
PHONE = np.array([1.3527, 2.633, 5.6678]); UPV = np.array([0.0, 1.0, 0.0]); Bm = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])      # Unity -> Blender


def apos(n):
    a = A[n]
    if "anchor" in a:
        q = a["anchor"]; return geo.track(q["s"], q["lateral"], q.get("height", 0.0), 1.0)
    return np.array(a["pos"], float)


def lat_of(P):
    """signed lateral of P from the track centreline (geo.track convention: negative = screen-left)"""
    d = np.linalg.norm(geo.CL[:, [0, 2]] - P[[0, 2]], axis=1); i = int(np.argmin(d)); i = min(i, len(geo.SEG) - 1)
    tg = (geo.CL[i + 1] - geo.CL[i]) / geo.SEG[i]; n = np.array([tg[2], 0, -tg[0]]); n /= np.linalg.norm(n)
    return float((P - geo.CL[i]) @ n)


def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 4))))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def in_hull(H, p, pad):
    # inside the convex hull grown by pad (distance to every edge line >= -pad)
    n = len(H)
    for i in range(n):
        a, b = H[i], H[(i + 1) % n]; e = b - a; nrm = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-9)
        if (p - a) @ nrm > pad: return False
    return True


# ------------------------------------------------------------------ region sources (EXISTING foam objects = footprint) + rules
def region_sources(R):
    if R == "R":
        names = [n for n in A if n.startswith("VR_FoamC1_W") or n.startswith("VR_PhoneFloorFoam_")]
        return names, [apos(n) for n in names]
    if R == "L":
        names = ["VR_FoamMound_00", "VR_FoamMound_01", "VR_FoamMound_02", "VR_FoamMound_03", "VR_FoamLeft_00", "VR_FoamLeft_01", "VR_FoamLeft_02"]
        pts = [apos(n) for n in names if n in A]
        for i in (12, 13, 14, 15, 16, 41):
            c = cfg["foam_puffs"]["clusters"][i]; pts.append(geo.track(c["s"], c["lateral"], -0.08, 1.0))
        return [n for n in names if n in A] + ["foam_puffs[12-16,41]"], pts
    if R == "BL":
        names = ["VR_FoamCorner_00", "VR_FoamCorner_01"]
        pts = [apos(n) for n in names]
        for i in (5, 40):
            c = cfg["foam_puffs"]["clusters"][i]; pts.append(geo.track(c["s"], c["lateral"], -0.05, 1.0))
        pts += [geo.track(7.2, -1.9, -0.05), geo.track(8.3, -1.25, -0.05)]
        return names + ["foam_puffs[5,40]"], pts
    if R == "D":
        names = ["VR_FoamC1_S%03d_0" % k for k in (204, 206, 208, 210, 212, 214, 216, 218, 31)] + ["VR_FoamV2_portal"]
        pts = [apos(n) for n in names[:-1]]
        # VR_FoamV2_portal bounds (Unity log): centre (-1.64, 0.34, 18.34) size (4.79, 0.51, 6.06) -> its near-door part along the left track side
        pts += [geo.track(s, l, 0.04) for s in (14.6, 15.4, 16.2) for l in (-1.5, -2.4)]
        return names, pts
    raise ValueError(R)


RULE = {  # grid spacing (m), lateral clamp, natural height range (m), radius clamp (m), max height (m), sink (m), metaball resolution
    "R": dict(sp=0.055, lat=(1.30, 9.0), rpx=(62, 135), rx=(0.06, 0.45), tower_z=3.4, nsurf=(0, 3), per_chunk=230, hmax=1.10, sink=0.04, occl=10, offscreen=True, split=[2.0, 3.6], res=[0.011, 0.02, 0.032]),
    "L": dict(sp=0.08, lat=(-9.0, -2.55), rpx=(55, 115), rx=(0.07, 0.55), tower_z=3.0, nsurf=(0, 2), per_chunk=230, hmax=1.40, sink=0.06, occl=95, offscreen=True, split=[], res=[0.026]),
    "BL": dict(sp=0.04, lat=(-9.0, -0.92), rpx=(34, 90), rx=(0.025, 0.20), tower_z=1.5, nsurf=(2, 4), per_chunk=300, hmax=0.45, sink=0.03, occl=12, offscreen=True, split=[], res=[0.009]),
    "D": dict(sp=0.10, lat=(-2.6, -1.40), rpx=(14, 34), rx=(0.08, 0.34), tower_z=8.0, nsurf=(1, 3), per_chunk=420, hmax=0.70, sink=0.03, occl=18, offscreen=False, split=[], res=[0.026]),
}


def solve_h(P, vtop):
    lo, hi = 0.0, 3.0
    if geo.proj(P + UPV * hi)[0][1] > vtop: return hi
    for _ in range(40):
        m = (lo + hi) / 2
        if geo.proj(P + UPV * m)[0][1] > vtop: lo = m
        else: hi = m
    return (lo + hi) / 2


def col_top(u, v0, occl=0):
    """walk up from v0 in his mask column u (gap tolerant; an occluded base may start up to occl px higher) -> top row, or None"""
    u = int(round(u)); v = int(min(863, round(v0)))
    if not (0 <= u < 1536) or v < 0: return None
    k = 0
    while k <= occl and not MASK[max(0, v - 2):v + 3, max(0, u - 2):u + 3].any():
        v -= 2; k += 2
    if k > occl or v < 0: return None
    last, gap = v, 0
    while v > 0:
        if MASK[v, u]: last, gap = v, 0
        else:
            gap += 1
            if gap > 8: break
        v -= 1
    return last


def lobes_for(R):
    rule = RULE[R]; names, src = region_sources(R); src = np.array(src)
    H2 = hull(src[:, [0, 2]]); ys = src[:, 1]
    x0, z0 = src[:, [0, 2]].min(0) - 0.6; x1, z1 = src[:, [0, 2]].max(0) + 0.6
    cand = []
    for x in np.arange(x0, x1, rule["sp"]):
        for z in np.arange(z0, z1, rule["sp"]):
            p2 = np.array([x, z]) + rng.uniform(-0.35, 0.35, 2) * rule["sp"]
            if not in_hull(H2, p2, 0.30): continue
            d = np.linalg.norm(src[:, [0, 2]] - p2, axis=1); w = 1 / (d + 0.05) ** 2
            P = np.array([p2[0], float((ys * w).sum() / w.sum()) - rule["sink"], p2[1]])
            lt = lat_of(P)
            if not (rule["lat"][0] <= lt <= rule["lat"][1]): continue
            cand.append(P)
    cand = np.array(cand); pr = geo.proj(cand)
    order = np.argsort(-pr[:, 2])                                   # far -> near
    cover = np.full(1536, 9999.0); kept = []
    hm = HMUL.get(R, 1.0)
    for i in order:
        P = cand[i]; u, v, z = pr[i]
        if z < 0.25: continue
        onscreen = 0 <= u < 1536 and v < 864
        vt = col_top(u, v, rule['occl']) if 0 <= u < 1536 else None
        if vt is None:
            if onscreen or not rule["offscreen"]: continue          # visible ground without his foam -> no foam here
            zp = max(0.5, float(np.linalg.norm(P - PHONE)))         # off-frame (phone-only) foam: lobes sized for the phone camera
            rp_ = rng.uniform(*rule["rpx"]); rxa = rp_ * zp / 1371.0
            if z > 0.3: rxa = min(rxa, rp_ * z / 1066.7)                 # also never oversized at the compare camera
            rxa = float(np.clip(rxa, *rule["rx"])); h = rxa * rng.uniform(1.75, 2.15)
        else:
            h_t = min(solve_h(P, vt) * hm, rule["hmax"])
            uu = int(np.clip(u, 0, 1535))
            rxa = float(np.clip(rng.uniform(*rule["rpx"]) * z / 1066.7, *rule["rx"]))   # his apparent lobe radius at this depth
            if cover[max(0, uu - 6):uu + 7].min() <= vt + 4 or v >= 864:   # column already filled by farther foam / ground below the frame -> natural height
                h = min(h_t, rxa * rng.uniform(1.75, 2.15))
            elif z < rule["tower_z"]:
                h = min(h_t, rxa * rng.uniform(1.8, 2.4))               # near: never a tower (his near foam = single big lobes)
            else:
                h = h_t
        if h < 0.03: continue
        rx = rxa if h < 2.2 * rxa else float(np.clip(0.5 * h, *rule["rx"]))
        if any(np.linalg.norm(P[[0, 2]] - q[0][[0, 2]]) < SPACE * min(rx, q[1]) for q in kept[-900:]): continue
        kept.append((P, rx, h))
        tp = geo.proj(P + UPV * h)[0]
        if 0 <= tp[0] < 1536:
            uu = int(tp[0]); cover[max(0, uu - 4):uu + 5] = np.minimum(cover[max(0, uu - 4):uu + 5], tp[1])
    # metaball elements (Unity world): main ellipsoid + cap + small surface lobes of very different sizes
    toward = -geo.FWD
    els = []
    for P, rx, h in kept:
        ry = min(0.5 * h, rx * 1.0) * rng.uniform(0.92, 1.05); cy = max(h - ry, ry * 0.35)
        dP = float((P - geo.C) @ geo.FWD)
        els.append((P + UPV * cy, (rx, ry, rx * rng.uniform(0.85, 1.15)), rng.uniform(0, 360), dP))
        yb = cy - ry * 0.9
        while yb > ry * 0.5:                                         # tall column: more lobes underneath (cloud tower, never a pillar)
            off = rng.normal(0, 0.25, 3) * rx; off[1] = 0
            rr2 = rx * rng.uniform(0.9, 1.25); els.append((P + UPV * yb + off, (rr2, ry * rng.uniform(0.8, 1.0), rr2), rng.uniform(0, 360), dP))
            yb -= ry * 1.2
        for _ in range(int(rng.integers(*RULE[R]['nsurf']))):
            r2 = rx * rng.uniform(0.3, 0.6)
            th = rng.uniform(0, 2 * math.pi); ph = rng.uniform(0.25, 1.1)
            dvec = np.array([math.cos(th) * math.cos(ph), math.sin(ph), math.sin(th) * math.cos(ph)])
            dvec = dvec + 0.35 * toward; dvec /= np.linalg.norm(dvec)
            c = P + UPV * cy + dvec * np.array([rx, ry, rx]) * 0.78
            els.append((c, (r2, r2 * rng.uniform(0.8, 1.0), r2), rng.uniform(0, 360), dP))
    return names, kept, els


# ------------------------------------------------------------------ Blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'


def to_mesh_from_mball(name, els, res):
    mb = bpy.data.metaballs.new(name); mb.resolution = res; mb.render_resolution = res; mb.threshold = FV4_THR
    ob = bpy.data.objects.new(name, mb); sc.collection.objects.link(ob)
    for c, (a, b, cc), yaw, *_ in els:
        e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = Vector(Bm @ c)
        R_ = max(a, b, cc) / KMB; e.radius = R_; e.stiffness = FV4_STIFF
        e.size_x, e.size_y, e.size_z = a / (KMB * R_), cc / (KMB * R_), b / (KMB * R_)
        e.rotation = Matrix.Rotation(math.radians(yaw), 4, 'Z').to_quaternion()
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); return me


# calibrate: visible radius of one isolated element of radius 1 (stiffness 2, threshold 0.6)
KMB = 1.0
FV4_THR = float(os.environ.get("FV4_THR", "0.1")); FV4_STIFF = float(os.environ.get("FV4_STIFF", "10"))
_m = to_mesh_from_mball("CalibBall", [(np.zeros(3), (1.0, 1.0, 1.0), 0.0)], 0.05)
_v = np.empty(len(_m.vertices) * 3); _m.vertices.foreach_get("co", _v); KMB = float(np.abs(_v).max()); bpy.data.meshes.remove(_m)
print("CHECK metaball visible radius per unit radius", round(KMB, 4))


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


KT = np.ones(3)
try:
    KT = np.array(json.load(open(ROOT + "/Captures/full_1206/recon_2125/b/brush/v9a_info.json"))["transfer_k_linear"])
except Exception as e:
    print("CHECK no transfer k", e)
info = {"tag": TAG, "kmb": KMB, "regions": {}}
chunk_objs = []
import bmesh
Lk = 0.60 * UPV - 0.62 * geo.RIGHT - 0.30 * geo.FWD; Lk /= np.linalg.norm(Lk)      # his key: upper-left, slightly from the camera side
for R in REGIONS:
    names, kept, els = lobes_for(R)
    rule = RULE[R]; edges = [-1e9] + rule["split"] + [1e9]
    rinfo = {"sources": names, "lobes": len(kept), "elements": len(els), "chunks": [], "colours": HIS["BL" if R == "BL" else R]}
    subs = []
    for j in range(len(edges) - 1):
        famj = [e for e in els if edges[j] <= e[3] < edges[j + 1]]
        if len(famj) < 3: continue
        k = int(math.ceil(len(famj) / float(rule.get("per_chunk", 230))))      # spatial sub-families (k-means on x / z) -> <= ~7.6k tris each, lobes kept
        X = np.array([[e[0][0], e[0][2]] for e in famj]); cen_ = X[np.linspace(0, len(X) - 1, k).astype(int)].copy()
        for _ in range(12):
            lab = np.argmin(((X[:, None] - cen_[None]) ** 2).sum(-1), 1)
            for q in range(k):
                if (lab == q).any(): cen_[q] = X[lab == q].mean(0)
        for q in range(k):
            f_ = [e for e, l_ in zip(famj, lab) if l_ == q]
            if len(f_) >= 3: subs.append((j, f_))
    for ci, (j, fam) in enumerate(subs):
        me = to_mesh_from_mball("FoamV4%s%d" % (R, ci), fam, rule["res"][j])
        cname = "VR_FoamV4_%s%d" % (R, ci)
        ob = bpy.data.objects.new(cname, me); sc.collection.objects.link(ob)
        ntri0 = sum(len(p.vertices) - 2 for p in me.polygons)
        if ntri0 > 7600:
            md = ob.modifiers.new("dec", 'DECIMATE'); md.ratio = 7600 / ntri0; md.use_collapse_triangulate = True
            dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me2; me = me2
        me.name = cname
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
        nv = len(me.vertices); V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        Nn = np.empty(nv * 3); me.vertices.foreach_get("normal", Nn); Nn = Nn.reshape(-1, 3)
        Vu = V @ Bm; Nu = Nn @ Bm
        bvh = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(p.vertices) for p in me.polygons])
        ymin = float(np.min([e[0][1] for e in fam]))
        dist = 1.6 * float(np.median([max(e[1]) for e in fam])); NR = 18
        dirs = rng.normal(0, 1, (NR, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        ao = np.ones(nv)
        for i in range(nv):
            n = Nu[i]; hit = 0.0
            for d in dirs:
                if d @ n < 0: d = -d
                d = 0.6 * d + 0.4 * n; d /= np.linalg.norm(d)
                r = bvh.ray_cast(Vector(V[i] + Bm @ (n * 0.002)), Vector(Bm @ d), dist)
                if r[0] is not None: hit += 1 - 0.5 * r[3] / dist
                elif d[1] < -0.05 and (ymin - Vu[i][1]) / d[1] < dist: hit += 0.8
            ao[i] = 1 - hit / NR
        ndl = Nu @ Lk; key = smooth(-0.35, 0.85, ndl); sky = 0.5 + 0.5 * Nu[:, 1]
        s_ = (0.78 * key + 0.22 * sky) * (0.12 + 0.88 * np.clip(ao, 0, 1) ** 1.6)
        vis = ((geo.C[None] - Vu) * Nu).sum(1) > 0                       # quantiles over camera-facing vertices only (what the eye sees)
        hs = rinfo["colours"]; top, mid, shd = (np.array(hs[k]) / 255.0 for k in ("top", "mid", "shadow"))
        deep = shd * 0.9 + np.array([0.02, 0.0, 0.04])                  # crease floor slightly deeper lavender than his 20 % shadow mean
        # quantile mapping to HIS tonal distribution of this region (his pixels: ~p8 deep crease, p25 shadow, p50 mid, p80+ white top)
        dz = np.maximum((Vu - geo.C) @ geo.FWD, 0.3); prj = geo.proj(Vu)
        inf = vis & (prj[:, 2] > 0.3) & (prj[:, 0] >= 0) & (prj[:, 0] < 1536) & (prj[:, 1] >= 0) & (prj[:, 1] < 864)
        wv = np.where(inf, 1.0 / dz ** 2, 0.0) if inf.sum() > 50 else np.where(vis, 1.0, 0.0) + 1e-6   # ~ screen area of what the compare camera sees
        o_s = np.argsort(s_); cw = np.cumsum(wv[o_s]); cw /= cw[-1]
        qs = np.interp(QTARGET.get(R, [0.08, 0.25, 0.5, 0.8]), cw, s_[o_s])
        col = deep[None] + (shd - deep)[None] * smooth(qs[0], qs[1], s_)[:, None]
        col = col + (mid[None] - col) * smooth(qs[1], qs[2], s_)[:, None]
        col = col + (top[None] - col) * smooth(qs[2], qs[3], s_)[:, None]
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
        for nm, cv in (("Prev", lin(np.clip(col, 0, 1))), ("Col", np.clip(lin(np.clip(col, 0, 1)) * KT[None], 0, 1))):
            ca = np.ones((len(li), 4), np.float32); ca[:, :3] = cv[li]
            me.color_attributes.new(nm, 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())
        piv_u = Vu.mean(0); piv_u[1] = float(Vu[:, 1].min())
        me.vertices.foreach_set("co", (V - Bm @ piv_u).ravel()); me.update()
        ob.matrix_world = Matrix.Translation(Vector(Bm @ piv_u))
        ntri = sum(len(p.vertices) - 2 for p in me.polygons)
        rinfo["chunks"].append({"name": cname, "pivot_unity": piv_u.round(4).tolist(), "tris": ntri, "tris_mball": ntri0, "elements": len(fam),
                                "ao_mean": round(float(ao.mean()), 3), "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FoamV4/%s_%s.fbx" % (cname, TAG)})
        chunk_objs.append(ob)
    info["regions"][R] = rinfo
    print("CHECK region", R, "lobes", len(kept), "elements", len(els), [(c["name"], c["elements"], c["tris_mball"], c["tris"], c["ao_mean"]) for c in rinfo["chunks"]],
          round(time.time() - T0, 1))

# ------------------------------------------------------------------ previews (emission of the target colours, transparent film)
mat = bpy.data.materials.new("VRM_FoamV4")
try:
    mat.use_nodes = True
except Exception:
    pass
nt = mat.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Prev"
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], o_.inputs[0])
for co in chunk_objs:
    co.data.materials.clear(); co.data.materials.append(mat)


def cam(name, pos, fwd, upv, compare=False, vfov=None):
    cd = bpy.data.cameras.new(name)
    if compare:
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0; cd.shift_y = -0.13 * 20.25 / 36.0
    else:
        cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(vfov)
    cd.clip_start, cd.clip_end = 0.05, 300.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co)
    fwd = fwd / np.linalg.norm(fwd); rg = np.cross(upv, fwd); rg /= np.linalg.norm(rg); u2 = np.cross(fwd, rg)
    rb, ub, bb = Bm @ rg, Bm @ u2, -(Bm @ fwd)
    co.matrix_world = Matrix.Translation(Vector(Bm @ pos)) @ Matrix(((rb[0], ub[0], bb[0]), (rb[1], ub[1], bb[1]), (rb[2], ub[2], bb[2]))).to_4x4()
    return co


def render(path, w, h, co, samples=8):
    sc.camera = co; sc.render.resolution_x, sc.render.resolution_y = w, h
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path, round(time.time() - T0, 1))


render(OUT + "/%s_compare_rgba.png" % TAG, 1536, 864, cam("cc", geo.C, geo.FWD, UPV, compare=True))
pp = np.array([1.3527, 2.633, 5.6678]); pl = np.array([1.9767, 0.35, 15.3838]); pu = np.array([0.0198, 0.9736, 0.2275])
render(OUT + "/%s_phone_rgba.png" % TAG, 1080, 1920, cam("cp", pp, pl - pp, pu / np.linalg.norm(pu), vfov=70.0), samples=6)
# close-up of the right bank from the compare ray
render(OUT + "/%s_closeup_rgba.png" % TAG, 900, 600, cam("cz", geo.C + np.array([0.25, 0.1, 0.6]), np.array([0.55, -0.55, 1.0]), UPV, vfov=45.0), samples=8)
if DO_EXPORT:
    for co in chunk_objs:
        co.data.materials.clear()
        m2 = bpy.data.materials.get("VRM_FoamV4_x") or bpy.data.materials.new("VRM_FoamV4_x"); co.data.materials.append(m2)
        if "Prev" in co.data.color_attributes: co.data.color_attributes.remove(co.data.color_attributes["Prev"])
        co.data.color_attributes.active_color = co.data.color_attributes["Col"]
        mw = co.matrix_world.copy(); co.matrix_world = Matrix.Identity(4)          # single object at the origin; pivot goes to the asset pos
        for o2 in sc.objects: o2.select_set(False)
        co.select_set(True); bpy.context.view_layer.objects.active = co
        path = ROOT + "/" + [c for r in info["regions"].values() for c in r["chunks"] if c["name"] == co.name][0]["fbx"]
        kw = dict(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                  axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
                  add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False, colors_type='SRGB')
        try:
            bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
        except TypeError:
            bpy.ops.export_scene.fbx(**kw)
        co.matrix_world = mw
        print("EXPORTED", path, round(os.path.getsize(path) / 1e6, 2), "MB")
json.dump(info, open(OUT + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1))
