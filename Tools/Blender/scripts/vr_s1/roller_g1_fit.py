# VR_S1 opening - ROLLER G1 = generic fit of a generated (Meshy / Tripo) textured roller GLB onto the in-game roller b9
# (hub point, spin axis, axial range, radius), Eevee preview at the locked compare camera, optional export for Unity.
# Brush asset specialist, lead 61d50895, 2026-12-06 (owner 06:50 Meshy + Tripo authorization).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/roller_g1_fit.py roller_g1_fit
#  env G1_GLB (glb path; "B9" = render the current b9 only), G1_TAG, G1_LONG (auto|x|y|z long axis of the GLB), G1_FLIP (0/1 which end = hub),
#      G1_ROT (deg about the long axis), G1_T0 / G1_T1 (axial range m from the hub, .24 / 1.72), G1_R0 / G1_R1 (radius at hub / far end .55 / .65),
#      G1_TRIS (80000), G1_EXPORT=1 -> Assets/BubbleWashKingdom/Art/Projected/Gen1206/Brush/VR_RollerV3_G1.fbx (+ VR_RollerG1_albedo.png 2048)
import bpy, math, json, os, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/full_1206/brush"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/Gen1206/Brush"
B9FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
GLB = os.environ.get("G1_GLB", "B9")
TAG = os.environ.get("G1_TAG", "g1")
LONG = os.environ.get("G1_LONG", "auto")
FLIP = os.environ.get("G1_FLIP", "auto") == "1"
ROT = math.radians(float(os.environ.get("G1_ROT", "0")))
TS, TE = float(os.environ.get("G1_T0", "0.24")), float(os.environ.get("G1_T1", "1.72"))
R0, R1 = float(os.environ.get("G1_R0", "0.55")), float(os.environ.get("G1_R1", "0.65"))
TRIS = int(os.environ.get("G1_TRIS", "80000"))
DO_EXPORT = os.environ.get("G1_EXPORT", "0") == "1"

info_b9 = json.load(open(ROOT + "/Captures/vr_s1/roller_v3/b9_info.json"))
Hh = np.array(info_b9["hub_point"], float)
Aa = np.array(info_b9["axis"], float); Aa /= np.linalg.norm(Aa)
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C)
RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.array([0.0, 1.0, 0.0])


def B(u):  # Unity -> Blender
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


log = {"glb": GLB, "tag": TAG}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
pre = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=B9FBX)
b9objs = [o for o in bpy.data.objects if o not in pre]
b9root = [o for o in b9objs if o.type == 'EMPTY' and o.parent is None and o.name.startswith("VR_RollerV3") and "Axis" not in o.name][0]
b9brush = [o for o in b9objs if o.type == 'MESH' and "_Brush_" in o.name]
mounts = [o for o in b9objs if o.type == 'MESH' and "_Mount_" in o.name]
marker = [o for o in b9objs if "AxisMarker" in o.name]

