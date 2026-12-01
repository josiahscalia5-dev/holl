# Read-only: names of the study flume objects (to hide the narrow water / rails in Unity) + the roller brush axis (PCA) and hub
# pivot in Blender world coordinates. Writes Tools/Blender/work/opening_study_v2_parts.json (lead 17a21286).
import bpy, json, re
import numpy as np

out = {"flume": [], "roller": []}
for o in bpy.data.collections["02  Water flume and moulded rails"].all_objects:
    out["flume"].append([o.name, "VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", o.name).strip("_"), o.type,
                         sorted({s.material.name for s in o.material_slots if s.material})])
dg = bpy.context.evaluated_depsgraph_get()
brush = []
for o in bpy.data.collections["06  Axle and striped wash brush"].all_objects:
    mats = sorted({s.material.name for s in o.material_slots if s.material})
    out["roller"].append([o.name, "VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", o.name).strip("_"), o.type, mats])
    if o.type == 'MESH' and any("brush" in m.lower() for m in mats):
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        M = np.array(o.matrix_world)
        vs = me.vertices
        co = np.array([[vs[i].co.x, vs[i].co.y, vs[i].co.z, 1.0] for i in range(0, len(vs), 7)])
        brush.append((co @ M.T)[:, :3])
        eo.to_mesh_clear()
if brush:
    B = np.concatenate(brush)
    c = B.mean(0)
    u, s, vt = np.linalg.svd(B - c, full_matrices=False)
    ax = vt[0] if vt[0][0] >= 0 else -vt[0]
    proj = (B - c) @ ax
    out["brush_axis"] = ax.round(4).tolist()
    out["brush_center"] = c.round(4).tolist()
    out["brush_extent_along"] = [round(float(proj.min()), 3), round(float(proj.max()), 3)]
json.dump(out, open("C:/Users/josia/thanksgiving/Tools/Blender/work/opening_study_v2_parts.json", "w"), indent=1)
print("CHECK flume", [(n[1], n[3]) for n in out["flume"]])
print("CHECK roller", [(n[1], n[3]) for n in out["roller"]])
print("CHECK axis", out.get("brush_axis"), out.get("brush_center"), out.get("brush_extent_along"))
print("DONE study_parts")
