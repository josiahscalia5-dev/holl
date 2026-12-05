# blender:mu1-build STAGE 1 (2026-12-04): split the owner's registered Meshy mascot (3.2 M tris, one fused mesh) into body / hat (+stripe)
# by base-colour class in UV space, flatten the two oversized foot bulbs into the body, decimate to game meshes, smart-UV them, groom fine
# short plush strands (mesh ribbons) on the body and BAKE: body albedo + normal from source + groom, hat albedo + normal + AO from the source.
# Source GLB and mu1_registered.blend are only READ. Output: Tools/Blender/work/mascot_mu1/mu1_stage1.blend (low meshes + groom, no source),
# textures in Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/, data in Captures/meshy_1204/ultra_fluffy/work/S1_stage1.json.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_stage1_split_bake.py mu1_stage1
import bpy, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
R = "C:/Users/josia/thanksgiving/"
WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; BL = R + "Tools/Blender/work/mascot_mu1/"
OUT = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"; os.makedirs(OUT, exist_ok=True)
TG = json.load(open(WK + "mu1_targets.json"))
BODY_TRIS, HAT_TRIS, N_STRANDS, TEX = 24000, 26000, 70000, 2048
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
def s2l(c): c = np.asarray(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
bpy.ops.wm.open_mainfile(filepath=BL + "mu1_registered.blend")
sc = bpy.context.scene; src = bpy.data.objects["Meshy_UltraFluffy_RAW"]; T = np.array(src.matrix_world); me = src.data
nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
V = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(np.float64)
Vc = V @ T[:3, :3].T + T[:3, 3]; del V                                     # locked-camera space (camera at origin, -Z forward)
LI = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", LI); F = LI.reshape(-1, 3); del LI
UV = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", UV); UV = UV.reshape(-1, 3, 2)
smat = me.materials[0]; nt = smat.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
img_b = next(l.from_node.image for l in nt.links if l.to_node == bs and l.to_socket.name == "Base Color" and l.from_node.type == "TEX_IMAGE")
W_, H_ = img_b.size; PX = np.empty(W_ * H_ * 4, np.float32); img_b.pixels.foreach_get(PX); PX = PX.reshape(H_, W_, 4)
fu = UV.mean(1); xi = np.clip((fu[:, 0] % 1) * W_, 0, W_ - 1).astype(np.int32); yi = np.clip((fu[:, 1] % 1) * H_, 0, H_ - 1).astype(np.int32)
P = PX[yi, xi, :3].astype(np.float64); del PX
mx, mn = P.max(1), P.min(1); s = (mx - mn) / (mx + 1e-6); d_ = np.maximum(mx - mn, 1e-6); r_, g_, b_ = P.T
h = np.where(mx == r_, ((g_ - b_) / d_) % 6, np.where(mx == g_, (b_ - r_) / d_ + 2, (r_ - g_) / d_ + 4)) * 60
pale = (s < 0.28) & (mx > 0.62); purple = (~pale) & (h >= 235) & (h < 300) & (s >= 0.2); pink = (~pale) & (~purple)
up = T[:3, :3] @ np.array([0, 0, 1.0]); up /= np.linalg.norm(up)
Fc = Vc[F].mean(1); hh = Fc @ up
# pom = purple faces around the top cluster
pid = np.where(purple)[0]; top = pid[hh[pid] >= np.percentile(hh[pid], 75)]; c0 = Fc[top].mean(0)
r0 = float(np.percentile(np.linalg.norm(Fc[top] - c0, axis=1), 85))
for _ in range(3):
    near = pid[np.linalg.norm(Fc[pid] - c0, axis=1) < 1.1 * r0]; c0 = Fc[near].mean(0); r0 = float(np.percentile(np.linalg.norm(Fc[near] - c0, axis=1), 85))
# run 3: the radial spikes make the pom a sphere -> algebraic sphere fit (the run-1 cut left the lower-left spikes on the crown)
def sfit(Pts):
    A_ = np.c_[2 * Pts, np.ones(len(Pts))]; b_ = (Pts ** 2).sum(1); x_ = np.linalg.lstsq(A_, b_, rcond=None)[0]; c_ = x_[:3]; return c_, math.sqrt(max(x_[3] + c_ @ c_, 1e-9))
cs, rs = sfit(Fc[top])
for _ in range(3):
    near = pid[np.linalg.norm(Fc[pid] - cs, axis=1) < 1.3 * rs]; cs, rs = sfit(Fc[near])
Rcut = 1.03 * float(np.percentile(np.linalg.norm(Fc[top] - cs, axis=1), 99))
pom = purple & (np.linalg.norm(Fc - cs, axis=1) < Rcut); c0, r0 = cs, Rcut
hat = (purple & ~pom) | pale
# cap the crown hole left by the pom: fan from the hole's boundary edges to a slightly domed centre vertex
hf = np.where(hat)[0]; Fh = F[hf]; NV = len(Vc)
ea = np.concatenate([Fh[:, k] for k in range(3)]).astype(np.int64); eb = np.concatenate([Fh[:, (k + 1) % 3] for k in range(3)]).astype(np.int64)
ua = np.concatenate([UV[hf, k] for k in range(3)]); ub = np.concatenate([UV[hf, (k + 1) % 3] for k in range(3)])
key = np.minimum(ea, eb) * NV + np.maximum(ea, eb); _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); bd = cnt[inv] == 1
mid = (Vc[ea] + Vc[eb]) / 2; bd &= np.linalg.norm(mid - cs, axis=1) < 1.4 * Rcut
bvs = np.unique(np.r_[ea[bd], eb[bd]]); cen = Vc[bvs].mean(0); ax = cs - Fc[hf].mean(0); ax /= np.linalg.norm(ax)
cen = cen + ax * 0.25 * float(np.linalg.norm(Vc[bvs] - cen, axis=1).mean())
Vc = np.vstack([Vc, cen]); ic = len(Vc) - 1; ncap = int(bd.sum())
F = np.vstack([F, np.c_[eb[bd], ea[bd], np.full(ncap, ic)].astype(F.dtype)]); UV = np.concatenate([UV, np.stack([ub[bd], ua[bd], ua[bd]], 1).astype(UV.dtype)])
pink = np.r_[pink, np.zeros(ncap, bool)]; hat = np.r_[hat, np.ones(ncap, bool)]; purple = np.r_[purple, np.zeros(ncap, bool)]; pale = np.r_[pale, np.zeros(ncap, bool)]
INFO["pom_cut"] = {"sphere_centre_cam": cs.tolist(), "sphere_r_fit": rs, "R_cut": Rcut, "cap_tris": ncap, "cap_boundary_verts": int(len(bvs))}
del ea, eb, ua, ub, key, inv, cnt, bd, mid
def proj(Pc): Pc = np.atleast_2d(Pc); z = -Pc[:, 2]; cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]; return np.stack([1536 * (0.5 + cam["fx"] * Pc[:, 0] / z), 864 * (cam["cy"] - cam["fy"] * Pc[:, 1] / z)], 1)
INFO["faces"] = {"pink": int(pink.sum()), "purple": int(purple.sum()), "pale": int(pale.sum()), "pom": int(pom.sum()), "hat": int(hat.sum())}
INFO["pom_raw"] = {"centre_cam": cs.tolist(), "r_cam": Rcut, "centre_px": proj(cs)[0].tolist()}
INFO["up_cam"] = up.tolist(); log("classes", INFO["faces"], "pom", INFO["pom_raw"])
# --- body: flatten the foot bulbs (radial residual vs a smooth cubic radius field over direction)
pf = np.where(pink)[0]; pv = np.unique(F[pf]); Vp = Vc[pv].copy()
cB = np.median(Vp, 0); D = Vp - cB; dd = np.linalg.norm(D, axis=1); U = D / dd[:, None]
def feat(U):
    x, y, z = U.T; return np.stack([np.ones_like(x), x, y, z, x * x, y * y, z * z, x * y, x * z, y * z, x ** 3, y ** 3, z ** 3, x * x * y, x * x * z, y * y * x, y * y * z, z * z * x, z * z * y, x * y * z], 1)
