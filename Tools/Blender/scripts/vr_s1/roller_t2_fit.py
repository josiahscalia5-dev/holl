# VR_S1 opening - ROLLER T2 = Tripo HD v3.5 TEXT-to-model "solid fur cylinder" (brush2 gen2, untextured, TRUE 3D capsule, round cross-section)
# fitted to the in-game roller b9 (hub point, spin axis, length 0.28..1.67 m from the hub, radius 0.55 -> 0.65) and PAINTED procedurally:
# band colours (pink / pink / cyan / white / pink, b9 band edges, soft transitions) x root -> tip gradient, encoded in a tiny 2D lookup texture:
# UV0 = (u: axial position along the brush, v: bristle height 0 root .. 1 tip).  Material VRM_RollerT2 (BWK/VRPlush, real soft lighting).
# Lead 61d50895 / Tripo scenery specialist, 2026-12-06.  Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_t2_fit.py roller_t2_fit
#   env T2_GLB, T2_TAG, T2_EXPORT=1, T2_TRIS (90000), T2_FLIP (0/1), T2_PREVIEW
#   exports Assets/.../Art/Projected/TripoScenery/RollerT2/VR_RollerV3_T2.fbx (b9 root + AxisMarker + gold Mount_* + brush VR_RollerV3_Brush_T2) + VR_RollerT2_albedo.png
import bpy, bmesh, math, json, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/tripo_scenery_1205/brush2"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/TripoScenery/RollerT2"
B9FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
GLB = os.environ.get("T2_GLB", W + "/gen2_meshopt.glb")
TAG = os.environ.get("T2_TAG", "t2a")
DO_EXPORT = os.environ.get("T2_EXPORT", "0") == "1"
TRIS = int(os.environ.get("T2_TRIS", "90000"))
FLIP = os.environ.get("T2_FLIP", "0") == "1"
PREVIEW = os.environ.get("T2_PREVIEW", "1") == "1"
R0, R1 = float(os.environ.get("T2_R0", "0.55")), float(os.environ.get("T2_R1", "0.65"))
EDGES = [0.2814, 0.4714, 0.6814, 0.9814, 1.3114, 1.6692]       # b9 band edges (m from the hub face)
CLS = ["P", "P", "C", "W", "P"]
T_START, T_END = EDGES[0], EDGES[-1]
# palette sRGB 0-255: (root, base, tip) measured on his crop 01_brush_APPROVED
PAL = {"P": ((222, 92, 160), (246, 138, 200), (253, 200, 236)),
       "C": ((78, 172, 214), (122, 214, 240), (178, 242, 253)),
       "W": ((204, 186, 226), (238, 230, 248), (255, 252, 255))}

