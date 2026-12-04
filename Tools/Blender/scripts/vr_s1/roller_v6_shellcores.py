# VR_S1 opening screen - ROLLER v6 (agent blender:brush-v6, owner 2026-12-04 06:10 "big differences first": rebuild the large
# pink / turquoise / white washing brush, thick dense fluffy like his).
# NEW construction (lead): smooth rounded BAND CORES (one mesh per band = soft donut rings that touch, the hub end a rounded dome)
# meant for Unity SHELL fur (shader BWK/FurPlushO2, like the O3 mascot parts) + per-vertex data for the shells; NOT strand geometry
# (b5-b11 locks) and NOT alpha cards (c1). A hair-curve render of the SAME design (strands rooted on the cores, length = intended shell
# length) is made only as the DESIGN preview at the locked compare camera.
# Mount (gold hub + lavender disc + gold arm), root empty and axis marker = UNCHANGED from the b9 FBX (names / pivot / axis kept, the
# spin block child prefix VR_RollerV3_Brush still matches the new band meshes).
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_v6_shellcores.py roller_v6_<tag>
#   env: RV6_TAG (d1), RV6_EXPORT (1), RV6_3Q (1), RV6_L (json 5 fur lengths m), RV6_DENS (strands per clump), RV6_SP (clump spacing m)
# Coordinates: UNITY world metres, converted with B(u) = (-x, -z, y) exactly like roller_v3*.py / roller_v4_cards.py.
import bpy, bmesh, json, math, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
CAP3 = ROOT + "/Captures/vr_s1/roller_v3"
OUTC = ROOT + "/Captures/vr_s1/roller_v6"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV6"
B9_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
TAG = os.environ.get("RV6_TAG", "d1")
FBX_NAME = "VR_RollerV6_shellcores.fbx"
DO_EXPORT = os.environ.get("RV6_EXPORT", "1") == "1"
DO_3Q = os.environ.get("RV6_3Q", "1") == "1"
os.makedirs(OUTC, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
rng = np.random.default_rng(20261204)

# ------------------------------------------------------------------ locked compare camera (Unity world) = roller_v3_b9_pastel.py
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37


def proj(P):
    d = np.asarray(P, float) - C; z = float(d @ FWD)
    return (0.5 + FX * float(d @ RIGHT) / z, CY - FY * float(d @ UP) / z, z)


def B(u):
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


def Bn(a):
    a = np.asarray(a, float); return np.stack([-a[:, 0], -a[:, 2], a[:, 1]], 1)


def Un(b):
    b = np.asarray(b, float); return np.stack([-b[:, 0], b[:, 2], -b[:, 1]], 1)


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def srgb2lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ his brush = the measured fit of roller_v3 (fit_p0, whole IoU .868)
fit = json.load(open(CAP3 + "/tools/fit_p0.json"))
P_ = fit["params"]
A = nrm(fit["axis"]); H = np.array(fit["hub_point"])
RD, DD, DL, LH = P_["rd"] * 0.75, P_["dd"], P_["DL"], P_["lh"]
TB = LH + DD
EF = np.array(P_["edges"], float)                       # 6 edges: P1 | W1 | C | W2 | P2 (t from the hub point along A)
RK = np.array(P_["R"], float); MM = float(P_["m"]); MF = float(P_["mf"])
BAND_CLS = ["P", "W", "C", "W", "P"]
BAND_NAMES = ["Band0_HubPink", "Band1_White", "Band2_Cyan", "Band3_White", "Band4_FarPink"]
E1 = nrm(np.cross(UP, A)); E2 = nrm(np.cross(A, E1))
if E2[1] < 0:
    E1, E2 = -E1, -E2
FURL = np.array(json.loads(os.environ.get("RV6_L", "[0.13, 0.10, 0.11, 0.10, 0.12]")), float)   # intended shell length per band
LEAN = float(os.environ.get("RV6_LEAN", "0.30"))        # strand / shell lean away from the hub (d1 0.45 hid too much of each band)

# his band colours = approved pixel percentiles inside his colour classes (measure_bands.py -> band_colours.json), SCREEN sRGB
def _c(*v):
    return np.array(v, float) / 255.0


STOPS = [[_c(198, 77, 149), _c(243, 136, 199), _c(250, 194, 236)],     # hub pink   (root p05-20 / mid p40-60 / tip p85-98)
         [_c(226, 180, 224), _c(246, 219, 246), _c(253, 248, 252)],    # white (lavender roots)
         [_c(84, 152, 198), _c(122, 186, 224), _c(180, 240, 252)],     # cyan
         [_c(226, 180, 224), _c(246, 219, 246), _c(253, 248, 252)],    # white
         [_c(178, 92, 160), _c(236, 128, 199), _c(250, 192, 236)]]     # far pink
LABEL_RGB = {"P": (1, 0, 0), "W": (0, 1, 0), "C": (0, 0, 1)}

# ------------------------------------------------------------------ 0. scene: b9 mount + hierarchy from its FBX (names kept)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=B9_FBX)
bpy.context.view_layer.update()
objs = {o.name: o for o in bpy.data.objects}
print("CHECK b9 import objects", sorted(objs.keys()))


def world_pts(ob):
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world); return Un(co @ M[:3, :3].T + M[:3, 3])


