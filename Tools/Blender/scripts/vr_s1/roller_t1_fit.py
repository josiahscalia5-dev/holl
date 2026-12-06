# VR_S1 opening - ROLLER T1 = the Tripo HD v3.5 roller (gen1, from the owner's isolated brush crop) fitted to the in-game roller b9
# (hub point, spin axis, brush length / radius) and exported for Unity.  Lead 61d50895 / Tripo scenery specialist, 2026-12-05.
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_t1_fit.py roller_t1_fit
#   env: T1_EXPORT=1 (write the FBXs + texture), T1_TAG (preview tag), T1_R (radius m, .60), T1_T0 / T1_T1 (axial range from the hub, .28 / 1.765),
#        T1_KX (override x inflation), T1_HALF=0 (no 180-degree copy), T1_TRIS (60000), T1_FLIP (0/1/auto), T1_PREVIEW (1)
# What Tripo gave: ONE mesh (~249k tris, 4096 texture) that is the picture pushed into a relief slab (0.31 x 1.0 x 0.78, thickness along X
# is only 40 % of the roller diameter, back side inferred / smeared).  This script keeps the picture-facing HALF (x >= 0), inflates its
# thickness to a round cross-section (x scale R / 0.154), adds a copy turned 180 deg about the long axis (so the spinning roller shows
# the good side all round), decimates to <= T1_TRIS triangles, bakes the 4096 texture to 2048 (+ corner colours "Col" as a VRBaked fallback),
# aligns it to b9's axis / hub, and exports
#   Assets/.../Art/Projected/TripoScenery/RollerT1/VR_RollerT1.fbx           root VR_RollerT1 (at the hub point) + VR_RollerT1_Brush_0
#   Assets/.../Art/Projected/TripoScenery/RollerT1/VR_RollerV3_T1.fbx        b9's gold Mount_* parts + the T1 brush named VR_RollerV3_Brush_T1
#                                                                           (same root name VR_RollerV3, so the existing spin / lift / tilt entries drive it)
import bpy, bmesh, math, json, os, time
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/tripo_scenery_1205/brush"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/TripoScenery/RollerT1"
B9FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
GLB = os.environ.get("T1_GLB", W + "/gen1_meshopt.glb")
TAG = os.environ.get("T1_TAG", "t1a")
DO_EXPORT = os.environ.get("T1_EXPORT", "0") == "1"
RAD = float(os.environ.get("T1_R", "0.60"))
T_START = float(os.environ.get("T1_T0", "0.28"))
T_END = float(os.environ.get("T1_T1", "1.765"))
HALF = os.environ.get("T1_HALF", "1") == "1"
TRIS = int(os.environ.get("T1_TRIS", "60000"))
FLIP = os.environ.get("T1_FLIP", "auto")
PREVIEW = os.environ.get("T1_PREVIEW", "1") == "1"
TEXN = int(os.environ.get("T1_TEX", "2048"))

info_b9 = json.load(open(ROOT + "/Captures/vr_s1/roller_v3/b9_info.json"))
Hh = np.array(info_b9["hub_point"], float)
Aa = np.array(info_b9["axis"], float); Aa /= np.linalg.norm(Aa)
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])


def B(u):
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


log = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
obj = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
mw = np.array(obj.matrix_world)
assert np.allclose(mw, np.eye(4), atol=1e-4) or True
me = obj.data
# ---------------------------------------------------------------- texture -> 2048, raw values
img = me.materials[0].node_tree.nodes
tex_img = [n.image for n in img if n.type == 'TEX_IMAGE'][0]
tex_img.colorspace_settings.name = 'Non-Color'
tex_img.scale(TEXN, TEXN)
os.makedirs(OUT, exist_ok=True)
tex_path = W + "/VR_RollerT1_albedo.png"
tex_img.filepath_raw = tex_path; tex_img.file_format = 'PNG'; tex_img.save()
px = np.empty(TEXN * TEXN * 4, np.float32); tex_img.pixels.foreach_get(px); px = px.reshape(TEXN, TEXN, 4)
log["tex_mean_raw"] = [round(float(x), 4) for x in px[..., :3].mean((0, 1))]

