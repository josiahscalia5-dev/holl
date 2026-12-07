# VR_S1 opening - GOLD ENTRANCE RIM v2 = his BROAD FLAT BEVELLED BAND (specialist B2, recon batch 2, lead 4aa64a05; owner 2026-12-06 21:25).
# His entrance rim (approved frame f0000) = one smooth broad flat gold band with rounded bevelled edges and the warm bulbs set into its middle.
# Unity it541 = round swept tube VRDR3_RimTube (rin 1.537, half width 0.13, depth 0.149, back plane +0.160 on the axis) + the inner gold lip
# VR_PT1_RimLip. Measured on his frame (radial profile at the axial plane -0.10, clean arcs 20-50 / 60-130 / 175-200 deg; rim/polar.py):
# dark inner bevel 1.37-1.45, bright flat face 1.47-1.63 (sRGB ~241,186,102), pale outer bevel 1.65-1.70, bulbs ~1.55 (= face centre).
# Build: one swept band around the SAME centre / axis (door_rim_grow centre [1.478, 1.1087, 15.6027], axis [-0.2006, 0, 0.9797]): rounded-rectangle
# cross-section (flat front face, rounded bevels, sides back to the old back plane), inner edge never inside the RimLip's inner radius (opening
# clearance kept), front face just behind the VR_PT1_PortalBulbs cores (bulbs stay proud), his colours baked per profile zone (BWK/VRBaked).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/rim_v2_band.py rim_v2_<tag>   (env RV2_TAG, RV2_EXPORT, RV2_RI, RV2_RO, RV2_FRONT)
import bpy, json, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"; W = ROOT + "/Captures/full_1206/recon_2125/batch2/b"
sys.path.insert(0, W); import geo  # noqa: E402
OUT = W + "/rim"; ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RimV2"
TAG = os.environ.get("RV2_TAG", "r2a"); DO_EXPORT = os.environ.get("RV2_EXPORT", "1") == "1"
os.makedirs(OUT, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
Cr = np.array([1.478, 1.1087, 15.6027]); Nax = np.array([-0.2006, 0, 0.9797]); Nax /= np.linalg.norm(Nax)
e1 = np.cross([0, 1.0, 0], Nax); e1 /= np.linalg.norm(e1); e2 = np.cross(Nax, e1)
Bm = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]); UPV = np.array([0, 1.0, 0])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def imp(path):
    pre = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']


def world_unity(o):
    me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    M = np.array(o.matrix_world); vb = v @ M[:3, :3].T + M[:3, 3]
    return vb @ Bm                                                     # Blender -> Unity


def rframe(P):
    d = P - Cr; ax = d @ Nax; rr = np.linalg.norm(d - np.outer(ax, Nax), axis=1); return rr, ax


