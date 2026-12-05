# MG1 build (blender:mg1-build 2026-12-05): FINISH HIS Meshy GLB for the Unity mobile opening - nothing redesigned.
#  source = the UV-preserving clustered copy of HIS GLB (mg1_a_analyse.py) + region labels (mg1_c_texture.py / mg1_c2_pomfix.py)
#  1 BODY (+ arms, feet, tail): Meshy shape kept, decimated with the body / hat seam vertices locked; smart UV; albedo baked from the CLEANED
#    body atlas (no white streaks, no purple / white seam bleed); normal baked from the Meshy body + a short combed hair groom (low contrast)
#  2 HAT: Meshy beanie kept (ribs, stripe, cuff, proportions), decimated with care; albedo (cleaned, stripe = HIS white-lavender), normal
#    (geometry ribs + Meshy knit normal map, filled atlas = no seam lines) and AO baked from the 1.39 M-tri source
#  3 BODY FUR: short soft strand-cluster cards (many fine tapered hairs per card, soft alpha), root colour from the clean body albedo,
#    combed outward + down, denser where the body turns away from the opening camera -> soft fuzzy outline, no slivers, no glow
#  4 POM: Meshy pom size + place kept; smooth core with a radial star texture (pole toward the camera) + radial soft tuft cards
#  5 export (O3 conventions, v4 pivots, fit matrix) + textures + 2 Eevee previews (locked camera 2x RGBA; HIS standalone view)
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_d_build.py mg1_build
import bpy, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
R = "C:/Users/josia/thanksgiving/"
WK = R + "Tools/Blender/work/mascot_mg1/"; OUT = R + "Captures/meshy_1205/mg1/blender/"; REN = OUT + "render/"
AS = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/"; TX = R + "Captures/meshy_1205/src/tex/"
for d_ in (REN, AS): os.makedirs(d_, exist_ok=True)
DEF = {"body_tris": 20000, "hat_tris": 24000, "tex": 2048, "groom_n": 120000, "groom_len": [0.006, 0.012], "groom_w": [0.0015, 0.0026],
       "groom_lift": 0.42, "body_nrm_keep": 0.4, "fur_cards": 12000, "fur_len": [0.009, 0.015], "fur_w": [0.008, 0.012], "fur_lift": 0.75,
       "fur_sil_w": 0.65, "fur_tip_gain": 1.05, "card_clip": 0.4, "pom_cards": 4200, "pom_core_k": 0.86, "pom_len": [0.032, 0.048],
       "pom_w": [0.022, 0.032], "pom_jit_deg": 10, "pom_root": [58, 18, 108], "pom_tip": [176, 112, 236], "pom_core_srgb": [98, 38, 164],
       "eevee_samples": 24, "stripe_tris": 8000, "hat_srgb": [120, 42, 172], "stripe_srgb": [238, 190, 228], "do_bake": True, "do_render": False, "do_export": True}
