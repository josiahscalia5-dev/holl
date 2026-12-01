# Export the owner's Opening Study v2 scenery (owner OK 2026-11-30 ~21:20) to FBX for the guarded scene BWK_VideoRebuild_S1.
# Lead 17a21286. Runs on the .blend in memory only (never saved): renames objects VRS_*, flattens procedural base colours to one
# representative colour per material (so the FBX carries a usable diffuse colour), exports one FBX per collection group, and writes
# Tools/Blender/work/opening_study_v2_export.json (materials, lights, camera, mascot base) for the Unity config builder.
import bpy, json, os, re
from mathutils import Vector

ROOT = "C:/Users/josia/thanksgiving"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/OpeningStudy_v2"
os.makedirs(OUT, exist_ok=True)
GROUPS = {
    "VRS_Flume": ["02  Water flume and moulded rails", "09b  Moulded flume bed and architectural infill"],
    "VRS_Drum": ["03  Illuminated wash drum"],
    "VRS_Console": ["04  Laundry console and folded towels"],
    "VRS_Hall": ["05  Pipework and machine hall"],
    "VRS_Roller": ["06  Axle and striped wash brush"],
    "VRS_Medallions": ["08  Paw medallions and cut gems"],
    "VRS_FoamBubbles": ["09  Foam, spray and iridescent bubbles"],
}


def rep_color(mat):
    if not mat.use_nodes or mat.node_tree is None:
        return list(mat.diffuse_color)
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    start = None
    if bsdf is not None:
        sock = bsdf.inputs.get('Base Color')
        if sock is not None and not sock.is_linked:
            return list(sock.default_value)
        if sock is not None:
            start = sock.links[0].from_node
    cols = []
    stack = [start] if start is not None else [n for n in nodes if n.type in ('EMISSION', 'BSDF_DIFFUSE', 'BSDF_GLOSSY')]
    seen = set()
    while stack:
        n = stack.pop()
        if n is None or n in seen:
            continue
        seen.add(n)
        if n.type == 'RGB':
            cols.append(list(n.outputs[0].default_value))
        elif n.type == 'VALTORGB':
            els = n.color_ramp.elements
            cols.append([sum(e.color[k] for e in els) / len(els) for k in range(4)])
        for inp in n.inputs:
            if inp.is_linked:
                stack.append(inp.links[0].from_node)
            elif inp.type == 'RGBA':
                cols.append(list(inp.default_value))
    if not cols:
        return list(bsdf.inputs['Base Color'].default_value) if bsdf else [0.8, 0.8, 0.8, 1.0]
    return [sum(c[k] for c in cols) / len(cols) for k in range(4)]


# lead 17a21286 it14: split the mixed roller filaments into 5 bands along the brush axis (hub -> far end: rose, white, aqua, white, rose),
# like the owner's frame; in memory only (the .blend is never saved)
import numpy as _np
try:
    _parts = json.load(open(ROOT + "/Tools/Blender/work/opening_study_v2_parts.json"))
    _ax = _np.array(_parts["brush_axis"]); _c = _np.array(_parts["brush_center"]); _lo, _hi = _parts["brush_extent_along"]
    _fil = next((o for o in bpy.data.objects if o.type == 'MESH' and re.sub(r"[^A-Za-z0-9]+", "_", o.name).startswith("Dense_curly_two_colour_brush_filaments")), None)
    print("CHECK roller filament object", _fil.name if _fil else None)
    _rose = bpy.data.materials.get("Rose brush pile"); _aqua = bpy.data.materials.get("Aqua brush pile")
    if _fil is not None and _rose is not None and _aqua is not None:
        _white = bpy.data.materials.get("White brush pile") or _rose.copy()
        _white.name = "White brush pile"
        _order = [_rose, _white, _aqua, _white, _rose]
        _me = _fil.data
        for _m in _order:
            if _me.materials.find(_m.name) < 0:
                _me.materials.append(_m)
        _idx = [_me.materials.find(_m.name) for _m in _order]
        _M = _np.array(_fil.matrix_world)
        _cnt = [0] * 5
        for _poly in _me.polygons:
            _w = _M @ _np.array([_poly.center.x, _poly.center.y, _poly.center.z, 1.0])
            _t = ((_w[:3] - _c) @ _ax - _lo) / (_hi - _lo)
            _b = int(min(4, max(0, _t * 5)))
            _poly.material_index = _idx[_b]
            _cnt[_b] += 1
        print("CHECK roller bands", _cnt)
