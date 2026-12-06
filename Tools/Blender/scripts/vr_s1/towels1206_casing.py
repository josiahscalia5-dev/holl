# TOWELS 1206: the pink DOME above the portal = VR_DrumV2_Door/VRD2_DoorCasing rising ~45 px above the gold rim (his lavender housing is a
# ~20 px band whose top edge sits at y ~37 around x 1100-1200 of 1536x864). This flattens the casing top into a plateau (deck) at the height Hc
# whose projected top edge over x 1080-1220 is TW_TOPPY (default 37) at the locked compare camera, and exports it as VR_DoorCasingG1
# (Gen1206/Towels, same material slots); the patch hides the original VRD2_DoorCasing. Only vertices above Hc move (straight down).
import bpy, json, os, numpy as np
ROOT = "C:/Users/josia/thanksgiving"; W = ROOT + "/Captures/full_1206/towels"; OUTD = ROOT + "/Assets/BubbleWashKingdom/Art/Projected/Gen1206/Towels/"
TOP = float(os.environ.get("TW_TOPPY", "37"))
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
F = (LOOK - C) / np.linalg.norm(LOOK - C); R = np.array([F[2], 0.0, -F[0]]); R /= np.linalg.norm(R); U = np.array([0, 1.0, 0])
def proj(P):
    d = P - C; z = d @ F
    return 768 + (d @ R) / z * 25 / 36 * 1536, 864 * (0.5 - ((d @ U) / z) * 25 / 20.25 - 0.13), z
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DrumV2/VR_DrumV2_Door.fbx")
ob = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("VRD2_DoorCasing")][0]
for o in list(bpy.data.objects):
    if o != ob and o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = mw
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data; n = len(me.vertices); V = np.empty(n * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
Uw = np.stack([-V[:, 0], V[:, 2], -V[:, 1]], 1)
def top_after(H):
    Y = np.minimum(Uw[:, 1], H); P = Uw.copy(); P[:, 1] = Y; px, py, z = proj(P)
    m = (px > 1080) & (px < 1220) & (z > 0.1)
    return float(py[m].min())
lo, hi = 2.0, float(Uw[:, 1].max())
for _ in range(50):
    H = (lo + hi) / 2
    if top_after(H) > TOP: lo = H
    else: hi = H
H = (lo + hi) / 2
moved = int((Uw[:, 1] > H).sum())
Uw[:, 1] = np.minimum(Uw[:, 1], H)
Vb = np.stack([-Uw[:, 0], -Uw[:, 2], Uw[:, 1]], 1)
me.vertices.foreach_set("co", Vb.ravel()); me.update()
px, py, z = proj(Uw)
ob.name = "VR_DoorCasingG1"; me.name = "VR_DoorCasingG1"
os.makedirs(OUTD, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUTD + "VR_DoorCasingG1.fbx", use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True,
                         mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
log = dict(H=round(H, 4), moved=moved, n=n, top_py=round(top_after(H), 1), mats=[s.material.name if s.material else "" for s in ob.material_slots],
           py_range=[int(py.min()), int(py.max())], fbx=OUTD + "VR_DoorCasingG1.fbx")
json.dump(log, open(W + "/casing_log.json", "w"), indent=1); print("CASLOG", json.dumps(log))