PF = OUT + "mg1_params.json"; P = dict(DEF)
if os.path.exists(PF): P.update(json.load(open(PF)))
json.dump(P, open(PF, "w"), indent=1)
t0 = time.time(); INFO = {"params": PF}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
A = json.load(open(OUT + "A_analysis.json")); CT = json.load(open(OUT + "C_texture.json")); T = np.array(A["matrix_world_model_to_cam"])
cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]
FX, FY, CY = cam["fx"], cam["fy"], cam["cy"]; W0, H0 = 1536, 864
V4 = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_O3v4/O3_PARTS.json"))
rng = np.random.default_rng(5)
def s2l(c): c = np.asarray(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def proj(Pc): Pc = np.atleast_2d(Pc); z = -Pc[:, 2]; return np.stack([W0 * (0.5 + FX * Pc[:, 0] / z), H0 * (CY - FY * Pc[:, 1] / z)], 1)
def s2l01(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def sock(node, ident, out=False): return next(x for x in (node.outputs if out else node.inputs) if x.identifier == ident)
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def mesh_np(o): m = o.data; V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); return V.reshape(-1, 3).astype(np.float64)
def faces_np(o): m = o.data; L = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", L); return L.reshape(-1, 3)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def new_mesh(name, V, F, uv=None, mats=()):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F))
    m.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); m.update(calc_edges=True)
    if uv is not None: m.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    for mt in mats: m.materials.append(mt)
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
def img_load(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im
def mat_tex(name, alb, nrm_img=None, rough=0.85, spec=0.25):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = alb; nt.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    if nrm_img is not None:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm_img; nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = 0.0
    for nmk in ("Specular IOR Level", "Specular"):
        if nmk in bs.inputs: bs.inputs[nmk].default_value = spec; break
    return m
# ------------------------------------------------------------------ 1. source (camera space) + game meshes
d = np.load(WK + "mg1_cluster.npz"); Vm, UVc, Fc, REG = d["V"].astype(np.float64), d["UV"], d["F"], d["REG"].copy()
# STRIPE as its own clean region: band edges = two smooth curves in the hat frame (per-azimuth p3 / p97 of the stripe faces, circular smoothing)
ax = np.array(A["hat_axis_model"]); cs = np.array(A["stripe_centre_model"]); e1h = np.cross(ax, [1.0, 0, 0]); e1h /= np.linalg.norm(e1h); e2h = np.cross(ax, e1h)
fcm = (Vm[Fc[:, 0]] + Vm[Fc[:, 1]] + Vm[Fc[:, 2]]) / 3; hatf = np.where((REG >= 2) & (REG <= 4))[0]; rel_ = fcm[hatf] - cs
hh_ = rel_ @ ax; th_h = np.arctan2(rel_ @ e2h, rel_ @ e1h); NBh = 180; bi_ = np.clip(((th_h + np.pi) / (2 * np.pi) * NBh).astype(int), 0, NBh - 1)
lo_ = np.full(NBh, np.nan); hi_ = np.full(NBh, np.nan); isst_ = REG[hatf] == 3
for k_ in range(NBh):
    m_ = (bi_ == k_) & isst_
    if m_.sum() > 20: lo_[k_], hi_[k_] = np.percentile(hh_[m_], [3, 97])
okb_ = ~np.isnan(lo_); ix_ = np.arange(NBh); lo_ = np.interp(ix_, ix_[okb_], lo_[okb_], period=NBh); hi_ = np.interp(ix_, ix_[okb_], hi_[okb_], period=NBh)
ker = np.ones(9) / 9; lo_ = np.convolve(np.r_[lo_[-4:], lo_, lo_[:4]], ker, "valid"); hi_ = np.convolve(np.r_[hi_[-4:], hi_, hi_[:4]], ker, "valid")
pos_ = (th_h + np.pi) / (2 * np.pi) * NBh - 0.5; i0_ = np.floor(pos_).astype(int) % NBh; i1_ = (i0_ + 1) % NBh; fr_ = pos_ - np.floor(pos_)
Lh = lo_[i0_] * (1 - fr_) + lo_[i1_] * fr_; Hh_ = hi_[i0_] * (1 - fr_) + hi_[i1_] * fr_
newh = np.where(hh_ < Lh, 4, np.where(hh_ > Hh_, 2, 3)).astype(np.uint8); INFO["stripe_relabel"] = {"changed": int((newh != REG[hatf]).sum()), "stripe_faces": int((newh == 3).sum()), "band_m_model": [round(float(np.median(Hh_ - Lh)), 4)]}
REG[hatf] = newh; del fcm, rel_
Vc = Vm @ T[:3, :3].T + T[:3, 3]; s_reg = float(np.linalg.norm(T[:3, 0])); del Vm
uvl = UVc[Fc].reshape(-1, 2).astype(np.float32).copy(); uvl[:, 1] = 1 - uvl[:, 1]; uvl = uvl.reshape(-1, 3, 2)
I_BODY = img_load(WK + "atlas_body_clean.png"); I_HAT = img_load(WK + "atlas_hat_clean.png"); I_HATN = img_load(WK + "atlas_hat_normal_fill.png", True)
M_SB = mat_tex("MG1_src_body", I_BODY); M_SH = mat_tex("MG1_src_hat", I_HAT, I_HATN)
mb, mh = REG == 1, (REG >= 2) & (REG <= 4); mhp, mst = (REG == 2) | (REG == 4), REG == 3
HB = new_mesh("HIGH_body", Vc, Fc[mb], uvl[mb], [M_SB]); HH = new_mesh("HIGH_hat", Vc, Fc[mh], uvl[mh], [M_SH])
for o in (HB, HH): o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); o.data.update()
del uvl
# welded copies for decimation (positions are shared per voxel -> exact weld)
uq, wid = np.unique(np.round(Vc, 7), axis=0, return_inverse=True); wid = wid.ravel(); Fw = wid[Fc]
cntp = np.zeros(len(uq), np.int8)
for mk in (mb, mhp, mst):
    us_ = np.zeros(len(uq), bool); us_[Fw[mk].ravel()] = True; cntp += us_
seam = cntp >= 2; INFO["seam_verts"] = int(seam.sum())
KD_SEAM = KDTree(int(seam.sum()))
for i_, v_ in enumerate(uq[seam]): KD_SEAM.insert(Vector(v_), i_)
KD_SEAM.balance()
def lowpart(name, fmask, target):
    Ff = Fw[fmask]; u, inv = np.unique(Ff, return_inverse=True); Fn = inv.reshape(-1, 3)
    o = new_mesh(name + "_hi_w", uq[u], Fn); vg = o.vertex_groups.new(name="dec"); w = np.where(seam[u], 0.0, 1.0)
    for val in (0.0, 1.0):
        ids = np.where(w == val)[0].tolist()
        if ids: vg.add(ids, val, "REPLACE")
    mod = o.modifiers.new("dec", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = min(1.0, target / len(Fn)); mod.use_collapse_triangulate = True
    mod.vertex_group = "dec"; mod.vertex_group_factor = 1000.0
    for it_ in range(4):
        dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); nfac = len(m.polygons)
        if nfac <= target * 1.12 or it_ == 3: break
        o.modifiers.remove(mod); old = o.data; o.data = m; bpy.data.meshes.remove(old)
        if "dec" not in o.vertex_groups: o.vertex_groups.new(name="dec")
        vgx = o.vertex_groups["dec"]; Vx_ = mesh_np(o); wx = np.ones(len(Vx_))
        for i_, v_ in enumerate(Vx_):
            if KD_SEAM.find(Vector(v_))[2] < 1e-6: wx[i_] = 0.0
        for val in (0.0, 1.0):
            ids = np.where(wx == val)[0].tolist()
            if ids: vgx.add(ids, val, "REPLACE")
        mod = o.modifiers.new("dec", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = min(1.0, target / nfac); mod.use_collapse_triangulate = True
        mod.vertex_group = "dec"; mod.vertex_group_factor = 1000.0; log("decimate pass", name, it_ + 1, nfac)
    m.name = name; lo = bpy.data.objects.new(name, m); sc.collection.objects.link(lo); bpy.data.objects.remove(o, do_unlink=True)
    m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); m.update(); return lo
LB = lowpart("MG1_Body", mb, P["body_tris"]); LH = lowpart("MG1_Hat", mhp, P["hat_tris"]); LS = lowpart("MG1_HatStripe", mst, P["stripe_tris"]); del Fw, wid
INFO["tris"] = {"body": len(LB.data.polygons), "hat": len(LH.data.polygons), "stripe": len(LS.data.polygons)}; log("low meshes", INFO["tris"], "seam verts", INFO["seam_verts"])
def unwrap(o, ang=66, margin=0.004):
    for x in sc.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=margin); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
