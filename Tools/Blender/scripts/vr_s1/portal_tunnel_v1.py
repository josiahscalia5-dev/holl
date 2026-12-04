# VR_S1 opening screen - PORTAL + TUNNEL v1 (agent blender:portal-tunnel-v1, owner 2026-12-04 08:53 area 3 + area 14).
# STAGED assets only (no Unity run, no scene / config edit): built in UNITY WORLD metres, converted with B(u) = (-x, -z, y) like
# door_v3.py / roller_v6; place every FBX at pos 0 / rot 0 / scale 1.
#   A. VR_PT1_PortalBulbs.fbx  - 11 big warm glass bulbs (glass dome + hot filament core + gold socket) seated ON the it367 rim tube
#      (Generated/VR_DoorV3_RimTube.asset) at HIS measured screen positions (mid band), hidden-angle bulbs at his spacing.
#   B. VR_PT1_RimLip.fbx       - emissive warm band hugging the inner edge of the rim tube (vertex colours = glow gradient).
#   C. VR_PT1_DotRings.fbx     - slim warm dotted rings (thin gold band + many small bulbs) for s 15.7-95, built with the EXACT drum5
#      rib formula of vr2_assemble.cs at the proposed config values (so the config path and the FBX path look the same).
#   D. VR_PT1_FarGlow.fbx      - far-centre light: an additive cobalt-lavender sleeve (s 62-106) + 3 layered aperture disks at the
#      deepest visible point; UV0 encodes the BWK/LightBlob radial shape (near-fade friendly), vertex colour = preview only.
# Preview renders (EEVEE): compare cam (new opaque pieces RGBA EXR, additive glow EXR, old-ring mask) + approach cam (old vs new).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/portal_tunnel_v1.py pt1_<tag>    env PT1_TAG (r1), PT1_EXPORT (1)
import bpy, bmesh, json, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
OUTC = ROOT + "/Captures/vr_s1/portal_tunnel_v1"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/PortalTunnelV1"
DOOR_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DoorV3/VR_DoorV3.fbx"
TAG = os.environ.get("PT1_TAG", "r1")
DO_EXPORT = os.environ.get("PT1_EXPORT", "1") == "1"
os.makedirs(OUTC + "/work", exist_ok=True); os.makedirs(ASSET, exist_ok=True)
sys.path.insert(0, OUTC)
import uasset
scene = bpy.context.scene
P = json.load(open(OUTC + "/pt1_params.json"))          # design parameters (written by design notes / previous run)

# ------------------------------------------------------------------ camera (locked compare camera, Unity world)
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
DC = np.array([1.478, 1.1087, 15.6027]); DN = np.array([-0.2006, 0.0, 0.9797]); DN /= np.linalg.norm(DN)


def projN(Pp, cam=C):
    d = np.asarray(Pp, float) - cam; z = d @ FWD
    return np.stack([(0.5 + FX * (d @ RIGHT) / z) * 1536, (CY - FY * (d @ UP) / z) * 864, z], -1)


def Bn(a):
    a = np.asarray(a, float); return np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def srgb2lin(c):
    c = np.asarray(c, float) / 255.0 if np.max(c) > 1.0 else np.asarray(c, float)
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def make_obj(name, V, F, col=None, uv=None, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in Bn(V)], [], [tuple(int(i) for i in f) for f in F])
    me.update()
    if col is not None:
        ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        c4 = np.ones((len(V), 4)); c4[:, :col.shape[1]] = col
        ca.data.foreach_set("color", c4.ravel().astype(np.float32))
    if uv is not None:
        ul = me.uv_layers.new(name="UVMap")
        li = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", li)
        ul.data.foreach_set("uv", np.asarray(uv, np.float32)[li].ravel())
    ob = bpy.data.objects.new(name, me); (coll or scene.collection).objects.link(ob)
    return ob


def sphere(c, r, nu=10, nv=7):
    V = [c + r * np.array([0, 0, 0])]; V = []
    for i in range(nv + 1):
        a = math.pi * i / nv
        for j in range(nu):
            b = 2 * math.pi * j / nu
            V.append(c + r * np.array([math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)]))
    F = []
    for i in range(nv):
        for j in range(nu):
            a0 = i * nu + j; a1 = i * nu + (j + 1) % nu; F.append((a0, a1, a1 + nu, a0 + nu))
    return np.array(V), F