except Exception as _e:
    print("CHECK roller bands skipped", _e)

matinfo = {}
for m in bpy.data.materials:
    c = [0.97, 0.95, 1.0, 1.0] if m.name == "White brush pile" else rep_color(m)
    matinfo[m.name] = [round(v, 4) for v in c]
    if m.use_nodes and m.node_tree:
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is not None:
            s = bsdf.inputs['Base Color']
            for l in list(s.links):
                m.node_tree.links.remove(l)
            s.default_value = c

# make everything selectable / visible for export
for o in bpy.data.objects:
    try:
        o.hide_set(False)
    except RuntimeError:
        pass
    o.hide_select = False
    o.hide_viewport = False


def objs_of(cnames):
    res = []
    for cn in cnames:
        c = bpy.data.collections.get(cn)
        if c is None:
            print("MISSING collection", cn)
            continue
        c.hide_viewport = False
        c.hide_select = False
        for o in c.all_objects:
            if o.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'EMPTY') and o not in res:
                res.append(o)
    return res


# bake world transforms (parents / constraints are not reliable through FBX): store, unparent, re-apply, drop constraints
bpy.context.view_layer.update()
allx = [o for cn in sum(GROUPS.values(), []) for o in (bpy.data.collections[cn].all_objects if bpy.data.collections.get(cn) else [])]
wm = {o.name: o.matrix_world.copy() for o in allx}
for o in allx:
    for c in list(getattr(o, "constraints", [])):
        o.constraints.remove(c)
    o.parent = None
for o in allx:
    o.matrix_world = wm[o.name]
bpy.context.view_layer.update()
print("CHECK baked world transforms for", len(allx), "objects")

used = set()
for gname, cnames in GROUPS.items():
    objs = objs_of(cnames)
    for o in objs:
        if not o.name.startswith("VRS_"):
            base = "VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", o.name).strip("_")
            nm = base
            k = 1
            while nm in used or (bpy.data.objects.get(nm) not in (None, o)):
                k += 1
                nm = base + "_%d" % k
            o.name = nm
            used.add(nm)
    bpy.ops.object.select_all(action='DESELECT')
    vl = bpy.context.view_layer
    sel = 0
    for o in objs:
        if o.name in vl.objects:
            o.select_set(True)
            sel += 1
    if sel == 0:
        print("SKIP", gname)
        continue
    vl.objects.active = next(o for o in objs if o.name in vl.objects)
    path = OUT + "/" + gname + ".fbx"
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'OTHER'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False)
    print("EXPORTED", path, "objects", sel)

lights = []
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        d = o.data
        fwd = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        lights.append({"name": o.name, "type": d.type, "loc": [round(v, 4) for v in o.matrix_world.translation], "dir": [round(v, 4) for v in fwd],
                       "color": [round(v, 4) for v in d.color], "energy": round(d.energy, 2),
                       "size": round(getattr(d, "size", 0.0), 3)})
masc = bpy.data.collections.get("07  Pink plush mascot and rib-knit bobble hat")
mb = None
if masc:
    pts = [o.matrix_world @ Vector(c) for o in masc.all_objects if o.type == 'MESH' for c in o.bound_box]
    if pts:
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        mb = {"min": list(mn), "max": list(mx)}
cam = bpy.data.objects.get("Opening • reference camera")
info = {"materials": matinfo, "lights": lights, "mascot_bounds": mb,
        "camera": {"loc": list(cam.matrix_world.translation), "lens": cam.data.lens, "shift_y": cam.data.shift_y} if cam else None}
json.dump(info, open(ROOT + "/Tools/Blender/work/opening_study_v2_export.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("DONE study_export")
