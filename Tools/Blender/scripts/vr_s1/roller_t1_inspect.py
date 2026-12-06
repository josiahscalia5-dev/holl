import bpy, numpy as np, json, math
from mathutils import Vector
ROOT="C:/Users/josia/thanksgiving"; W=ROOT+"/Captures/tripo_scenery_1205/brush"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=W+"/gen1_meshopt.glb")
obs=[o for o in bpy.data.objects if o.type=='MESH']
info={"objs":[]}
allv=[]; tris=0
for o in obs:
    me=o.data; n=len(me.vertices); tris+=sum(len(p.vertices)-2 for p in me.polygons)
    co=np.empty(n*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); allv.append(co@M[:3,:3].T+M[:3,3])
    info["objs"].append({"name":o.name,"verts":n,"mats":[m.name for m in me.materials]})
v=np.concatenate(allv); c=v.mean(0); u,s,vt=np.linalg.svd(v-c,full_matrices=False)
info["tris"]=tris; info["bbox"]=[v.min(0).tolist(),v.max(0).tolist()]; info["pca_axes"]=vt.tolist(); info["pca_sd"]=(s/np.sqrt(len(v))).tolist()
for m in bpy.data.images: info.setdefault("images",[]).append([m.name,list(m.size)])
json.dump(info,open(W+"/gen1_inspect.json","w"),indent=1)
print("CHECK",json.dumps(info)[:600])
# quick preview renders (workbench, texture colour) from 4 directions
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='FLAT'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=sc.render.resolution_y=640
sc.world=bpy.data.worlds.new("w"); sc.world.color=(1,1,1)
ext=np.linalg.norm(v.max(0)-v.min(0))
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=ext*1.1
for nm,d in [("front",(0,-1,0)),("side",(1,0,0)),("top",(0,0,1)),("three",(0.7,-0.7,0.5))]:
    d=Vector(d).normalized(); cam.location=Vector(c)+d*ext*2
    cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=W+"/raw_%s.png"%nm; bpy.ops.render.render(write_still=True)
print("DONE")
