"""Evaluate a GENERATED 3D scene (GLB / glTF / FBX / OBJ from an image-to-3D service) against the approved frame.

Owner brief 2026-11-28 13:17 (Rodin WorldGen / Mira-Scene tests): real textured editable geometry, proportions, and the look
held during CONTINUOUS camera movement. This script only reads the model (never exports into the game) and renders with
Workbench (fast on the iGPU, no lights needed):
  matched.png          textured, UNLIT (generated textures carry their own baked light) from the source / matched camera
  clay_matched.png     neutral grey studio shading from the same camera (proves real geometry, shows facets / holes)
  angle_1..5.png       textured views from outside / around the scene (front, left, right, high oblique, back)
  fly_00..NN.png       forward fly-through from the matched camera along its view direction (continuous movement)
  stats.json           objects, triangles, materials, image textures (+ sizes), vertex colours, bounding box, camera used

Headless (through the heavy-process lock):
  BWK_GLB=<model> BWK_OUT=<new empty dir> bash Tools/blender_run.sh Tools/Blender/scripts/eval_scene_glb.py <logname>
Optional environment variables (Blender coordinates: Z up; glTF -Z forward becomes Blender +Y after import):
  BWK_CAM  = JSON {"loc":[x,y,z], "dir":[x,y,z], "hfov":70}     default: origin looking +Y if the origin lies inside the
             scene bounds (typical image-to-scene convention), else the bounds' -Y side looking +Y; hfov 70
  BWK_FLY  = JSON {"frames":24, "dist":<scene units>}           default: 24 frames over 45 % of the bounds' extent along dir
  BWK_RES  = "1280x720" (default)                               BWK_HIDE = comma-separated object-name substrings to hide
  BWK_ONLY = comma-separated subset of: matched,clay,angles,fly,stats
"""
import json
import math
import os

import bpy
from mathutils import Vector

src = os.environ["BWK_GLB"]
out = os.environ["BWK_OUT"]
os.makedirs(out, exist_ok=True)
only = set((os.environ.get("BWK_ONLY") or "matched,clay,angles,fly,stats").split(","))
rx, ry = (int(v) for v in (os.environ.get("BWK_RES") or "1280x720").lower().split("x"))
hide = [h.strip().lower() for h in (os.environ.get("BWK_HIDE") or "").split(",") if h.strip()]

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in (".glb", ".gltf"):
    bpy.ops.import_scene.gltf(filepath=src)
elif ext == ".fbx":
    bpy.ops.import_scene.fbx(filepath=src)
elif ext == ".obj":
    bpy.ops.wm.obj_import(filepath=src)
elif ext == ".ply":
    bpy.ops.wm.ply_import(filepath=src)
else:
    raise SystemExit(f"unsupported model type {ext}")

sc = bpy.context.scene
meshes = [o for o in sc.objects if o.type == "MESH"]
for o in meshes:
    if any(h in o.name.lower() for h in hide):
        o.hide_render = True
vis = [o for o in meshes if not o.hide_render]
if not vis:
    raise SystemExit("no visible meshes")

# ---- statistics ---------------------------------------------------------------------------------------------------
dg = bpy.context.evaluated_depsgraph_get()
mn, mx = Vector((1e18,) * 3), Vector((-1e18,) * 3)
objs, tris_total, has_vcol = [], 0, False
for o in meshes:
    me = o.evaluated_get(dg).data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if not o.hide_render:
        tris_total += tris
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    vc = len(getattr(me, "color_attributes", []) or []) > 0
    has_vcol = has_vcol or vc
    objs.append({"name": o.name, "tris": tris, "hidden": o.hide_render, "vertex_colors": vc,
                 "materials": [s.material.name for s in o.material_slots if s.material]})
images = [{"name": im.name, "size": list(im.size)} for im in bpy.data.images if im.size[0] > 0]
center, dims = (mn + mx) / 2, mx - mn
size = max(dims)


def base_color_image_node(mat):
    """The image texture feeding the Principled BSDF base colour (searched upstream), else the first image node."""
    if not mat or not mat.use_nodes:
        return None
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        stack, seen = [bsdf.inputs[0]], set()
        while stack:
            sock = stack.pop()
            for link in sock.links:
                n = link.from_node
                if n.name in seen:
                    continue
                seen.add(n.name)
                if n.type == "TEX_IMAGE":
                    return n
                stack.extend(i for i in n.inputs if i.is_linked)
    return next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)


