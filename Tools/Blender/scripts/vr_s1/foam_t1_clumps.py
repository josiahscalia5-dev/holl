# VR_S1 opening - FOAM T1 clumps (Tripo scenery specialist, lead 61d50895, owner 12-05 20:20 asset 03).
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/foam_t1_clumps.py foam_t1
# env: FOAM_SRC = glb (Tripo gen GLB, default) | meta (merged metaballs fallback);  FOAM_GLB = path;  FOAM_TRIS (6000);  FOAM_EXPORT=1 (write FBX);  FOAM_TAG
# Output (Art/Projected/TripoScenery/FoamT1/, gitignored): VR_FoamT1.fbx (objects VR_FoamT1_A/_B/_C side by side) and VR_FoamT1_A/B/C.fbx (ONE
# object each, origin at the base centre, +Y up in Unity, longest horizontal extent = 1.0 m) - the opening assembler instantiates a whole FBX per
# asset entry, so the patch uses the single-object files.  Material slot name "VRM_FoamPuff" (shader BWK/VRFoamPuff is procedural: it reads only
# normals, vertex colour R = crevice AO when A > 0, and positions - no texture needed).  Per-vertex colour "Col": R = baked AO, A = 1.
import bpy, bmesh, math, os, time, random, json
import numpy as np
from mathutils import Vector, Matrix

ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/tripo_scenery_1205/foam"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/TripoScenery/FoamT1"
SRC = os.environ.get("FOAM_SRC", "glb")
GLB = os.environ.get("FOAM_GLB", W + "/gen1.glb")
TRIS = int(os.environ.get("FOAM_TRIS", "6000"))
DO_EXPORT = os.environ.get("FOAM_EXPORT", "0") == "1"
TAG = os.environ.get("FOAM_TAG", "f1")
log = {"src": SRC}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def meta_clump(seed, nballs=5):
    """cumulus clump (the pack's merged-mass fallback): a big base mass, 3-4 neighbours of different size overlapping it, 2 masses piled on top.
    Overlapping spheres are WELDED by a voxel remesh (volume union), so the masses stay distinct round lumps with soft creases where they meet
    (his foam), not a metaball peanut chain.  Name kept (meta_clump) for the env FOAM_SRC=meta switch."""
    rnd = random.Random(seed)
    parts = []
    def sph(x, y, z, r, sz=1.0):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((1, 1, sz, 1)))
        parts.append(bm)
    sph(0, 0, 0.0, 0.42, 0.85)
    n_side = 3 + (seed % 2)
    a0 = rnd.uniform(0, 6.283)
    for i in range(n_side):
        a = a0 + i * 6.283 / n_side + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(0.27, 0.37); d = (0.42 + r) * rnd.uniform(0.68, 0.78)
        sph(math.cos(a) * d, math.sin(a) * d, rnd.uniform(-0.04, 0.0), r, 0.85)
    for i in range(2):
        a = rnd.uniform(0, 6.283); d = rnd.uniform(0.12, 0.34)
        r = rnd.uniform(0.22, 0.3)
        sph(math.cos(a) * d, math.sin(a) * d, rnd.uniform(0.26, 0.33), r, 0.9)
    bm = bmesh.new()
    me_tmp = bpy.data.meshes.new("tmpc")
    for q in parts:
        q.to_mesh(me_tmp) if False else None
    ob_list = []
    for q in parts:
        m = bpy.data.meshes.new("pp"); q.to_mesh(m); q.free()
        o = bpy.data.objects.new("pp", m); sc.collection.objects.link(o); ob_list.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ob_list: o.select_set(True)
    bpy.context.view_layer.objects.active = ob_list[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    rm = ob.modifiers.new("rm", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.014; rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier="rm")
    return ob


def load_glb():
    bpy.ops.import_scene.gltf(filepath=GLB)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def to_unity_up(ob):
    # glTF import is Y-up -> Blender Z-up already (importer converts); make sure the clump sits z >= 0 with centre XY at origin
    me = ob.data
    co = np.array([v.co[:] for v in me.vertices])
    return co


def finish_variant(base, name, sx, sy, sz, rotz, flat, seed):
    me = base.data.copy()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    co = np.array([v.co[:] for v in me.vertices])
    # non-uniform scale + rotation about Z (variant shape), then re-centre
    c, s = math.cos(rotz), math.sin(rotz)
    x = co[:, 0] * sx; y = co[:, 1] * sy; z = co[:, 2] * sz
    co2 = np.stack([x * c - y * s, x * s + y * c, z], 1)
    # gentle low-frequency lobe displacement so the variants do not repeat the same silhouette
    rnd = np.random.RandomState(seed)
    for _ in range(3):
        d = rnd.normal(size=3); d /= np.linalg.norm(d); d[2] = abs(d[2])
        p = co2 - co2.mean(0)
        k = np.clip(p @ d / (np.abs(p @ d).max() + 1e-6), 0, 1) ** 3
        co2 += (p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-6)) * (0.03 * k[:, None])
    # base: centre on XY bbox mid, sink-flatten the underside (z below flat*height is pressed to a flat footprint)
    mn = co2.min(0); mx = co2.max(0)
    co2[:, 0] -= (mn[0] + mx[0]) / 2; co2[:, 1] -= (mn[1] + mx[1]) / 2
    h = mx[2] - mn[2]
    zb = mn[2] + flat * h
    co2[:, 2] = np.where(co2[:, 2] < zb, zb - (zb - co2[:, 2]) * 0.15, co2[:, 2])
    co2[:, 2] -= co2[:, 2].min()
    ext = max(co2[:, 0].max() - co2[:, 0].min(), co2[:, 1].max() - co2[:, 1].min())
    co2 /= ext
    for v, p in zip(me.vertices, co2): v.co = p
    return ob


