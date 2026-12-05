# TR1 step A (Blender, headless): import HIS Tripo GLB AS IS (default glTF importer settings), note time + memory, check the importer's
# Y-up -> Z-up conversion, export what the numpy analysis needs, free everything. NEVER saves a .blend (high-poly ~0.5 GB, C: is short).
# Output Captures/tripo_1205/inspect/tr1_mesh.npz:
#   co (nV,3) float32 = vertex positions in Blender world (importer conversion glTF (x, y, z) -> Blender (x, -z, y), object matrix checked)
#   tris (nT,3) int32 = loop-triangle vertex indices; uv_vert (nV,2) float32 = Blender UV (v up; image row = (1 - v) * H) and, only if
#   some vertex has two different corner UVs, uv_corner (nT,3,2); vnormal (nV,3) float32 = Blender vertex normals.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_a_import.py tr1_import
import bpy, json, time, ctypes, os
from ctypes import wintypes
import numpy as np
SRC = "C:/Users/josia/Downloads/pink furry creature 3d model.glb"      # READ ONLY
OUT = "C:/Users/josia/thanksgiving/Captures/tripo_1205/inspect/"
t0 = time.time(); INFO = {}
class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
k32 = ctypes.WinDLL("kernel32"); k32.GetCurrentProcess.restype = wintypes.HANDLE
try:
    gpmi = ctypes.WinDLL("psapi").GetProcessMemoryInfo
except Exception:
    gpmi = k32.K32GetProcessMemoryInfo
gpmi.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]; gpmi.restype = wintypes.BOOL
def mem():
    p = PMC(); p.cb = ctypes.sizeof(PMC); gpmi(k32.GetCurrentProcess(), ctypes.byref(p), p.cb)
    return {"ws_mb": round(p.WorkingSetSize / 2 ** 20), "peak_ws_mb": round(p.PeakWorkingSetSize / 2 ** 20),
            "commit_mb": round(p.PagefileUsage / 2 ** 20), "peak_commit_mb": round(p.PeakPagefileUsage / 2 ** 20)}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
INFO["mem_before"] = mem(); log("mem before", INFO["mem_before"])
ti = time.time()
bpy.ops.import_scene.gltf(filepath=SRC)
INFO["import_s"] = round(time.time() - ti, 1); INFO["mem_after_import"] = mem(); log("import", INFO["import_s"], "s", INFO["mem_after_import"])
obs = [o for o in bpy.data.objects]; INFO["objects"] = [{"name": o.name, "type": o.type, "matrix_world": [list(r) for r in o.matrix_world]} for o in obs]
ob = next(o for o in obs if o.type == "MESH"); me = ob.data
INFO["mesh"] = {"verts": len(me.vertices), "edges": len(me.edges), "polys": len(me.polygons), "loops": len(me.loops),
                "uv_layers": [u.name for u in me.uv_layers], "color_attrs": [c.name for c in me.color_attributes],
                "has_custom_normals": bool(getattr(me, "has_custom_normals", False)), "materials": [m.name if m else None for m in me.materials]}
INFO["images"] = [{"name": im.name, "size": list(im.size), "colorspace": im.colorspace_settings.name, "packed": bool(im.packed_file)} for im in bpy.data.images]
mats = []
for m in bpy.data.materials:
    d = {"name": m.name, "nodes": []}
    if m.use_nodes:
        for n in m.node_tree.nodes:
            e = {"type": n.type}
            if n.type == "TEX_IMAGE" and n.image: e["image"] = n.image.name
            if n.type == "BSDF_PRINCIPLED":
                e["inputs_set"] = {i.name: (list(i.default_value) if hasattr(i.default_value, "__len__") else i.default_value) for i in n.inputs
                                   if i.name in ("Metallic", "Roughness", "Transmission Weight", "Alpha", "IOR") and not i.is_linked}
                e["linked"] = [i.name for i in n.inputs if i.is_linked]
            d["nodes"].append(e)
    d["blend_method"] = getattr(m, "blend_method", None); d["surface_render_method"] = getattr(m, "surface_render_method", None)
    mats.append(d)
INFO["materials"] = mats
log("mesh", INFO["mesh"])
nV, nL = len(me.vertices), len(me.loops)
co = np.empty(nV * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
Mw = np.array(ob.matrix_world, np.float64)
if not np.allclose(Mw, np.eye(4)): co = (co.astype(np.float64) @ Mw[:3, :3].T + Mw[:3, 3]).astype(np.float32)
INFO["bbox_world"] = [co.min(0).round(5).tolist(), co.max(0).round(5).tolist()]
INFO["expected_bbox_from_gltf_xyz_to_x_negz_y"] = [[-0.46359, -0.3575, 0.0], [0.46359, 0.3575, 1.0]]
me.calc_loop_triangles(); nT = len(me.loop_triangles)
tris = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("vertices", tris); tris = tris.reshape(-1, 3)
tl = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("loops", tl)
uvl = np.empty(nL * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
lv = np.empty(nL, np.int32); me.loops.foreach_get("vertex_index", lv)
uv_vert = np.zeros((nV, 2), np.float32); uv_vert[lv] = uvl
dev = float(np.abs(uv_vert[lv] - uvl).max()); INFO["uv_corner_vs_vertex_max_dev"] = dev
uv_corner = None
if dev > 1e-6: uv_corner = uvl[tl].reshape(-1, 3, 2)
del uvl, lv
vn = np.empty(nV * 3, np.float32); me.vertex_normals.foreach_get("vector", vn); vn = vn.reshape(-1, 3)
INFO["loop_triangles"] = nT; INFO["mem_after_arrays"] = mem(); log("arrays", nT, "uv dev", dev, INFO["mem_after_arrays"])
d = {"co": co, "tris": tris, "uv_vert": uv_vert, "vnormal": vn}
if uv_corner is not None: d["uv_corner"] = uv_corner
np.savez(OUT + "tr1_mesh.npz", **d); log("EXPORTED", OUT + "tr1_mesh.npz", round(os.path.getsize(OUT + "tr1_mesh.npz") / 2 ** 20, 1), "MB")
del d, co, tris, tl, uv_vert, vn
bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
for im in list(bpy.data.images): bpy.data.images.remove(im)
INFO["total_s"] = round(time.time() - t0, 1); INFO["mem_end"] = mem()
json.dump(INFO, open(OUT + "A_import.json", "w"), indent=1)
log("DONE import", INFO["total_s"], "s peak", INFO["mem_end"])