textured = 0
for m in bpy.data.materials:
    n = base_color_image_node(m)
    if n is not None:
        m.node_tree.nodes.active = n
        textured += 1

# ---- camera -------------------------------------------------------------------------------------------------------
cam_cfg = json.loads(os.environ["BWK_CAM"]) if os.environ.get("BWK_CAM") else {}
inside = all(mn[i] - 1e-6 <= 0.0 <= mx[i] + 1e-6 for i in range(3))
loc = Vector(cam_cfg.get("loc", [0.0, 0.0, 0.0] if inside else [center.x, mn.y - 0.05 * size, center.z]))
d = Vector(cam_cfg.get("dir", [0.0, 1.0, 0.0])).normalized()
hfov = float(cam_cfg.get("hfov", 70.0))
cd = bpy.data.cameras.new("EvalCam")
cd.sensor_fit = "HORIZONTAL"
cd.angle = math.radians(hfov)
cd.clip_start = max(1e-4, size * 1e-4)
cd.clip_end = size * 20
cam = bpy.data.objects.new("EvalCam", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def aim(location, direction):
    cam.location = location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


# ---- render settings (Workbench) ----------------------------------------------------------------------------------
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
try:
    sc.view_settings.view_transform = "Standard"
except TypeError:
    pass
sh = sc.display.shading
world = bpy.data.worlds.new("EvalWorld")
sc.world = world
world.color = (0.08, 0.05, 0.12)
tex_mode = "TEXTURE" if textured else ("VERTEX" if has_vcol else "MATERIAL")


def textured_look():
    sh.light = "FLAT"
    sh.color_type = tex_mode
    sh.show_cavity = False
    sh.show_shadows = False
    sh.show_specular_highlight = False


def clay_look():
    sh.light = "STUDIO"
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.62, 0.64)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"


def shot(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"PREVIEW {path}")


if "matched" in only:
    textured_look(); aim(loc, d); shot(os.path.join(out, "matched.png"))
if "clay" in only:
    clay_look(); aim(loc, d); shot(os.path.join(out, "clay_matched.png"))
if "angles" in only:
    textured_look()
    dist = size * 1.5
    for i, (yaw, pitch) in enumerate(((0, 8), (-70, 8), (70, 8), (0, 55), (180, 15)), start=1):
        a, p = math.radians(yaw), math.radians(pitch)
        pos = center + Vector((math.sin(a) * math.cos(p) * dist, -math.cos(a) * math.cos(p) * dist, math.sin(p) * dist))
        aim(pos, (center - pos).normalized())
        shot(os.path.join(out, f"angle_{i}.png"))
fly = json.loads(os.environ["BWK_FLY"]) if os.environ.get("BWK_FLY") else {}
frames = int(fly.get("frames", 24))
extent = abs(dims.x * d.x) + abs(dims.y * d.y) + abs(dims.z * d.z)
fly_dist = float(fly.get("dist", 0.45 * extent))
if "fly" in only:
    textured_look()
    for k in range(frames):
        t = k / max(1, frames - 1)
        aim(loc + d * fly_dist * t, d)
        shot(os.path.join(out, f"fly_{k:02d}.png"))
if "stats" in only:
    stats = {"source": src, "objects": objs, "mesh_objects": len(meshes), "visible_tris": tris_total,
             "materials": len(bpy.data.materials), "textured_materials": textured, "images": images,
             "vertex_colors": has_vcol, "render_color": tex_mode,
             "bounds_min": list(mn), "bounds_max": list(mx), "dims": list(dims),
             "camera": {"loc": list(loc), "dir": list(d), "hfov": hfov, "origin_inside_bounds": inside},
             "fly": {"frames": frames, "dist": fly_dist}}
    with open(os.path.join(out, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1)
    print(f"CHECK meshes {len(meshes)} tris {tris_total} textured materials {textured} images {len(images)} "
          f"dims {dims.x:.3f} x {dims.y:.3f} x {dims.z:.3f} color {tex_mode}")
print("DONE eval_scene_glb")