unwrap(LB); unwrap(LH); unwrap(LS); log("uv done")
# ------------------------------------------------------------------ 2. groom (bake only) on the exposed body
dg = bpy.context.evaluated_depsgraph_get(); bvh_hat = BVHTree.FromObject(LH, dg)
bv = mesh_np(LB); bf = faces_np(LB); A0, B0, C0 = bv[bf[:, 0]], bv[bf[:, 1]], bv[bf[:, 2]]
fn = np.cross(B0 - A0, C0 - A0); fa = np.linalg.norm(fn, axis=1) / 2; fn = nrm(fn)
vn = np.zeros_like(bv)
for k in range(3): np.add.at(vn, bf[:, k], fn * fa[:, None])
vn = nrm(vn); cB = np.median(bv, 0)
up = nrm(T[:3, :3] @ np.array([0, 0, 1.0]))
def sample(n, wts=None):
    p_ = fa if wts is None else fa * wts; fi = rng.choice(len(bf), n, p=p_ / p_.sum()); a, b = rng.random(n), rng.random(n); sw = a + b > 1; a[sw], b[sw] = 1 - a[sw], 1 - b[sw]
    p = A0[fi] + (B0[fi] - A0[fi]) * a[:, None] + (C0[fi] - A0[fi]) * b[:, None]
    nn = vn[bf[fi, 0]] * (1 - a - b)[:, None] + vn[bf[fi, 1]] * a[:, None] + vn[bf[fi, 2]] * b[:, None]; return p, nrm(nn)
def exposed(p, n, dist=0.05):
    ok = np.ones(len(p), bool)
    for i in range(len(p)):
        if bvh_hat.ray_cast(Vector(p[i] + n[i] * 0.002), Vector(n[i]), dist)[0] is not None: ok[i] = False
    return ok
def comb(p, n, swirl=0.22):
    out_ = nrm(p - cB); g = -up * 0.8 + out_ * 0.35 + swirl * np.cross(up, out_)
    t = g - (g * n).sum(1)[:, None] * n; tl = np.linalg.norm(t, axis=1); rnd = rng.normal(size=t.shape); rnd -= (rnd * n).sum(1)[:, None] * n
    return nrm(np.where(tl[:, None] > 0.2, t, rnd))
p, n = sample(int(P["groom_n"] * 1.25)); ok = exposed(p, n, 0.03); p, n = p[ok][:P["groom_n"]], n[ok][:P["groom_n"]]; ns = len(p)
t = comb(p, n); d_ = nrm(n * P["groom_lift"] + t + rng.normal(size=t.shape) * 0.22)
L = rng.uniform(*P["groom_len"], ns); w = rng.uniform(*P["groom_w"], ns); bb = nrm(np.cross(n, d_)); root = p - n * 0.001
GV = np.concatenate([root - bb * w[:, None] / 2, root + bb * w[:, None] / 2, root + d_ * L[:, None]]); GF = np.stack([np.arange(ns), np.arange(ns) + ns, np.arange(ns) + 2 * ns], 1)
GR = new_mesh("MG1_groom_bake", GV, GF); INFO["groom"] = {"strands": ns, "len_m": P["groom_len"]}; log("groom", ns)
# ------------------------------------------------------------------ 3. bakes
TEXN = P["tex"]
def bake_target(o, name):
    m = bpy.data.materials.new(name); m.use_nodes = True; o.data.materials.clear(); o.data.materials.append(m)
    tn = m.node_tree.nodes.new("ShaderNodeTexImage"); m.node_tree.nodes.active = tn; return tn
