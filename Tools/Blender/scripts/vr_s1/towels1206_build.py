# TOWELS 1206 (towel specialist, wave 1b, lead 253fa86e): Meshy towel-stack GLB -> normalized game mesh (<= 8k tris), studio turntable,
# compare-camera composite over the current Unity render (holdouts = door rim / casing so occlusion is honest), optional FBX + texture export.
# env: TW_GLB (path), TW_TAG, TW_YAW (deg, extra Blender yaw after the PCA alignment so the fold front faces -Y), TW_EXPORT=1,
#      TW_PLACE = json list of placements [{"name","box":[x0,x1,y0,y1],"anchor":[ux,uz],"yaw":deg}] (solved at the locked compare camera)
import bpy, bmesh, json, math, os, numpy as np
from mathutils import Matrix, Vector
ROOT = "C:/Users/josia/thanksgiving"; W = ROOT + "/Captures/full_1206/towels"
GLB = os.environ["TW_GLB"]; TAG = os.environ.get("TW_TAG", "t1"); YAW = float(os.environ.get("TW_YAW", "0"))
EXPORT = os.environ.get("TW_EXPORT", "0") == "1"
PLACE = json.loads(os.environ.get("TW_PLACE", "[]"))
OUTD = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/Gen1206/Towels/"
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C); RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT); UP = np.array([0.0, 1.0, 0.0])
Bm = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])      # Unity -> Blender
def proj(P):
    d = P - C; z = d @ FWD
    return 768 + (d @ RIGHT) / z * 25 / 36 * 1536, 864 * (0.5 - ((d @ UP) / z) * 25 / 20.25 - 0.13), z
def Ry(t):
    t = math.radians(t); return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