# ------------------------------------------------------------------ measure the existing lip + bulbs (FBX keep their prefab transform in Unity)
meas = {}
lip = imp(ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/PortalTunnelV1/VR_PT1_RimLip.fbx")
Pl = np.concatenate([world_unity(o) for o in lip]); rr, ax = rframe(Pl)
meas["rimlip"] = {"centre_unity": Pl.mean(0).round(3).tolist(), "r": [round(float(np.percentile(rr, 1)), 3), round(float(np.percentile(rr, 99)), 3)],
                  "ax": [round(float(ax.min()), 3), round(float(ax.max()), 3)]}
bul = imp(ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/PortalTunnelV1/VR_PT1_PortalBulbs.fbx")
for o in bul:
    P = world_unity(o); rr, ax = rframe(P)
    meas[o.name] = {"n": len(P), "r": [round(float(np.percentile(rr, 2)), 3), round(float(np.median(rr)), 3), round(float(np.percentile(rr, 98)), 3)],
                    "ax": [round(float(np.percentile(ax, 2)), 3), round(float(np.median(ax)), 3), round(float(np.percentile(ax, 98)), 3)]}
print("CHECK measure", json.dumps(meas))
for o in lip + bul:
    bpy.data.objects.remove(o)

core = next((v for k, v in meas.items() if "Core" in k), None) or next(v for k, v in meas.items() if k != "rimlip")
sock = next((v for k, v in meas.items() if "Socket" in k), None)
RI = float(os.environ.get("RV2_RI", max(1.37, meas["rimlip"]["r"][0] + 0.005)))
RO = float(os.environ.get("RV2_RO", 1.70))
AXB = 0.160                                                            # old back plane
AXF = float(os.environ.get("RV2_FRONT", round(core["ax"][1] + 0.015, 3)))   # front face just behind the bulb cores (axis points INTO the tunnel)
RB = float(os.environ.get("RV2_BEVEL", 0.05)); RBB = 0.015
print("CHECK band ri", RI, "ro", RO, "front ax", AXF, "back ax", AXB, "bevel", RB)

# ------------------------------------------------------------------ cross-section profile (r, ax), counter-clockwise, with zone tags
def arc(cx, cy, rad, a0, a1, n):
    t = np.linspace(a0, a1, n); return [(cx + rad * math.cos(x), cy + rad * math.sin(x)) for x in t]


prof = []; zone = []
# front face runs from inner bevel to outer bevel at ax = AXF (toward the camera = smaller ax)
seg = arc(RI + RB, AXF + RB, RB, math.radians(180), math.radians(270), 7)          # inner front bevel (from inner side to front face)
prof += seg; zone += ["ibev"] * len(seg)
nf = 9
for k in range(1, nf):
    prof.append((RI + RB + (RO - RI - 2 * RB) * k / nf, AXF)); zone.append("face")
seg = arc(RO - RB, AXF + RB, RB, math.radians(270), math.radians(360), 7)
prof += seg; zone += ["obev"] * len(seg)
seg = arc(RO - RBB, AXB - RBB, RBB, math.radians(0), math.radians(90), 3)           # outer back corner
prof += [(RO, AXF + RB + (AXB - RBB - AXF - RB) * 0.5)] + seg; zone += ["oside"] + ["back"] * len(seg)
seg = arc(RI + RBB, AXB - RBB, RBB, math.radians(90), math.radians(180), 3)
prof += seg + [(RI, AXF + RB + (AXB - RBB - AXF - RB) * 0.5)]; zone += ["back"] * len(seg) + ["iside"]
prof = np.array(prof); NP = len(prof)

# ------------------------------------------------------------------ sweep
SA = 240
ang = np.linspace(-math.pi, math.pi, SA, endpoint=False)
V = []; Z = []; A_ = []
for a in ang:
    e = e1 * math.cos(a) + e2 * math.sin(a)
    for (r, x), zn in zip(prof, zone):
        V.append(Cr + e * r + Nax * x); Z.append(zn); A_.append(a)
V = np.array(V); A_ = np.array(A_)
T = []
for i in range(SA):
    i2 = (i + 1) % SA
    for k in range(NP):
        k2 = (k + 1) % NP
        a0, a1, b0, b1 = i * NP + k, i * NP + k2, i2 * NP + k, i2 * NP + k2
        T += [(a0, b0, b1), (a0, b1, a1)]
T = np.array(T)
# outward orientation: away from the profile centroid (in the section plane)
pc = np.array([prof[:, 0].mean(), prof[:, 1].mean()])
cen = np.array([Cr + (e1 * math.cos(a) + e2 * math.sin(a)) * pc[0] + Nax * pc[1] for a in A_])
fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fc = V[T].mean(1)
flip = (fn * (fc - cen[T[:, 0]])).sum(1) < 0; T[flip] = T[flip][:, [0, 2, 1]]


# ------------------------------------------------------------------ his colours per zone (sRGB), soft top-left light, slight angular variation
def _c(*v): return np.array(v, float) / 255.0


ZC = {"ibev": _c(208, 112, 98), "face": _c(241, 186, 102), "obev": _c(236, 190, 140), "oside": _c(196, 120, 80), "iside": _c(150, 70, 70), "back": _c(120, 60, 50)}
for _zk in ("ibev", "iside", "back", "oside"):   # I3 best-of (lead 4aa64a05 12-07): optional env override RV2_<ZONE>="r,g,b" (absent = r2d colours)
    if os.environ.get("RV2_" + _zk.upper()): ZC[_zk] = _c(*[float(x) for x in os.environ["RV2_" + _zk.upper()].split(",")])
col = np.array([ZC[z] for z in Z])
# within the face: a soft cylindrical highlight band (his face is brightest at its middle, warmer at the edges)
for i, z in enumerate(Z):
    if z == "face":
        r = np.linalg.norm((V[i] - Cr) - ((V[i] - Cr) @ Nax) * Nax); t = (r - RI) / (RO - RI)
        col[i] = col[i] * (0.93 + 0.1 * math.exp(-((t - 0.52) / 0.22) ** 2))
# light: top-left of the screen brighter (his key), bottom darker
up_s = np.array([math.sin(a) for a in A_]); lr = np.array([math.cos(a) for a in A_])
col *= (0.92 + 0.08 * up_s - 0.03 * lr)[:, None]
col = np.clip(col, 0, 1)


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


KT = np.ones(3)
try:
    KT = np.array(json.load(open(ROOT + "/Captures/full_1206/recon_2125/b/brush/v9a_info.json"))["transfer_k_linear"])
except Exception as e:
    print("CHECK no transfer", e)

# ------------------------------------------------------------------ Blender object (data relative to the rim centre pivot)
Vb = (V - Cr) @ Bm.T
me = bpy.data.meshes.new("VR_RimV2_Band"); me.vertices.add(len(Vb)); me.vertices.foreach_set("co", Vb.astype(np.float32).ravel())
me.loops.add(len(T) * 3); me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); me.update()
# UV: u along the angle (8 repeats), v across the profile
uv = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
ia = li // NP; ik = li % NP
uv.data.foreach_set("uv", np.stack([ia / SA * 8.0, ik / NP], 1).astype(np.float32).ravel())
for nm, cv in (("Prev", lin(col)), ("Col", np.clip(lin(col) * KT[None], 0, 1))):
    ca = np.ones((len(li), 4), np.float32); ca[:, :3] = cv[li]
    me.color_attributes.new(nm, 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())
ob = bpy.data.objects.new("VR_RimV2_Band", me); sc.collection.objects.link(ob)
ob.matrix_world = Matrix.Translation(Vector(Bm @ Cr))
mat = bpy.data.materials.new("VRM_RimV2Band")
try:
    mat.use_nodes = True
except Exception:
    pass
nt = mat.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Prev"
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], o_.inputs[0])
me.materials.append(mat)
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'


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


