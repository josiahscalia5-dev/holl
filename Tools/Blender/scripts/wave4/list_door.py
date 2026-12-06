import bpy, numpy as np, json
def Bn(a): a = np.asarray(a, float); return np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)
DC = Bn([1.478, 1.1087, 15.6027]); DN = Bn([-0.2006, 0.0, 0.9797]); DN /= np.linalg.norm(DN)
R = "C:/Users/josia/thanksgiving/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/"
for f in ["DoorV3/VR_DoorV3.fbx", "DrumV2/VR_DrumV2_Door.fbx"]:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.import_scene.fbx(filepath=R + f, axis_forward='-Z', axis_up='Y')
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.vertices); V = np.zeros(n * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        M = np.array(o.matrix_world); W = V @ M[:3, :3].T + M[:3, 3]; d = W - DC; ax = d @ DN; r = np.linalg.norm(d - np.outer(ax, DN), axis=1)
        print("CHECK", f.split('/')[1], o.name, n, [m.name for m in me.materials], "r %.2f-%.2f ax %.2f-%.2f" % (np.percentile(r, 2), np.percentile(r, 98), ax.min(), ax.max()))
