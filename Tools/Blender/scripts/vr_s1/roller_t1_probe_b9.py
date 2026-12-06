# read-only: measure the b9 roller brush meshes (axial extent from the hub point, radial profile) -> Captures/tripo_scenery_1205/brush/b9_measure.json
import bpy, json, numpy as np
ROOT="C:/Users/josia/thanksgiving"
info=json.load(open(ROOT+"/Captures/vr_s1/roller_v3/b9_info.json"))
fbx=ROOT+"/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/RollerV3/VR_RollerV3_b9_pastel.fbx"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
bpy.context.view_layer.update()
def B2U(p): # blender -> unity: B(u)=(-x,-z,y) => u=(-bx, bz, -by)
    return np.stack([-p[:,0],p[:,2],-p[:,1]],1)
H=np.array(info["hub_point"]); A=np.array(info["axis"]); A/=np.linalg.norm(A)
res={}
allp=[]
for ob in bpy.data.objects:
    if ob.type!='MESH': continue
    me=ob.data; n=len(me.vertices)
    co=np.empty(n*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    M=np.array(ob.matrix_world); w=co@M[:3,:3].T+M[:3,3]
    u=B2U(w)
    t=(u-H)@A; r=np.linalg.norm((u-H)-np.outer(t,A),axis=1)
    res[ob.name]={"n":n,"t":[float(t.min()),float(t.max())],"rmax":float(r.max()),"obj_loc":[float(x) for x in ob.location],"parent":ob.parent.name if ob.parent else None}
    if "Brush" in ob.name: allp.append((t,r))
t=np.concatenate([a for a,b in allp]); r=np.concatenate([b for a,b in allp])
bins=np.linspace(t.min(),t.max(),21)
prof=[]
for i in range(20):
    m=(t>=bins[i])&(t<bins[i+1])
    prof.append([float(bins[i]),float(r[m].max()) if m.any() else 0.0])
res["_brush"]={"t_min":float(t.min()),"t_max":float(t.max()),"rmax":float(r.max()),"profile":prof}
json.dump(res,open(ROOT+"/Captures/tripo_scenery_1205/brush/b9_measure.json","w"),indent=1)
print("CHECK",json.dumps(res["_brush"])[:300])
print("DONE")
