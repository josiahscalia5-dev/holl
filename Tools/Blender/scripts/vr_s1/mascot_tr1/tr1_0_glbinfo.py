# TR1 step 0 (numpy only, read only): HIS Tripo GLB header / accessors / images -> short summary + the three texture files
# extracted byte-for-byte (no re-encode) to Captures/tripo_1205/inspect/tex/ (LOCAL ONLY: Tripo's textures come from his picture).
# Run: uv run --quiet --python 3.12 --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_0_glbinfo.py
import json, struct, os
SRC = "C:/Users/josia/Downloads/pink furry creature 3d model.glb"     # READ ONLY
OUT = "C:/Users/josia/thanksgiving/Captures/tripo_1205/inspect/"
with open(SRC, "rb") as f:
    h = f.read(12); n0 = struct.unpack("<I", f.read(4))[0]; f.read(4); js = json.loads(f.read(n0))
    n1 = struct.unpack("<I", f.read(4))[0]; f.read(4); bin_off = 12 + 8 + n0 + 8
info = {k: js[k] for k in ("asset", "extensionsUsed", "extensionsRequired", "nodes", "materials", "samplers", "textures", "images", "scenes") if k in js}
info["meshes"] = [{"name": m.get("name"), "primitives": [{"attributes": p["attributes"], "indices": p.get("indices"), "material": p.get("material"),
                   "mode": p.get("mode", 4), "extensions": list(p.get("extensions", {}).keys())} for p in m["primitives"]]} for m in js["meshes"]]
acc = []
for p in js["meshes"][0]["primitives"]:
    for k, i in list(p["attributes"].items()) + [("indices", p["indices"])]:
        a = js["accessors"][i]; acc.append({"attr": k, "count": a["count"], "type": a["type"], "componentType": a["componentType"], "min": a.get("min"), "max": a.get("max")})
info["accessors_used"] = acc
info["bin_chunk_bytes"] = n1; info["file_bytes"] = os.path.getsize(SRC)
ims = []
with open(SRC, "rb") as f:
    for j, im in enumerate(js.get("images", [])):
        bv = js["bufferViews"][im["bufferView"]]; f.seek(bin_off + bv.get("byteOffset", 0)); data = f.read(bv["byteLength"])
        ext = {"image/jpeg": ".jpg", "image/png": ".png"}.get(im.get("mimeType"), ".bin")
        role = {0: "basecolor", 1: "metalrough", 2: "normal"}.get(j, "img%d" % j)
        path = OUT + "tex/" + role + ext; open(path, "wb").write(data); ims.append({"index": j, "mime": im.get("mimeType"), "bytes": len(data), "file": path})
info["extracted_images"] = ims
json.dump(info, open(OUT + "tr1_glbinfo.json", "w"), indent=1)
print(json.dumps(info, indent=1)[:6000])
