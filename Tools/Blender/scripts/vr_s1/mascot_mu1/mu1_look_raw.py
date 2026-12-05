# blender:mu1-look (2026-12-04): bring the owner's RAW Meshy mascot GLB into Blender, register it to HIS mascot at the LOCKED compare
# camera (pose from Captures/meshy_1204/ultra_fluffy/work/B_register.json = object transform only, mesh untouched), save
# Tools/Blender/work/mascot_mu1/mu1_registered.blend, then render with its OWN textures: locked camera 2x (border = mascot box, RGBA)
# + a neutral-studio turnaround (rear / his rear three-quarter / side / front). Source GLB is read only.
import bpy, json, math, os, time
from mathutils import Matrix, Vector
R = "C:/Users/josia/thanksgiving/"
SRC = R + "Captures/meshy_1204/ultra_fluffy/src/Meshy_AI_Ultra_Fluffy_Plush_Mascot_20261204_image-to-3d-texture.glb"
WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; REN = R + "Captures/meshy_1204/ultra_fluffy/look/render/"; os.makedirs(REN, exist_ok=True)
BLEND = R + "Tools/Blender/work/mascot_mu1/mu1_registered.blend"; os.makedirs(os.path.dirname(BLEND), exist_ok=True)
reg = json.load(open(WK + "B_register.json")); T = Matrix(reg["matrix_world_model_to_cam"])
cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]
FX, FY, CY = cam["fx"], cam["fy"], cam["cy"]; W0, H0 = 1536, 864
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
objs = [o for o in sc.objects if o.type == "MESH"]; ob = objs[0]; ob.name = "Meshy_UltraFluffy_RAW"
print("CHECK import %.1fs meshes=%d" % (time.time() - t0, len(objs)))
for o in sc.objects:                                    # importer may add an empty / parent: keep the mesh only, transform = registration
    if o is not ob and o.type == "EMPTY": pass
ob.parent = None; ob.matrix_world = T
ob["mu1_note"] = "RAW Meshy GLB, mesh data untouched; matrix_world = registration model->locked camera space (B_register.json)"
ob["mu1_register_pose"] = json.dumps(reg["pose"])
me = ob.data; info = {"object": ob.name, "verts": len(me.vertices), "polys": len(me.polygons), "loop_tris": sum(len(p.vertices) - 2 for p in me.polygons),
                      "materials": [m.name for m in me.materials], "images": {i.name: list(i.size) for i in bpy.data.images}}
mat = me.materials[0]; nodes = mat.node_tree.nodes; bs = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
info["principled_links"] = sorted({l.to_socket.name for l in mat.node_tree.links if l.to_node == bs})
# locked camera (same convention as Captures/meshy_1203/o3/v4/o3v4_build.py)
cd = bpy.data.cameras.new("LockedCam"); cd.type = "PERSP"; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.lens = FX * 36.0; cd.shift_y = -(0.5 - CY) * H0 / W0; cd.clip_start = 0.01; cd.clip_end = 100
lc = bpy.data.objects.new("LockedCam", cd); sc.collection.objects.link(lc); lc.matrix_world = Matrix.Identity(4); sc.camera = lc
sc.render.resolution_x, sc.render.resolution_y = W0, H0
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 24
except Exception: pass
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
# opening-like light: soft violet ambient, warm key from the portal side (behind / right of the mascot), cool fill from the camera side
def light(name, typ, energy, color, M, size=1.0):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if typ == "AREA": ld.size = size
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.matrix_world = M; return lo
def look_at(pos, target, up=Vector((0, 1, 0))):
    z = (pos - target).normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    M = Matrix(((x[0], y[0], z[0], pos[0]), (x[1], y[1], z[1], pos[1]), (x[2], y[2], z[2], pos[2]), (0, 0, 0, 1))); return M