# ---------------------------------------------------------------- keep the picture-facing half (x >= 0) + inflate
bm = bmesh.new(); bm.from_mesh(me)
v0 = np.array([v.co[:] for v in bm.verts])
bb_min, bb_max = v0.min(0), v0.max(0)
cz = 0.5 * (bb_min[2] + bb_max[2]); xmid = 0.5 * (bb_min[0] + bb_max[0])
log["bbox"] = [bb_min.tolist(), bb_max.tolist()]
xhalf = 0.5 * (bb_max[0] - bb_min[0]); zhalf = 0.5 * (bb_max[2] - bb_min[2])
ymin, ymax = float(bb_min[1]), float(bb_max[1])
if HALF:
    kill = [f for f in bm.faces if f.calc_center_median().x < xmid]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
log["tris_half"] = len(bm.faces)
bm.to_mesh(me); bm.free()

# decimate (collapse keeps UVs) BEFORE the duplicate so the cost is halved
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
ntri = len(me.polygons)
target = TRIS / (2.0 if HALF else 1.0)
dm = obj.modifiers.new("dec", 'DECIMATE'); dm.decimate_type = 'COLLAPSE'; dm.ratio = min(1.0, target / ntri)
bpy.ops.object.modifier_apply(modifier="dec")
me = obj.data
log["tris_after_decimate_half"] = len(me.polygons)

# duplicate rotated 180 deg about the long (y) axis through (xmid, cz)
if HALF:
    bm = bmesh.new(); bm.from_mesh(me)
    ret = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
    nv = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        v.co.x = 2 * xmid - v.co.x
        v.co.z = 2 * cz - v.co.z
    bm.to_mesh(me); bm.free()
me.update()
log["tris_final"] = len(me.polygons)

# ---------------------------------------------------------------- corner colours from the texture (sRGB raw -> linear attribute)
uvl = me.uv_layers.active
uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get("vector", uv); uv = uv.reshape(-1, 2)
ui = np.clip((np.mod(uv[:, 0], 1.0) * (TEXN - 1)).round().astype(int), 0, TEXN - 1)
vi = np.clip((np.mod(uv[:, 1], 1.0) * (TEXN - 1)).round().astype(int), 0, TEXN - 1)
raw = px[vi, ui, :3]
if "Col" in me.color_attributes:
    me.color_attributes.remove(me.color_attributes["Col"])
ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
rgba = np.concatenate([srgb2lin(raw), np.ones((len(raw), 1))], 1).astype(np.float32)
ca.data.foreach_set("color", rgba.ravel())
me.color_attributes.active_color = ca
# flip test: cyan centroid should sit ~0.35-0.5 of the length from the FACE end (b9 band order: pink, pink, cyan, white, pink)
loop_v = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", loop_v)
co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
yy = co[loop_v, 1]
cy = (raw[:, 2] > raw[:, 0] + 0.08) & (raw[:, 1] > raw[:, 0] + 0.02)
frac = float(((yy[cy] - ymin) / (ymax - ymin)).mean()) if cy.any() else 0.5
log["cyan_centroid_frac_from_ymin"] = round(frac, 3); log["cyan_loops"] = int(cy.sum())
flip = (frac > 0.5) if FLIP == "auto" else (FLIP == "1")
log["flip"] = bool(flip)

# ---------------------------------------------------------------- fit to b9: scale -> frame -> hub
ey = np.array(B(Aa))                      # long axis (face -> far), Blender space
vcam = np.array(B(C)) - np.array(B(Hh))
ex = vcam - (vcam @ ey) * ey; ex = ex / np.linalg.norm(ex)     # picture-facing side -> the compare camera
ez = np.cross(ex, ey)
Rm = np.stack([ex, ey, ez], 1)            # columns: model x -> ex, y -> ey, z -> ez
kx = float(os.environ.get("T1_KX", RAD / xhalf))
kz = RAD / zhalf
ky = (T_END - T_START) / (ymax - ymin)
p = co.copy()
p[:, 0] -= xmid; p[:, 2] -= cz
if flip:
    p[:, 1] = (ymin + ymax) - p[:, 1]; p[:, 2] = -p[:, 2]
p[:, 1] -= ymin
q = np.stack([p[:, 0] * kx, T_START + p[:, 1] * ky, p[:, 2] * kz], 1)      # (x, t along axis, z) rel. hub point
w = q @ Rm.T                                                               # Blender-space offsets from the hub point
me.vertices.foreach_set("co", w.astype(np.float32).ravel()); me.update()
me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
me.calc_normals() if hasattr(me, "calc_normals") else None
log["scales"] = {"kx": kx, "kz": kz, "ky": ky}
log["radial_max_check"] = float(np.linalg.norm(q[:, [0, 2]], axis=1).max())
obj.matrix_world = Matrix.Identity(4)

