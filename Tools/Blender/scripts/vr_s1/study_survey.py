# Read-only survey of the owner's Opening Study v2 .blend (lead 17a21286). Prints one compact JSON summary; saves nothing.
import bpy, json, sys
from mathutils import Vector

out = {"file": bpy.data.filepath, "unit_scale": bpy.context.scene.unit_settings.scale_length, "render_res": [bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y]}


def coll_tree(c, depth=0):
    objs = list(c.objects)
    verts = 0
    types = {}
    for o in objs:
        types[o.type] = types.get(o.type, 0) + 1
        if o.type == 'MESH':
            verts += len(o.data.vertices)
    node = {"name": c.name, "n_obj": len(objs), "types": types, "verts": verts, "hide_render": c.hide_render}
    kids = [coll_tree(k, depth + 1) for k in c.children]
    if kids:
        node["children"] = kids
    return node


out["collections"] = [coll_tree(c) for c in bpy.context.scene.collection.children]
mods = {}
psys = []
curves = 0
for o in bpy.context.scene.objects:
    for m in getattr(o, "modifiers", []):
        mods[m.type] = mods.get(m.type, 0) + 1
    if o.type == 'MESH' and o.particle_systems:
        psys.append([o.name, [p.settings.type for p in o.particle_systems], [p.settings.count for p in o.particle_systems]])
    if o.type in ('CURVE', 'CURVES'):
        curves += 1
out["modifier_types"] = mods
out["particle_systems"] = psys[:20]
out["n_curve_objects"] = curves
cams = []
for o in bpy.context.scene.objects:
    if o.type == 'CAMERA':
        d = o.data
        cams.append({"name": o.name, "loc": [round(v, 4) for v in o.matrix_world.translation], "rot_euler": [round(v, 5) for v in o.matrix_world.to_euler('XYZ')],
                     "matrix": [[round(v, 6) for v in row] for row in o.matrix_world], "lens": d.lens, "sensor_w": d.sensor_width, "sensor_h": d.sensor_height,
                     "sensor_fit": d.sensor_fit, "shift": [d.shift_x, d.shift_y], "type": d.type})
out["cameras"] = cams
out["scene_camera"] = bpy.context.scene.camera.name if bpy.context.scene.camera else None
# world bounds of every top-level collection's mesh objects + some named key objects
def bounds(objs):
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9)); n = 0
    for o in objs:
        if o.type not in ('MESH', 'CURVE', 'CURVES'):
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w)); n += 1
    return None if n == 0 else [[round(v, 3) for v in mn], [round(v, 3) for v in mx]]
out["collection_bounds"] = {c.name: bounds(c.all_objects) for c in bpy.context.scene.collection.children}
mats = sorted({s.material.name for o in bpy.context.scene.objects for s in getattr(o, "material_slots", []) if s.material})
out["n_materials"] = len(mats)
out["materials"] = mats[:80]
out["n_images"] = len(bpy.data.images)
out["images"] = [[i.name, list(i.size), i.filepath] for i in bpy.data.images][:20]
out["lights"] = [[o.name, o.data.type, round(o.data.energy, 1)] for o in bpy.context.scene.objects if o.type == 'LIGHT'][:30]
out["texts"] = [t.name for t in bpy.data.texts]
print("SURVEY_JSON " + json.dumps(out))
