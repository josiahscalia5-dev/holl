# TR1 step E (Blender, LOOK = Blender PREVIEW, not Unity): HIS Tripo mascot as the UV-preserving clustered copy (tr1_c_register.py) ->
# Decimate (collapse) to about 150k triangles (UVs kept) -> exported as tr1_dec150k.npz; then EEVEE renders with its ORIGINAL Tripo
# material (base colour + metallic-roughness + normal) and an untextured clay version under soft neutral light, at HIS standalone camera
# (orthographic 1254 x 1254) and at the locked compare camera (1536 x 864). Registration TR1_register.json; cameras = mg1_d_build.py.
# Never saves a .blend. Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_e_look.py tr1_look
import bpy, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/tripo_1205/inspect/"; WK = R + "Tools/Blender/work/mascot_tr1/"; REN = OUT + "render/"; TX = OUT + "tex/"
os.makedirs(REN, exist_ok=True); t0 = time.time()
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
PJ = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/O3_PARTS.json")); A = json.load(open(R + "Captures/meshy_1205/mg1/blender/A_analysis.json"))
CT = json.load(open(R + "Captures/meshy_1205/mg1/blender/C_texture.json")); REG = json.load(open(OUT + "TR1_register.json"))
FIT = np.array(PJ["blender"]["fit_matrix_world_model_to_cam"]); CAMP = PJ["blender"]["camera"]; T = np.array(A["matrix_world_model_to_cam"]); s_reg = float(np.linalg.norm(T[:3, 0]))
MREG = np.array(REG["tr1_world_to_mg1_model"]); M_obj = FIT @ MREG
FX, CY, W0, H0 = CAMP["fx"], CAMP["cy"], CAMP["w"], CAMP["h"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
d = np.load(WK + "tr1_cluster.npz"); V, UV, F = d["V"], d["UV"], d["F"]
me = bpy.data.meshes.new("TR1_cluster"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True)
me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[F].reshape(-1, 2).astype(np.float32).ravel())
me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); del d
ob = bpy.data.objects.new("TR1", me); sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
mod = ob.modifiers.new("Dec", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = 150000.0 / len(F); mod.use_collapse_triangulate = True
td = time.time(); bpy.ops.object.modifier_apply(modifier="Dec"); me = ob.data; log("decimate", len(F), "->", len(me.polygons), "in %.0fs" % (time.time() - td))
me.calc_loop_triangles(); nT = len(me.loop_triangles); nV = len(me.vertices)
co = np.empty(nV * 3, np.float32); me.vertices.foreach_get("co", co); tri = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri)
tl = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); uvl = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uvl)
vn = np.empty(nV * 3, np.float32); me.vertex_normals.foreach_get("vector", vn)
np.savez(OUT + "tr1_dec150k.npz", co=co.reshape(-1, 3), tris=tri.reshape(-1, 3), uv_corner=uvl.reshape(-1, 2)[tl].reshape(-1, 3, 2), vnormal=vn.reshape(-1, 3),
         note=np.array("TR1 world (Blender Z up) like tr1_mesh.npz; uv_corner Blender convention (v up); made from tr1_cluster.npz by Decimate collapse"))
log("EXPORTED tr1_dec150k.npz", nV, nT)
ob.matrix_world = Matrix(M_obj.tolist())
def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im
mat = bpy.data.materials.new("TR1_tripo_original"); mat.use_nodes = True; nt = mat.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = img(TX + "basecolor.jpg"); nt.links.new(tb.outputs["Color"], bs.inputs["Base Color"])
tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = img(TX + "metalrough.jpg", True); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tr.outputs["Color"], sp.inputs[0])
nt.links.new(sp.outputs[1], bs.inputs["Roughness"]); nt.links.new(sp.outputs[2], bs.inputs["Metallic"])
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img(TX + "normal.png", True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"
nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
clay = bpy.data.materials.new("TR1_clay"); clay.use_nodes = True; cb = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
cb.inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1); cb.inputs["Roughness"].default_value = 0.65
me.materials.clear(); me.materials.append(mat)
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True; bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.55
def look_at(pos, target, up):
    z = (pos - target).normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    return Matrix(((x[0], y[0], z[0], pos[0]), (x[1], y[1], z[1], pos[1]), (x[2], y[2], z[2], pos[2]), (0, 0, 0, 1)))