Af = feat(U); keep = np.ones(len(dd), bool)
for _ in range(5):
    coef = np.linalg.lstsq(Af[keep], dd[keep], rcond=None)[0]; res = dd - Af @ coef; sg = np.median(np.abs(res[keep])) * 1.4826; keep = res < 2.5 * sg
nub = res > max(4 * sg, 0.05 * np.median(dd)); idx = np.where(nub)[0]; clusters = []
while len(idx) > 80 and len(clusters) < 8:
    j = idx[np.argmax(res[idx])]; inC = U[idx] @ U[j] > math.cos(math.radians(38)); clusters.append(idx[inC]); idx = idx[~inC]
CL = []
for cl in clusters:
    if len(cl) < 150: continue
    uc = U[cl].mean(0); uc /= np.linalg.norm(uc); ang = np.degrees(np.arccos(np.clip(U[cl] @ uc, -1, 1)))
    CL.append({"n": int(len(cl)), "dir": uc.tolist(), "ang90": float(np.percentile(ang, 90)), "height": float((Vp[cl] @ up).mean() - cB @ up),
               "px": proj(Vp[cl].mean(0))[0].tolist(), "max_res": float(res[cl].max())})
CL.sort(key=lambda c: c["height"]); INFO["nubs"] = CL; log("nubs", [(c["n"], [round(x) for x in c["px"]], round(c["height"], 3)) for c in CL])
feet = [c for c in CL if c["height"] < -0.03]   # run 3: the left foot bulb split into 2 clusters
for c in feet:
    uc = np.array(c["dir"]); th = math.radians(c["ang90"]) + 0.12; mg = 0.3
    ang = np.arccos(np.clip(U @ uc, -1, 1)); w = np.clip((th + mg - ang) / mg, 0, 1); w = w * w * (3 - 2 * w)
    dn = dd - w * (np.maximum(res, 0) + 0.004); Vp = cB + U * dn[:, None]; dd = dn