def render(path, w, h, co, samples=12):
    sc.camera = co; sc.render.resolution_x, sc.render.resolution_y = w, h
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path, round(time.time() - T0, 1))


render(OUT + "/%s_compare_rgba.png" % TAG, 1536, 864, cam("cc", geo.C, geo.FWD, UPV, compare=True))
pp = np.array([1.3527, 2.633, 5.6678]); pl = np.array([1.9767, 0.35, 15.3838]); pu = np.array([0.0198, 0.9736, 0.2275])
render(OUT + "/%s_phone_rgba.png" % TAG, 1080, 1920, cam("cp", pp, pl - pp, pu / np.linalg.norm(pu), vfov=70.0), samples=8)
info = {"tag": TAG, "measure": meas, "ri": RI, "ro": RO, "front_ax": AXF, "back_ax": AXB, "bevel": RB, "tris": int(len(T)), "verts": int(len(V)),
        "pivot_unity": Cr.tolist(), "colours_srgb": {k: (v * 255).round().tolist() for k, v in ZC.items()}}
if DO_EXPORT:
    me.color_attributes.remove(me.color_attributes["Prev"]); me.color_attributes.active_color = me.color_attributes["Col"]
    me.materials.clear(); me.materials.append(bpy.data.materials.new("VRM_RimV2Band_x"))
    ob.matrix_world = Matrix.Identity(4)
    for o2 in sc.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    path = ASSET + "/VR_RimV2_Band_%s.fbx" % TAG
    kw = dict(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
              axis_forward='-Z', axis_up='Y', bake_space_transform=True, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    info["fbx"] = path; print("EXPORTED", path, round(os.path.getsize(path) / 1e6, 2), "MB")
json.dump(info, open(OUT + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1))
