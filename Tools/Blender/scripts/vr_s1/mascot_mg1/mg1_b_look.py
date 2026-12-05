# MG1 step B (Blender, LOOK): HIS raw Meshy GLB (as the UV-preserving 1.39 M-tri clustered copy from mg1_a_analyse.py, its OWN textures)
# registered at the locked compare camera -> 2x Eevee render (RGBA, mascot box) for the composite over the it422 scenery, plus one render
# from HIS standalone view direction in neutral studio light. Saves the light working blend Tools/Blender/work/mascot_mg1/mg1_look.blend.
# The source GLB is never opened or modified here. Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_b_look.py mg1_look
import bpy, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
R = "C:/Users/josia/thanksgiving/"
WK = R + "Tools/Blender/work/mascot_mg1/"; OUT = R + "Captures/meshy_1205/mg1/blender/"; REN = OUT + "render/"; TX = R + "Captures/meshy_1205/src/tex/"
os.makedirs(REN, exist_ok=True)
A = json.load(open(OUT + "A_analysis.json")); T = Matrix(A["matrix_world_model_to_cam"])
cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]
FX, FY, CY = cam["fx"], cam["fy"], cam["cy"]; W0, H0 = 1536, 864
t0 = time.time()
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
d = np.load(WK + "mg1_cluster.npz"); V, UV, F = d["V"], d["UV"], d["F"]
me = bpy.data.meshes.new("MG1_RAW_cluster"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True)
uvv = UV[F].reshape(-1, 2).astype(np.float32).copy(); uvv[:, 1] = 1 - uvv[:, 1]; me.uv_layers.new(name="UVMap").data.foreach_set("uv", uvv.ravel()); del uvv
me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
ob = bpy.data.objects.new("MG1_RAW_cluster", me); sc.collection.objects.link(ob); ob.matrix_world = T
ob["note"] = "HIS Meshy GLB, UV-preserving clustered copy (mg1_a_analyse.py), own textures; matrix_world = registration model -> locked camera"
log("mesh", len(V), len(F))
def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im
mat = bpy.data.materials.new("MG1_raw_meshy"); mat.use_nodes = True; nt = mat.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = img(TX + "basecolor.jpg"); nt.links.new(tb.outputs["Color"], bs.inputs["Base Color"])
tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = img(TX + "metalrough.png", True); sp = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(tr.outputs["Color"], sp.inputs[0]); nt.links.new(sp.outputs[1], bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = 0.0
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img(TX + "normal.png", True); nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
me.materials.append(mat)
cd = bpy.data.cameras.new("LockedCam"); cd.type = "PERSP"; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.lens = FX * 36.0; cd.shift_y = -(0.5 - CY) * H0 / W0; cd.clip_start = 0.01; cd.clip_end = 100
lc = bpy.data.objects.new("LockedCam", cd); sc.collection.objects.link(lc); lc.matrix_world = Matrix.Identity(4); sc.camera = lc
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True; bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
def light(name, typ, energy, color, M, size=1.0):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if typ == "AREA": ld.size = size
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.matrix_world = M; return lo
def look_at(pos, target, up=Vector((0, 1, 0))):
    z = (pos - target).normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    return Matrix(((x[0], y[0], z[0], pos[0]), (x[1], y[1], z[1], pos[1]), (x[2], y[2], z[2], pos[2]), (0, 0, 0, 1)))
c_w = T @ Vector(A["model_centre_bbox_model"])
rig = [light("Key", "AREA", 260, (1.0, 0.93, 0.88), look_at(c_w + Vector((1.4, 1.6, 0.9)), c_w), 1.5),
       light("Fill", "AREA", 90, (0.8, 0.9, 1.0), look_at(c_w + Vector((-1.6, 0.4, 1.2)), c_w), 2.0),
       light("PortalRim", "AREA", 220, (1.0, 0.85, 0.6), look_at(c_w + Vector((0.3, 0.9, -2.0)), c_w), 1.2)]
bg.inputs[0].default_value = (0.62, 0.52, 0.78, 1); bg.inputs[1].default_value = 0.55
bpy.ops.wm.save_as_mainfile(filepath=WK + "mg1_look.blend", compress=True); log("saved look blend")
bx = A["bbox_raw_px"]; m = 40; x0, y0, x1, y1 = max(0, bx[0] - m), max(0, bx[1] - m), min(W0, bx[2] + m), min(H0, bx[3] + m)
sc.render.resolution_x, sc.render.resolution_y = W0, H0; sc.render.resolution_percentage = 200; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
sc.render.filepath = REN + "RAW_locked_2x.png"; bpy.ops.render.render(write_still=True); log("locked render")
sc.render.use_border = False; sc.render.resolution_percentage = 100
# standalone view: HIS standalone picture is a rear three-quarter product shot, the same side as the locked camera -> camera on the
# mascot-to-locked-camera line, neutral studio light, white-ish background
Rn = T.to_3x3().normalized(); s = T.to_3x3().col[0].length; upw = (Rn @ Vector((0, 0, 1))).normalized()
dw = (Vector((0, 0, 0)) - c_w).normalized()
dw = (dw - upw * dw.dot(upw)).normalized() * math.cos(math.radians(12)) + upw * math.sin(math.radians(12))
tc = bpy.data.cameras.new("StandaloneCam"); tc.lens = 85; tco = bpy.data.objects.new("StandaloneCam", tc); sc.collection.objects.link(tco); sc.camera = tco
Hm = 2.0 * s; dist = Hm * 3.4; tco.matrix_world = look_at(c_w + dw * dist, c_w + upw * (0.02 * Hm), upw)
for o in rig: bpy.data.objects.remove(o, do_unlink=True)
side = upw.cross(dw).normalized()
light("StudioKey", "AREA", 320, (1, 1, 1), look_at(c_w + (dw + side * 0.9 + upw * 0.9).normalized() * dist, c_w, upw), 2.5)
light("StudioFill", "AREA", 140, (1, 1, 1), look_at(c_w + (dw - side * 1.0 + upw * 0.2).normalized() * dist, c_w, upw), 3.0)
light("StudioTop", "AREA", 120, (1, 1, 1), look_at(c_w + (upw * 1.0 - dw * 0.3).normalized() * dist, c_w, dw), 3.0)
bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.65
sc.render.resolution_x = sc.render.resolution_y = 900; sc.render.film_transparent = True
sc.render.filepath = REN + "RAW_standalone.png"; bpy.ops.render.render(write_still=True); log("standalone render")
json.dump({"standalone_cam_dir_world": list(dw), "up_world": list(upw), "dist": dist, "lens": 85, "box_locked": [x0, y0, x1, y1]}, open(OUT + "B_look_info.json", "w"), indent=1)
print("DONE look %.0fs" % (time.time() - t0))