info_b9 = json.load(open(ROOT + "/Captures/vr_s1/roller_v3/b9_info.json"))
Hh = np.array(info_b9["hub_point"], float)
Aa = np.array(info_b9["axis"], float); Aa /= np.linalg.norm(Aa)
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])
def B(u): return Vector((-float(u[0]), -float(u[2]), float(u[1])))
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
log = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
obj = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
me = obj.data
log["tris_src"] = len(me.polygons)
for m in list(me.materials): pass
me.materials.clear()
dm = obj.modifiers.new("dec", 'DECIMATE'); dm.decimate_type = 'COLLAPSE'; dm.ratio = min(1.0, TRIS / len(me.polygons))
bpy.ops.object.modifier_apply(modifier="dec"); me = obj.data
log["tris_final"] = len(me.polygons)
co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
bmin, bmax = co.min(0), co.max(0)
cx, cz = 0.5 * (bmin[0] + bmax[0]), 0.5 * (bmin[2] + bmax[2]); cy = 0.5 * (bmin[1] + bmax[1])
xh, zh, yh = 0.5 * (bmax[0] - bmin[0]), 0.5 * (bmax[2] - bmin[2]), 0.5 * (bmax[1] - bmin[1])
log["half_extents"] = [xh, yh, zh]
p = co - np.array([cx, cy, cz])
if FLIP: p[:, 1] = -p[:, 1]; p[:, 2] = -p[:, 2]
Rm_t = 0.5 * (xh + zh)
# tip factor: height above a core capsule (pelt depth ~ 20 % of the radius)
pelt = 0.20 * Rm_t
r = np.hypot(p[:, 0], p[:, 2])
dxy = (r - (Rm_t - pelt)) / pelt
dy = (np.abs(p[:, 1]) - (yh - pelt)) / pelt
tf = np.clip(np.maximum(dxy, dy), 0, 1)
log["tipfactor_mean"] = float(tf.mean())
tn = (p[:, 1] + yh) / (2 * yh)                    # 0 face .. 1 far end
tt = T_START + tn * (T_END - T_START)              # metres from hub
Rt = R0 + (R1 - R0) * tn                           # in-game radius at that station
kx = Rt / xh; kz = Rt / zh
q = np.stack([p[:, 0] * kx, tt, p[:, 2] * kz], 1)
# frame (as T1): long axis -> b9 axis, x -> the side facing the compare camera
ey = np.array(B(Aa)); vcam = np.array(B(C)) - np.array(B(Hh))
ex = vcam - (vcam @ ey) * ey; ex /= np.linalg.norm(ex); ez = np.cross(ex, ey)
Rm = np.stack([ex, ey, ez], 1)
w = q @ Rm.T
me.vertices.foreach_set("co", w.astype(np.float32).ravel()); me.update()
me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
# UV0 = (u along the brush, v = bristle height)
uu = np.clip((tt - T_START) / (T_END - T_START), 0, 1)
uvs = np.stack([uu * 0.96 + 0.02, tf * 0.96 + 0.02], 1)
uvl = me.uv_layers.new(name="UVMap")
lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
uvl.uv.foreach_set("vector", uvs[lv].astype(np.float32).ravel())
log["radial_max"] = float(np.linalg.norm(q[:, [0, 2]], axis=1).max())

# ---------------------------------------------------------------- lookup texture 1024 x 256
NU, NV = 1024, 256
ucoord = (np.arange(NU) + 0.5) / NU
mt_ = np.clip((ucoord - 0.02) / 0.96, 0, 1) * (T_END - T_START) + T_START
def lerp(a, b, t): return a + (b - a) * t
def band_w(m):   # soft band weights
    w_ = []
    for i in range(5):
        lo, hi = EDGES[i], EDGES[i + 1]; s = 0.035
        a = 1 / (1 + np.exp(-(m - lo) / (s / 3))) if i > 0 else np.ones_like(m)
        b = 1 / (1 + np.exp((m - hi) / (s / 3))) if i < 4 else np.ones_like(m)
        w_.append(a * b)
    w_ = np.array(w_); return w_ / np.maximum(w_.sum(0), 1e-6)
bw = band_w(mt_)                                   # (5, NU)
vcoord = (np.arange(NV) + 0.5) / NV
vt = np.clip((vcoord - 0.02) / 0.96, 0, 1)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
img = np.zeros((NV, NU, 3))
for i in range(5):
    root, base, tip = [np.array(c, float) / 255 for c in PAL[CLS[i]]]
    cv = lerp(root[None, :], base[None, :], smooth(0.0, 0.55, vt)[:, None])
    cv = lerp(cv, tip[None, :], smooth(0.5, 1.0, vt)[:, None] * 0.85)
    img += cv[:, None, :] * bw[i][None, :, None]
lin = img
rgba = np.concatenate([lin, np.ones((NV, NU, 1))], 2).astype(np.float32)
tex = bpy.data.images.new("VR_RollerT2_albedo", NU, NV, alpha=False)
tex.colorspace_settings.name = 'sRGB'
tex.pixels.foreach_set(rgba.ravel()); tex.update()
os.makedirs(OUT, exist_ok=True)
tex_path = W + "/VR_RollerT2_albedo.png"
tex.filepath_raw = tex_path; tex.file_format = 'PNG'; tex.save()