cand = None
if GLB != "B9":
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in pre]
    meshes = [o for o in new if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    cand = bpy.context.view_layer.objects.active
    cand.parent = None
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = cand.data
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); p = co.reshape(-1, 3).astype(float)
    lo, hi = p.min(0), p.max(0); ext = hi - lo
    L = int(np.argmax(ext)) if LONG == "auto" else "xyz".index(LONG)
    o1, o2 = [i for i in range(3) if i != L]
    ctr = 0.5 * (lo + hi)
    s = (p[:, L] - lo[L]) / ext[L]
    rad = np.hypot(p[:, o1] - ctr[o1], p[:, o2] - ctr[o2]); rq = np.percentile(rad, 99)
    # axle stub = thin core poking out of one end -> that end is the hub; trim it (faces whose verts are all thin + near an end)
    thin = rad < 0.22 * rq
    end0 = int((thin & (s < 0.06)).sum()); end1 = int((thin & (s > 0.94)).sum())
    log["stub_votes"] = [end0, end1]
    if os.environ.get("G1_FLIP", "auto") == "auto":
        FLIP = end1 > end0
    stub = thin & ((s < 0.10) | (s > 0.90))
    if stub.sum() > 0:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        kill = [f for f in bm.faces if all(stub[v.index] for v in f.verts)]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
        log["stub_faces_removed"] = len(kill)
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); p = co.reshape(-1, 3).astype(float)
        lo, hi = p.min(0), p.max(0); ext = hi - lo; ctr = 0.5 * (lo + hi)
        s = (p[:, L] - lo[L]) / ext[L]
    log["flip"] = bool(FLIP)
    if FLIP: s = 1 - s
    a1 = p[:, o1] - ctr[o1]; a2 = p[:, o2] - ctr[o2]
    if FLIP: a2 = -a2
    ca, sa = math.cos(ROT), math.sin(ROT)
    a1, a2 = a1 * ca - a2 * sa, a1 * sa + a2 * ca
    rmax = float(np.percentile(np.hypot(a1, a2), 99.5))
    t = TS + s * (TE - TS); Rt = R0 + (R1 - R0) * s
    k = Rt / rmax
    ey = np.array(B(Aa)); vcam = np.array(B(C)) - np.array(B(Hh))
    ex = vcam - (vcam @ ey) * ey; ex /= np.linalg.norm(ex); ez = np.cross(ex, ey)
    hub = np.array(B(Hh))
    w = hub[None] + t[:, None] * ey[None] + (a1 * k)[:, None] * ex[None] + (a2 * k)[:, None] * ez[None]
    me.vertices.foreach_set("co", w.astype(np.float32).ravel()); me.update()
    log.update(long=L, ext=ext.tolist(), rmax_src=rmax, tris_src=sum(len(pg.vertices) - 2 for pg in me.polygons))
    ntri = log["tris_src"]
    if ntri > TRIS:
        dm = cand.modifiers.new("dec", 'DECIMATE'); dm.decimate_type = 'COLLAPSE'; dm.ratio = TRIS / ntri
        bpy.ops.object.modifier_apply(modifier="dec")
    log["tris"] = sum(len(pg.vertices) - 2 for pg in cand.data.polygons)
    for o in b9brush: o.hide_render = True
    # albedo texture -> 2048 png
    mt = cand.data.materials[0]
    imgs = [nd.image for nd in mt.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image]
    base = None
    bs = [nd for nd in mt.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'][0]
    if bs.inputs["Base Color"].is_linked:
        base = bs.inputs["Base Color"].links[0].from_node.image
    log["texture"] = base.name if base else None
    if base is not None:
        if base.size[0] > 2048: base.scale(2048, 2048)
        os.makedirs(W, exist_ok=True)
        base.filepath_raw = W + "/%s_albedo.png" % TAG; base.file_format = 'PNG'; base.save()
    # preview material: albedo + plush emission (Unity VRPlush-like soft look)
    for k_ in ("Metallic",): bs.inputs[k_].default_value = 0.0
    if bs.inputs["Metallic"].is_linked: mt.node_tree.links.remove(bs.inputs["Metallic"].links[0])
    if bs.inputs["Roughness"].is_linked: mt.node_tree.links.remove(bs.inputs["Roughness"].links[0])
    bs.inputs["Roughness"].default_value = 0.85
    if base is not None and "Emission Color" in bs.inputs:
        mt.node_tree.links.new(bs.inputs["Base Color"].links[0].from_socket, bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 0.35
else:
    for o in b9brush:
        m = o.active_material
        m.use_nodes = True; nt = m.node_tree
        for nd in list(nt.nodes): nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial"); at = nt.nodes.new("ShaderNodeVertexColor")
        bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.85
        nt.links.new(at.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 0.35
        nt.links.new(bs.outputs[0], out.inputs[0])

# gold preview for mounts
for o in mounts:
    m = bpy.data.materials.new("pvgold"); m.use_nodes = True
    b_ = [nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'][0]
    b_.inputs["Base Color"].default_value = (0.9, 0.55, 0.15, 1); b_.inputs["Metallic"].default_value = 1.0; b_.inputs["Roughness"].default_value = 0.3
    o.data.materials.clear(); o.data.materials.append(m)

# ---------------------------------------------------------------- render
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng; break
    except TypeError:
        continue
scene.view_settings.view_transform = 'Standard'
wd = bpy.data.worlds.new("pvw"); scene.world = wd; wd.use_nodes = True
bg = [nd for nd in wd.node_tree.nodes if nd.type == 'BACKGROUND'][0]
bg.inputs[0].default_value = (0.62, 0.52, 0.78, 1); bg.inputs[1].default_value = 0.9
sd = bpy.data.lights.new("key", 'SUN'); sd.energy = 2.2
sun = bpy.data.objects.new("key", sd); scene.collection.objects.link(sun)
kd = Vector(B(-FWD * 0.6 + UP * 0.7 + RIGHT * 0.3)).normalized()
sun.rotation_euler = (-kd).to_track_quat('-Z', 'Y').to_euler()
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
cd = bpy.data.cameras.new("PV_CompareCam"); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("PV_CompareCam", cd); scene.collection.objects.link(cam)
rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
cam.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()


def render(path, w_, h_, camo):
    scene.camera = camo; scene.render.resolution_x, scene.render.resolution_y = w_, h_
    scene.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path)


render(W + "/%s_cam.png" % TAG, 1536, 864, cam)
c3d = bpy.data.cameras.new("PV_3Q"); c3d.lens = 30; c3d.sensor_fit = 'HORIZONTAL'; c3d.sensor_width = 36
c3 = bpy.data.objects.new("PV_3Q", c3d); scene.collection.objects.link(c3)
side = np.cross(UP, Aa); side /= np.linalg.norm(side)
if side @ (C - Hh) < 0: side = -side
p3 = Hh + Aa * 0.95 + side * 3.2 + UP * 0.6
c3.location = B(p3); c3.rotation_euler = (B(Hh + Aa * 0.95) - B(p3)).to_track_quat('-Z', 'Y').to_euler()
render(W + "/%s_side.png" % TAG, 960, 540, c3)
p4 = Hh + Aa * 0.95 - side * 3.2 + UP * 0.6          # the far (back) side, never seen by the compare camera but seen while spinning
c3.location = B(p4); c3.rotation_euler = (B(Hh + Aa * 0.95) - B(p4)).to_track_quat('-Z', 'Y').to_euler()
render(W + "/%s_back.png" % TAG, 960, 540, c3)

if DO_EXPORT and cand is not None:
    os.makedirs(OUT, exist_ok=True)
    import shutil
    shutil.copyfile(W + "/%s_albedo.png" % TAG, OUT + "/VR_RollerG1_albedo.png")
    for o in b9brush: bpy.data.objects.remove(o, do_unlink=True)
    mw = cand.matrix_world.copy()
    cand.parent = b9root; cand.matrix_parent_inverse = b9root.matrix_world.inverted(); cand.matrix_world = mw
    cand.name = "VR_RollerV3_Brush_G1"; cand.data.name = "VR_RollerV3_Brush_G1"
    cand.data.materials[0].name = "VRM_RollerG1"
    bpy.ops.object.select_all(action='DESELECT')
    sel = [b9root] + marker + mounts + [cand]
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active = b9root
    bpy.ops.export_scene.fbx(filepath=OUT + "/VR_RollerV3_G1.fbx", use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False,
                             use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False,
                             path_mode='AUTO', embed_textures=False)
    log["exported"] = OUT + "/VR_RollerV3_G1.fbx"
json.dump(log, open(W + "/%s_log.json" % TAG, "w"), indent=1)
print("CHECK", json.dumps(log)); print("DONE", round(time.time() - T0, 1))
