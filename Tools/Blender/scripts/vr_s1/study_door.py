# Read-only (lead 17a21286): door bulb ring (centre, normal, radius) + bulb object names, console button objects. Blender world coords.
import bpy, json, re
import numpy as np


def vrs(n): return "VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", n).strip("_")


def wcenter(o):
    pts = np.array([list(o.matrix_world @ __import__("mathutils").Vector(c)) for c in o.bound_box])
    return pts.mean(0), pts.max(0) - pts.min(0)


out = {"bulbs": [], "buttons": []}
for o in bpy.data.collections["03  Illuminated wash drum"].all_objects:
    if o.type == 'MESH' and any(s.material and s.material.name == "Incandescent bulb" for s in o.material_slots):
        c, size = wcenter(o)
        out["bulbs"].append([o.name, vrs(o.name), c.round(3).tolist(), size.round(3).tolist(), len(o.data.vertices)])
for o in bpy.data.collections["04  Laundry console and folded towels"].all_objects:
    mats = [s.material.name for s in o.material_slots if s.material]
    if any(m in ("Golden yellow control", "Lagoon blue control") for m in mats):
        c, size = wcenter(o)
        out["buttons"].append([o.name, vrs(o.name), o.type, mats, c.round(3).tolist(), size.round(3).tolist()])
# door ring: per-vertex bulb positions of the front-most bulb cluster
P = []
for name, _, c, size, nv in out["bulbs"]:
    o = bpy.data.objects[name]
    M = np.array(o.matrix_world)
    vs = o.data.vertices
    V = np.array([[vs[i].co.x, vs[i].co.y, vs[i].co.z, 1.0] for i in range(0, len(vs), 3)])
    P.append((V @ M.T)[:, :3])
if P:
    P = np.concatenate(P)
    y0 = P[:, 1].min()
    front = P[P[:, 1] < y0 + 2.5]
    c = front.mean(0)
    u, s, vt = np.linalg.svd(front - c, full_matrices=False)
    n = vt[2] if vt[2][1] >= 0 else -vt[2]
    r = np.linalg.norm((front - c) - np.outer((front - c) @ n, n), axis=1)
    out["door"] = {"center": c.round(4).tolist(), "normal": n.round(4).tolist(), "r_mean": round(float(r.mean()), 4), "r_min": round(float(r.min()), 4),
                   "r_max": round(float(r.max()), 4), "n_pts": int(len(front))}
json.dump(out, open("C:/Users/josia/thanksgiving/Tools/Blender/work/opening_study_v2_door.json", "w"), indent=1)
print("CHECK bulbs", [(b[1], b[2], b[4]) for b in out["bulbs"]][:12], "count", len(out["bulbs"]))
print("CHECK buttons", [(b[1], b[2], b[3], b[4], b[5]) for b in out["buttons"]])
print("CHECK door", out.get("door"))
print("DONE study_door")