def bake(lo, his, typ, size, name, noncolor, extr, dist, samples=1, pf=None):
    im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    lo.active_material.node_tree.nodes.active.image = im
    for x in sc.objects: x.select_set(False)
    for x in his: x.select_set(True)
    lo.select_set(True); bpy.context.view_layer.objects.active = lo; sc.cycles.samples = samples; ts = time.time()
    kw = dict(type=typ, use_selected_to_active=True, cage_extrusion=extr, max_ray_distance=dist, margin=16)
    if pf: kw["pass_filter"] = pf
    if typ == "NORMAL": kw["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kw); log("baked", name, "%.0fs" % (time.time() - ts)); return im
def img_np(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
def img_set(im, a): im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); im.update()
def save_png(im, path): im.filepath_raw = path; im.file_format = "PNG"; im.save()
if P["do_bake"]:
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; bk = sc.render.bake; bk.margin = 16
    try: bk.margin_type = "EXTEND"
    except Exception: pass
    try: sc.cycles.use_denoising = False
    except Exception: pass
    bake_target(LB, "MG1_body_bake"); bake_target(LH, "MG1_hat_bake")
    IBN = bake(LB, [HB, GR], "NORMAL", TEXN, "MG1_Body_normal", True, 0.03, 0.06)
    IBA = bake(LB, [HB], "DIFFUSE", TEXN, "MG1_Body_albedo", False, 0.03, 0.06, 1, {"COLOR"})
    IHN = bake(LH, [HH], "NORMAL", TEXN, "MG1_Hat_normal", True, 0.015, 0.03)
    IHA = bake(LH, [HH], "DIFFUSE", TEXN, "MG1_Hat_albedo", False, 0.015, 0.03, 1, {"COLOR"})
    IHO = bake(LH, [HH], "AO", 1024, "MG1_Hat_ao", True, 0.015, 0.03, 16)
    bake_target(LS, "MG1_stripe_bake")
    ISN = bake(LS, [HH], "NORMAL", 1024, "MG1_HatStripe_normal", True, 0.015, 0.03)
    ISA = bake(LS, [HH], "DIFFUSE", 1024, "MG1_HatStripe_albedo", False, 0.015, 0.03, 1, {"COLOR"})
    ISO = bake(LS, [HH], "AO", 512, "MG1_HatStripe_ao", True, 0.015, 0.03, 16)
    def recolour(im, tgt, lo_c, hi_c):
        a = img_np(im); L_ = a[..., :3].mean(-1); valid = L_ > 0.02; med = float(np.median(L_[valid])) if valid.any() else 1.0
        rel = np.clip((L_ / max(med, 1e-3)) ** 0.9, lo_c, hi_c); a[..., :3] = np.clip(np.asarray(tgt, float)[None, None, :] / 255 * rel[..., None], 0, 1); img_set(im, a)
        return {"median_src": round(med * 255, 1), "target_srgb": tgt}
    INFO["recolour"] = {"hat": recolour(IHA, P["hat_srgb"], 0.45, 1.3), "stripe": recolour(ISA, P["stripe_srgb"], 0.62, 1.08)}
    a = img_np(ISO); a[..., :3] = 0.6 + 0.4 * a[..., :3]; img_set(ISO, a)
    # body normal: low contrast plush grain (lerp toward flat), hat AO: never below 0.55 (no black grooves on mobile)
    a = img_np(IBN); nv_ = a[..., :3] * 2 - 1; k = P["body_nrm_keep"]; nv_ = nrm(np.array([0, 0, 1.0]) * (1 - k) + nv_ * k); a[..., :3] = nv_ * 0.5 + 0.5; img_set(IBN, a)
    a = img_np(IHO); a[..., :3] = 0.55 + 0.45 * a[..., :3]; img_set(IHO, a)
    for im, fnm in ((IBN, "MG1_Body_normal"), (IBA, "MG1_Body_albedo"), (IHN, "MG1_Hat_normal"), (IHA, "MG1_Hat_albedo"), (IHO, "MG1_Hat_ao"), (ISN, "MG1_HatStripe_normal"), (ISA, "MG1_HatStripe_albedo"), (ISO, "MG1_HatStripe_ao")): save_png(im, AS + fnm + ".png")
    INFO["body_albedo_mean_srgb"] = (img_np(IBA)[..., :3].reshape(-1, 3).mean(0) * 255).round(1).tolist()
    log("textures saved", INFO["body_albedo_mean_srgb"])
else:
    IBN = img_load(AS + "MG1_Body_normal.png", True); IBA = img_load(AS + "MG1_Body_albedo.png"); IHN = img_load(AS + "MG1_Hat_normal.png", True)
    IHA = img_load(AS + "MG1_Hat_albedo.png"); IHO = img_load(AS + "MG1_Hat_ao.png", True)
    ISN = img_load(AS + "MG1_HatStripe_normal.png", True); ISA = img_load(AS + "MG1_HatStripe_albedo.png"); ISO = img_load(AS + "MG1_HatStripe_ao.png", True)
bpy.data.objects.remove(GR, do_unlink=True)
M_BODY = mat_tex("VRM_MG1_Body", IBA, IBN, 0.85, 0.2); M_HAT = mat_tex("VRM_MG1_Hat", IHA, IHN, 0.9, 0.15)
nth = M_HAT.node_tree; bsh = next(n for n in nth.nodes if n.type == "BSDF_PRINCIPLED"); tal = next(n for n in nth.nodes if n.type == "TEX_IMAGE" and n.image == IHA)
tao = nth.nodes.new("ShaderNodeTexImage"); tao.image = IHO; mix = nth.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
nth.links.new(tal.outputs["Color"], sock(mix, "A_Color")); nth.links.new(tao.outputs["Color"], sock(mix, "B_Color")); nth.links.new(sock(mix, "Result_Color", True), bsh.inputs["Base Color"])
def add_ao(mt, ialb, iao):
    ntx = mt.node_tree; bsx = next(n for n in ntx.nodes if n.type == "BSDF_PRINCIPLED"); tlx = next(n for n in ntx.nodes if n.type == "TEX_IMAGE" and n.image == ialb)
    tox = ntx.nodes.new("ShaderNodeTexImage"); tox.image = iao; mx_ = ntx.nodes.new("ShaderNodeMix"); mx_.data_type = "RGBA"; mx_.blend_type = "MULTIPLY"; mx_.inputs[0].default_value = 1.0
    ntx.links.new(tlx.outputs["Color"], sock(mx_, "A_Color")); ntx.links.new(tox.outputs["Color"], sock(mx_, "B_Color")); ntx.links.new(sock(mx_, "Result_Color", True), bsx.inputs["Base Color"])
M_STR = mat_tex("VRM_MG1_HatStripe", ISA, ISN, 0.9, 0.15); add_ao(M_STR, ISA, ISO)
LB.data.materials.clear(); LB.data.materials.append(M_BODY); LH.data.materials.clear(); LH.data.materials.append(M_HAT); LS.data.materials.clear(); LS.data.materials.append(M_STR)
# ------------------------------------------------------------------ 4. fur atlas (1024, RGBA): body strand clusters (row 0), pom tufts (row 1), pom core (u .75-1)
AT = 1024; atl = np.zeros((AT, AT, 4), np.float32)          # row 0 = bottom (Blender pixel order), v up
def strands(cw, ch, nstr, fan, conv, wid, lenr, seed):
    r_ = np.random.default_rng(seed); cell = np.zeros((ch, cw, 4), np.float32); yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    tip_c = cw * r_.uniform(0.4, 0.6)
    for i in range(nstr):
        x0 = r_.uniform(0.08, 0.92) * cw; Ls = r_.uniform(*lenr) * ch; x1 = x0 + r_.uniform(-fan, fan) * cw
        if conv > 0: x1 = x1 * (1 - conv) + tip_c * conv
        bend = r_.uniform(-0.06, 0.06) * cw; wr = r_.uniform(*wid); br = r_.uniform(0.82, 1.0)
        tt = yy / max(Ls, 1); m_ = (tt >= 0) & (tt <= 1.05)
        cx = x0 + (x1 - x0) * tt + bend * 4 * tt * (1 - tt); ww = wr * (1 - 0.75 * np.clip(tt, 0, 1)) + 0.35
        aa = np.exp(-((xx - cx) / ww) ** 2) * np.clip(1 - np.clip(tt, 0, 1) ** 2.2, 0, 1) * m_
        upd = aa > cell[..., 3]; cell[..., 3] = np.maximum(cell[..., 3], aa)
        val = np.ones_like(tt); cell[..., :3] = np.where(upd[..., None], val[..., None], cell[..., :3])
    cell[..., :3] = 1.0; return cell
CW, CH = 256, 512; cells = {}
for ci in range(3):
    atl[0:CH, ci * CW:(ci + 1) * CW] = strands(CW, CH, 24, 0.10, 0.0, (2.5, 4.5), (0.55, 1.0), 100 + ci)
    atl[CH:2 * CH, ci * CW:(ci + 1) * CW] = strands(CW, CH, 22, 0.08, 0.55, (3.0, 5.5), (0.6, 1.0), 200 + ci)
# pom core: radial streaks from the pole (v = 0 at the pole -> 1 past the equator), u = azimuth; opaque
r_ = np.random.default_rng(7); cu = np.zeros((AT, 256), np.float32) + 0.62; yy, xx = np.mgrid[0:AT, 0:256].astype(np.float32)
for i in range(900):
    x0 = r_.uniform(0, 256); y0 = r_.uniform(0, AT); ln = r_.uniform(40, 160); wd = r_.uniform(1.0, 2.6); g = r_.uniform(0.75, 1.3)
    m_ = (yy >= y0) & (yy <= y0 + ln); dx = np.minimum(np.abs(xx - x0), 256 - np.abs(xx - x0))
    tt = np.clip((yy - y0) / ln, 0, 1); cu = np.where(m_ & (dx < 3 * wd), np.maximum(cu, 0.45 + 0.6 * g * np.exp(-(dx / wd) ** 2) * (0.55 + 0.45 * tt)), cu)
cu = np.clip(cu, 0.3, 1.25) / 1.25
atl[:, 768:1024, :3] = cu[..., None]; atl[:, 768:1024, 3] = 1.0
np.save(WK + "fur_atlas.npy", atl)
I_AT = bpy.data.images.new("MG1_Fur_atlas", AT, AT, alpha=True, float_buffer=False); img_set(I_AT, atl); save_png(I_AT, AS + "MG1_Fur_atlas.png")
UVC = {"body": [(ci * 0.25, 0.0, (ci + 1) * 0.25, 0.5) for ci in range(3)], "tuft": [(ci * 0.25, 0.5, (ci + 1) * 0.25, 1.0) for ci in range(3)], "core": (0.75, 0.0, 1.0, 1.0)}
def mat_card(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = I_AT; t.interpolation = "Linear"
    va = nt.nodes.new("ShaderNodeVertexColor"); va.layer_name = "Col"
    mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0
    nt.links.new(t.outputs["Color"], sock(mu, "A_Color")); nt.links.new(va.outputs["Color"], sock(mu, "B_Color")); nt.links.new(sock(mu, "Result_Color", True), bs.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = P["card_clip"]
    nt.links.new(t.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs["Alpha"])
    bs.inputs["Roughness"].default_value = 1.0
    for nmk in ("Specular IOR Level", "Specular"):
        if nmk in bs.inputs: bs.inputs[nmk].default_value = 0.0; break
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    try: m.use_backface_culling = False
    except Exception: pass
    return m
M_CARD = mat_card("VRM_MG1_FurCard")
def card_mesh(name, root, dirs, wdir, L, Wd, nrm_v, col_root, col_tip, uvrects):
    n_ = len(root); flip = (np.cross(wdir, dirs) * nrm_v).sum(1) < 0; wdir = np.where(flip[:, None], -wdir, wdir); hw = (Wd / 2)[:, None] * wdir
    V = np.concatenate([root - hw, root + hw, root + hw + dirs * L[:, None], root - hw + dirs * L[:, None]])
    i = np.arange(n_); Fq = np.concatenate([np.stack([i, i + n_, i + 2 * n_], 1), np.stack([i, i + 2 * n_, i + 3 * n_], 1)])
    o = new_mesh(name, V, Fq)
    ri = rng.integers(0, len(uvrects), n_); rc = np.array(uvrects, float)[ri]; u0, v0, u1, v1 = rc[:, 0], rc[:, 1], rc[:, 2], rc[:, 3]
    vuv = np.concatenate([np.stack([u0, v0], 1), np.stack([u1, v0], 1), np.stack([u1, v1], 1), np.stack([u0, v1], 1)])
    val = np.concatenate([np.zeros(n_), np.zeros(n_), np.ones(n_), np.ones(n_)])
    L_ = faces_np(o).ravel(); o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", vuv[L_].astype(np.float32).ravel())
    o.data.uv_layers.new(name="UVAlong").data.foreach_set("uv", np.stack([np.zeros(len(L_)), val[L_]], 1).astype(np.float32).ravel())
    Cv = np.concatenate([col_root, col_root, col_tip, col_tip]); ca = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.c_[Cv, np.ones(len(Cv))].astype(np.float32).ravel())
    Nv = np.concatenate([nrm_v] * 4)
    try:
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); o.data.normals_split_custom_set_from_vertices(Nv.tolist())
    except Exception as ex: log("custom normals failed", ex)
    o.data.materials.append(M_CARD); o.visible_shadow = False
    return o
# ------------------------------------------------------------------ 5. body fur cards
cam_dir = nrm(-(A0 + B0 + C0) / 3); facing = np.abs((fn * cam_dir).sum(1)); wts = (1 - P["fur_sil_w"]) + P["fur_sil_w"] * (1 - facing) ** 2
p, n = sample(int(P["fur_cards"] * 1.3), wts); ok = exposed(p, n, 0.05); p, n = p[ok][:P["fur_cards"]], n[ok][:P["fur_cards"]]; nc = len(p)
t = comb(p, n); dirs = nrm(n * P["fur_lift"] + t + rng.normal(size=t.shape) * 0.18)
wr = nrm(np.cross(n, dirs)); rnd = nrm(np.cross(dirs, rng.normal(size=dirs.shape))); wdir = nrm(wr * 0.6 + rnd * 0.4)
Lc = rng.uniform(*P["fur_len"], nc); Wc = rng.uniform(*P["fur_w"], nc); root = p - n * 0.0015
# root colour = the clean baked body albedo at the nearest body vertex (UV lookup through the low mesh)
kd = KDTree(len(bv))
for i, v_ in enumerate(bv): kd.insert(Vector(v_), i)
kd.balance()
uvL = np.empty(len(LB.data.loops) * 2, np.float32); LB.data.uv_layers.active.data.foreach_get("uv", uvL); uvL = uvL.reshape(-1, 2)
vuv_ = np.zeros((len(bv), 2)); vuv_[faces_np(LB).ravel()] = uvL
ALB = img_np(IBA)[..., :3]; hA, wA = ALB.shape[:2]
idx = np.array([kd.find(Vector(q))[1] for q in p]); uvp = vuv_[idx]
croot = ALB[np.clip((uvp[:, 1] * hA).astype(int), 0, hA - 1), np.clip((uvp[:, 0] * wA).astype(int), 0, wA - 1)]   # linear (image is sRGB -> pixels are linear floats)
croot_s = croot; ctip_s = np.clip(croot_s * P["fur_tip_gain"], 0, 1)     # image pixels of a byte sRGB image = sRGB values
FUR = card_mesh("MG1_BodyFur", root, dirs, wdir, Lc, Wc, n, s2l01(croot_s), s2l01(ctip_s), UVC["body"])
INFO["body_fur"] = {"cards": nc, "len_m": P["fur_len"], "w_m": P["fur_w"], "lift": P["fur_lift"], "silhouette_weight": P["fur_sil_w"]}; log("body fur cards", nc)
# ------------------------------------------------------------------ 6. pom: core + radial tufts at the Meshy pom place / size
ps = CT["pom_split_fix"]; cPm = np.array(ps["centre_model"]); cPc = T[:3, :3] @ cPm + T[:3, 3]
r50 = ps["r_p50"] * s_reg; r05 = ps["r_p05"] * s_reg; r95 = ps["r_p95"] * s_reg; rc = P["pom_core_k"] * r50
pole = nrm(-cPc)                                            # toward the camera (opening + gameplay views look at the pom from behind)
e1 = nrm(np.cross(pole, up)); e2 = np.cross(pole, e1)
NU, NV = 48, 24; th_ = np.linspace(0, np.pi, NV + 1); ph_ = np.linspace(0, 2 * np.pi, NU + 1)
PV, PUV = [], []
for j in range(NV + 1):
    for i in range(NU + 1):
        dvec = pole * np.cos(th_[j]) + (e1 * np.cos(ph_[i]) + e2 * np.sin(ph_[i])) * np.sin(th_[j]); PV.append(cPc + dvec * rc)
        PUV.append((0.75 + 0.25 * i / NU, min(1.0, th_[j] / (0.62 * np.pi))))
PV = np.array(PV); PUV = np.array(PUV); PF_ = []
for j in range(NV):
    for i in range(NU):
        a_ = j * (NU + 1) + i; b_ = a_ + 1; c_ = a_ + NU + 1; d2_ = c_ + 1; PF_ += [(a_, c_, d2_), (a_, d2_, b_)]
PF_ = np.array(PF_)
core = new_mesh("MG1_PomCore", PV, PF_); Lp = faces_np(core).ravel(); core.data.uv_layers.new(name="UVMap").data.foreach_set("uv", PUV[Lp].astype(np.float32).ravel())
alongc = np.clip(0.35 + 0.4 * (th_[np.repeat(np.arange(NV + 1), NU + 1)] / np.pi), 0, 1)
core.data.uv_layers.new(name="UVAlong").data.foreach_set("uv", np.stack([np.zeros(len(Lp)), alongc[Lp]], 1).astype(np.float32).ravel())
ccol = np.tile(s2l01(np.asarray(P["pom_core_srgb"], float) / 255), (len(PV), 1)); ca = core.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[ccol, np.ones(len(ccol))].astype(np.float32).ravel())
core.data.polygons.foreach_set("use_smooth", np.ones(len(PF_), bool)); core.data.materials.append(M_CARD); core.data.update()
# tufts: Fibonacci roots on the core, radial with jitter, random roll around the radial axis
npc = P["pom_cards"]; gi = np.arange(npc) + 0.5; zz = 1 - 2 * gi / npc; rr = np.sqrt(1 - zz ** 2); phi = np.pi * (1 + 5 ** 0.5) * gi
U_ = np.stack([rr * np.cos(phi), rr * np.sin(phi), zz], 1); U_ = nrm(U_ + rng.normal(size=U_.shape) * 0.02)
dirs = nrm(U_ + rng.normal(size=U_.shape) * math.radians(P["pom_jit_deg"]))
proot = cPc + U_ * (rc - 0.006); Lp_ = rng.uniform(*P["pom_len"], npc); Wp = rng.uniform(*P["pom_w"], npc)
wdir = nrm(np.cross(dirs, rng.normal(size=dirs.shape)))
gain = rng.uniform(0.93, 1.07, npc)[:, None]; facing_p = (U_ @ pole)
proot_c = np.clip(np.asarray(P["pom_root"], float) / 255 * gain, 0, 1); ptip_c = np.clip(np.asarray(P["pom_tip"], float) / 255 * gain * (0.92 + 0.08 * np.clip(1 - facing_p, 0, 1))[:, None], 0, 1)
POMC = card_mesh("MG1_PomFur", proot, dirs, wdir, Lp_, Wp, U_, s2l01(proot_c), s2l01(ptip_c), UVC["tuft"])
INFO["pom"] = {"centre_cam": cPc.round(5).tolist(), "centre_px": proj(cPc)[0].round(1).tolist(), "meshy_r_m": [round(r05, 4), round(r50, 4), round(r95, 4)], "core_r_m": round(rc, 4),
               "cards": npc, "len_m": P["pom_len"], "outer_r_m": round(rc + P["pom_len"][1] * 0.9, 4), "outer_r_px": round(float((rc + P["pom_len"][1] * 0.9) * W0 * FX / -cPc[2]), 1)}