log = {"glb": GLB, "tag": TAG}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
ms = [o for o in sc.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
ntri = sum(len(p.vertices) - 2 for p in me.polygons); log["tris_in"] = ntri
if ntri > 8000:
    md = ob.modifiers.new("dec", 'DECIMATE'); md.ratio = 7900 / ntri; bpy.ops.object.modifier_apply(modifier="dec")
    ntri = sum(len(p.vertices) - 2 for p in me.polygons)
log["tris"] = ntri
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
xy = V[:, :2] - V[:, :2].mean(0); ev, evec = np.linalg.eigh(np.cov(xy.T)); ax = evec[:, np.argmax(ev)]
ang = -math.atan2(ax[1], ax[0]) + math.radians(YAW)
R2 = Matrix.Rotation(ang, 4, 'Z'); me.transform(R2); me.update()
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
lo, hi = V.min(0), V.max(0); ext = max(hi[0] - lo[0], hi[1] - lo[1]); s = 1.0 / ext
me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
me.update(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
lo, hi = V.min(0), V.max(0); log["dims"] = [round(float(v), 3) for v in (hi - lo)]
ob.name = "VR_TowelG1_" + TAG; me.name = ob.name
mat = ob.active_material
img = None
for n in mat.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and img is None: img = n.image
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
# preview look ~ Unity URP Lit + emission(albedo) 0.35, no specular
nt = mat.node_tree
try:
    bsdf.inputs["Roughness"].default_value = 0.9
    tl = next(l for l in nt.links if l.to_node == bsdf and l.to_socket.name == "Base Color")
    nt.links.new(tl.from_socket, bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = 0.35
    for nm in ("Metallic",):
        for l in list(nt.links):
            if l.to_node == bsdf and l.to_socket.name == nm: nt.links.remove(l)
        bsdf.inputs[nm].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.1
except Exception as e: log["mat_err"] = str(e)
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; break
    except TypeError: continue
sc.view_settings.view_transform = 'Standard'
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
bg = [n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'][0]; bg.inputs[0].default_value = (0.62, 0.55, 0.78, 1); bg.inputs[1].default_value = 0.8
sd = bpy.data.lights.new("key", 'SUN'); sd.energy = 2.0; sun = bpy.data.objects.new("key", sd); sc.collection.objects.link(sun)
kd = Vector(Bm @ (-FWD * 0.6 + UP * 0.7 + RIGHT * 0.3)).normalized(); sun.rotation_euler = (-kd).to_track_quat('-Z', 'Y').to_euler()
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
def render(path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
# studio turntable: front (-Y), right, back, left, 3/4
cd = bpy.data.cameras.new("st"); cd.lens = 50; st = bpy.data.objects.new("st", cd); sc.collection.objects.link(st); sc.camera = st
cz = (hi[2] - lo[2]) / 2
for k, a in enumerate((0, 90, 180, 270, 35)):
    r = 3.2; el = 0.55 if k < 4 else 0.9
    p = Vector((math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r, cz + el))
    st.location = p; st.rotation_euler = (Vector((0, 0, cz)) - p).to_track_quat('-Z', 'Y').to_euler()
    render(W + "/%s_tt%d.png" % (TAG, k), 420, 420)
# compare-camera composite
if PLACE:
    for f, nm in (("DoorV3/VR_DoorV3.fbx", "door"), (os.environ.get("TW_CASING", "DrumV2/VR_DrumV2_Door.fbx"), "casing"), ("PortalTunnelV1/VR_PT1_PortalBulbs.fbx", "bulbs")):
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=(f if ":" in f else ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/" + f))
        for o in [o for o in bpy.data.objects if o not in pre]:
            if o.type != 'MESH': continue
            o.is_holdout = True
            if any(o.name.startswith(h) for h in ("VRD2_DoorRim", "VRD2_DoorBulbs", "VRD2_DoorLip", "VRDR3_Bulbs")): o.hide_render = True
            # FBX import: Blender coords of the FBX == B(unity) at identity transform (door assets are at identity)
    # the console (with its assembler transform) as holdout; its own towels hidden (the patch hides them in Unity)
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/ConsoleV3/VR_ConsoleV3.fbx"); bpy.context.view_layer.update()
    Mc = Bm @ Ry(154.8085) @ (np.eye(3) * 0.37) @ Bm.T; tc = Bm @ np.array([2.2306, 0.0342, 7.8895])
    Mc4 = Matrix(((Mc[0, 0], Mc[0, 1], Mc[0, 2], tc[0]), (Mc[1, 0], Mc[1, 1], Mc[1, 2], tc[1]), (Mc[2, 0], Mc[2, 1], Mc[2, 2], tc[2]), (0, 0, 0, 1)))
    for o in [o for o in bpy.data.objects if o not in pre and o.parent is None]: o.matrix_world = Mc4 @ o.matrix_world
    for o in [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']:
        o.is_holdout = True
        if o.name.startswith("VRC3_Towel"): o.hide_render = True
    cam_d = bpy.data.cameras.new("cc"); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.sensor_width = 36.0; cam_d.sensor_height = 20.25; cam_d.lens = 25.0
    cam_d.shift_y = -0.13 * 20.25 / 36.0; cam_d.clip_start, cam_d.clip_end = 0.05, 300.0
    cc = bpy.data.objects.new("cc", cam_d); sc.collection.objects.link(cc)
    rb, ub, bb = Bm @ RIGHT, Bm @ UP, -(Bm @ FWD)
    cc.matrix_world = Matrix.Translation(Vector(Bm @ C)) @ Matrix(((rb[0], ub[0], bb[0]), (rb[1], ub[1], bb[1]), (rb[2], ub[2], bb[2]))).to_4x4()
    Vl = np.stack([-V[:, 0], V[:, 2], -V[:, 1]], 1)    # Blender canonical -> Unity local
    log["place"] = []
    for P in PLACE:
        x0, x1, y0, y1 = P["box"]; yaw = P["yaw"]; ux, uz = P["anchor"]; sc_ = P.get("s0", 0.8); uy = P.get("y0", 2.8)
        pos = np.array([ux, uy, uz])
        sy_ = sc_
        for it in range(40):
            S = np.array([sc_, sy_, sc_])
            Wp = (Vl * S) @ Ry(yaw).T + pos; px, py, z = proj(Wp)
            sc_ *= (x1 - x0) / (px.max() - px.min())
            if "base_y" not in P: sy_ *= (y1 - y0) / (py.max() - py.min())
            S = np.array([sc_, sy_, sc_])
            Wp = (Vl * S) @ Ry(yaw).T + pos; px, py, z = proj(Wp); zm = float(np.median(z))
            pos = pos + RIGHT * ((x0 + x1) / 2 - (px.max() + px.min()) / 2) / (25 / 36 * 1536) * zm
            if "base_y" in P:
                pos[1] = P["base_y"]; sy_ *= (py.max() - y0) / max(py.max() - py.min(), 1) if False else 1.0
                Wp = (Vl * np.array([sc_, sy_, sc_])) @ Ry(yaw).T + pos; px, py, z = proj(Wp)
                sy_ *= (py.max() - y0) / max(py.max() - py.min(), 1)
            else:
                pos[1] += (py.max() - y1) / (25 / 20.25 * 864) * zm
        S = np.array([sc_, sy_, sc_])
        Wp = (Vl * S) @ Ry(yaw).T + pos; px, py, z = proj(Wp)
        rec = dict(name=P["name"], pos=[round(float(v), 4) for v in pos], yaw=yaw, scale=[round(float(v), 4) for v in S],
                   px=[int(px.min()), int(px.max())], py=[int(py.min()), int(py.max())])
        log["place"].append(rec)
        o2 = ob.copy(); sc.collection.objects.link(o2); o2.name = "PV_" + P["name"]
        M = Bm @ Ry(yaw) @ np.diag(S) @ Bm.T; t = Bm @ pos
        o2.matrix_world = Matrix(((M[0, 0], M[0, 1], M[0, 2], t[0]), (M[1, 0], M[1, 1], M[1, 2], t[1]), (M[2, 0], M[2, 1], M[2, 2], t[2]), (0, 0, 0, 1)))
    ob.hide_render = True
    sc.camera = cc; render(W + "/%s_cam.png" % TAG, 1536, 864)
    if os.environ.get("TW_MASKS", "0") == "1":
        em = bpy.data.materials.new("mask_white"); em.use_nodes = True; ntm = em.node_tree
        for nd in list(ntm.nodes): ntm.nodes.remove(nd)
        e = ntm.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.0; o_ = ntm.nodes.new("ShaderNodeOutputMaterial"); ntm.links.new(e.outputs[0], o_.inputs[0])
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumV2/VR_DrumV2_Door.fbx")
        oldc = [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']
        for o in oldc:
            if not o.name.startswith("VRD2_DoorCasing"): o.hide_render = True
        oldc = [o for o in oldc if o.name.startswith("VRD2_DoorCasing")]
        newc = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("VR_DoorCasingG1")]
        sc.render.engine = sc.render.engine
        sc.view_settings.view_transform = 'Standard'
        for o in [o for o in bpy.data.objects if o.name.startswith("PV_")]: o.hide_render = True
        for grp, tagm in ((oldc, "mask_old"), (newc, "mask_new")):
            for o in oldc + newc:
                o.hide_render = o not in grp
                if o in grp:
                    o.is_holdout = False; o.data.materials.clear(); o.data.materials.append(em)
            render(W + "/%s_%s.png" % (TAG, tagm), 1536, 864)
    ob.hide_render = False
if EXPORT:
    os.makedirs(OUTD, exist_ok=True)
    for o in sc.objects: o.select_set(False)
    for o in list(sc.objects):
        if o != ob and o.type == 'MESH': o.hide_set(True)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if img is not None:
        img.filepath_raw = OUTD + "VR_TowelG1_%s_albedo.png" % TAG; img.file_format = 'PNG'; img.save(); log["albedo"] = img.filepath_raw
    bpy.ops.export_scene.fbx(filepath=OUTD + "VR_TowelG1_%s.fbx" % TAG, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True,
                             mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
    log["fbx"] = OUTD + "VR_TowelG1_%s.fbx" % TAG
json.dump(log, open(W + "/%s_log.json" % TAG, "w"), indent=1)
print("TWLOG", json.dumps(log))