_lay = json.load(open(ROOT + "/Captures/step1_1130/layout/v5/layout.json"))["track"]["centerline"]
_cl = np.array([(p["x"], p["y"], p["z"]) for p in _lay])
_cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_cl, axis=0), axis=1))])
T_CUT1 = 0.6814 + 0.04


def tr_of(P):
    rel = np.asarray(P, float) - H[None]; t = rel @ A
    return t, np.linalg.norm(rel - A[None] * t[:, None], axis=1)


def cl_stats(P):
    """= roller_v3_b9_pastel.py / roller_v4_cards.py cl_stats (same measure for b9 and v6)"""
    P = np.asarray(P, float)
    a2 = _cl[:-1][:, [0, 2]]; ab = _cl[1:][:, [0, 2]] - a2; sg = np.linalg.norm(np.diff(_cl, axis=0), axis=1)
    low = P[np.argsort(P[:, 1])[:6000]]
    qq = low[:, [0, 2]]
    tt = np.clip(((qq[:, None, :] - a2[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
    dd = np.linalg.norm(qq[:, None, :] - (a2[None] + tt[..., None] * ab[None]), axis=-1)
    ib = np.argmin(dd, 1); s_ = _cs[ib] + tt[np.arange(len(low)), ib] * sg[ib]; dmin = dd[np.arange(len(low)), ib]
    near = dmin < 1.2
    t_ax = (low - H[None]) @ A
    out = {"lowest_y_within_1p2m": round(float(low[near, 1].min()), 3) if near.any() else None,
           "hub_zone_lowest_y_within_1p2m": round(float(low[near & (t_ax < T_CUT1), 1].min()), 3) if (near & (t_ax < T_CUT1)).any() else None,
           "per_s_bin_lowest_y": []}
    for s0 in np.arange(8.5, 11.5, 0.5):
        m_ = near & (s_ >= s0) & (s_ < s0 + 0.5)
        if m_.any():
            out["per_s_bin_lowest_y"].append([float(s0), round(float(low[m_, 1].min()), 3)])
    ss = np.linspace(8.6, 9.8, 25)
    line = np.stack([np.interp(ss, _cs, _cl[:, 0]), np.interp(ss, _cs, _cl[:, 1]) + 0.95, np.interp(ss, _cs, _cl[:, 2])], 1)
    Ps = P if len(P) < 400000 else P[rng.choice(len(P), 400000, replace=False)]
    dl = np.full(len(Ps), 9.0)
    for i0 in range(0, len(Ps), 50000):
        dl[i0:i0 + 50000] = np.linalg.norm(Ps[i0:i0 + 50000, None, :] - line[None], axis=-1).min(1)
    out["min_dist_to_path_line_s8.6-9.8_at_+0.95m"] = round(float(dl.min()), 3)
    t_, r_ = tr_of(P)
    out["max_radius_per_t"] = [[round(float(t0), 2), round(float(r_[(t_ >= t0) & (t_ < t0 + 0.1)].max()), 3)]
                               for t0 in np.arange(0.2, 1.8, 0.1) if ((t_ >= t0) & (t_ < t0 + 0.1)).any()]
    return out


brush_names = [n for n in objs if n.startswith("VR_RollerV3_Brush")]
b9_pts = np.concatenate([world_pts(objs[n]) for n in brush_names])
CL_B9 = cl_stats(b9_pts)
print("CHECK b9 clearance", json.dumps(CL_B9))
root_e = objs["VR_RollerV3"]; marker = objs["VR_RollerV3_AxisMarker"]
mounts = [objs[n] for n in ("VR_RollerV3_Mount_Hub", "VR_RollerV3_Mount_Disc", "VR_RollerV3_Mount_Arm")]
_keep = {o.name: o.matrix_world.copy() for o in [marker] + mounts}
root_e.matrix_world = Matrix.Translation(B(H))
bpy.context.view_layer.update()
for o in [marker] + mounts:
    o.matrix_world = _keep[o.name]
bpy.context.view_layer.update()
print("CHECK root at", [round(x, 4) for x in Un(np.array([root_e.matrix_world.translation]))[0]], "hub point", H.round(4).tolist())

# ------------------------------------------------------------------ render helpers + compare camera
def set_engine():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng; return eng
        except TypeError:
            continue
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 16; return 'CYCLES'


ENG = set_engine()
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
for k, v in (("hair_type", 'STRIP'), ("hair_subdiv", 1)):
    try:
        setattr(scene.render, k, v)
    except Exception as ex:
        print("CHECK hair setting", k, ex)


def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return nt


def mat_attr_emis(m, attr):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    try:
        at.attribute_type = 'GEOMETRY'
    except Exception:
        pass
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])


def mat_simple(m, rgb, metal, rough, coat=0.0, emis=0.0):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*srgb2lin(rgb), 1)
    bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
    if emis > 0 and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (*srgb2lin(rgb), 1); bs.inputs["Emission Strength"].default_value = emis
    nt.links.new(bs.outputs[0], out.inputs[0])


def mat_flat(m, rgb):
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1)
    nt.links.new(em.outputs[0], out.inputs[0])


