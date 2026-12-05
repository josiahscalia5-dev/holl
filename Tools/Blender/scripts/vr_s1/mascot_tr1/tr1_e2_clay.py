# TR1 step E2 (Blender, PREVIEW): the clay renders of tr1_e_look.py were over-exposed (white). Re-render ONLY the two clay views from the
# exported decimated mesh (tr1_dec150k.npz) with the same cameras / light rig and exposure -1.6 (view transform Standard). No .blend saved.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_e2_clay.py tr1_clay
import bpy, sys, json, time
import numpy as np
from mathutils import Matrix, Vector
sys.argv = [sys.argv[0]]
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/tripo_1205/inspect/"; REN = OUT + "render/"
src = open(R + "Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_e_look.py", encoding="utf-8").read()
# reuse the look script but: load the decimated npz instead of decimating, clay only, exposure -1.6
head = src[:src.index("bpy.ops.wm.read_factory_settings")]
exec(head)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
d = np.load(OUT + "tr1_dec150k.npz"); V, F, UVc = d["co"], d["tris"], d["uv_corner"]
me = bpy.data.meshes.new("TR1_dec"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True)
me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
ob = bpy.data.objects.new("TR1", me); sc.collection.objects.link(ob); ob.matrix_world = Matrix(M_obj.tolist())
clay = bpy.data.materials.new("TR1_clay"); clay.use_nodes = True; cb = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
cb.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1); cb.inputs["Roughness"].default_value = 0.7; me.materials.append(clay)
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = -1.6; sc.render.film_transparent = True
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
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = en; ld.size = size
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.matrix_world = look_at(c_w + dirv.normalized() * dist, c_w, upv); rig.append(lo)
c_w = Vector((M_obj[:3, :3] @ V.mean(0) + M_obj[:3, 3]).tolist())
SF = CT["standalone_fit"]; Rsa = np.array(SF["R_model_to_cam"]); kpx = SF["k_px_per_model_unit"]; uc, vc = SF["centre_px"]; Wim = SF["image"][0]
Rn = T[:3, :3] / s_reg; xw, yw, zw = (Rn @ Rsa[0]), (Rn @ Rsa[1]), (Rn @ Rsa[2])
cen_w = T[:3, :3] @ np.array(SF["model_centre"]) + T[:3, 3]; ctr = cen_w + s_reg * (xw * (Wim / 2 - uc) / kpx + yw * (vc - Wim / 2) / kpx); posc = ctr + zw * 6.0
tc = bpy.data.cameras.new("StandaloneCam"); tc.type = "ORTHO"; tc.ortho_scale = Wim / kpx * s_reg; tc.clip_start = 0.1; tc.clip_end = 20
tco = bpy.data.objects.new("StandaloneCam", tc); sc.collection.objects.link(tco)
tco.matrix_world = Matrix(((xw[0], yw[0], zw[0], posc[0]), (xw[1], yw[1], zw[1], posc[1]), (xw[2], yw[2], zw[2], posc[2]), (0, 0, 0, 1))); sc.camera = tco
studio(c_w, Vector(zw.tolist()), Vector(yw.tolist()), 3.0); sc.render.resolution_x = sc.render.resolution_y = int(Wim)
sc.render.filepath = REN + "TR1_standalone_clay.png"; bpy.ops.render.render(write_still=True); print("PREVIEW clay standalone", flush=True)
cd = bpy.data.cameras.new("LockedCam"); cd.type = "PERSP"; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.lens = FX * 36.0; cd.shift_y = -(0.5 - CY) * H0 / W0; cd.clip_start = 0.01; cd.clip_end = 100
lc = bpy.data.objects.new("LockedCam", cd); sc.collection.objects.link(lc); lc.matrix_world = Matrix.Identity(4); sc.camera = lc
studio(c_w, (Vector((0, 0, 0)) - c_w).normalized(), Vector((0, 1, 0)), 3.0)
x0, y0, x1, y1 = 300, 170, 880, 790
sc.render.resolution_x, sc.render.resolution_y = W0, H0; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
sc.render.filepath = REN + "TR1_locked_clay.png"; bpy.ops.render.render(write_still=True); print("PREVIEW clay locked DONE", flush=True)