c_w = T @ Vector(reg["model_centre_bbox_model"])
rig = []
def opening_light():
    for o in rig: bpy.data.objects.remove(o, do_unlink=True)
    rig.clear(); bg.inputs[0].default_value = (0.62, 0.52, 0.78, 1); bg.inputs[1].default_value = 0.55
    rig.append(light("Key", "AREA", 260, (1.0, 0.93, 0.88), look_at(c_w + Vector((1.4, 1.6, 0.9)), c_w), 1.5))
    rig.append(light("Fill", "AREA", 90, (0.8, 0.9, 1.0), look_at(c_w + Vector((-1.6, 0.4, 1.2)), c_w), 2.0))
    rig.append(light("PortalRim", "AREA", 220, (1.0, 0.85, 0.6), look_at(c_w + Vector((0.3, 0.9, -2.0)), c_w), 1.2))
opening_light()
bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
print("CHECK saved %s %.1fs" % (BLEND, time.time() - t0))
# (a)+(c) locked camera at 2x, border = mascot box (+ margin) -> PIL makes the 1x composite and the close-ups
bx = reg["bbox_raw"]; m = 40; x0, y0, x1, y1 = max(0, bx[0] - m), max(0, bx[1] - m), min(W0, bx[2] + m), min(H0, bx[3] + m)
sc.render.resolution_percentage = 200; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
sc.render.filepath = REN + "RAW_locked_2x.png"
try: bpy.ops.render.render(write_still=True); info["engine_locked"] = sc.render.engine
except Exception as ex:
    print("CHECK eevee failed -> workbench", ex); sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"
    bpy.ops.render.render(write_still=True); info["engine_locked"] = "BLENDER_WORKBENCH"
print("CHECK locked render %.1fs" % (time.time() - t0))
sc.render.use_border = False; sc.render.resolution_percentage = 100
# (b) turnaround in neutral studio light: camera directions in MODEL space (front = model -Y = glTF +Z), mapped by the registration
Rm = T.to_3x3(); s = Rm.col[0].length; Rn = Rm.normalized(); upw = (Rn @ Vector((0, 0, 1))).normalized()
lc_dir_model = (Rn.inverted() @ (Vector((0, 0, 0)) - c_w)).normalized()    # direction from the mascot to the locked camera, model space
views = [("rear_gameplay", Vector((0, 1, 0.18))), ("his_rear34", lc_dir_model), ("side_right", Vector((1, 0, 0.12))), ("front", Vector((0, -1, 0.12)))]
tc = bpy.data.cameras.new("TurnCam"); tc.lens = 70; tco = bpy.data.objects.new("TurnCam", tc); sc.collection.objects.link(tco); sc.camera = tco
sc.render.resolution_x = sc.render.resolution_y = 900; sc.render.film_transparent = False
for o in rig: bpy.data.objects.remove(o, do_unlink=True)
rig.clear(); bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1); bg.inputs[1].default_value = 0.7
key = light("StudioKey", "AREA", 300, (1, 1, 1), Matrix.Identity(4), 2.0); fil = light("StudioFill", "AREA", 110, (1, 1, 1), Matrix.Identity(4), 3.0)
H = 1.902 * s; dist = H * 2.9
for nm, dm in views:
    dw = (Rn @ dm.normalized()).normalized(); pos = c_w + dw * dist
    tco.matrix_world = look_at(pos, c_w, upw); side = upw.cross(dw).normalized()
    key.matrix_world = look_at(c_w + (dw + side * 0.9 + upw * 0.8).normalized() * dist, c_w, upw)
    fil.matrix_world = look_at(c_w + (dw - side * 1.0 + upw * 0.2).normalized() * dist, c_w, upw)
    sc.render.filepath = REN + "TURN_" + nm + ".png"
    try: bpy.ops.render.render(write_still=True)
    except Exception as ex: print("CHECK turn render failed", nm, ex)
    print("CHECK turn %s %.1fs" % (nm, time.time() - t0))
info["seconds"] = round(time.time() - t0, 1); json.dump(info, open(WK + "C_blender_info.json", "w"), indent=1)
print("DONE", json.dumps(info)[:600])
