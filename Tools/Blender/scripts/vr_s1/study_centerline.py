# Read-only: extract the water-surface centreline + width of the Opening Study flume (lead 17a21286). Writes
# Tools/Blender/work/opening_study_v2_centerline.json in Blender world coordinates; the .blend is not saved.
import bpy, json
import numpy as np

col = bpy.data.collections["02  Water flume and moulded rails"]
dg = bpy.context.evaluated_depsgraph_get()
pts = []
names = []
for o in col.all_objects:
    if o.type != 'MESH':
        continue
    mi = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith("Flowing turquoise")]
    if not mi:
        continue
    names.append(o.name)
    eo = o.evaluated_get(dg)
    me = eo.to_mesh()
    vids = set()
    for p in me.polygons:
        if p.material_index in mi:
            vids.update(p.vertices)
    M = np.array(o.matrix_world)
    for i in vids:
        v = me.vertices[i].co
        w = M @ np.array([v.x, v.y, v.z, 1.0])
        pts.append(w[:3])
    eo.to_mesh_clear()
P = np.array(pts)
print("CHECK water objects", names, "verts", len(P))
y0 = P[:, 1].min()
near = P[P[:, 1] < y0 + 0.6]
c = np.array([(near[:, 0].min() + near[:, 0].max()) / 2, y0 + 0.3, np.median(near[:, 2])])
d = np.array([0.0, 1.0])
step = 0.5
cl = [c.tolist()]
widths = []
for k in range(1000):
    perp = np.array([d[1], -d[0]])          # right of d in Blender XY (x right, y forward)
    rel = P[:, :2] - c[:2]
    along = rel @ d
    lat = rel @ perp
    m = (along > step - 0.3) & (along < step + 0.3) & (np.abs(lat) < 9.0)
    if m.sum() < 4:
        break
    l = lat[m]
    mid = (l.min() + l.max()) / 2
    nxy = c[:2] + d * step + perp * mid
    nd = nxy - c[:2]
    nd /= np.linalg.norm(nd)
    d = 0.6 * d + 0.4 * nd
    d /= np.linalg.norm(d)
    c = np.array([nxy[0], nxy[1], float(np.median(P[m][:, 2]))])
    cl.append(c.tolist())
    widths.append(float(l.max() - l.min()))
json.dump({"centerline": cl, "widths": widths, "step": step}, open("C:/Users/josia/thanksgiving/Tools/Blender/work/opening_study_v2_centerline.json", "w"), indent=0)
print("CHECK centreline points", len(cl), "first", np.round(cl[0], 2).tolist(), "last", np.round(cl[-1], 2).tolist(),
      "width min/median/max", round(min(widths), 2), round(float(np.median(widths)), 2), round(max(widths), 2))
print("DONE study_centerline")
