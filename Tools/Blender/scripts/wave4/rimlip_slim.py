# wave4 fixer A (lead 1717fb01, 2026-12-06): slimmer portal rim lip. Imports the ORIGINAL VR_PT1_RimLip.fbx (untouched), squashes the band
# radially toward its inner edge (per angle bin) and toward the band centre along the door axis -> exports a NEW FBX in Art/VideoRebuild_S1/Wave4/.
# Vertex colours (linear, the BWK/VRBaked glow gradient) are kept. env W4_K (radial keep factor, default 0.5), W4_KA (axial, default 0.75).
import bpy, numpy as np, os, json
SRC = "C:/Users/josia/thanksgiving/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/PortalTunnelV1/VR_PT1_RimLip.fbx"
K = float(os.environ.get("W4_K", "0.5")); KA = float(os.environ.get("W4_KA", "0.75"))
DST = "C:/Users/josia/thanksgiving/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Wave4/VR_W4_RimLipSlim_k%02d.fbx" % int(round(K * 100))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=SRC, axis_forward='-Z', axis_up='Y')
obs = [o for o in bpy.data.objects if o.type == 'MESH']; print("IMPORTED", [(o.name, len(o.data.vertices)) for o in obs])
def Bn(a): a = np.asarray(a, float); return np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)
DC = Bn([1.478, 1.1087, 15.6027]); DN = Bn([-0.2006, 0.0, 0.9797]); DN /= np.linalg.norm(DN)
info = {}
for o in obs:
    me = o.data; n = len(me.vertices); V = np.zeros(n * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    M = np.array(o.matrix_world); W = V @ M[:3, :3].T + M[:3, 3]
    d = W - DC; ax = d @ DN; rv = d - np.outer(ax, DN); r = np.linalg.norm(rv, axis=1); u = rv / np.maximum(r[:, None], 1e-6)
    ref = np.cross(DN, [0, 0, 1.0]); ref /= np.linalg.norm(ref); ref2 = np.cross(DN, ref)
    phi = np.arctan2(u @ ref2, u @ ref); b = np.floor((phi + np.pi) / (2 * np.pi) * 240).astype(int) % 240
    rn = r.copy(); an = ax.copy()
    for k in np.unique(b):
        m = b == k; r0 = r[m].min(); a0 = ax[m].mean()
        rn[m] = r0 + (r[m] - r0) * K; an[m] = a0 + (ax[m] - a0) * KA
    Wn = DC + np.outer(an, DN) + u * rn[:, None]
    Vn = (Wn - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
    me.vertices.foreach_set("co", Vn.ravel()); me.update()
    info[o.name] = {"verts": n, "r_range": [round(float(r.min()), 3), round(float(r.max()), 3)], "ax_range": [round(float(ax.min()), 3), round(float(ax.max()), 3)], "band_w_mean": round(float(np.mean([r[b == k].max() - r[b == k].min() for k in np.unique(b)])), 4)}
print("INFO", json.dumps(info))
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
kw = dict(filepath=DST, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
          bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False,
          path_mode='AUTO', embed_textures=False, colors_type='LINEAR')
try: bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
except TypeError: bpy.ops.export_scene.fbx(**kw)
print("EXPORTED", DST, os.path.getsize(DST))