log("pom", INFO["pom"])
# join pom core + tufts into one part
for x in sc.objects: x.select_set(False)
core.select_set(True); POMC.select_set(True); bpy.context.view_layer.objects.active = core; bpy.ops.object.join(); POM = core; POM.name = "MG1_Pom"; POM.visible_shadow = False
for x in (HB, HH): bpy.data.objects.remove(x, do_unlink=True)
for m in list(bpy.data.meshes):
    if m.users == 0: bpy.data.meshes.remove(m)
INFO["tris_parts"] = {o.name: len(o.data.polygons) for o in (LB, FUR, LH, LS, POM)}; INFO["tris_total"] = sum(INFO["tris_parts"].values()); log("tris", INFO["tris_parts"], INFO["tris_total"])
# ------------------------------------------------------------------ 7. previews (Eevee): locked camera 2x RGBA + HIS standalone view
cd = bpy.data.cameras.new("LockedCam"); cd.type = "PERSP"; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.lens = FX * 36.0; cd.shift_y = -(0.5 - CY) * H0 / W0; cd.clip_start = 0.01; cd.clip_end = 100
lc = bpy.data.objects.new("LockedCam", cd); sc.collection.objects.link(lc); lc.matrix_world = Matrix.Identity(4); sc.camera = lc
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True; bg = next(n_ for n_ in world.node_tree.nodes if n_.type == "BACKGROUND")
def light(name, typ, energy, color, M, size=1.0):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if typ == "AREA": ld.size = size
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.matrix_world = M; return lo
def look_at(pos, target, upv=Vector((0, 1, 0))):
    z = (pos - target).normalized(); x = upv.cross(z).normalized(); y = z.cross(x)
    return Matrix(((x[0], y[0], z[0], pos[0]), (x[1], y[1], z[1], pos[1]), (x[2], y[2], z[2], pos[2]), (0, 0, 0, 1)))