INFO["feet_flattened"] = [c["px"] for c in feet]
Vc[pv] = Vp
# --- sub-meshes (camera space, identity transform)
def sub_mesh(name, mask, mat):
    Fs = F[mask]; u, inv = np.unique(Fs, return_inverse=True); Fn = inv.reshape(-1, 3).astype(np.int32); k = len(Fn)
    m = bpy.data.meshes.new(name); m.vertices.add(len(u)); m.vertices.foreach_set("co", Vc[u].astype(np.float32).ravel())
    m.loops.add(3 * k); m.loops.foreach_set("vertex_index", Fn.ravel()); m.polygons.add(k); m.polygons.foreach_set("loop_start", np.arange(0, 3 * k, 3, dtype=np.int32))
    m.update(calc_edges=True); lay = m.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", UV[mask].astype(np.float32).ravel())
    m.materials.append(mat); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
pinkL = s2l(TG["his_pink_body_median"])
mbh = bpy.data.materials.new("MU1_bodyHigh_bake"); mbh.use_nodes = True; b2 = next(n for n in mbh.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b2.inputs["Base Color"].default_value = (*(s2l(TG["his_pink_body_dark_p10_30"]) * 0.9), 1)
HP = sub_mesh("HIGH_pink", pink, mbh); HH = sub_mesh("HIGH_hat", hat, smat)
bpy.data.objects.remove(src, do_unlink=True); bpy.data.meshes.remove(me); del F, UV, Fc, P, hh
log("sub meshes", len(HP.data.polygons), len(HH.data.polygons))
def low_from(o, target, name):
    mod = o.modifiers.new("dec", "DECIMATE"); mod.ratio = min(1.0, target / len(o.data.polygons)); mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.remove(mod)
    m.name = name; lo = bpy.data.objects.new(name, m); sc.collection.objects.link(lo)
    while len(m.uv_layers): m.uv_layers.remove(m.uv_layers[0])
    m.materials.clear(); m.uv_layers.new(name="UVMap")
    try: m.shade_smooth()
    except Exception: m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool))
    return lo
LB = low_from(HP, BODY_TRIS, "MU1_Body"); LH = low_from(HH, HAT_TRIS, "MU1_Hat"); log("low", len(LB.data.polygons), len(LH.data.polygons))
def unwrap(o):
    for x in sc.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    try: bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003); how = "smart"
    except Exception as ex: log("smart_project failed", ex); bpy.ops.uv.lightmap_pack(PREF_MARGIN_DIV=0.2); how = "lightmap"
    bpy.ops.object.mode_set(mode="OBJECT"); return how
