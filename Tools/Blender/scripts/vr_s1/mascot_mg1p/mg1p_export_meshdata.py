# MG1P (lead 329ea3e7, 2026-12-05): export the MG1 game meshes' raw data (positions, normals, per-corner UVs, triangles, vertex colours)
# from the exported FBX files to .npz so the texture agents can rasterise per-texel 3D positions without Blender. Read-only on the assets.
import bpy, numpy as np, os, json
A = 'C:/Users/josia/thanksgiving/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/'
OUT = 'C:/Users/josia/thanksgiving/Captures/meshy_1205/mg1p/mesh/'
os.makedirs(OUT, exist_ok=True)
info = {}
for name in ['O3_Body', 'O3_Hat', 'O3_HatStripe', 'O3_Pom', 'O3_BodyFur']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=A + name + '.fbx')
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        me = o.data
        me.calc_loop_triangles()
        nv, nl, nt = len(me.vertices), len(me.loops), len(me.loop_triangles)
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        vn = np.empty(nv * 3, np.float32); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3)
        tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
        tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
        d = dict(co=co, vnormal=vn, tris=tv, tri_loops=tl, matrix_world=np.array(o.matrix_world, np.float32))
        try:
            cn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', cn); d['corner_normal'] = cn.reshape(-1, 3)
        except Exception as e:
            d['corner_normal_error'] = np.array(str(e))
        for i, uvl in enumerate(me.uv_layers):
            a = np.empty(nl * 2, np.float32); uvl.data.foreach_get('uv', a); d['uv%d' % i] = a.reshape(-1, 2)
        for ca in me.color_attributes:
            n = nv if ca.domain == 'POINT' else nl
            a = np.empty(n * 4, np.float32); ca.data.foreach_get('color', a); d['col_' + ca.domain.lower() + '_' + ca.name] = a.reshape(-1, 4)
        fn = OUT + name + '.npz' if o.name.startswith(name) or True else None
        np.savez_compressed(OUT + name + '.npz', **d)
        info[name] = dict(obj=o.name, verts=nv, loops=nl, tris=nt, uv_layers=[u.name for u in me.uv_layers],
                          colors=[(c.name, c.domain, c.data_type) for c in me.color_attributes],
                          bbox_world_min=list(map(float, (np.array(o.matrix_world)[:3, :3] @ co.T).T.min(0) + np.array(o.matrix_world)[:3, 3])),
                          bbox_world_max=list(map(float, (np.array(o.matrix_world)[:3, :3] @ co.T).T.max(0) + np.array(o.matrix_world)[:3, 3])))
        break
json.dump(info, open(OUT + 'mesh_info.json', 'w'), indent=1)
print('MG1P meshdata', json.dumps(info))