world = bpy.data.worlds.new("PV_World"); scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
cd = bpy.data.cameras.new("PV_CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()


def render(path, w, h, cam_obj, samples=16, transparent=False, filt=1.5):
    scene.camera = cam_obj
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    scene.render.filter_size = filt
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, round(time.time() - T0, 1), "s")


# b9 brush mask at the compare camera (to remove the old brush pixels from the it347 frame in the composite)
marker.hide_render = True; root_e.hide_render = True
mwhite = bpy.data.materials.new("PV_MaskWhite"); mat_flat(mwhite, (1, 1, 1))
for n in brush_names:
    ob = objs[n]; ob.data.materials.clear(); ob.data.materials.append(mwhite)
for ob in mounts:
    ob.hide_render = True
bg.inputs["Color"].default_value = (0, 0, 0, 1)
render(OUTC + "/b9_mask.png", 1536, 864, cam, samples=4)
for ob in mounts:
    ob.hide_render = False
for n in brush_names:
    me = objs[n].data; bpy.data.objects.remove(objs[n], do_unlink=True); bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ 1. profiles: his tip envelope, capped by b9's clearance
CAPB = [(float(a), float(b) - 0.004) for a, b in CL_B9["max_radius_per_t"]]   # b9 max radius per 0.1 m t-bin minus 4 mm
# d2: pom-line clearance made ROTATIONAL (the brush spins): distance of a (t, rho) circle to the line points = sqrt(dt^2 + drho^2)
_ss = np.linspace(8.6, 9.8, 49)
_line = np.stack([np.interp(_ss, _cs, _cl[:, 0]), np.interp(_ss, _cs, _cl[:, 1]) + 0.95, np.interp(_ss, _cs, _cl[:, 2])], 1)
LQ_T, LQ_R = tr_of(_line)
DMIN = float(CL_B9["min_dist_to_path_line_s8.6-9.8_at_+0.95m"]) + 0.002


def line_ok(t, r):
    t = np.asarray(t, float); r = np.asarray(r, float)
    d2 = (t[..., None] - LQ_T) ** 2 + (r[..., None] - LQ_R) ** 2
    return np.sqrt(d2.min(-1)) >= DMIN



def cap_bin(t):
    t = np.asarray(t, float); out = np.full(t.shape, CAPB[0][1])
    for t0, r in CAPB:
        out = np.where(t >= t0 - 1e-9, r, out)
    out = np.where(t >= CAPB[-1][0] + 0.1, CAPB[-1][1] - 0.02, out)
    return out


TG = np.arange(EF[0] - 0.12, EF[5] + 0.12, 0.002)
_cb = cap_bin(TG)
_w = 15                                                     # +- 3 cm min filter, then +- 2 cm box blur, then min with the cap again
_pad = np.pad(_cb, _w, mode='edge')
_mn = np.lib.stride_tricks.sliding_window_view(_pad, 2 * _w + 1).min(-1)
_k = np.ones(21) / 21.0
_bl = np.convolve(np.pad(_mn, 10, mode='edge'), _k, mode='valid')
CAPS = np.minimum(_bl, _cb)


def cap_s(t):
    return np.interp(t, TG, CAPS)


def band_of(t):
    return np.clip(np.searchsorted(EF[1:5], np.asarray(t, float), side='right'), 0, 4)