INFO["uv"] = [unwrap(LB), unwrap(LH)]; log("uv", INFO["uv"])
# --- groom: fine short plush strands on the exposed body (rays along the normal that hit the hat = covered -> skipped)
dg = bpy.context.evaluated_depsgraph_get(); bvh_hat = BVHTree.FromObject(LH, dg)
mb = LB.data; bv = np.array([v.co[:] for v in mb.vertices]); bf = np.array([p.vertices[:] for p in mb.polygons])
A0, B0, C0 = bv[bf[:, 0]], bv[bf[:, 1]], bv[bf[:, 2]]; fn = np.cross(B0 - A0, C0 - A0); fa = np.linalg.norm(fn, axis=1) / 2; fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
vn = np.zeros_like(bv)
for k in range(3): np.add.at(vn, bf[:, k], fn * fa[:, None])
vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
rng = np.random.default_rng(11)
def sample(n):
    fi = rng.choice(len(bf), n, p=fa / fa.sum()); a, b = rng.random(n), rng.random(n); sw = a + b > 1; a[sw], b[sw] = 1 - a[sw], 1 - b[sw]
    p = A0[fi] + (B0[fi] - A0[fi]) * a[:, None] + (C0[fi] - A0[fi]) * b[:, None]
    nn = vn[bf[fi, 0]] * (1 - a - b)[:, None] + vn[bf[fi, 1]] * a[:, None] + vn[bf[fi, 2]] * b[:, None]; nn /= np.linalg.norm(nn, axis=1)[:, None]
    return p, nn
def exposed(p, n):
    ok = np.ones(len(p), bool)
    for i in range(len(p)):
        hit = bvh_hat.ray_cast(Vector(p[i] + n[i] * 0.002), Vector(n[i]), 0.12)
        if hit[0] is not None: ok[i] = False
    return ok
def comb(p, n, swirl=0.25):
    g = -up + swirl * np.cross(up, (p - cB) / np.linalg.norm(p - cB, axis=1)[:, None])
    t = g - (g * n).sum(1)[:, None] * n; tl = np.linalg.norm(t, axis=1); rnd = rng.normal(size=t.shape); rnd -= (rnd * n).sum(1)[:, None] * n
    t = np.where(tl[:, None] > 0.25, t, rnd); t /= np.linalg.norm(t, axis=1)[:, None]; return t