def torus(c, n, R, r, nu=16, nv=6):
    n = n / np.linalg.norm(n); e1 = np.cross(n, [0, 1, 0] if abs(n[1]) < 0.9 else [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    V = []
    for i in range(nu):
        a = 2 * math.pi * i / nu; d = e1 * math.cos(a) + e2 * math.sin(a)
        for j in range(nv):
            b = 2 * math.pi * j / nv; V.append(c + d * (R + r * math.cos(b)) + n * (r * math.sin(b)))
    F = [(i * nv + j, i * nv + (j + 1) % nv, ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j) for i in range(nu) for j in range(nv)]
    return np.array(V), F


def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(v); F += [tuple(i + o for i in q) for q in f]; o += len(v)
    return np.concatenate(V), F


# ------------------------------------------------------------------ 1. it367 context geometry (read-only, Generated/*.asset)
ctx = bpy.data.collections.new("CTX"); scene.collection.children.link(ctx)
CTX = {}
for k in range(6):
    sfx = "" if k == 0 else "_c%d" % k
    for base in ("VRD3_Drum5_Wall", "VRD3_Drum5_Ribs", "VRD3_Drum5_Slots", "VRD3_Drum5_BulbsGold"):
        try:
            m = uasset.load(base + sfx)
        except Exception:
            continue
        F = m["idx"]; col = m.get("col")
        if base.endswith("Ribs"):                     # split gold (G) rib tubes from violet (M) ribs by vertex colour
            g = (col[:, 0] > 1.6 * col[:, 2]) & (col[:, 0] > 0.2)
            fg = g[F].all(1)
            CTX[base + "G" + sfx] = make_obj(base + "G" + sfx, m["pos"], F[fg], col, coll=ctx)
            CTX[base + "M" + sfx] = make_obj(base + "M" + sfx, m["pos"], F[~fg], col, coll=ctx)
        else:
            CTX[base + sfx] = make_obj(base + sfx, m["pos"], F, col, coll=ctx)
tube_m = uasset.load("VR_DoorV3_RimTube")
CTX["RimTube"] = make_obj("VR_DoorV3_RimTube", tube_m["pos"], tube_m["idx"], coll=ctx)
before = set(bpy.data.objects.keys())
bpy.ops.import_scene.fbx(filepath=DOOR_FBX)
door_objs = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before if bpy.data.objects[n].type == 'MESH']
for ob in door_objs:
    for c_ in list(ob.users_collection):
        c_.objects.unlink(ob)
    ctx.objects.link(ob)
print("CHECK door objs", sorted(o.name for o in door_objs))
# drum axis (fitted per wall row: centre, radius, s) from the measurement step
ax = np.load(OUTC + "/work/geo.npz")["axis"].astype(float)     # cols x y z R s
AXS = ax[:, 4]


def axis_at(s):
    i = np.clip(np.searchsorted(AXS, s), 1, len(AXS) - 1); t = (s - AXS[i - 1]) / max(1e-6, AXS[i] - AXS[i - 1])
    c = ax[i - 1, :3] * (1 - t) + ax[i, :3] * t; Rr = ax[i - 1, 3] * (1 - t) + ax[i, 3] * t
    fw = ax[i, :3] - ax[i - 1, :3]; fw[1] = 0; fw /= np.linalg.norm(fw)
    rt = np.cross(UP, fw); rt /= np.linalg.norm(rt)
    return c, Rr, rt, fw


def rad5base(s):
    return 2.1 + 0.07 * float(smooth(37, 41, s))


# ------------------------------------------------------------------ 2A. portal bulbs on the rim tube at HIS screen positions
new = bpy.data.collections.new("NEW"); scene.collection.children.link(new)
TP = tube_m["pos"].reshape(241, 29, 3); TN = tube_m["nrm"].reshape(241, 29, 3)
used = np.zeros(len(tube_m["pos"]), bool); used[tube_m["idx"].ravel()] = True
row_ok = used.reshape(241, 29).all(1)
TPP = projN(TP.reshape(-1, 3)).reshape(241, 29, 3)
PC = projN(DC)[:2]
his = [b for b in json.load(open(OUTC + "/work/m2_base.json"))["approved"]["bulbs"] if b["r_eq"] >= P["bulbs"]["min_req_px"]]
fit = []
for b in his:
    d = np.hypot(TPP[..., 0] - b["x"], TPP[..., 1] - b["y"]); d[~row_ok] = 1e9; d[:, :P["bulbs"]["it_min"]] = 1e9; d[:, P["bulbs"]["it_max"] + 1:] = 1e9
    ia, it = np.unravel_index(np.argmin(d), d.shape); fit.append((b["ang"], int(ia), int(it), round(float(d[ia, it]), 1)))
print("CHECK bulb fit (img ang, row, phi idx, px err)", fit)
step = P["bulbs"]["spacing_deg"]; a0 = P["bulbs"]["anchor_deg"]
it_med = int(np.median([f[2] for f in fit]))
img_ang_row = (np.degrees(np.arctan2(-(TPP[:, it_med, 1] - PC[1]), TPP[:, it_med, 0] - PC[0])) + 360) % 360
slots = []
for k in range(int(round(360 / step))):
    ang = (a0 + k * step) % 360
    near = [f for f in fit if min(abs(f[0] - ang), 360 - abs(f[0] - ang)) < step * 0.45]
    if near:
        slots.append(("his", near[0][0], near[0][1], near[0][2])); continue
    dd = np.minimum(abs(img_ang_row - ang), 360 - abs(img_ang_row - ang)); dd[~row_ok] = 1e9
    ia = int(np.argmin(dd))
    if dd[ia] < 2.0 and row_ok[max(0, ia - 3):ia + 4].all():
        slots.append(("fill", round(ang, 1), ia, it_med))
print("CHECK bulb slots", slots)
rb_, rc_, rs_, rs_r, rs_w = P["bulbs"]["glass_r"], P["bulbs"]["core_r"], P["bulbs"]["socket_R"], P["bulbs"]["socket_r"], P["bulbs"]["lift"]
glass, core, sock, bulb_pts = [], [], [], []
YMIN = P["water_cut_y"]
slots = [q for q in slots if TP[q[2], q[3]][1] > YMIN]
for kind, ang, ia, it in slots:
    p0 = TP[ia, it]; n0 = TN[ia, it] / np.linalg.norm(TN[ia, it])
    c0 = p0 + n0 * rs_w
    glass.append(sphere(c0, rb_, 12, 8)); core.append(sphere(c0 + n0 * 0.01, rc_, 8, 5)); sock.append(torus(p0 + n0 * 0.006, n0, rs_, rs_r, 16, 6))
    bulb_pts.append({"kind": kind, "img_ang": ang, "row": ia, "phi_idx": it, "centre_unity": np.round(c0, 4).tolist(), "normal": np.round(n0, 4).tolist(),
                     "px": np.round(projN(c0)[:2], 1).tolist()})
o_glass = make_obj("VR_PT1_BulbGlass", *merge(glass), coll=new)
o_core = make_obj("VR_PT1_BulbCores", *merge(core), coll=new)
o_sock = make_obj("VR_PT1_BulbSockets", *merge(sock), coll=new)
# clearance: every new door vertex must stay outside the free opening (min radius of the tube inner edge) and in front of the throat
allv = np.concatenate([merge(glass)[0], merge(core)[0], merge(sock)[0]])
dd_ = allv - DC; rad_ = np.linalg.norm(dd_ - np.outer(dd_ @ DN, DN), axis=1)
tub = tube_m["pos"] - DC; tub_r = np.linalg.norm(tub - np.outer(tub @ DN, DN), axis=1)
CLR = {"door_new_min_radius_m": round(float(rad_.min()), 4), "rim_tube_min_radius_m": round(float(tub_r.min()), 4)}

# ------------------------------------------------------------------ 2B. rim lip: emissive band on the inner side of the tube
LP = P["lip"]; its = list(range(LP["it0"], LP["it1"] + 1))
LV, LC, LF = [], [], []
rows = [ia for ia in range(241) if row_ok[ia]]
stops = np.array(LP["stops_it"], float); cols = srgb2lin(np.array(LP["stops_rgb"], float))
for ia in range(241):
    for it in its:
        n0 = TN[ia, it] / np.linalg.norm(TN[ia, it]); LV.append(TP[ia, it] + n0 * LP["offset"])
        c_ = np.array([np.interp(it, stops, cols[:, k]) for k in range(3)]); LC.append(c_ * LP["gain"])
W = len(its)
for ia in range(240):
    if not (row_ok[ia] and row_ok[ia + 1]) or min(TP[ia, its, 1].min(), TP[ia + 1, its, 1].min()) < P["water_cut_y"]:
        continue
    for j in range(W - 1):
        a = ia * W + j; LF.append((a, a + W, a + W + 1, a + 1))
o_lip = make_obj("VR_PT1_RimLip", np.array(LV), LF, np.array(LC), coll=new)

# ------------------------------------------------------------------ 2C. slim dotted rings (exact drum5 G-rib formula, proposed values)
RG = P["rings"]; ra, rb2 = -28.0, 208.0
ring_rows = []


def build_rings(nphi, nb, bi, bj, ck_lo, ck_hi):
    BV, BF, BC, UV_, UF = [], [], [], [], []
    for q in RG["list"]:
        if not (ck_lo <= q["s"] < ck_hi):
            continue
        c, Rr, rt, fw = axis_at(q["s"]); rk = Rr / rad5base(q["s"]); r = q["r"] * rk; tube = q["tube"]
        b0 = len(BV); pitch = 360.0 / q["bulbs"]
        for i in range(nphi + 1):
            th = math.radians(ra + (rb2 - ra) * i / nphi); d = rt * math.cos(th) + UP * math.sin(th); pc = c + d * r
            for b in range(nb + 1):
                be = 2 * math.pi * b / nb; nr = d * math.cos(be) + fw * math.sin(be); BV.append(pc + nr * tube)
                k = np.clip(0.5 + 0.5 * (0.6 * -math.sin(be) + 0.5 * -math.cos(be)) + 0.12 * d[1], 0, 1); k = k * k * (3 - 2 * k)
                BC.append(srgb2lin(RG["band_shade"]) * (1 - k) + srgb2lin(RG["band_lit"]) * k)
        for i in range(nphi):
            for b in range(nb):
                a = b0 + i * (nb + 1) + b; e = a + nb + 1; BF.append((a, e, e + 1, a + 1))
        th = ra
        while th <= rb2 + 1e-6:
            d = rt * math.cos(math.radians(th)) + UP * math.sin(math.radians(th))
            pc = c + d * (r - tube * 0.62) - fw * (tube * 0.72)
            v, f = sphere(pc, q["bulb_r"], bj, bi); UF.append((len(UV_), f)); UV_.append(v); th += pitch
        ring_rows.append({"s": q["s"], "r_m": round(r, 4), "tube": tube, "bulbs_on_arc": int((rb2 - ra) / pitch) + 1, "bulb_r": q["bulb_r"],
                          "min_radius_m": round(r - tube - 0.0, 4), "px_radius_vert": round(float(projN(c)[1] - projN(c + UP * r)[1]), 1)})
    bv = merge([(v, f) for (_, f), v in zip(UF, UV_)]) if UV_ else (np.zeros((0, 3)), [])
    return (np.array(BV), BF, np.array(BC)), bv


ring_objs = []
CK = [15.7, 35.0, 55.0, 75.0, 95.0]
for k in range(4):
    (bv, bf, bc), (uv_, uf) = build_rings(RG["nphi"], RG["nb"], RG["bulb_i"], RG["bulb_j"], CK[k], CK[k + 1])
    if len(bv):
        ring_objs.append(make_obj("VR_PT1_DotRingBand_c%d" % k, bv, bf, bc, coll=new))
        ring_objs.append(make_obj("VR_PT1_DotRingBulbs_c%d" % k, uv_, uf, coll=new))
print("CHECK rings", ring_rows)

# ------------------------------------------------------------------ 2D. far glow: additive sleeve + aperture disks (LightBlob UV shape)
FG = P["far"]; glow_objs = []
sv, sf, suv, sc = [], [], [], []
ss = np.linspace(FG["sleeve_s0"], FG["sleeve_s1"], 70); ths = np.linspace(FG["sleeve_th0"], FG["sleeve_th1"], 48)
for s in ss:
    c, Rr, rt, fw = axis_at(min(s, AXS[-1])) if s <= AXS[-1] else axis_at(AXS[-1])
    if s > AXS[-1]:
        c = c + fw * (s - AXS[-1])
    kk = 1.0 - float(smooth(FG["sleeve_s0"], FG["sleeve_full_s"], s))       # 0 = full, 1 = none (LightBlob radial r)
    a_ = 1.0 - float(smooth(0.0, 1.0, kk))
    for th in ths:
        d = rt * math.cos(math.radians(th)) + UP * math.sin(math.radians(th)); sv.append(c + d * (Rr - FG["sleeve_inset"]))
        suv.append((0.5 + 0.5 * kk, 0.5)); sc.append(srgb2lin(FG["sleeve_rgb"]) * FG["sleeve_strength"] * a_)
nt_ = len(ths)
for i in range(len(ss) - 1):
    for j in range(nt_ - 1):
        a = i * nt_ + j; sf.append((a, a + 1, a + nt_ + 1, a + nt_))
glow_objs.append(make_obj("VR_PT1_FarSleeve", np.array(sv), sf, np.array(sc), np.array(suv), coll=new))
# deepest visible point through the opening: ray cast over the tunnel box against the context geometry
dg = bpy.context.evaluated_depsgraph_get()
best = (0, None, None)
for yy in range(250, 345, 3):
    for xx in range(1200, 1380, 3):
        dirc = FWD + RIGHT * ((xx / 1536 - 0.5) / FX) - UP * ((yy / 864 - CY) / FY); dirc /= np.linalg.norm(dirc)
        hit, loc, nrm_, idx_, ob_, mw_ = scene.ray_cast(dg, Vector(tuple(Bn(C))), Vector(tuple(Bn(dirc))), distance=400.0)
        if hit:
            dd = (Vector(loc) - Vector(tuple(Bn(C)))).length
            if dd > best[0]:
                best = (dd, (xx, yy), ob_.name)
print("CHECK deepest visible", best)
DEEP = {"dist_m": round(best[0], 2), "px": best[1], "object": best[2]}
xx, yy = best[1]
dirc = FWD + RIGHT * ((xx / 1536 - 0.5) / FX) - UP * ((yy / 864 - CY) / FY); dirc /= np.linalg.norm(dirc)
core_c = C + dirc * best[0] * FG["core_frac"]
e1 = np.cross(dirc, UP); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, dirc)
for li, L in enumerate(FG["layers"]):
    V, F_, UVd, CC = [], [], [], []
    nr_, na_ = 14, 40
    cl = core_c - dirc * (0.4 * li)                    # nearer layers slightly in front
    for i in range(nr_ + 1):
        rr = i / nr_
        for j in range(na_):
            a = 2 * math.pi * j / na_; V.append(cl + (e1 * math.cos(a) + e2 * math.sin(a)) * L["radius"] * rr)
            UVd.append((0.5 + 0.5 * rr * math.cos(a), 0.5 + 0.5 * rr * math.sin(a)))
            al = (1.0 - float(smooth(1.0 - L["softness"], 1.0, rr))) ** L["core"]
            CC.append(srgb2lin(L["rgb"]) * L["strength"] * al)
    for i in range(nr_):
        for j in range(na_):
            a = i * na_ + j; b = i * na_ + (j + 1) % na_; F_.append((a, b, b + na_, a + na_))
    glow_objs.append(make_obj("VR_PT1_FarCore%d" % li, np.array(V), F_, np.array(CC), np.array(UVd), coll=new))