c_w = Vector((T @ np.r_[A["model_centre_bbox_model"], 1.0])[:3])
rig = [light("Key", "AREA", 260, (1.0, 0.93, 0.88), look_at(c_w + Vector((1.4, 1.6, 0.9)), c_w), 1.5),
       light("Fill", "AREA", 90, (0.8, 0.9, 1.0), look_at(c_w + Vector((-1.6, 0.4, 1.2)), c_w), 2.0),
       light("PortalRim", "AREA", 220, (1.0, 0.85, 0.6), look_at(c_w + Vector((0.3, 0.9, -2.0)), c_w), 1.2)]
bg.inputs[0].default_value = (0.62, 0.52, 0.78, 1); bg.inputs[1].default_value = 0.55
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = P["eevee_samples"]
except Exception: pass
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
bpy.ops.wm.save_as_mainfile(filepath=WK + "mg1_build.blend", compress=True); log("saved build blend")
TAG = P.get("tag", "MG1")
if P["do_render"]:
    x0, y0, x1, y1 = 300, 170, 880, 790
    sc.render.resolution_x, sc.render.resolution_y = W0, H0; sc.render.resolution_percentage = 200; sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
    sc.render.filepath = REN + TAG + "_locked_2x.png"; bpy.ops.render.render(write_still=True); log("locked render")
    sc.render.use_border = False; sc.render.resolution_percentage = 100
    SF = CT["standalone_fit"]; Rsa = np.array(SF["R_model_to_cam"]); kpx = SF["k_px_per_model_unit"]; uc, vc = SF["centre_px"]; Wim = SF["image"][0]
    Rn = T[:3, :3] / s_reg; xw, yw, zw = (Rn @ Rsa[0]), (Rn @ Rsa[1]), (Rn @ Rsa[2])
    cen_w = T[:3, :3] @ np.array(SF["model_centre"]) + T[:3, 3]
    ctr = cen_w + s_reg * (xw * (Wim / 2 - uc) / kpx + yw * (vc - Wim / 2) / kpx); posc = ctr + zw * 6.0
    tc = bpy.data.cameras.new("StandaloneCam"); tc.type = "ORTHO"; tc.ortho_scale = Wim / kpx * s_reg; tc.clip_start = 0.1; tc.clip_end = 20
    tco = bpy.data.objects.new("StandaloneCam", tc); sc.collection.objects.link(tco)
    tco.matrix_world = Matrix(((xw[0], yw[0], zw[0], posc[0]), (xw[1], yw[1], zw[1], posc[1]), (xw[2], yw[2], zw[2], posc[2]), (0, 0, 0, 1))); sc.camera = tco
    for o in rig: bpy.data.objects.remove(o, do_unlink=True)
    dwv, upv_ = Vector(zw), Vector(yw); side = upv_.cross(dwv).normalized(); dist = 3.0
    light("StudioKey", "AREA", 300, (1, 1, 1), look_at(c_w + (dwv + side * 0.8 + upv_ * 0.9).normalized() * dist, c_w, upv_), 2.5)
    light("StudioFill", "AREA", 130, (1, 1, 1), look_at(c_w + (dwv - side * 1.0 + upv_ * 0.2).normalized() * dist, c_w, upv_), 3.0)
    light("StudioTop", "AREA", 110, (1, 1, 1), look_at(c_w + (upv_ * 1.0 - dwv * 0.3).normalized() * dist, c_w, dwv), 3.0)
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.65
    sc.render.resolution_x = sc.render.resolution_y = 900; sc.render.filepath = REN + TAG + "_standalone.png"; bpy.ops.render.render(write_still=True); log("standalone render")