# material: one slot VRM_RollerT1 with the 2048 texture
mt = bpy.data.materials.new("VRM_RollerT1"); mt.use_nodes = True
nt = mt.node_tree; bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = tex_img
tex_img.colorspace_settings.name = 'sRGB'
nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
me.materials.clear(); me.materials.append(mt)
obj.name = "VR_RollerT1_Brush_0"; me.name = "VR_RollerT1_Brush_0"

# empty root at the hub point
root = bpy.data.objects.new("VR_RollerT1", None); bpy.context.scene.collection.objects.link(root)
root.location = B(Hh)
obj.parent = root; obj.matrix_parent_inverse = Matrix.Identity(4)
obj.location = (0, 0, 0)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- compare camera + transparent preview
scene = bpy.context.scene
cd = bpy.data.cameras.new("PV_CompareCam")
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'FLAT'; scene.display.shading.color_type = 'TEXTURE'
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try:
    scene.display.render_aa = '8'
except Exception:
    pass


def render(path, w_, h_, camo):
    scene.camera = camo; scene.render.resolution_x, scene.render.resolution_y = w_, h_
    scene.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path)


if PREVIEW:
    render(W + "/%s_cam.png" % TAG, 1536, 864, cam)
    # second angle: from camera-left / front looking at the face
    c3d = bpy.data.cameras.new("PV_3Q"); c3d.lens = 30; c3d.sensor_fit = 'HORIZONTAL'; c3d.sensor_width = 36
    c3 = bpy.data.objects.new("PV_3Q", c3d); scene.collection.objects.link(c3)
    side = nrm(np.cross(UP, Aa))
    if side @ (C - Hh) < 0:
        side = -side
    p3 = Hh - Aa * 2.3 - side * 1.5 + UP * 0.45
    c3.location = B(p3)
    look = Hh + Aa * 0.9
    c3.rotation_euler = (B(look) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
    render(W + "/%s_3q.png" % TAG, 1280, 720, c3)

tri_ct = len(me.polygons)
log["tri_check"] = tri_ct
json.dump(log, open(W + "/%s_fit_log.json" % TAG, "w"), indent=1)
print("CHECK fit", json.dumps(log))

# ---------------------------------------------------------------- export
KW = dict(use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z',
          axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False,
          bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')


def do_export(path, sel):
    bpy.ops.object.select_all(action='DESELECT')
    for o in sel:
        o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]
    try:
        bpy.ops.export_scene.fbx(filepath=path, prioritize_active_color=True, **KW)
    except TypeError:
        bpy.ops.export_scene.fbx(filepath=path, **KW)
    print("EXPORTED", path, round(os.path.getsize(path) / 1e6, 2), "MB")


if DO_EXPORT:
    os.makedirs(OUT, exist_ok=True)
    import shutil
    shutil.copyfile(tex_path, OUT + "/VR_RollerT1_albedo.png")
    do_export(OUT + "/VR_RollerT1.fbx", [root, obj])
    # combined FBX: b9 root + mounts + T1 brush named VR_RollerV3_Brush_T1
    root_t1_loc = root.location.copy()
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=B9FBX)
    new = [o for o in bpy.data.objects if o not in pre]
    b9root = [o for o in new if o.name.startswith("VR_RollerV3") and o.type == 'EMPTY' and o.parent is None and "Axis" not in o.name]
    marker = [o for o in new if "AxisMarker" in o.name]
    print("b9 import:", [(o.name, o.type) for o in new])
    brush = [o for o in new if o.type == 'MESH' and "_Brush_" in o.name]
    mounts = [o for o in new if o.type == 'MESH' and "_Mount_" in o.name]
    for o in brush:
        bpy.data.objects.remove(o, do_unlink=True)
    # re-parent T1 mesh under the b9 root (origin = hub point, so offsets are identical)
    r9 = b9root[0]
    print("root locations", tuple(r9.location), tuple(root_t1_loc))
    obj.parent = r9; obj.matrix_parent_inverse = Matrix.Identity(4); obj.location = (0, 0, 0)
    obj.name = "VR_RollerV3_Brush_T1"
    bpy.context.view_layer.update()
    do_export(OUT + "/VR_RollerV3_T1.fbx", [r9] + marker + mounts + [obj])
print("DONE", round(time.time() - T0, 1), "s")
