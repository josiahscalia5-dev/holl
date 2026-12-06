# towels 1206: Unity-world bounds + compare-camera projection of every VR_TowelStacks object and the door casing.
import bpy, json, math, numpy as np, sys
sys.path.insert(0, "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1")
ROOT = "C:/Users/josia/thanksgiving"
cfg = json.load(open(ROOT + "/Captures/full_1206/scenery/cfg_it488.json"))
HE = set(cfg.get("hide_exact", []))
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
F = (LOOK - C) / np.linalg.norm(LOOK - C); R = np.array([F[2], 0.0, -F[0]]); R /= np.linalg.norm(R); U = np.array([0, 1.0, 0])
def proj(P):
    d = P - C; z = d @ F
    return 768 + (d @ R) / z * 25 / 36 * 1536, 864 * (0.5 - ((d @ U) / z) * 25 / 20.25 - 0.13), z
def trs(a):
    p = np.array(a.get("pos") or [0, 0, 0], float); r = a.get("rot") or [0, 0, 0]; s = a.get("scale", 1)
    ry = math.radians(r[1]); M = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    return M, float(s), p
out = {}
for nm in ("VR_TowelStacks", "VR_DrumV2_Door"):
    a = [x for x in cfg["assets"] if x.get("name") == nm][0]
    pre = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=ROOT + "/" + a["fbx"]); bpy.context.view_layer.update()
    M, s, p = trs(a)
    for o in [o for o in bpy.data.objects if o not in pre and o.type == 'MESH']:
        n = len(o.data.vertices); V = np.empty(n * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        W = np.array(o.matrix_world); V = V @ W[:3, :3].T + W[:3, 3]
        Uw = (np.stack([-V[:, 0], V[:, 2], -V[:, 1]], 1) * s) @ M.T + p
        px, py, z = proj(Uw)
        out[o.name] = dict(hidden=o.name.split(".")[0] in HE, n=n, umin=[round(float(v), 3) for v in Uw.min(0)], umax=[round(float(v), 3) for v in Uw.max(0)],
                           px=[int(px.min()), int(px.max())], py=[int(py.min()), int(py.max())])
json.dump(out, open(ROOT + "/Captures/full_1206/towels/bounds.json", "w"), indent=1)
for k, v in out.items(): print("BOUNDS", k, v)