FARC = {"core_centre_unity": np.round(core_c, 3).tolist(), "core_px": np.round(projN(core_c)[:2], 1).tolist(), "deep": DEEP}
print("CHECK far core", FARC)

# ------------------------------------------------------------------ 3. preview materials + renders
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng; break
    except TypeError:
        continue
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
world = bpy.data.worlds.new("W"); scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bgn = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
bgn.inputs["Color"].default_value = (0, 0, 0, 1)


def mat_new(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return m, nt


def mat_emis_attr(name, gain=1.0, additive=False, sat=1.0, dist_glow=None):
    m, nt = mat_new(name); out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    src = at.outputs["Color"]
    if sat != 1.0:
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; nt.links.new(src, hs.inputs["Color"]); src = hs.outputs[0]
    if dist_glow is not None:                         # VRBakedDistGlow: col * (1 + G * mul * kd) + G * add * kd, kd = smoothstep(d0, d1, dcam)^2
        G, mul, add, d0, d1 = dist_glow
        cd = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs[1].default_value = d0; mr.inputs[2].default_value = d1; nt.links.new(cd.outputs["View Distance"], mr.inputs[0])
        sq = nt.nodes.new("ShaderNodeMath"); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0; nt.links.new(mr.outputs[0], sq.inputs[0])
        k1 = nt.nodes.new("ShaderNodeMix"); k1.data_type = 'RGBA'; k1.blend_type = 'MULTIPLY'; k1.inputs["Factor"].default_value = 1.0
        g1 = nt.nodes.new("ShaderNodeMix"); g1.data_type = 'RGBA'; g1.blend_type = 'MIX'
        nt.links.new(sq.outputs[0], g1.inputs["Factor"]); g1.inputs["A"].default_value = (1, 1, 1, 1)
        g1.inputs["B"].default_value = (1 + G[0] * mul, 1 + G[1] * mul, 1 + G[2] * mul, 1)
        nt.links.new(src, k1.inputs["A"]); nt.links.new(g1.outputs["Result"], k1.inputs["B"])
        ad = nt.nodes.new("ShaderNodeMix"); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; nt.links.new(sq.outputs[0], ad.inputs["Factor"])
        nt.links.new(k1.outputs["Result"], ad.inputs["A"]); ad.inputs["B"].default_value = (G[0] * add, G[1] * add, G[2] * add, 1)
        src = ad.outputs["Result"]
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = gain; nt.links.new(src, em.inputs["Color"])
    if additive:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); adds = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(em.outputs[0], adds.inputs[0]); nt.links.new(tr.outputs[0], adds.inputs[1]); nt.links.new(adds.outputs[0], out.inputs[0])
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mat_flat(name, rgb_lin, strength=1.0):
    m, nt = mat_new(name); out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb_lin, 1); em.inputs["Strength"].default_value = strength; nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mat_gold(name, lit, shade, gain=1.0):
    # facing-ratio gold (view-dependent sheen like VR gold): Layer Weight facing -> lerp shade..lit, emission only
    m, nt = mat_new(name); out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs["A"].default_value = (*srgb2lin(lit), 1); mx.inputs["B"].default_value = (*srgb2lin(shade), 1)
    nt.links.new(lw.outputs["Facing"], mx.inputs["Factor"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = gain; nt.links.new(mx.outputs["Result"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def assign(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)


# new pieces
assign(o_glass, mat_flat("PV_BulbGlass", srgb2lin(P["bulbs"]["glass_rgb"]), P["bulbs"]["glass_strength"]))
assign(o_core, mat_flat("PV_BulbCore", srgb2lin(P["bulbs"]["core_rgb"]), P["bulbs"]["core_strength"]))
assign(o_sock, mat_gold("PV_Socket", (255, 215, 140), (205, 130, 60)))
assign(o_lip, mat_emis_attr("PV_Lip", 1.0))
for ob in ring_objs:
    if "Band" in ob.name:
        assign(ob, mat_emis_attr("PV_RingBand", RG["band_gain"]))
    else:
        assign(ob, mat_flat("PV_RingBulb", srgb2lin(RG["bulb_rgb"]), RG["bulb_strength"]))
for ob in glow_objs:
    assign(ob, mat_emis_attr("PV_Glow_" + ob.name, 1.0, additive=True))
# context (approach view approximations of the Unity materials)
mw_open = mat_emis_attr("PV_WallOpen", 0.82, sat=1.55, dist_glow=((0.74, 0.7, 1.0), 8.0, 0.5, 50.0, 105.0))
mw_ribs = mat_emis_attr("PV_RibsOpen", 0.70, sat=1.35, dist_glow=((0.74, 0.7, 1.0), 8.0, 0.5, 50.0, 105.0))
mw_base = mat_emis_attr("PV_WallBase", 1.0, dist_glow=((1.0, 0.78, 1.0), 8.0, 0.5, 50.0, 105.0))
m_oldbulb = mat_flat("PV_OldBulb", srgb2lin((255, 200, 140)), 3.0)
m_tube = mat_gold("PV_RimGold", (246, 196, 112), (196, 110, 40), 1.0)
m_throat = mat_flat("PV_Throat", srgb2lin((88, 46, 160)), 1.0)
for nm, ob in CTX.items():
    if ob.name.startswith("VRD3"):
        ck = int(ob.name.split("_c")[-1]) if "_c" in ob.name else 0
        if "BulbsGold" in ob.name:
            assign(ob, m_oldbulb)
        elif "Ribs" in ob.name:
            assign(ob, mw_ribs if ck <= 3 else mw_base)
        else:
            assign(ob, mw_open if (ck <= 3 and "Wall" in ob.name) else mw_base)
assign(CTX["RimTube"], m_tube)
for ob in door_objs:
    has_col = len(ob.data.color_attributes) > 0
    if has_col:
        ob.data.color_attributes.active_color = ob.data.color_attributes[0]
        nmc = ob.data.color_attributes[0].name
        m = mat_emis_attr("PV_Door_" + ob.name, 1.0); m.node_tree.nodes["Attribute"].attribute_name = nmc
    elif "Bulb" in ob.name:
        m = m_oldbulb
    elif "Rim" in ob.name:
        m = m_tube
    else:
        m = m_throat
    assign(ob, m)
door_by = {o.name: o for o in door_objs}
old_door_bulbs = [o for o in door_objs if o.name.startswith("VRDR3_Bulbs")]
hidden_door = [o for o in door_objs if o.name.startswith("VRDR3_RimFront") or o.name.startswith("VRDR3_Star")]

cd = bpy.data.cameras.new("CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 400.0
cam = bpy.data.objects.new("CompareCam", cd); scene.collection.objects.link(cam)
rb3, ub3, bb3 = Vector(tuple(Bn(RIGHT))), Vector(tuple(Bn(UP))), -Vector(tuple(Bn(FWD)))
ROT = Matrix(((rb3.x, ub3.x, bb3.x), (rb3.y, ub3.y, bb3.y), (rb3.z, ub3.z, bb3.z))).to_4x4()
cam.matrix_world = Matrix.Translation(Vector(tuple(Bn(C)))) @ ROT
CA = C + (DC - C) / np.linalg.norm(DC - C) * P["approach_m"]
cam2 = bpy.data.objects.new("ApproachCam", cd); scene.collection.objects.link(cam2)
LA_ = axis_at(P["approach_look_s"])[0]; fa = (LA_ - CA) / np.linalg.norm(LA_ - CA); ra_ = np.cross(fa, UP); ra_ = -ra_ / np.linalg.norm(ra_) if np.dot(np.cross(fa, UP), RIGHT) < 0 else ra_ / np.linalg.norm(ra_)
ua_ = np.cross(ra_, fa)
r3, u3, b3 = Vector(tuple(Bn(ra_))), Vector(tuple(Bn(ua_))), -Vector(tuple(Bn(fa)))
cam2.matrix_world = Matrix.Translation(Vector(tuple(Bn(CA)))) @ Matrix(((r3.x, u3.x, b3.x), (r3.y, u3.y, b3.y), (r3.z, u3.z, b3.z))).to_4x4()


def setvis(show, holdout):
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        ob.hide_render = ob not in show and ob not in holdout
        ob.is_holdout = ob in holdout


def render(path, cam_obj, w=1536, h=864, exr=True, transparent=True, samples=8):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.film_transparent = transparent
    st = scene.render.image_settings
    if exr:
        st.file_format = 'OPEN_EXR'; st.color_depth = '16'; st.color_mode = 'RGBA'
    else:
        st.file_format = 'PNG'; st.color_mode = 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if exr:
        img = bpy.data.images.load(path); a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1]
        np.save(path.replace(".exr", ".npy"), a); bpy.data.images.remove(img)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


ctx_ribG = [o for n, o in CTX.items() if "RibsG" in n]
ctx_oldbulb = [o for n, o in CTX.items() if "BulbsGold" in n]
ctx_keep = [o for o in ctx.objects if o.type == 'MESH' and o not in ctx_ribG + ctx_oldbulb + old_door_bulbs + hidden_door]
NEW_OPQ = [o_glass, o_core, o_sock, o_lip] + ring_objs
W_ = OUTC + "/work/" + TAG
setvis(NEW_OPQ, ctx_keep); render(W_ + "_new.exr", cam)
setvis(glow_objs, ctx_keep + NEW_OPQ); render(W_ + "_glow.exr", cam)
mo = mat_flat("PV_MaskWhite", (1, 1, 1), 1.0)
saved = {o.name: list(o.data.materials) for o in ctx_ribG + ctx_oldbulb}
for o in ctx_ribG + ctx_oldbulb:
    assign(o, mo)
setvis(ctx_ribG + ctx_oldbulb, ctx_keep); render(W_ + "_oldmask.exr", cam, samples=1)
for o in ctx_ribG + ctx_oldbulb:
    o.data.materials.clear(); [o.data.materials.append(m) for m in saved[o.name]]
# approach view: full Blender approximation, OLD (it367 parts) vs NEW (PT1)
for o in scene.objects:
    o.is_holdout = False
setvis(ctx_keep + ctx_ribG + ctx_oldbulb + old_door_bulbs, []); bgn.inputs["Color"].default_value = (*srgb2lin((40, 22, 70)), 1)
render(W_ + "_app_old.exr", cam2, transparent=False, samples=12)
render(W_ + "_cmp_old.exr", cam, transparent=False, samples=8)
WG = P["far"]["wall_glow"]
mw_far_new = mat_emis_attr("PV_WallFarNew", 0.82, sat=1.55, dist_glow=(tuple(WG[:3]), WG[3], WG[4], 50.0, 105.0))
far_walls = [o for n, o in CTX.items() if n.startswith("VRD3") and ("Wall" in n or "RibsM" in n) and any(n.endswith("_c%d" % k) for k in (2, 3, 4, 5))]
saved_far = {o.name: list(o.data.materials) for o in far_walls}
for o in far_walls:
    assign(o, mw_far_new)
setvis(ctx_keep + NEW_OPQ + glow_objs, []); render(W_ + "_app_new.exr", cam2, transparent=False, samples=12)
setvis(ctx_keep + NEW_OPQ + glow_objs, []); render(W_ + "_cmp_new.exr", cam, transparent=False, samples=8)
for o in far_walls:
    o.data.materials.clear(); [o.data.materials.append(m) for m in saved_far[o.name]]

# ------------------------------------------------------------------ 4. info + FBX export (staged, Unity world via B())
tris = {}
for ob in NEW_OPQ + glow_objs:
    ob.data.calc_loop_triangles(); tris[ob.name] = len(ob.data.loop_triangles)
ringv = np.concatenate([np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices]) for ob in ring_objs])
ringU = np.stack([-ringv[:, 0], ringv[:, 2], -ringv[:, 1]], 1)
rmin = []
for p_ in ringU[::7]:
    s_i = np.argmin(np.linalg.norm(ax[:, :3] - p_, axis=1)); rmin.append(np.linalg.norm(p_ - ax[s_i, :3]))
CLR["rings_min_radius_from_axis_m"] = round(float(np.min(rmin)), 4)
info = {"tag": TAG, "bulbs": bulb_pts, "bulb_fit": fit, "rings": ring_rows, "far": FARC, "clearance": CLR, "tris": tris,
        "approach_cam_unity": np.round(CA, 3).tolist(), "elapsed_s": round(time.time() - T0, 1)}
if DO_EXPORT:
    groups = {"VR_PT1_PortalBulbs.fbx": [o_glass, o_core, o_sock], "VR_PT1_RimLip.fbx": [o_lip],
              "VR_PT1_DotRings.fbx": ring_objs, "VR_PT1_FarGlow.fbx": glow_objs}
    info["fbx"] = {}
    for fn, obs in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:
            o.hide_render = False; o.hide_set(False); o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        path = ASSET + "/" + fn
        kw = dict(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                  axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                  use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='LINEAR')
        try:
            bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
        except TypeError:
            bpy.ops.export_scene.fbx(**kw)
        info["fbx"][fn] = {"objects": [o.name for o in obs], "MB": round(os.path.getsize(path) / 1e6, 3)}
        print("EXPORTED", path, info["fbx"][fn])
json.dump(info, open(OUTC + "/work/%s_info.json" % TAG, "w"), indent=1)
print("DONE", TAG, round(time.time() - T0, 1), "s", json.dumps(CLR))
