# towels 1206 probe: which non-hidden opening objects project into the portal-top region (his towels) at the locked compare camera.
import bpy, json, math, numpy as np
from mathutils import Matrix, Vector, Euler
ROOT = "C:/Users/josia/thanksgiving"
cfg = json.load(open(ROOT + "/Captures/full_1206/scenery/cfg_it488.json"))
HP = cfg.get("hide_prefixes", []); HE = set(cfg.get("hide_exact", []))
C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
F = (LOOK - C) / np.linalg.norm(LOOK - C); R = np.array([F[2], 0.0, -F[0]]); R /= np.linalg.norm(R); U = np.array([0, 1.0, 0])
def proj(P):
    d = P - C; z = d @ F; x = d @ R; y = d @ U
    px = 768 + x / z * 25 / 36 * 1536; py = 864 * (0.5 - (y / z) * 25 / 20.25 - 0.13)
    return px, py, z
def unity_trs(a):
    p = np.array(a.get("pos") or [0, 0, 0], float); r = a.get("rot") or [0, 0, 0]; s = a.get("scale", 1)
    s = np.array([s] * 3 if not isinstance(s, list) else s, float)
    rx, ry, rz = [math.radians(v) for v in r]
    def Rx(t): return np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
    def Ry(t): return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    def Rz(t): return np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    M = Ry(ry) @ Rx(rx) @ Rz(rz)
    return M, s, p
out = {}
for a in cfg["assets"]:
    if not isinstance(a, dict) or "anchor" in a or not a.get("fbx"): continue
    pre = set(bpy.data.objects)
    try: bpy.ops.import_scene.fbx(filepath=ROOT + "/" + a["fbx"])
    except Exception as e: print("ERR", a["name"], e); continue
    new = [o for o in bpy.data.objects if o not in pre]
    bpy.context.view_layer.update()
    M, s, p = unity_trs(a)
    for o in new:
        if o.type != 'MESH': continue
        nm = o.name.split(".")[0]
        hid = nm in HE or any(nm.startswith(h) for h in HP)
        me = o.data; n = len(me.vertices)
        V = np.empty(n * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        W = np.array(o.matrix_world); V = V @ W[:3, :3].T + W[:3, 3]
        Ul = np.stack([-V[:, 0], V[:, 2], -V[:, 1]], 1)   # Blender -> Unity local
        Uw = (Ul * s) @ M.T + p
        px, py, z = proj(Uw)
        m = (z > 0.1) & (px > 960) & (px < 1300) & (py > -40) & (py < 80)
        if m.sum() > 0:
            mats = [ms.material.name if ms.material else "" for ms in o.material_slots]
            out[a["name"] + "/" + o.name] = dict(n=int(m.sum()), hidden=hid, mats=mats[:4], z=[round(float(z[m].min()), 2), round(float(z[m].max()), 2)],
                px=[int(px[m].min()), int(px[m].max())], py=[int(py[m].min()), int(py[m].max())],
                uw_min=[round(float(v), 2) for v in Uw[m].min(0)], uw_max=[round(float(v), 2) for v in Uw[m].max(0)])
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
json.dump(out, open(ROOT + "/Captures/full_1206/towels/probe.json", "w"), indent=1)
for k, v in sorted(out.items(), key=lambda kv: kv[1]["z"][0]): print("PROBE", k, v)