rig = []
def studio(c_w, dwv, upv, dist):
    for o in rig: bpy.data.objects.remove(o, do_unlink=True)
    rig.clear(); side = upv.cross(dwv).normalized()
    for name, en, dirv, size in (("Key", 300, (dwv + side * 0.8 + upv * 0.9), 2.5), ("Fill", 140, (dwv - side * 1.0 + upv * 0.2), 3.0), ("Top", 110, (upv * 1.0 - dwv * 0.3), 3.0)):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = en; ld.size = size; ld.color = (1, 1, 1)
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.matrix_world = look_at(c_w + dirv.normalized() * dist, c_w, upv); rig.append(lo)
c_w = Vector((M_obj[:3, :3] @ V.mean(0) + M_obj[:3, 3]).tolist())
def shoot(path, clayed):
    me.materials[0] = clay if clayed else mat; sc.render.filepath = path; bpy.ops.render.render(write_still=True); log("PREVIEW", path)
# standalone camera (mg1_d_build.py lines 371-377)
SF = CT["standalone_fit"]; Rsa = np.array(SF["R_model_to_cam"]); kpx = SF["k_px_per_model_unit"]; uc, vc = SF["centre_px"]; Wim = SF["image"][0]
Rn = T[:3, :3] / s_reg; xw, yw, zw = (Rn @ Rsa[0]), (Rn @ Rsa[1]), (Rn @ Rsa[2])
cen_w = T[:3, :3] @ np.array(SF["model_centre"]) + T[:3, 3]; ctr = cen_w + s_reg * (xw * (Wim / 2 - uc) / kpx + yw * (vc - Wim / 2) / kpx); posc = ctr + zw * 6.0
tc = bpy.data.cameras.new("StandaloneCam"); tc.type = "ORTHO"; tc.ortho_scale = Wim / kpx * s_reg; tc.clip_start = 0.1; tc.clip_end = 20
tco = bpy.data.objects.new("StandaloneCam", tc); sc.collection.objects.link(tco)
tco.matrix_world = Matrix(((xw[0], yw[0], zw[0], posc[0]), (xw[1], yw[1], zw[1], posc[1]), (xw[2], yw[2], zw[2], posc[2]), (0, 0, 0, 1))); sc.camera = tco
studio(c_w, Vector(zw.tolist()), Vector(yw.tolist()), 3.0)
sc.render.resolution_x = sc.render.resolution_y = int(Wim); sc.render.resolution_percentage = 100
shoot(REN + "TR1_standalone_tex.png", False); shoot(REN + "TR1_standalone_clay.png", True)
# locked compare camera (mg1_b_look.py)
cd = bpy.data.cameras.new("LockedCam"); cd.type = "PERSP"; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.lens = FX * 36.0; cd.shift_y = -(0.5 - CY) * H0 / W0; cd.clip_start = 0.01; cd.clip_end = 100
lc = bpy.data.objects.new("LockedCam", cd); sc.collection.objects.link(lc); lc.matrix_world = Matrix.Identity(4); sc.camera = lc
dl = (Vector((0, 0, 0)) - c_w).normalized(); studio(c_w, dl, Vector((0, 1, 0)), 3.0)
x0, y0, x1, y1 = 300, 170, 880, 790
sc.render.resolution_x, sc.render.resolution_y = W0, H0; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
shoot(REN + "TR1_locked_tex.png", False); shoot(REN + "TR1_locked_clay.png", True)
json.dump({"decimated_tris": nT, "decimated_verts": nV, "object_matrix_tr1_world_to_locked_cam": M_obj.round(7).tolist(), "light": "white studio rig (key 300 W / fill 140 W / top 110 W area) + white world 0.55",
           "view_transform": "Standard", "engine": sc.render.engine}, open(OUT + "E_look_info.json", "w"), indent=1)
print("DONE look %.0fs" % (time.time() - t0))
