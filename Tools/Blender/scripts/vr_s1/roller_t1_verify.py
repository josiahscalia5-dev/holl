import bpy, numpy as np, json
ROOT="C:/Users/josia/thanksgiving"
D=ROOT+"/Assets/BubbleWashKingdom/Art/"
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p); bpy.context.view_layer.update()
    out={}
    for o in bpy.data.objects:
        d={"type":o.type,"parent":o.parent.name if o.parent else None,"loc":[round(x,4) for x in o.matrix_world.translation]}
        if o.type=='MESH':
            me=o.data; d["tris"]=sum(len(p.vertices)-2 for p in me.polygons); d["uv"]=[u.name for u in me.uv_layers]; d["mats"]=[m.name for m in me.materials]
            ca=me.color_attributes.get("Col") or (me.color_attributes[0] if len(me.color_attributes) else None)
            if ca is not None:
                buf=np.empty(len(ca.data)*4,np.float32); ca.data.foreach_get("color",buf); d["col_med"]=[round(float(x),3) for x in np.median(buf.reshape(-1,4)[:,:3],0)]
            co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
            M=np.array(o.matrix_world); w=co@M[:3,:3].T+M[:3,3]; d["bmin"]=[round(float(x),3) for x in w.min(0)]; d["bmax"]=[round(float(x),3) for x in w.max(0)]
        out[o.name]=d
    return out
r={"b9":load(D+"VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"),"T1":load(D+"Projected/TripoScenery/RollerT1/VR_RollerT1.fbx"),"combined":load(D+"Projected/TripoScenery/RollerT1/VR_RollerV3_T1.fbx")}
json.dump(r,open(ROOT+"/Captures/tripo_scenery_1205/brush/verify.json","w"),indent=1)
print("DONE")
