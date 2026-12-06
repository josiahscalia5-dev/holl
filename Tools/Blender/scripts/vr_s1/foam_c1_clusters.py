# VR_S1 opening - FOAM C1 = merged soap-foam CLUSTERS (foam specialist wave 1b, lead 253fa86e, owner 12-06 06:50 / 06:40, rows 79, 85-91, 118).
# His foam = bright white cumulus clusters of MANY round puffs of very different sizes, smoothly merged with soft creases, lavender only in the
# creases / undersides.  Rejected before: FoamT1 (5-6 big smooth masses per clump, grey), it489 white mats without form, separate balls.
# Here every variant = 12-34 overlapping spheres piled by a support rule (big base puffs, medium + small puffs resting on them), welded by a
# voxel remesh (volume union -> crisp-but-soft creases), flat underside, decimated to <= TRIS, crease AO baked into vertex colour R (A = 1)
# which BWK/VRFoamPuff reads (_AOStrength).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/foam_c1_clusters.py foam_c1
# env: C1_TAG (c1), C1_TRIS (3200), C1_EXPORT=1 -> Assets/BubbleWashKingdom/Art/Projected/Gen1206/Foam/VR_FoamC1_<V>.fbx (ONE object each, origin = base
#      centre, Unity +Y up, longest horizontal extent 1.0 m), C1_PLACE = placements json (Unity world, from the patch) for the compare-camera preview,
#      C1_EXTRA = optional generated GLB(s) (comma list) to show beside the variants in the studio sheet.
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
W = ROOT + "/Captures/full_1206/foam"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/Gen1206/Foam"
TAG = os.environ.get("C1_TAG", "c1")
TRIS = int(os.environ.get("C1_TRIS", "1700"))   # decimate counts quads: ~2x this in triangles
DO_EXPORT = os.environ.get("C1_EXPORT", "0") == "1"
PLACE = os.environ.get("C1_PLACE", "")
EXTRA = [p for p in os.environ.get("C1_EXTRA", "").split(",") if p]
log = {"tag": TAG}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# variant: (name, seed, n_spheres, footprint ax, ay, r_big, r_small, n_base, height_cap)
VARS = [
    ("A", 11, 12, 1.00, 0.70, 0.30, 0.13, 4, 0.62),   # broad bank piece
    ("B", 23, 14, 0.85, 0.75, 0.28, 0.12, 4, 0.82),   # taller cumulus
    ("C", 37, 9, 0.70, 0.55, 0.28, 0.14, 3, 0.62),    # compact cluster
    ("D", 41, 10, 1.00, 0.42, 0.24, 0.12, 4, 0.46),   # long low ridge
    ("E", 59, 16, 0.80, 0.80, 0.26, 0.11, 3, 0.70),   # dome of medium puffs
    ("F", 67, 10, 1.00, 0.85, 0.30, 0.14, 5, 0.42),   # low skirt of big puffs
]


def gen_spheres(seed, n, ax, ay, rb, rs, nb, hcap):
    rnd = random.Random(seed)
    S = []
    def in_ell(x, y, r):
        return (x / max(ax / 2 - r * 0.6, 0.05)) ** 2 + (y / max(ay / 2 - r * 0.6, 0.05)) ** 2 <= 1.0
    # base puffs, spread over the footprint
    tries = 0
    while len(S) < nb and tries < 400:
        tries += 1
        r = rb * rnd.uniform(0.72, 1.0)
        x = rnd.uniform(-ax / 2, ax / 2); y = rnd.uniform(-ay / 2, ay / 2)
        if not in_ell(x, y, r): continue
        if any(math.hypot(x - a, y - b) < (r + c) * 0.62 for a, b, z, c in S): continue
        S.append((x, y, r * 0.5, r))
    tries = 0
    while len(S) < n and tries < 4000:
        tries += 1
        u = rnd.random()
        r = rs + (rb * 0.8 - rs) * u ** 1.6
        x = rnd.uniform(-ax / 2, ax / 2); y = rnd.uniform(-ay / 2, ay / 2)
        if not in_ell(x, y, r): continue
        z = r * 0.45
        for a, b, zz, c in S:
            d = math.hypot(x - a, y - b)
            reach = c + r * 0.55
            if d < reach:
                z = max(z, zz + math.sqrt(max(reach * reach - d * d, 0.0)) * 0.82)
        if z + r > hcap: continue
        # avoid one puff swallowing another (keeps distinct puffs)
        if any(math.sqrt((x - a) ** 2 + (y - b) ** 2 + (z - zz) ** 2) < max(r, c) * 0.55 for a, b, zz, c in S): continue
        S.append((x, y, z, r))
    return S


