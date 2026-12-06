# Inspect a Tripo roller GLB: bbox, tris, PCA, textured previews from several angles + cross-section. env T2_GLB, T2_OUT
import bpy, os, json, math, numpy as np
from mathutils import Vector
GLB = os.environ["T2_GLB"]; OUT = os.environ["T2_OUT"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
log = {"meshes": len(ms)}
co = np.concatenate([np.array([ (o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in ms])
log["tris"] = sum(len(o.data.polygons) for o in ms); log["verts"] = len(co)
log["bmin"] = co.min(0).tolist(); log["bmax"] = co.max(0).tolist()
c = co - co.mean(0); u, s, vt = np.linalg.svd(c[::7], full_matrices=False)
log["pca_sv"] = (s / s[0]).round(3).tolist(); log["pca_axes"] = vt.round(3).tolist()
log["mats"] = [(m.name, [n.image.size[:] for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]) for o in ms for m in o.data.materials]
print("CHECK", json.dumps(log))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; lit = os.environ.get('T2_LIT','0')=='1'; sc.display.shading.light = 'STUDIO' if lit else 'FLAT'; sc.display.shading.color_type = 'SINGLE' if lit else 'TEXTURE'; sc.display.shading.single_color = (0.95,0.6,0.8); sc.display.shading.show_cavity = lit
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.5, 0.5, 0.55)
sc.view_settings.view_transform = 'Standard'
ctr = Vector(co.mean(0)); R = float(np.linalg.norm(co.max(0) - co.min(0))) * 0.62
def cam(name, d):
    cd = bpy.data.cameras.new(name); cd.lens = 50
    co_ = bpy.data.objects.new(name, cd); sc.collection.objects.link(co_)
    d = Vector(d).normalized(); co_.location = ctr + d * R * float(os.environ.get("T2_DIST","2.6"))
    co_.rotation_euler = (ctr - co_.location).to_track_quat('-Z', 'Y').to_euler(); return co_
ax = Vector(vt[0]); 
views = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1), "d1": (1, 1, 0.8), "d2": (-1, 0.7, -0.6)}
sc.render.resolution_x = sc.render.resolution_y = 560
os.makedirs(OUT, exist_ok=True)
for k, d in views.items():
    sc.camera = cam("c" + k, d); sc.render.filepath = OUT + "/insp_%s.png" % k
    bpy.ops.render.render(write_still=True)
# cross-section: slice thickness histogram of radial extent around PCA axis 0 and others
for i in range(3):
    a = vt[i]; t = c @ a
    print("CHECK axis", i, "extent", float(t.min()), float(t.max()))