mt = bpy.data.materials.new("VRM_RollerT2"); mt.use_nodes = True
nt = mt.node_tree; bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
tn_ = nt.nodes.new('ShaderNodeTexImage'); tn_.image = tex; tn_.extension = 'EXTEND'
nt.links.new(tn_.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.9
me.materials.append(mt)
obj.name = "VR_RollerT2_Brush_0"; me.name = "VR_RollerT2_Brush_0"
root = bpy.data.objects.new("VR_RollerT2", None); bpy.context.scene.collection.objects.link(root)
root.location = B(Hh); obj.parent = root; obj.matrix_parent_inverse = Matrix.Identity(4); obj.location = (0, 0, 0)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- previews at the locked compare camera
scene = bpy.context.scene
cd = bpy.data.cameras.new("PV_CompareCam"); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = os.environ.get("T2_LIGHT", "STUDIO"); scene.display.shading.color_type = 'TEXTURE'
scene.display.shading.studio_light = 'rim.sl' if False else scene.display.shading.studio_light
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.display.render_aa = '8'
except Exception: pass
def render(path, w_, h_, camo):
    scene.camera = camo; scene.render.resolution_x, scene.render.resolution_y = w_, h_
    scene.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path)
if PREVIEW:
    render(W + "/%s_cam.png" % TAG, 1536, 864, cam)
    c3d = bpy.data.cameras.new("PV_3Q"); c3d.lens = 30; c3d.sensor_fit = 'HORIZONTAL'; c3d.sensor_width = 36
    c3 = bpy.data.objects.new("PV_3Q", c3d); scene.collection.objects.link(c3)
    side = nrm(np.cross(UP, Aa))
    if side @ (C - Hh) < 0: side = -side
    p3 = Hh - Aa * 2.3 - side * 1.5 + UP * 0.45
    c3.location = B(p3); look = Hh + Aa * 0.9
    c3.rotation_euler = (B(look) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(W + "/%s_3q.png" % TAG, 1280, 720, c3)
json.dump(log, open(W + "/%s_fit_log.json" % TAG, "w"), indent=1)
print("CHECK fit", json.dumps(log))

KW = dict(use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z',
          axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False,
          bake_anim=False, path_mode='AUTO', embed_textures=False)
def do_export(path, sel):
    bpy.ops.object.select_all(action='DESELECT')
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]
    bpy.ops.export_scene.fbx(filepath=path, **KW)
    print("EXPORTED", path, round(os.path.getsize(path) / 1e6, 2), "MB")
if DO_EXPORT:
    import shutil
    shutil.copyfile(tex_path, OUT + "/VR_RollerT2_albedo.png")
    do_export(OUT + "/VR_RollerT2.fbx", [root, obj])
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=B9FBX)
    new = [o for o in bpy.data.objects if o not in pre]
    b9root = [o for o in new if o.name.startswith("VR_RollerV3") and o.type == 'EMPTY' and o.parent is None and "Axis" not in o.name]
    marker = [o for o in new if "AxisMarker" in o.name]
    brush = [o for o in new if o.type == 'MESH' and "_Brush_" in o.name]
    mounts = [o for o in new if o.type == 'MESH' and "_Mount_" in o.name]
    for o in brush: bpy.data.objects.remove(o, do_unlink=True)
    r9 = b9root[0]
    print("b9 import:", [(o.name, o.type) for o in new], "root", tuple(r9.location))
    obj.parent = r9; obj.matrix_parent_inverse = Matrix.Identity(4); obj.location = (0, 0, 0)
    obj.name = "VR_RollerV3_Brush_T2"
    bpy.context.view_layer.update()
    do_export(OUT + "/VR_RollerV3_T2.fbx", [r9] + marker + mounts + [obj])
print("DONE", round(time.time() - T0, 1), "s")