def build(var):
    nm, seed, n, ax, ay, rb, rs, nb, hcap = var
    S = gen_spheres(seed, n, ax, ay, rb, rs, nb, hcap)
    bm = bmesh.new()
    for (x, y, z, r) in S:
        sub = 4 if r > 0.12 else 3
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((1, 1, 0.93, 1)))
    me = bpy.data.meshes.new("FC1_" + nm); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("VR_FoamC1_" + nm, me); sc.collection.objects.link(ob)
    for o in sc.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    rm = ob.modifiers.new("rm", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.0095; rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier="rm")
    # tiny corrective smooth = soft fillet in the creases, puffs stay round
    sm = ob.modifiers.new("sm", 'SMOOTH'); sm.factor = 0.5; sm.iterations = 2
    bpy.ops.object.modifier_apply(modifier="sm")
    # flat underside: everything below z = 0.012 pressed onto the floor, drop faces fully under it
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for v in bm.verts:
        if v.co.z < 0.012: v.co.z = 0.0
    dead = [f for f in bm.faces if all(v.co.z <= 0.0001 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(ob.data); bm.free()
    n0 = len(ob.data.polygons)
    dec = ob.modifiers.new("dec", 'DECIMATE'); dec.ratio = min(1.0, TRIS / max(1, n0 * 2.0 if False else n0))
    bpy.ops.object.modifier_apply(modifier="dec")
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = True
    # normalise: base centre at origin, longest horizontal extent 1.0
    co = np.array([v.co[:] for v in ob.data.vertices])
    mn, mx = co.min(0), co.max(0)
    co[:, 0] -= (mn[0] + mx[0]) / 2; co[:, 1] -= (mn[1] + mx[1]) / 2; co[:, 2] -= mn[2]
    ext = max(mx[0] - mn[0], mx[1] - mn[1]); co /= ext
    for v, p in zip(ob.data.vertices, co): v.co = p
    ob.data.update()
    info = {"spheres": len(S), "voxel_tris": n0, "tris": len(ob.data.polygons), "height": round(float(co[:, 2].max()), 3),
            "extent_xy": [round(float(co[:, 0].max() - co[:, 0].min()), 3), round(float(co[:, 1].max() - co[:, 1].min()), 3)]}
    return ob, info


def bake_ao(ob):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    rnd = random.Random(5)
    dirs = []
    for i in range(16):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); dirs.append(d)
    ao = []
    for v in bm.verts:
        n = v.normal.normalized(); o = v.co + n * 0.003
        hits = 0.0; N = 0
        for d in dirs:
            dd = d if d.dot(n) > 0 else -d
            dd = (dd + n * 0.6).normalized()
            N += 1
            h = bvh.ray_cast(o, dd, 0.14)
            if h[0] is not None: hits += 1.0 - h[3] / 0.14 * 0.4
            elif (dd.z < 0 and v.co.z + dd.z * 0.22 < 0): hits += 0.5      # floor
        occ = hits / N
        crease = max(0.0, occ - 0.08) * 1.6
        under = max(0.0, -n.z) * 0.25 + (0.18 * (1 - v.co.z / 0.05) if v.co.z < 0.05 else 0.0)
        ao.append(min(1.0, max(0.25, 1.0 - crease - under)))
    lay = bm.loops.layers.color.new("Col")
    for f in bm.faces:
        for l in f.loops:
            a = ao[l.vert.index]; l[lay] = (a, 1.0, 1.0, 1.0)
    bm.to_mesh(me); bm.free()
    return round(float(np.mean(ao)), 3), round(float(np.min(ao)), 3)


objs = []
for var in VARS:
    ob, info = build(var)
    info["ao_mean_min"] = bake_ao(ob)
    log[var[0]] = info
    print("CHECK variant", var[0], json.dumps(info))
    objs.append(ob)

# ---------------------------------------------------------------- preview material = the BWK/VRFoamPuff maths (form = key(view) + sky, x AO)
KEYV = Vector((-0.5, 0.62, 0.6)).normalized()


def foam_mat(cam_obj, colA=(1.26, 1.24, 1.30), shadow=(0.66, 0.6, 0.96), keyw=0.85, skyw=0.45, bias=-0.4, gamma=1.6):
    m = bpy.data.materials.new("pv_foam"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for x in list(N): N.remove(x)
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission")
    geo = N.new("ShaderNodeNewGeometry"); attr = N.new("ShaderNodeVertexColor"); attr.layer_name = "Col"
    sep = N.new("ShaderNodeSeparateColor")
    # key dir: view space -> world (camera matrix; Unity view space = right, up, BACK toward the camera -> Blender camera local = same)
    kw = (cam_obj.matrix_world.to_3x3() @ Vector((KEYV.x, KEYV.y, KEYV.z))).normalized()
    dk = N.new("ShaderNodeVectorMath"); dk.operation = 'DOT_PRODUCT'; dk.inputs[1].default_value = kw
    L.new(geo.outputs["Normal"], dk.inputs[0])
    def math_(op, a=None, b=None, va=None, vb=None):
        x = N.new("ShaderNodeMath"); x.operation = op
        if a is not None: L.new(a, x.inputs[0])
        else: x.inputs[0].default_value = va
        if b is not None: L.new(b, x.inputs[1])
        elif vb is not None: x.inputs[1].default_value = vb
        return x.outputs[0]
    key = math_('MULTIPLY_ADD' if False else 'ADD', math_('MULTIPLY', dk.outputs["Value"], vb=0.5), vb=0.5)
    sepn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sepn.inputs[0])
    sky = math_('ADD', math_('MULTIPLY', sepn.outputs["Z"], vb=0.5), vb=0.5)
    f = math_('ADD', math_('ADD', math_('MULTIPLY', key, vb=keyw), math_('MULTIPLY', sky, vb=skyw)), vb=bias)
    f = math_('MINIMUM', math_('MAXIMUM', f, vb=0.0), vb=1.0)
    f = math_('POWER', f, vb=gamma)
    L.new(attr.outputs["Color"], sep.inputs[0])
    f = math_('MULTIPLY', f, sep.outputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    ia = next(x for x in mix.inputs if x.identifier == "A_Color"); ib = next(x for x in mix.inputs if x.identifier == "B_Color")
    oc = next(x for x in mix.outputs if x.identifier == "Result_Color")
    L.new(f, mix.inputs["Factor"]); ia.default_value = (*shadow, 1); ib.default_value = (*colA, 1)
    L.new(oc, em.inputs["Color"]); L.new(em.outputs[0], out.inputs[0])
    return m


for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.3, 0.62, 1)


def B(u):
    return Vector((-float(u[0]), -float(u[2]), float(u[1])))


# ---------------------------------------------------------------- studio sheet: the 6 variants (+ extra generated models) from the opening-camera elevation
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.location = (2.5 + 0.0, -6.2, 2.4); cam.rotation_euler = (math.radians(70), 0, 0); cam.data.lens = 45; sc.camera = cam
extras = []
for p in EXTRA:
    pre = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=p)
    except Exception as ex:
        print("CHECK extra import failed", os.path.basename(p), str(ex)[:200]); continue
    ms = [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']
    if not ms:
        print("CHECK extra has no mesh", os.path.basename(p)); continue
    for o in bpy.data.objects: o.select_set(o in ms)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    e = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    co = np.array([v.co[:] for v in e.data.vertices]); mn, mx = co.min(0), co.max(0)
    s = 1.0 / max(mx[0] - mn[0], mx[1] - mn[1])
    for v in e.data.vertices:
        v.co = Vector(((v.co.x - (mn[0] + mx[0]) / 2) * s, (v.co.y - (mn[1] + mx[1]) / 2) * s, (v.co.z - mn[2]) * s))
    e.data.update(); e.data.materials.clear()
    for pp in e.data.polygons: pp.use_smooth = True
    log["extra_" + os.path.basename(p)] = {"tris": len(e.data.polygons)}
    bake_ao(e)
    extras.append(e)
row = extras + objs
for i, o in enumerate(row):
    o.location = ((i % 4) * 1.15, (i // 4) * 1.3, 0)
cam.location = (1.72, -4.4, 3.3); cam.rotation_euler = (math.radians(60), 0, 0); cam.data.lens = 30
mat = foam_mat(cam)
for o in row:
    o.data.materials.clear(); o.data.materials.append(mat)
sc.render.resolution_x, sc.render.resolution_y = 1500, 800
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
sc.render.filepath = W + "/%s_studio.jpg" % TAG
bpy.ops.render.render(write_still=True); print("PREVIEW", sc.render.filepath)
for o in extras: o.hide_render = True

# ---------------------------------------------------------------- compare-camera preview with the patch placements (RGBA over the Unity frame later)
if PLACE and os.path.exists(PLACE):
    C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
    FWD = (LOOK - C) / np.linalg.norm(LOOK - C); RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT); UP = np.array([0.0, 1.0, 0.0])
    cd = bpy.data.cameras.new("PV_CompareCam"); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0
    cd.shift_y = -0.13 * 20.25 / 36.0; cd.clip_start, cd.clip_end = 0.05, 300.0
    cc = bpy.data.objects.new("PV_CompareCam", cd); sc.collection.objects.link(cc)
    rb_, ub_, bb_ = B(RIGHT), B(UP), -B(FWD)
    cc.matrix_world = Matrix.Translation(B(C)) @ Matrix(((rb_.x, ub_.x, bb_.x), (rb_.y, ub_.y, bb_.y), (rb_.z, ub_.z, bb_.z))).to_4x4()
    mat2 = foam_mat(cc)
    for o in objs: o.hide_render = True
    byname = {o.name.split("_")[-1]: o for o in objs}
    P = json.load(open(PLACE))
    for k, pl in enumerate(P["world"]):
        src = byname[pl["v"]]
        d = bpy.data.objects.new("PL%03d" % k, src.data); sc.collection.objects.link(d)
        d.data.materials.clear(); d.data.materials.append(mat2)
        d.location = B(pl["pos"]); d.rotation_euler = (0, 0, math.radians(-pl["yaw"]))
        d.scale = (pl["sxz"], pl["sxz"], pl["sy"])
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.camera = cc; sc.render.resolution_x, sc.render.resolution_y = 1536, 864
    sc.render.filepath = W + "/%s_cam.png" % TAG
    bpy.ops.render.render(write_still=True); print("PREVIEW", sc.render.filepath)
    if os.environ.get("C1_OLDBANK", "0") == "1":   # emulator calibration: the CURRENT in-game bank with ITS material values
        for o in sc.objects:
            if o.name.startswith("PL"): o.hide_render = True
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FoamV2/VR_FoamV2_right.fbx")
        ob_old = [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']
        mo = foam_mat(cc, colA=(1.24, 1.21, 1.42), shadow=(0.56, 0.5, 0.95), keyw=0.9, skyw=0.5, bias=-0.45, gamma=1.7)
        for o in ob_old:
            o.matrix_world = Matrix.Translation(B((2.7369, 0.034, 10.3614))) @ o.matrix_world
            o.data.materials.clear(); o.data.materials.append(mo)
        sc.render.filepath = W + "/%s_old_cam.png" % TAG
        bpy.ops.render.render(write_still=True); print("PREVIEW", sc.render.filepath)
        for o in ob_old: o.hide_render = True
        for o in sc.objects:
            if o.name.startswith("PL"): o.hide_render = False
    # a high 3/4 look from behind-right (phone-like elevation) at the same placements
    c2 = bpy.data.objects.new("PV_High", bpy.data.cameras.new("PV_High")); sc.collection.objects.link(c2)
    eye = C - FWD * 2.0 + UP * 2.4 + RIGHT * 0.3; tgt = np.array([2.6, 0.2, 12.0])
    f2 = (tgt - eye) / np.linalg.norm(tgt - eye); r2 = np.array([f2[2], 0, -f2[0]]); r2 /= np.linalg.norm(r2); u2 = np.cross(f2, r2) * -1
    u2 = np.cross(r2, f2) * -1 if np.cross(r2, f2)[1] < 0 else np.cross(r2, f2)
    rb2, ub2, bb2 = B(r2), B(u2), -B(f2)
    c2.matrix_world = Matrix.Translation(B(eye)) @ Matrix(((rb2.x, ub2.x, bb2.x), (rb2.y, ub2.y, bb2.y), (rb2.z, ub2.z, bb2.z))).to_4x4()
    c2.data.lens = 22
    for o in sc.objects:
        if o.type == 'MESH' and o.name.startswith("PL"): o.data.materials.clear(); o.data.materials.append(foam_mat(c2))
    sc.camera = c2; sc.render.resolution_x, sc.render.resolution_y = 864, 1200
    sc.render.filepath = W + "/%s_high.png" % TAG
    bpy.ops.render.render(write_still=True); print("PREVIEW", sc.render.filepath)

# ---------------------------------------------------------------- export (one object per FBX, Unity-local = B^-1, same settings as FoamV2 / FoamT1)
if DO_EXPORT:
    os.makedirs(OUT, exist_ok=True)
    for o in objs:
        o.hide_render = False; o.location = (0, 0, 0)
        o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new("VRM_FoamC1"))
        for x in sc.objects: x.select_set(x == o)
        bpy.context.view_layer.objects.active = o
        path = OUT + "/" + o.name + ".fbx"
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                                 use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='LINEAR')   # AO bytes = the baked values (Unity reads vertex colours raw)
        print("EXPORTED", path)
log["secs"] = round(time.time() - T0, 1)
json.dump(log, open(W + "/%s_log.json" % TAG, "w"), indent=1)
print("DONE", json.dumps(log)[:900])