def bake_ao(ob):
    # cheap crevice AO: for each vertex count how deep it sits relative to local neighbourhood radius (concavity via normal-offset ray)
    from mathutils.bvhtree import BVHTree
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    ao = []
    rnd = random.Random(7)
    for v in bm.verts:
        n = v.normal.normalized(); o = v.co + n * 0.004
        hits = 0; N = 10
        for i in range(N):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            if d.dot(n) < 0: d = -d
            d = (d + n).normalized()
            h = bvh.ray_cast(o, d, 0.25)
            if h[0] is not None: hits += 1
        # underside + contact darkening
        under = max(0.0, -n.z) * 0.35 + (0.25 if v.co.z < 0.04 else 0.0)
        ao.append(max(0.45, 1.0 - 0.55 * hits / N - under))
    lay = bm.loops.layers.color.new("Col")
    for f in bm.faces:
        for l in f.loops:
            a = ao[l.vert.index]; l[lay] = (a, a, a, 1.0)
    bm.to_mesh(me); bm.free()
    return float(np.mean(ao)), float(np.min(ao))


def decimate_smooth(ob, tris):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    # remove loose + merge, smooth to round masses, then decimate
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data); bm.free()
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    n0 = len(ob.data.polygons)
    if SRC == "glb":
        # Tripo's relief has creases / hairline cracks between the masses: a voxel remesh welds them into ONE soft merged volume
        co = np.array([v.co[:] for v in ob.data.vertices]); ext = float((co.max(0) - co.min(0)).max())
        rm = ob.modifiers.new("rm", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = ext * float(os.environ.get("FOAM_VOXEL", "0.014")); rm.use_smooth_shade = True
        bpy.ops.object.modifier_apply(modifier="rm")
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        log["after_remesh_tris"] = len(ob.data.polygons)
        n0 = len(ob.data.polygons)
    if n0 > tris * 1.3:
        m = ob.modifiers.new("dec", 'DECIMATE'); m.ratio = min(1.0, tris * 1.0 / n0)
        bpy.ops.object.modifier_apply(modifier="dec")
    sm = ob.modifiers.new("sm", 'SMOOTH'); sm.factor = 0.6; sm.iterations = int(os.environ.get("FOAM_SMOOTH", "12" if SRC == "glb" else "3"))
    bpy.ops.object.modifier_apply(modifier="sm")
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = True
    return n0, len(ob.data.polygons)


T0 = time.time()
VARS = []
objs = []
if SRC == "glb":
    base = load_glb()
    log["base_verts"] = len(base.data.vertices)
    base.data.materials.clear()
    n0, n1 = decimate_smooth(base, TRIS); log["decimate"] = [n0, n1]
    ZS = float(os.environ.get("FOAM_ZS", "0.62"))
    VARS = [("VR_FoamT1_A", 1.0, 1.0, 1.0 * ZS, 0.0, 0.18, 1), ("VR_FoamT1_B", 1.15, 0.85, 0.9 * ZS, 2.1, 0.16, 2), ("VR_FoamT1_C", 0.9, 1.1, 1.12 * ZS, 4.0, 0.2, 3)]
    bases = [base] * 3
else:
    VARS = [("VR_FoamT1_A", 1, 1, 1, 0.0, 0.12, 1), ("VR_FoamT1_B", 1, 1, 1, 0.0, 0.12, 2), ("VR_FoamT1_C", 1, 1, 1, 0.0, 0.12, 3)]
    bases = []
    for i, seed in enumerate((11, 24, 37)):
        b = meta_clump(seed); b.data.materials.clear()
        n0, n1 = decimate_smooth(b, TRIS); log["decimate_%d" % i] = [n0, n1]
        bases.append(b)
for (nm, sx, sy, sz, rz, fl, sd), base in zip(VARS, bases):
    o = finish_variant(base, nm, sx, sy, sz, rz, fl, sd)
    o.data.materials.append(bpy.data.materials.new("VRM_FoamPuff"))
    for p in o.data.polygons: p.use_smooth = True
    m_ao = bake_ao(o)
    d = np.array([v.co[:] for v in o.data.vertices])
    log[nm] = {"tris": len(o.data.polygons), "bbox_min": d.min(0).round(3).tolist(), "bbox_max": d.max(0).round(3).tolist(), "ao_mean_min": [round(m_ao[0], 3), round(m_ao[1], 3)]}
    objs.append(o)
for b in set(bases):
    bpy.data.objects.remove(b, do_unlink=True)

# ---------------------------------------------------------------- preview: three clumps beside each other (flat shaded off, simple white-lavender material)
mat = bpy.data.materials.new("prev"); mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.93, 0.9, 1.0, 1); bsdf.inputs["Roughness"].default_value = 0.55
for i, o in enumerate(objs):
    o.location = (i * 1.25, 0, 0)
    o.data.materials.clear(); o.data.materials.append(mat)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.location = (1.25, -5.0, 2.4); cam.rotation_euler = (math.radians(66), 0, 0); cam.data.lens = 50; sc.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35)); sun.data.energy = 3.0
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.7, 1); sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
try:
    sc.render.engine = 'BLENDER_EEVEE'
except TypeError:
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = 1400; sc.render.resolution_y = 700
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 85
sc.render.filepath = W + "/preview_%s.jpg" % TAG
bpy.ops.render.render(write_still=True)
print("PREVIEW", sc.render.filepath)

# ---------------------------------------------------------------- export
if DO_EXPORT:
    os.makedirs(OUT, exist_ok=True)
    for o in objs:
        o.location = (0, 0, 0)
        o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new("VRM_FoamPuff"))

    def exp(sel, path):
        bpy.ops.object.select_all(action='DESELECT')
        for o in sel: o.select_set(True)
        bpy.context.view_layer.objects.active = sel[0]
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                                 use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
        print("EXPORTED", path)
    for o in objs: exp([o], OUT + "/" + o.name + ".fbx")
    for i, o in enumerate(objs): o.location = (i * 1.25, 0, 0)
    exp(objs, OUT + "/VR_FoamT1.fbx")
log["secs"] = round(time.time() - T0, 1)
json.dump(log, open(W + "/foam_t1_log_%s.json" % TAG, "w"), indent=1)
print("DONE", json.dumps(log)[:600])