p, n = sample(int(N_STRANDS * 1.35)); ok = exposed(p, n); p, n = p[ok][:N_STRANDS], n[ok][:N_STRANDS]; ns = len(p)
t = comb(p, n); jit = rng.normal(size=t.shape) * 0.28; d = n * 0.5 + t * 0.85 + jit; d /= np.linalg.norm(d, axis=1)[:, None]
L = rng.uniform(0.010, 0.020, ns); w = rng.uniform(0.0018, 0.0030, ns); bb = np.cross(n, d); bb /= np.linalg.norm(bb, axis=1)[:, None] + 1e-9
root = p - n * 0.0012; SV = np.concatenate([root - bb * w[:, None] / 2, root + bb * w[:, None] / 2, root + d * L[:, None]])
SF = np.stack([np.arange(ns), np.arange(ns) + ns, np.arange(ns) + 2 * ns], 1)
gain = rng.uniform(0.85, 1.12, ns)[:, None]
dark, light = s2l(TG["his_pink_body_dark_p10_30"]), s2l(TG["his_pink_body_light_p75_95"])
SC = np.concatenate([np.clip(dark * 1.0 * gain, 0, 1)] * 2 + [np.clip(light * gain * 1.0, 0, 1)])
ms = bpy.data.meshes.new("MU1_BodyGroom"); ms.from_pydata(SV.tolist(), [], SF.tolist()); ms.update()
ca = ms.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[SC, np.ones(len(SC))].astype(np.float32).ravel())
mg_ = bpy.data.materials.new("MU1_groom_bake"); mg_.use_nodes = True; b3 = next(x for x in mg_.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
at = mg_.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Col"; mg_.node_tree.links.new(at.outputs["Color"], b3.inputs["Base Color"])
ms.materials.append(mg_); GR = bpy.data.objects.new("MU1_BodyGroom", ms); sc.collection.objects.link(GR)
INFO["groom"] = {"strands": ns, "len_m": [0.010, 0.020], "root_w_m": [0.0018, 0.003], "note": "mesh ribbons (1 tri each), combed down the body + swirl"}
log("groom", ns)
# --- bakes
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; bk = sc.render.bake; bk.use_selected_to_active = True; bk.margin = 8
try: sc.cycles.use_denoising = False
except Exception: pass
def bake_mat(o, name):
    m = bpy.data.materials.new(name); m.use_nodes = True; o.data.materials.clear(); o.data.materials.append(m)
    tn = m.node_tree.nodes.new("ShaderNodeTexImage"); m.node_tree.nodes.active = tn; return tn
def bake(lo, his, typ, size, name, noncolor, extr, dist, samples=1, pf=None):
    im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    lo.active_material.node_tree.nodes.active.image = im
    for x in sc.objects: x.select_set(False)
    for x in his: x.select_set(True)
    lo.select_set(True); bpy.context.view_layer.objects.active = lo
    sc.cycles.samples = samples; bk.cage_extrusion = extr; bk.max_ray_distance = dist; ts = time.time()
    kw = dict(type=typ, use_selected_to_active=True, cage_extrusion=extr, max_ray_distance=dist, margin=8)
    if pf: kw["pass_filter"] = pf
    if typ == "NORMAL": kw["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kw); im.filepath_raw = (WK if name.endswith("_src") else OUT) + name + ".png"; im.file_format = "PNG"; im.save(); log("baked", name, "%.0fs" % (time.time() - ts)); return im
bake_mat(LB, "MU1_body_bake"); bake_mat(LH, "MU1_hat_bake")
bake(LB, [HP, GR], "NORMAL", TEX, "MU1_Body_normal", True, 0.028, 0.06)
bake(LB, [HP, GR], "DIFFUSE", TEX, "MU1_Body_albedo", False, 0.028, 0.06, 4, {"COLOR"})
bake(LH, [HH], "NORMAL", TEX, "MU1_Hat_normal", True, 0.012, 0.03)
imH = bake(LH, [HH], "DIFFUSE", TEX, "MU1_Hat_albedo_src", False, 0.012, 0.03, 2, {"COLOR"})
try: bake(LH, [HH], "AO", 1024, "MU1_Hat_ao", True, 0.012, 0.03, 12)
except Exception as ex: log("AO bake failed", ex)
# hat recolour (sRGB texels): purple -> HIS deep purple, pale -> HIS soft lavender stripe; texel luminance keeps the yarn / groove detail
px = np.empty(TEX * TEX * 4, np.float32); imH.pixels.foreach_get(px); px = px.reshape(TEX, TEX, 4); Pq = px[..., :3].astype(np.float64)
mx2, mn2 = Pq.max(-1), Pq.min(-1); s2 = (mx2 - mn2) / (mx2 + 1e-6); paleT = (s2 < 0.3) & (mx2 > 0.55); valid = mx2 > 0.02
cuff, crown, stripe = np.array(TG["his_cuff_median"]) / 255, np.array(TG["his_crown_median"]) / 255, np.array(TG["his_stripe_median"]) / 255
tgt_p = (cuff * 0.85 + crown * 0.15) * 0.97; tgt_s = stripe * 0.85   # run 3: deeper purple, softer lavender
out = Pq.copy()
for m_, tg in ((valid & ~paleT, tgt_p), (valid & paleT, tgt_s)):
    Lm = Pq[m_].mean(1); rel = (Lm / max(Lm.mean(), 1e-6)) ** 0.75; out[m_] = np.clip(tg[None, :] * rel[:, None], 0, 1)
    INFO.setdefault("hat_recolour", []).append({"texels": int(m_.sum()), "src_mean_srgb": (Pq[m_].mean(0) * 255).round().tolist(), "target_srgb": (tg * 255).round().tolist()})
px[..., :3] = out; imA = bpy.data.images.new("MU1_Hat_albedo", TEX, TEX, alpha=False); imA.pixels.foreach_set(px.ravel())
imA.filepath_raw = OUT + "MU1_Hat_albedo.png"; imA.file_format = "PNG"; imA.save(); log("hat recolour", INFO["hat_recolour"])
INFO["tris"] = {"MU1_Body": len(LB.data.polygons), "MU1_Hat": len(LH.data.polygons)}
INFO["body_centre_cam"] = cB.tolist()
for x in (HP, HH): bpy.data.objects.remove(x, do_unlink=True)
for m in list(bpy.data.meshes):
    if m.users == 0: bpy.data.meshes.remove(m)
for im in list(bpy.data.images):
    if im.users == 0 and im.name.startswith("Image_"): bpy.data.images.remove(im)
json.dump(INFO, open(WK + "S1_stage1.json", "w"), indent=1, default=float)
bpy.ops.wm.save_as_mainfile(filepath=BL + "mu1_stage1.blend", compress=True)
log("saved stage1"); print("DONE stage1", time.time() - t0)
