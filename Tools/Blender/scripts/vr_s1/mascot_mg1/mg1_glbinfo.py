# MG1 step 0 (numpy only): read the GLB header / accessors of HIS Meshy GLB (read only) and print a short summary.
import json, struct, sys
SRC = "C:/Users/josia/thanksgiving/Captures/meshy_1205/src/Meshy_AI_Bubble_Wash_Mascot_Fixed_Stripe_20261205_texture.glb"
f = open(SRC, "rb"); h = f.read(20); n0 = struct.unpack("<I", h[12:16])[0]; js = json.loads(f.read(n0))
print(json.dumps({k: js[k] for k in ("asset", "nodes", "materials", "samplers", "textures", "images") if k in js}, indent=0)[:3000])
pr = js["meshes"][0]["primitives"]; print("primitives", len(pr), [p["attributes"] for p in pr])
for p in pr:
    for k, i in list(p["attributes"].items()) + [("indices", p["indices"])]:
        a = js["accessors"][i]; print(k, a["count"], a["type"], a["componentType"], a.get("min"), a.get("max"))