def r_design(t):
    t = np.asarray(t, float); bi = band_of(t)
    lo, hi = EF[bi], EF[bi + 1]
    x = np.clip((t - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    shape = 1 - (1 - MM) * (2 * x - 1) ** 2
    shape = np.where((bi == 0) & (x < 0.5), 1.0, shape)
    far = (bi == 4) & (x > 0.5)
    shape = np.where(far, np.sqrt(np.clip(1 - (1 - MF) * ((x - 0.5) / 0.5) ** 2, 0, 1)), shape)
    return RK[bi] * shape


def r_tip(t):
    return np.minimum(r_design(t), cap_s(t))


RRIM = float(r_tip(EF[0] + 0.005))


def face_t(rho):
    return TB - DL * np.clip((np.asarray(rho, float) - RD) / max(RRIM - RD, 1e-3), 0, 1) ** 1.4


def chaikin(P, it=2):
    P = np.asarray(P, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q.append(0.75 * a + 0.25 * b); Q.append(0.25 * a + 0.75 * b)
        Q.append(P[-1]); P = np.array(Q)
    return P


SN, CS = LEAN / math.sqrt(1 + LEAN ** 2), 1 / math.sqrt(1 + LEAN ** 2)


_Lg = FURL[band_of(TG)]
_Lg = np.convolve(np.pad(_Lg, 15, mode='edge'), np.ones(31) / 31.0, mode='valid')   # fur length blends over +-3 cm at band edges


def furlen(t):
    return np.interp(np.asarray(t, float), TG, _Lg)


def side_core(t, L=None):
    t = np.asarray(t, float); L = furlen(t)
    return np.maximum(r_tip(t + L * SN) - L * CS, 0.12)


def resample(P, step):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(math.ceil(s[-1] / step)), 4); u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)


# meridian polylines (t, rho) per band, consecutive bands share their edge point (no gaps)
MER = []
for b in range(5):
    L = FURL[b]; lo, hi = EF[b], EF[b + 1]
    n = max(6, int(math.ceil((hi - lo) / 0.015)))
    ts = np.linspace(lo, hi, n + 1)
    side = np.stack([ts, side_core(ts, L)], 1)
    if b == 0:                                               # hub dome: face (collar -> rim) + rounded shoulder + side
        t_s0 = lo + 0.05
        side = np.stack([np.linspace(t_s0, hi, n + 1), side_core(np.linspace(t_s0, hi, n + 1), L)], 1)
        rho_fe = float(side[0, 1]) - 0.015
        rf = np.linspace(RD - 0.012, rho_fe, 12)
        tf = np.minimum(face_t(np.minimum(rf + 0.94 * L, RRIM)) + 0.035, TB + 0.012)
        side = np.concatenate([np.stack([tf, rf], 1), side], 0)
    if b == 4:
        side = side[side[:, 0] <= hi - 0.035]
    if b == 4:                                               # far end: rounded closure toward the axis (faces away from the camera)
        tl, rl = side[-1]
        ang = np.linspace(0, math.pi / 2, 7)[1:]
        cap_pts = np.stack([tl + 0.035 * np.sin(ang), 0.04 + (rl - 0.04) * np.cos(ang)], 1)
        side = np.concatenate([side, cap_pts], 0)
    P = chaikin(side, 2)
    MER.append(resample(P, 0.012))
for b in range(4):                                            # exact shared edge points
    MER[b + 1][0] = MER[b][-1]


def mer_normals(P):
    d = np.gradient(P, axis=0); d = nrm_rows(d)
    n = np.stack([-d[:, 1], d[:, 0]], 1)                     # (n_t, n_rho): rotate tangent -90 deg
    return n


# ------------------------------------------------------------------ 2. band core meshes (+ per-vertex shell data)
NPHI = 80
PHI = np.linspace(0, 2 * math.pi, NPHI + 1)                  # seam column duplicated (UV0 u 0..1)
EP = np.cos(PHI)[:, None] * E1[None] + np.sin(PHI)[:, None] * E2[None]   # rho-hat per column (Unity)


def strand_dir(nt_, nr_, rh):
    """strand / shell direction in the meridian plane: normal + lean away from the hub; on the hub FACE mostly radial"""
    facew = smoothstep(0.3, 0.8, -nt_)
    dt = nt_ + LEAN
    dr = nr_ + 1.6 * facew
    ln = np.sqrt(dt ** 2 + dr ** 2)
    return dt / ln, dr / ln, facew


def allowed_len(t0, r0, dt, dr, L):
    """longest length <= L whose strand stays under the clearance cap (rotational, so (t, rho) suffices)"""
    ok = np.ones_like(t0, bool); best = np.zeros_like(t0)
    for f in np.linspace(0.08, 1.0, 24):
        ti, ri = t0 + dt * L * f, r0 + dr * L * f
        good = ok & (ri <= cap_s(ti) + 1e-6) & line_ok(ti, ri)
        best = np.where(good, L * f, best); ok = good
    return best


CORE = []
mat_band = []
for b in range(5):
    m_ = bpy.data.materials.get("VRM_RollerV6_" + BAND_NAMES[b]) or bpy.data.materials.new("VRM_RollerV6_" + BAND_NAMES[b])
    mat_band.append(m_)
for b in range(5):
    P = MER[b]; nm_ = mer_normals(P); M = len(P)
    t_m, r_m = P[:, 0], P[:, 1]
    V = H[None, None] + A[None, None] * t_m[:, None, None] + r_m[:, None, None] * EP[None]      # (M, NPHI+1, 3) Unity
    Nw = nm_[:, 0][:, None, None] * A[None, None] + nm_[:, 1][:, None, None] * EP[None]
    dt, dr, facew = strand_dir(nm_[:, 0], nm_[:, 1], r_m)
    theta = np.arctan2(dt, dr)                                                         # flow angle in the meridian plane
    Lt = np.where(facew > 0.5, FURL[0], furlen(t_m))
    Lok = allowed_len(t_m, r_m, dt, dr, Lt)
    # shell offset in Unity = exported normal (+ lean): check that direction too, keep the shorter
    ndt_e, ndr_e = nm_[:, 0] + 0.25 * (1 - facew), nm_[:, 1] + 1.0 * facew
    le = np.sqrt(ndt_e ** 2 + ndr_e ** 2)
    Lok2 = allowed_len(t_m, r_m, ndt_e / le, ndr_e / le, Lt)
    mask = np.clip(np.minimum(Lok, Lok2) / FURL[b], 0, 1)
    # exported normals: analytic, tilted radially on the hub face (shells there stand out radially = fibres radiating from the hub)
    Ne = nrm_rows(nm_[:, 0][:, None, None] * A[None, None] + (nm_[:, 1] + 1.0 * facew)[:, None, None] * EP[None])
    # vertex tint (RGB multiplies the shell colours): darker in the valleys between bands (root occlusion), 1 on the crests
    rel = np.clip((r_m - r_m.min()) / max(r_m.max() - r_m.min(), 1e-3), 0, 1)
    tint = 0.88 + 0.12 * rel
    if b == 0:
        tint = np.where(facew > 0.5, 0.92 + 0.08 * rel, tint)
    CORE.append(dict(P=P, n=nm_, V=V, N=Nw, Ne=Ne, theta=theta, mask=mask, tint=tint, facew=facew, dt=dt, dr=dr))
    print("CHECK band", b, BAND_NAMES[b], "pts", M, "t %.3f-%.3f" % (t_m.min(), t_m.max()), "rho %.3f-%.3f" % (r_m.min(), r_m.max()),
          "mask min %.2f mean %.2f" % (mask.min(), mask.mean()), "furL", FURL[b])


def build_band_mesh(b, d):
    Mv, Nc = d["V"].shape[0], d["V"].shape[1]
    Vb = Bn(d["V"].reshape(-1, 3)) - np.array(B(H))[None]
    faces = []
    for i in range(Mv - 1):
        for j in range(Nc - 1):
            a0 = i * Nc + j; faces.append((a0, a0 + 1, a0 + Nc + 1, a0 + Nc))
    me = bpy.data.meshes.new("VR_RollerV3_Brush_V6" + BAND_NAMES[b])
    me.from_pydata([tuple(x) for x in Vb], [], faces); me.update()
    # orientation: geometric normal must agree with the analytic outward normal
    me.calc_loop_triangles() if hasattr(me, "calc_loop_triangles") else None
    fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
    an = Bn(d["N"].reshape(-1, 3))
    fc = np.array([f[0] for f in faces])
    orient = float((fn * an[fc]).sum(1).mean())
    if orient < 0:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    print("CHECK band mesh", b, "orientation dot", round(orient, 3), "flipped" if orient < 0 else "ok")
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    ii, jj = np.divmod(np.arange(Mv * Nc), Nc)
    # UV0 = (phi / 2pi, s along the band 0..1); UV1 = (0, fur-length mask) - the shell builder writes x = shell height;
    # UV2 = (flow angle theta rad in the meridian plane: atan2(along-axis-away-from-hub, radial), band id)
    s_al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d["P"], axis=0), axis=1))]); s_al /= s_al[-1]
    uv0 = np.stack([jj / (Nc - 1), s_al[ii]], 1)
    uv1 = np.stack([np.zeros(Mv * Nc), d["mask"][ii]], 1)
    uv2 = np.stack([d["theta"][ii], np.full(Mv * Nc, float(b))], 1)
    for nm, uv in (("UVMap", uv0), ("UVFurMask", uv1), ("UVFlow", uv2)):
        lay = me.uv_layers.new(name=nm); lay.data.foreach_set("uv", uv[li].astype(np.float32).ravel())
    tint = d["tint"][ii]
    ca = np.ones((len(li), 4), np.float32); ca[:, :3] = srgb2lin(np.stack([tint] * 3, 1))[li]; ca[:, 3] = 1.0
    me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())
    root_c = 0.5 * (STOPS[b][0] + STOPS[b][1])
    pv = np.ones((len(li), 4), np.float32); pv[:, :3] = srgb2lin(np.clip(root_c[None] * tint[:, None], 0, 1))[li]
    me.color_attributes.new("PV", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", pv.ravel())
    lb = np.ones((len(li), 4), np.float32); lb[:, :3] = LABEL_RGB[BAND_CLS[b]]
    me.color_attributes.new("LB", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", lb.ravel())
    me.color_attributes.active_color = me.color_attributes["Col"]
    me.shade_smooth()
    try:
        me.normals_split_custom_set_from_vertices([tuple(x) for x in nrm_rows(Bn(d["Ne"].reshape(-1, 3)))])
    except Exception as ex:
        print("CHECK custom normals failed", ex)
    me.materials.append(mat_band[b])
    ob = bpy.data.objects.new(me.name, me); scene.collection.objects.link(ob)
    ob.parent = root_e; ob.matrix_world = Matrix.Translation(B(H))
    return ob


band_objs = [build_band_mesh(b, CORE[b]) for b in range(5)]
bpy.context.view_layer.update()
core_pts = np.concatenate([CORE[b]["V"].reshape(-1, 3) for b in range(5)])

# ------------------------------------------------------------------ 3. DESIGN preview strands (hair curves rooted on the cores)
SP = float(os.environ.get("RV6_SP", "0.034")); DENS = int(os.environ.get("RV6_DENS", "30"))
KEYL = nrm(-0.50 * RIGHT + 0.80 * UP - 0.45 * FWD)
NPT = 5
SFR = np.linspace(0, 1, NPT)
ALL_P, ALL_C, ALL_L, ALL_R = [], [], [], []
n_str = []
for b in range(5):
    d = CORE[b]; P = d["P"]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s_al = np.concatenate([[0], np.cumsum(seg)])
    w = np.concatenate([[0], np.cumsum(seg * 0.5 * (P[1:, 1] + P[:-1, 1]))])             # area CDF along the meridian
    area = 2 * math.pi * w[-1]
    ncl = int(area / SP ** 2)
    sc = np.interp(rng.uniform(0, w[-1], ncl), w, s_al); pc = rng.uniform(0, 2 * math.pi, ncl)
    per = rng.integers(int(DENS * 0.6), int(DENS * 1.3), ncl)
    ci = np.repeat(np.arange(ncl), per); ns = len(ci)
    rc = np.interp(sc, s_al, P[:, 1])
    ss = np.clip(sc[ci] + rng.normal(0, SP * 0.36, ns), 0, s_al[-1])
    ph = pc[ci] + rng.normal(0, SP * 0.36, ns) / np.maximum(rc[ci], 0.05)

    def ev(s, phi):
        t = np.interp(s, s_al, P[:, 0]); r = np.interp(s, s_al, P[:, 1])
        nt_ = np.interp(s, s_al, d["n"][:, 0]); nr_ = np.interp(s, s_al, d["n"][:, 1])
        rh = np.cos(phi)[:, None] * E1[None] + np.sin(phi)[:, None] * E2[None]
        return t, r, nt_, nr_, rh

    t0, r0, nt0, nr0, rh0 = ev(ss, ph)
    tcl, rcl, ntc, nrc, rhc = ev(sc, pc)
    dt0, dr0, fw0 = strand_dir(nt0, nr0, r0)
    dtc, drc, fwc = strand_dir(ntc, nrc, rcl)
    jit = rng.normal(0, 0.10, (ncl, 2))
    dtc, drc = dtc + jit[:, 0], drc + jit[:, 1]
    L0 = np.where(fw0 > 0.5, FURL[0], furlen(t0)) * rng.uniform(0.78, 1.12, ns)
    Lc = np.where(fwc > 0.5, FURL[0], furlen(tcl)) * rng.uniform(0.9, 1.08, ncl)
    pull = rng.uniform(0.6, 0.9, ns)
    # strand points in (t, rho) + tangent offset (phi) - own path, clump path, blended with s^1.4 toward the clump
    pts_t = np.zeros((ns, NPT)); pts_r = np.zeros((ns, NPT)); pts_ph = np.zeros((ns, NPT))
    bend = rng.uniform(0.06, 0.16, ns)
    for k, f in enumerate(SFR):
        ot = t0 + dt0 * L0 * f + bend * L0 * (f * f - f) * dr0 * 0.0
        orr = r0 + dr0 * L0 * f
        ct = tcl[ci] + dtc[ci] * Lc[ci] * f; cr = rcl[ci] + drc[ci] * Lc[ci] * f
        g = pull * f ** 1.4
        pts_t[:, k] = ot + (ct - ot) * g
        pts_r[:, k] = orr + (cr - orr) * g
        dphi = (pc[ci] - ph + math.pi) % (2 * math.pi) - math.pi
        pts_ph[:, k] = ph + dphi * g
        # slight curl: tips bend further away from the hub (soft curved fibres)
        pts_t[:, k] += bend * L0 * f * f * 0.5
    # clearance: shrink strands whose path leaves the cap
    for _ in range(12):
        bad = ((pts_r > cap_s(pts_t) + 1e-6) | ~line_ok(pts_t, pts_r)).any(1)
        if not bad.any():
            break
        base_t, base_r = pts_t[bad, :1], pts_r[bad, :1]
        pts_t[bad] = base_t + (pts_t[bad] - base_t) * 0.9; pts_r[bad] = base_r + (pts_r[bad] - base_r) * 0.9
    rh = np.cos(pts_ph)[..., None] * E1[None, None] + np.sin(pts_ph)[..., None] * E2[None, None]
    PW = H[None, None] + A[None, None] * pts_t[..., None] + pts_r[..., None] * rh                # (ns, NPT, 3) Unity
    # colour: root -> mid -> tip (his percentiles), soft key light on the strand direction, clump + strand tone jitter
    st = STOPS[b]
    cols = np.zeros((ns, NPT, 3))
    for k, f in enumerate(SFR):
        q = np.clip(f + rng.normal(0, 0.05, ns), 0, 1)[:, None]
        cols[:, k] = np.where(q < 0.62, st[0] + (st[1] - st[0]) * (q / 0.62), st[1] + (st[2] - st[1]) * ((q - 0.62) / 0.38) ** 1.3)
    Dw = nrm_rows(PW[:, -1] - PW[:, 0])
    lit = 0.90 + 0.20 * np.clip(((Dw @ KEYL) + 0.5) / 1.5, 0, 1)
    tone = (1 + rng.normal(0, 0.05, ncl))[ci] * (1 + rng.normal(0, 0.035, ns))
    cols = np.clip(cols * (lit * tone)[:, None, None], 0, 1)
    rad = np.linspace(0.0027, 0.0006, NPT)[None].repeat(ns, 0)
    ALL_P.append(PW); ALL_C.append(cols); ALL_R.append(rad); ALL_L.append(np.full(ns, b))
    n_str.append(int(ns))
    print("CHECK strands band", b, "clumps", ncl, "strands", ns, "area m2 %.2f" % area)
SPW = np.concatenate(ALL_P); SCOL = np.concatenate(ALL_C); SRAD = np.concatenate(ALL_R); SBAND = np.concatenate(ALL_L)
NS = len(SPW)
CL_V6 = cl_stats(np.concatenate([SPW.reshape(-1, 3), core_pts]))
print("CHECK v6 clearance (strand design + cores)", json.dumps(CL_V6))

hc = bpy.data.hair_curves.new("PV_V6_Strands")
hc.add_curves([NPT] * NS)
hc.position_data.foreach_set("vector", Bn(SPW.reshape(-1, 3)).astype(np.float32).ravel())
ra = hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')
ra.data.foreach_set("value", SRAD.astype(np.float32).ravel())
pvc = np.ones((NS * NPT, 4), np.float32); pvc[:, :3] = srgb2lin(SCOL.reshape(-1, 3))
hc.attributes.new("PV", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", pvc.ravel())
lbc = np.ones((NS * NPT, 4), np.float32); lbc[:, :3] = np.array([LABEL_RGB[BAND_CLS[int(b)]] for b in SBAND])[:, None, :].repeat(NPT, 1).reshape(-1, 3)
hc.attributes.new("LB", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", lbc.ravel())
m_str = bpy.data.materials.new("PV_Strands"); hc.materials.append(m_str)
o_str = bpy.data.objects.new("PV_V6_Strands", hc); scene.collection.objects.link(o_str)
print("CHECK strands total", NS, "points", NS * NPT, round(time.time() - T0, 1), "s")

# ------------------------------------------------------------------ 4. renders: preview (compare cam), 3/4 view, label
mount_mats = sorted({sl.material.name for ob in mounts for sl in ob.material_slots if sl.material})


def preview_look():
    mat_attr_emis(m_str, "PV")
    for m_ in mat_band:
        mat_attr_emis(m_, "PV")
    for nm in mount_mats:
        if "Gold" in nm:
            mat_simple(bpy.data.materials[nm], (0.95, 0.70, 0.33), 1.0, 0.30, coat=0.3, emis=0.12)
        elif "Ring" in nm:
            mat_simple(bpy.data.materials[nm], (0.52, 0.30, 0.68), 0.0, 0.35, coat=0.3, emis=0.04)
        else:
            mat_simple(bpy.data.materials[nm], (0.80, 0.56, 0.90), 0.0, 0.30, coat=0.5, emis=0.06)


def light(name, kind, loc_u, aim_u, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
    lo.location = B(loc_u); lo.rotation_euler = (B(aim_u) - B(loc_u)).to_track_quat('-Z', 'Y').to_euler()
    return lo


ctr = H + A * (0.35 * EF[5])
lights = [light("PV_Key", 'AREA', ctr + np.array([-1.6, 2.4, -2.2]), ctr, 560, 2.5, (1.0, 0.94, 0.95)),
          light("PV_Fill", 'AREA', C + np.array([0.3, 0.6, 0.0]), ctr, 260, 3.0, (0.88, 0.84, 1.0)),
          light("PV_Rim", 'AREA', ctr + np.array([1.8, 1.2, 2.6]), ctr, 450, 2.0, (0.85, 0.72, 1.0))]
preview_look()
bg.inputs["Color"].default_value = (*srgb2lin((0.16, 0.10, 0.24)), 1); bg.inputs["Strength"].default_value = 1.0
render(OUTC + "/%s_preview_rgba.png" % TAG, 1536, 864, cam, samples=16, transparent=True)
if DO_3Q:
    side = nrm(np.cross(UP, A))
    if side @ (C - ctr) < 0:
        side = -side
    p3 = H - A * 2.3 - side * 1.5 + UP * 0.45
    cd3 = bpy.data.cameras.new("PV_3Q"); cd3.lens = 30.0; cd3.sensor_fit = 'HORIZONTAL'; cd3.sensor_width = 36.0
    c3 = bpy.data.objects.new("PV_3Q", cd3); scene.collection.objects.link(c3)
    c3.location = B(p3); look_at = H + A * 0.75 + UP * 0.1
    c3.rotation_euler = (B(look_at) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(OUTC + "/%s_3q.png" % TAG, 1280, 720, c3, samples=16)
    o_str.hide_render = True
    render(OUTC + "/%s_3q_cores.png" % TAG, 1280, 720, c3, samples=8)
    o_str.hide_render = False
for lo in lights:
    lo.hide_render = True
mat_attr_emis(m_str, "LB")
for m_ in mat_band:
    mat_attr_emis(m_, "LB")
for nm in mount_mats:
    mat_flat(bpy.data.materials[nm], (1, 1, 0) if "Gold" in nm else (1, 0, 1))
bg.inputs["Color"].default_value = (0, 0, 0, 1)
render(OUTC + "/%s_label.png" % TAG, 1536, 864, cam, samples=8)
o_str.hide_render = True
render(OUTC + "/%s_label_cores.png" % TAG, 1536, 864, cam, samples=4)

# ------------------------------------------------------------------ 5. FBX (b9 mount + 5 band cores; strands = preview only, not exported)
tris = {}
for ob in band_objs + mounts:
    ob.data.calc_loop_triangles(); tris[ob.name] = len(ob.data.loop_triangles)
info = {"tag": TAG, "engine": ENG, "hub_point": H.round(4).tolist(), "axis": A.round(5).tolist(),
        "band_edges_t": EF.round(4).tolist(), "band_names": BAND_NAMES, "band_classes": BAND_CLS,
        "fit_radii_his": RK.round(4).tolist(), "fur_length_m": FURL.tolist(), "lean_tan": LEAN,
        "cap_b9_minus_4mm": CAPB, "rim_radius_face": round(RRIM, 4),
        "strands_preview": {"total": NS, "per_band": n_str, "clump_spacing_m": SP, "per_clump": DENS, "points_per_strand": NPT},
        "core_tris": tris, "clearance_b9_same_measure": CL_B9, "clearance_v6_design": CL_V6,
        "band_core_rho_range": [[round(float(CORE[b]["P"][:, 1].min()), 3), round(float(CORE[b]["P"][:, 1].max()), 3)] for b in range(5)],
        "band_mask_mean": [round(float(CORE[b]["mask"].mean()), 3) for b in range(5)],
        "projected": {"hub": [round(x, 4) for x in proj(H)[:2]], "far_end": [round(x, 4) for x in proj(H + A * EF[5])[:2]]}}
if DO_EXPORT:
    o_str.select_set(False)
    bpy.data.objects.remove(o_str, do_unlink=True)
    for ob in band_objs:
        me = ob.data
        for nm in ("PV", "LB"):
            a_ = me.color_attributes.get(nm)
            if a_ is not None:
                me.color_attributes.remove(a_)
        me.color_attributes.active_color = me.color_attributes.get("Col")
        for i, m_ in enumerate(me.materials):
            pass
    for b, m_ in enumerate(mat_band):                           # neutral export materials (Unity side assigns BWK/FurPlushO2 clones)
        mat_simple(m_, tuple(STOPS[b][1]), 0.0, 0.8)
    for ob in mounts:
        me = ob.data
        for a_ in list(me.color_attributes):
            if a_.name in ("PV", "LB"):
                me.color_attributes.remove(a_)
    bpy.ops.object.select_all(action='DESELECT')
    parts = band_objs + mounts
    for ob in [root_e, marker] + parts:
        ob.hide_render = False; ob.select_set(True)
    bpy.context.view_layer.objects.active = root_e
    path = ASSET + "/" + FBX_NAME
    kw = dict(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
              apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
              bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='OFF', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    print("EXPORTED", path, "MB", round(os.path.getsize(path) / 1e6, 2))
    ref = {ob.name: [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box] for ob in parts}
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    worst = 0.0
    for ob in bpy.data.objects:
        if ob.name in ref:
            bb = [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
            worst = max(worst, max((Vector(a) - Vector(b)).length for a, b in zip(bb, ref[ob.name])))
    names = sorted(o.name for o in bpy.data.objects)
    uvs = {o.name: [l.name for l in o.data.uv_layers] for o in bpy.data.objects if o.type == 'MESH'}
    mats = {o.name: [s.material.name for s in o.material_slots if s.material] for o in bpy.data.objects if o.type == 'MESH'}
    print("VERIFY fbx round trip worst", round(worst, 5), names, json.dumps(uvs)[:400])
    info["fbx"] = {"path": path, "MB": round(os.path.getsize(path) / 1e6, 2), "roundtrip_worst_m": round(worst, 5),
                   "objects": names, "uv_layers": uvs, "materials": mats}
json.dump(info, open(OUTC + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1), "s")