# ------------------------------------------------------------------ 8. export (O3 conventions: g03 model space minus the v4 pivots, same fit matrix)
if P["do_export"]:
    MX = np.array(V4["blender"]["fit_matrix_world_model_to_cam"]); MXi = np.linalg.inv(MX); piv4 = {p_["name"]: p_["pivot_model"] for p_ in V4["parts"]}
    MAP = [("O3_Body", LB, "O3_Body", "body", "VRM_MG1_Body (URP Lit): MG1_Body_albedo.png + MG1_Body_normal.png. Arms, both feet and the tail are part of this mesh."),
           ("O3_BodyFur", FUR, "O3_Body", "body", "VRM_MG1_FurCard (BWK/VRFibreCard): MG1_Fur_atlas.png x vertex colour Col (sRGB), uv2 = along the fibre, alpha clip 0.4, Cull Off, no shadow casting"),
           ("O3_Hat", LH, "O3_Hat", "hat (or head)", "VRM_MG1_Hat (URP Lit): MG1_Hat_albedo.png + MG1_Hat_normal.png + MG1_Hat_ao.png (crown + cuff purple)"),
           ("O3_HatStripe", LS, "O3_Hat", "hat (or head) - same bone as O3_Hat", "VRM_MG1_HatStripe (URP Lit): MG1_HatStripe_albedo.png + MG1_HatStripe_normal.png + MG1_HatStripe_ao.png (white-lavender stripe, own material, shares its edge vertices with O3_Hat)"),
           ("O3_Pom", POM, "O3_Pom", "hat (or hat_tip / pompom)", "VRM_MG1_FurCard (same as body fur): core = opaque radial streak region (u .75-1), tufts = soft tuft region (v .5-1)")]
    parts_json = []
    for pn, o, pv, bone, matn in MAP:
        Vx = mesh_np(o); bx = proj(Vx); bx = [int(bx[:, 0].min()), int(bx[:, 1].min()), int(bx[:, 0].max()), int(bx[:, 1].max())]
        piv = np.array(piv4[pv]); M = Matrix.Translation(Vector(-piv)) @ Matrix(MXi.tolist())
        ex = o.copy(); ex.data = o.data.copy(); ex.name = pn; sc.collection.objects.link(ex); ex.data.transform(M); ex.matrix_world = Matrix.Identity(4)
        for x in sc.objects: x.select_set(False)
        ex.select_set(True); bpy.context.view_layer.objects.active = ex
        kw = dict(filepath=AS + pn + ".fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                  bake_space_transform=True, mesh_smooth_type="FACE", path_mode="STRIP", use_mesh_modifiers=True)
        try: bpy.ops.export_scene.fbx(colors_type="SRGB", **kw)
        except TypeError: bpy.ops.export_scene.fbx(**kw)
        tris = len(o.data.polygons)
        parts_json.append({"name": pn, "file": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MG1/" + pn + ".fbx", "tris": tris, "verts": len(o.data.vertices), "bone": bone,
                           "pivot_model": [float(x) for x in piv], "box_px_locked_projected": bx, "box_px_visible": bx, "material": matn})
        bpy.data.objects.remove(ex, do_unlink=True); log("EXPORTED", pn, tris, bx)
    PJ = {"label": "MG1 (blender:mg1-build 2026-12-05): HIS Meshy GLB finished in Blender - Meshy body / hat kept (decimated), clean body texture, baked knit, soft strand-cluster body fur cards, radial tuft pom",
          "created_by": "Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_d_build.py (+ mg1_a_analyse.py, mg1_c_texture.py, mg1_c2_pomfix.py)",
          "units": V4["units"], "source": "Captures/meshy_1205/src/Meshy_AI_Bubble_Wash_Mascot_Fixed_Stripe_20261205_texture.glb (read only)",
          "work_files": ["Tools/Blender/work/mascot_mg1/mg1_build.blend"], "replaces": "Mascot_O3v4 O3_Body (+ O3_Arm, O3_Tail, O3_Foot: all part of O3_Body here), O3_Hat, O3_Pom; O3_BodyFur = new soft fur cards",
          "parts": parts_json, "blender": {"camera": {"fx": FX, "fy": FY, "cy": CY, "w": W0, "h": H0}, "fit_matrix_world_model_to_cam": V4["blender"]["fit_matrix_world_model_to_cam"],
          "note": "no hat_fit block: rib_smooth / lip_pull must stay OFF; no fur shells on any MG1 part"}, "mg1": INFO}
    json.dump(PJ, open(AS + "O3_PARTS.json", "w"), indent=1, default=float)
json.dump(INFO, open(OUT + "mg1_build_info.json", "w"), indent=1, default=float)
print("DONE mg1_build tris", INFO["tris_total"], "%.0fs" % (time.time() - t0))
