# blender:mu1-build STAGE 2 (2026-12-04): on top of mu1_stage1.blend (Meshy body + hat game meshes with baked maps):
# hat placed on HIS measurements (scale 1.057, -10 / +32 px), body FUR CARDS for a soft plush silhouette (normals = body normals,
# root dark -> tip light), POM rebuilt as dense soft RADIAL fibre cards around a dark-violet core, small furry TAIL puff + FOOT at his
# positions; Eevee renders at the LOCKED camera (2x, RGBA) + turnaround; FBX per part in the O3 conventions (g03 model space minus the
# v4 pivots, same fit matrix) + O3_PARTS.json into Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_stage2_parts.py mu1_stage2
import bpy, bmesh, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
R = "C:/Users/josia/thanksgiving/"
WK = R + "Captures/meshy_1204/ultra_fluffy/work/"; BL = R + "Tools/Blender/work/mascot_mu1/"; REN = R + "Captures/meshy_1204/ultra_fluffy/render/"
OUT = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/"; os.makedirs(REN, exist_ok=True)
PRM = json.load(open(WK + "mu1_params.json")) if os.path.exists(WK + "mu1_params.json") else {}
def P_(k, d): return PRM.get(k, d)
TG = json.load(open(WK + "mu1_targets.json")); S1 = json.load(open(WK + "S1_stage1.json")); REG = json.load(open(WK + "B_register.json"))
V4 = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_O3v4/O3_PARTS.json"))
cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]
FX, FY, CY = cam["fx"], cam["fy"], cam["cy"]; W0, H0 = 1536, 864
t0 = time.time(); INFO = {"params": PRM}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
def s2l(c): c = np.asarray(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def proj(Pc): Pc = np.atleast_2d(Pc); z = -Pc[:, 2]; return np.stack([W0 * (0.5 + FX * Pc[:, 0] / z), H0 * (CY - FY * Pc[:, 1] / z)], 1)
def px2len(px, depth): return px * depth / (W0 * FX)
def shift_px(Pc, dx, dy):   # move a camera-space point so its projection shifts by (dx, dy) px at the same depth
    z = -Pc[2]; return Pc + np.array([dx / W0 / FX * z, -dy / H0 / FY * z, 0.0])
def ray_px(px, py): d = np.array([(px / W0 - 0.5) / FX, (CY - py / H0) / FY, -1.0]); return d / np.linalg.norm(d)
bpy.ops.wm.open_mainfile(filepath=BL + "mu1_stage1.blend"); sc = bpy.context.scene
LB, LH, GR = bpy.data.objects["MU1_Body"], bpy.data.objects["MU1_Hat"], bpy.data.objects["MU1_BodyGroom"]
GR.hide_render = True; GR.hide_set(True)
up = np.array(S1["up_cam"]); cB = np.array(S1["body_centre_cam"]); rng = np.random.default_rng(5)
def mesh_np(o):
    m = o.data; V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); return V.reshape(-1, 3).astype(np.float64)
def set_np(o, V): o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); o.data.update()
# --- 1. hat on HIS measurements (look stage: raw hat centre 518,455 width 333 | his 508,487 width 352)
Vh = mesh_np(LH); ch = Vh.mean(0); k = P_("hat_scale", 352 / 333.0)
Vh = ch + (Vh - ch) * k; ch2 = shift_px(ch, *P_("hat_shift_px", [-10, 32])); Vh += ch2 - ch; set_np(LH, Vh)
INFO["hat"] = {"scale": k, "shift_px": P_("hat_shift_px", [-10, 32]), "centre_cam": ch2.tolist()}
# --- 1b (r1, critic fix 4): the screen-right ARM stub -> ~1.2x rounder mitten pointing right + slightly up. Arm verts = body verts that
# stick out of the round body (distance from the body centre > ~1.08 x median) on the screen-right side above the foot zone.
Vb = mesh_np(LB); pb = proj(Vb); dB = np.linalg.norm(Vb - cB, axis=1); med = np.median(dB); rr = dB / med
AX0, AY0, AY1 = P_("arm_sel_px", [700, 380, 640])
cand = (pb[:, 0] > AX0) & (pb[:, 1] > AY0) & (pb[:, 1] < AY1)
w = np.clip((rr - P_("arm_r_lo", 1.04)) / (P_("arm_r_hi", 1.22) - P_("arm_r_lo", 1.04)), 0, 1) * cand; w = w * w * (3 - 2 * w)
INFO["arm"] = {"sel_verts": int((w > 0.05).sum()), "median_r_m": float(med)}
if (w > 0.5).sum() > 20:
    base = Vb[(w > 0.05) & (w < 0.35)].mean(0) if ((w > 0.05) & (w < 0.35)).sum() > 5 else Vb[w > 0.5].mean(0)
    sc_ = 1 + (P_("arm_scale", 1.2) - 1) * w; V2 = base + (Vb - base) * sc_[:, None]
    dx, dy = P_("arm_shift_px", [6, -12]); depth_a = -base[2]
    V2 += w[:, None] * np.array([dx / W0 / FX * depth_a, -dy / H0 / FY * depth_a, 0.0]); set_np(LB, V2)
    q2 = proj(V2[w > 0.5]); INFO["arm"].update({"box_px_after": [int(q2[:, 0].min()), int(q2[:, 1].min()), int(q2[:, 0].max()), int(q2[:, 1].max())],
                                                 "box_px_before": [int(pb[w > 0.5, 0].min()), int(pb[w > 0.5, 1].min()), int(pb[w > 0.5, 0].max()), int(pb[w > 0.5, 1].max())]})
log("arm", INFO["arm"])
dg =bpy.context.evaluated_depsgraph_get(); bvh_hat = BVHTree.FromObject(LH, dg); bvh_body = BVHTree.FromObject(LB, dg)
# --- generic card / ball builder
class Part:
    def __init__(s): s.V, s.F, s.UV, s.C, s.N = [], [], [], [], []; s.n = 0
    def add(s, V, F, UV, C, N):
        s.V.append(V); s.F.append(F + s.n); s.UV.append(UV); s.C.append(C); s.N.append(N); s.n += len(V)
    def cards(s, P, D, B, L, w, croot, ctip, N, umax=0.875):
        n = len(P); bw = B * (w / 2)[:, None]; tip = P + D * L[:, None]
        V = np.concatenate([P - bw, P + bw, tip + bw * 0.85, tip - bw * 0.85]); i = np.arange(n)
        F = np.stack([i, i + n, i + 2 * n, i + 3 * n], 1); fl = rng.random(n) < 0.5; u0 = np.where(fl, umax, 0.0); u1 = umax - u0
        UV = np.concatenate([np.c_[u0, np.zeros(n)], np.c_[u1, np.zeros(n)], np.c_[u1, np.ones(n)], np.c_[u0, np.ones(n)]])
        C = np.concatenate([croot, croot, ctip, ctip]); NN = np.concatenate([N, N, N, N]); s.add(V, F, UV, C, NN)
    def ball(s, c, radii, col, axes=np.eye(3), sub=3):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        U = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
        V = c + (U * radii) @ axes; Nn = (U / np.asarray(radii)) @ axes; Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        s.add(V, F, np.tile([0.95, 0.5], (len(V), 1)), np.tile(col, (len(V), 1)), Nn)
    def build(s, name, mat):
        V = np.concatenate(s.V); F = [f for a in s.F for f in a.tolist()]; UV = np.concatenate(s.UV); C = np.concatenate(s.C); N = np.concatenate(s.N)
        m = bpy.data.meshes.new(name); m.from_pydata(V.tolist(), [], F); m.update()
        li = np.empty(len(m.loops), np.int64); m.loops.foreach_get("vertex_index", li)
        lay = m.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
        ca = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
        m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool))
        try: m.normals_split_custom_set_from_vertices([tuple(x) for x in N])
        except Exception as ex: log("custom normals failed", name, ex)
        m.materials.append(mat); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
def perp(D):
    a = np.where(np.abs(D[:, 0:1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]])); b = np.cross(D, a); b /= np.linalg.norm(b, axis=1)[:, None]
    c = np.cross(D, b); th = rng.uniform(0, math.pi, len(D))[:, None]; return b * np.cos(th) + c * np.sin(th)
def nrm(x): return x / np.linalg.norm(x, axis=1)[:, None]
# --- materials (Eevee preview; Unity recipe in MU1_UNITY_RECIPE.md)
def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im
def mat_card(name, tex, rough=0.75, sheen=0.4, clip=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(tex); vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0
    nt.links.new(t.outputs["Color"], mu.inputs[6]); nt.links.new(vc.outputs["Color"], mu.inputs[7]); nt.links.new(mu.outputs[2], bs.inputs["Base Color"])
    if clip is None: nt.links.new(t.outputs["Alpha"], bs.inputs["Alpha"])
    else:   # r1: hard alpha CLIP (opaque fibres, no translucent haze) = what the Unity AlphaClip card shader does
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = clip
        nt.links.new(t.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs["Alpha"])
    bs.inputs["Roughness"].default_value = rough
    try: bs.inputs["Specular IOR Level"].default_value = P_("card_specular", 0.5)   # r1: 0 = no white key-light glare on the fibres (the pom haze)
    except Exception: pass
    try: bs.inputs["Sheen Weight"].default_value = sheen; bs.inputs["Sheen Tint"].default_value = (1, 0.85, 0.95, 1)
    except Exception: pass
    for a, v in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try: setattr(m, a, v)
        except Exception: pass
    try: m.use_backface_culling = False
    except Exception: pass
    return m
def mat_tex(name, alb, nor, ao=None, rough=0.85, nstr=1.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(alb); col = t.outputs["Color"]
    if ao:
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = img(ao, True); mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"
        mu.inputs[0].default_value = 0.8; nt.links.new(col, mu.inputs[6]); nt.links.new(ta.outputs["Color"], mu.inputs[7]); col = mu.outputs[2]
    nt.links.new(col, bs.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img(nor, True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"]); bs.inputs["Roughness"].default_value = rough
    try: bs.inputs["Specular IOR Level"].default_value = P_("solid_specular", 0.5)   # r1: matte plush / yarn
    except Exception: pass
    try: bs.inputs["Sheen Weight"].default_value = sheen
    except Exception: pass
    return m
LB.data.materials.clear(); LB.data.materials.append(mat_tex("MU1_Body", OUT + "MU1_Body_albedo.png", OUT + "MU1_Body_normal.png", rough=0.9, nstr=P_("body_normal_strength", 0.4), sheen=0.0))
LH.data.materials.clear(); LH.data.materials.append(mat_tex("MU1_Hat", OUT + "MU1_Hat_albedo.png", OUT + "MU1_Hat_normal.png", OUT + "MU1_Hat_ao.png", rough=0.88, nstr=1.2, sheen=0.0))
MC_B = mat_card("MU1_FurCard_body", OUT + "MU1_FurCard_body.png", sheen=0.0); MC_P = mat_card("MU1_FurCard_pom", OUT + "MU1_FurCard_pom.png", sheen=0.0, clip=P_("pom_alpha_clip", None))
dark, light, mid = s2l(TG["his_pink_body_dark_p10_30"]), s2l(TG["his_pink_body_light_p75_95"]), s2l(TG["his_pink_body_median"])
# --- 2. body fur cards (silhouette): area-weighted roots on the exposed body (not under / inside the hat)
mb = LB.data; bv = mesh_np(LB); bf = np.array([p.vertices[:] for p in mb.polygons])
A0, B0, C0 = bv[bf[:, 0]], bv[bf[:, 1]], bv[bf[:, 2]]; fn = np.cross(B0 - A0, C0 - A0); fa = np.linalg.norm(fn, axis=1) / 2; fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
vn = np.zeros_like(bv)
for kk in range(3): np.add.at(vn, bf[:, kk], fn * fa[:, None])
vn = nrm(vn + 1e-12)
def sample(n):
    fi = rng.choice(len(bf), n, p=fa / fa.sum()); a, b = rng.random(n), rng.random(n); sw = a + b > 1; a[sw], b[sw] = 1 - a[sw], 1 - b[sw]
    p = A0[fi] + (B0[fi] - A0[fi]) * a[:, None] + (C0[fi] - A0[fi]) * b[:, None]
    nn = nrm(vn[bf[fi, 0]] * (1 - a - b)[:, None] + vn[bf[fi, 1]] * a[:, None] + vn[bf[fi, 2]] * b[:, None]); return p, nn
def exposed(p, n, dist=0.12):
    return np.array([bvh_hat.ray_cast(Vector(p[i] + n[i] * 0.002), Vector(n[i]), dist)[0] is None for i in range(len(p))])
def comb(p, n, swirl=0.25):
    g = -up + swirl * np.cross(up, nrm(p - cB)); t = g - (g * n).sum(1)[:, None] * n; tl = np.linalg.norm(t, axis=1)
    rnd = rng.normal(size=t.shape); rnd -= (rnd * n).sum(1)[:, None] * n; t = np.where(tl[:, None] > 0.25, t, rnd); return nrm(t)
# r1 (critic fix 3): RIM cards (surface seen side-on from the opening camera, |n . view| < rim_facing) = lifted, longer, thinner, light tips
# -> a fuzzy plush outline; INTERIOR cards = short, low-contrast (mid -> slightly lighter) so they no longer streak the body face.
NB = int(P_("body_cards", 3600)); NR = int(P_("rim_cards", 0)); p, n = sample(int((NB + NR) * 2.4)); ok = exposed(p, n); p, n = p[ok], n[ok]
fac = np.abs((n * nrm(-p)).sum(1)); isr = fac < P_("rim_facing", 0.42)
pr_, nr_ = p[isr][:NR], n[isr][:NR]; pi_, ni_ = p[~isr][:NB], n[~isr][:NB]
fur = Part()
def body_cards(p, n, lift, lens, widths, croot, ctip):
    nb = len(p); t = comb(p, n); d = nrm(n * lift + t * 0.8 + rng.normal(size=t.shape) * 0.22)
    bb = nrm(np.cross(n, d)); rot = rng.uniform(-1.0, 1.0, nb)[:, None]; cc = nrm(np.cross(d, bb)); B = nrm(bb * np.cos(rot) + cc * np.sin(rot))
    Lc = rng.uniform(*lens, nb); wc = rng.uniform(*widths, nb); g = rng.uniform(0.93, 1.07, nb)[:, None]
    fur.cards(p - n * 0.005, d, B, Lc, wc, np.clip(croot * g, 0, 1), np.clip(ctip * g, 0, 1), n)
body_cards(pi_, ni_, P_("card_lift", 0.55), P_("body_card_len", [0.024, 0.038]), (0.014, 0.022), mid * 0.97, mid * 1.06)
if NR: body_cards(pr_, nr_, P_("rim_card_lift", 0.7), P_("rim_card_len", [0.025, 0.035]), P_("rim_card_w", [0.008, 0.013]), mid * 0.98, light * 1.1)
FU = fur.build("MU1_BodyFur", MC_B); INFO["body_fur"] = {"cards_interior": len(pi_), "cards_rim": len(pr_), "len_m": P_("body_card_len", [0.024, 0.038]),
                                                         "rim_len_m": P_("rim_card_len", None), "rim_lift": P_("rim_card_lift", None)}; log("body cards", INFO["body_fur"])
# --- 3. pom: dense soft radial fibre cards around a dark-violet core at HIS position / size
pc_raw = np.array(S1["pom_raw"]["centre_cam"]); q = proj(pc_raw)[0]; tgt = P_("pom_centre_px", [483, 314])
pcen = shift_px(pc_raw, tgt[0] - q[0], tgt[1] - q[1]); depth = -pcen[2]; Rp = px2len(P_("pom_radius_px", 96), depth)
pom = Part(); pom.ball(pcen, [Rp * 0.52] * 3, s2l(P_("pom_core_srgb", [80, 28, 135])))
NCL, PER = P_("pom_clumps", 520), P_("pom_per_clump", 7)
gi = np.arange(NCL) + 0.5; phi = np.arccos(1 - 2 * gi / NCL); th = math.pi * (1 + 5 ** 0.5) * gi
CD = np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)] + rng.normal(size=(NCL, 3)) * 0.08; CD = nrm(CD)
D = nrm(np.repeat(CD, PER, 0) + rng.normal(size=(NCL * PER, 3)) * 0.13); npc = len(D)
root = pcen + D * Rp * 0.4; Lp = Rp * rng.uniform(0.5, 0.64, npc); wp = Rp * rng.uniform(0.22, 0.30, npc)
# r1 (critic fix 1): per-CLUMP brightness (distinct radial clumps, not a uniform haze) + per-card jitter
gcl = np.repeat(rng.uniform(*P_("pom_clump_gain", [0.85, 1.12]), NCL), PER); gp = (gcl * rng.uniform(0.94, 1.06, npc))[:, None]
pr, pt = s2l(P_("pom_root_srgb", [78, 26, 128])), s2l(P_("pom_tip_srgb", [184, 104, 232]))
# r1: cards pointing at the camera show their TIPS in the pom centre -> darken those tips toward the root colour (his pom: dark core, bright rim)
vcam = -pcen / np.linalg.norm(pcen); fcam = np.clip(D @ vcam, 0, 1) ** P_("pom_face_pow", 1.2) * P_("pom_face_dark", 0.0)
ptip = pt[None, :] * (1 - fcam[:, None]) + (pr * 1.3)[None, :] * fcam[:, None]
pom.cards(root, D, perp(D), Lp, wp, np.clip(pr * gp, 0, 1), np.clip(ptip * gp, 0, 1), D)
INFO["pom_r1"] = {"root": P_("pom_root_srgb", None), "tip": P_("pom_tip_srgb", None), "clip": P_("pom_alpha_clip", None), "face_dark": P_("pom_face_dark", 0.0)}
# run 4: inner short layer for density (his pom reads opaque with bright tips)
D2 = nrm(rng.normal(size=(npc // 2, 3))); pom.cards(pcen + D2 * Rp * 0.42, D2, perp(D2), Rp * rng.uniform(0.3, 0.42, len(D2)), Rp * rng.uniform(0.25, 0.32, len(D2)), np.tile(pr * 1.1, (len(D2), 1)), np.tile((pr + pt) * 0.55, (len(D2), 1)), D2)
PO = pom.build("MU1_Pom", MC_P); INFO["pom"] = {"centre_cam": pcen.tolist(), "centre_px": proj(pcen)[0].tolist(), "R_m": Rp, "cards": npc}; log("pom", INFO["pom"])
# --- 4. tail puff + foot at HIS positions (ray from the camera onto the Meshy body, ball sunk half into it)
def on_body(px, py):
    hit = bvh_body.ray_cast(Vector((0, 0, 0)), Vector(ray_px(px, py)), 10.0)
    return (np.array(hit[0][:]), np.array(hit[1][:])) if hit[0] is not None else (None, None)
def puff(name, px, py, rpx, sink, ncards, clen, cr, ct, axes_scale=(1, 1, 1)):
    hp, hn = on_body(px, py)
    if hp is None:   # run 4: no surface under his pixel (the foot hangs below the body edge) -> ray point nearest to the body
        best = None
        for z in np.arange(1.5, 2.8, 0.01):
            q_ = ray_px(px, py) * z / -ray_px(px, py)[2]; nr = bvh_body.find_nearest(Vector(q_))
            if nr[0] is not None and (best is None or nr[3] < best[0]): best = (nr[3], q_, q_ - np.array(nr[0][:]))
        if best is None: log("WARN no body", name); return None
        hp, hn = best[1], best[2] / (np.linalg.norm(best[2]) + 1e-9); sink = 1.0; log("fallback anchor", name, round(best[0], 3))
    elif hn @ hp > 0: hn = -hn
    Rr = px2len(rpx, -hp[2]); c = hp + hn * Rr * (1 - sink) * 0.75; prt = Part(); prt.ball(c, np.array(axes_scale) * Rr * 0.7, cr * 1.05)
    Dd = nrm(rng.normal(size=(ncards, 3))); Dd = nrm(Dd + hn * 0.35); rt = c + Dd * Rr * 0.5
    prt.cards(rt, Dd, perp(Dd), Rr * rng.uniform(*clen, ncards), Rr * rng.uniform(0.3, 0.42, ncards), np.tile(cr, (ncards, 1)), np.tile(ct, (ncards, 1)), np.tile(hn, (ncards, 1)) if P_("puff_surface_normals", False) else Dd)   # r1: shade like the body surface (no dark fringe)
    o = prt.build(name, MC_B); INFO[name] = {"centre_cam": c.tolist(), "centre_px": proj(c)[0].tolist(), "R_m": Rr, "cards": ncards}; return o
TA = puff("MU1_Tail", *P_("tail_px", [538, 675]), P_("tail_r_px", 25), 0.35, P_("tail_cards", 420), tuple(P_("tail_card_len", [0.4, 0.55])), mid * 0.95, light * 1.08)
# r1 (critic fix 4): the foot = a larger rounded LOBE half-embedded in the lower-right body (his foot is a soft bulge of the body), body pink + body fur
FO = puff("MU1_Foot", *P_("foot_px", [716, 690]), P_("foot_r_px", 26), P_("foot_sink", 0.45), P_("foot_cards", 120), tuple(P_("foot_card_len", [0.25, 0.38])),
          mid * 0.97 if P_("foot_lobe", False) else dark * 0.95, light * 1.02 if P_("foot_lobe", False) else mid * 1.05, tuple(P_("foot_axes", [1.0, 0.85, 1.0])))
log("tail / foot", INFO.get("MU1_Tail"), INFO.get("MU1_Foot"))
PARTS = [o for o in (LB, FU, LH, PO, TA, FO) if o is not None]
for o in (FU, PO, TA, FO):   # run 4: alpha cards cast no shadows (run 3 self-shadowing turned the pom + fur grey); same rule for Unity
    if o is not None:
        try: o.visible_shadow = False
        except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=BL + "mu1_build.blend", compress=True); log("saved build blend")
# --- 5. renders: locked camera 2x RGBA (border = mascot box) + turnaround
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 48
except Exception: pass
sc.camera = bpy.data.objects["LockedCam"]; sc.render.resolution_x, sc.render.resolution_y = W0, H0
sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
x0, y0, x1, y1 = 290, 170, 900, 810
sc.render.resolution_percentage = 200; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
sc.render.filepath = REN + "MU1_locked_2x.png"; bpy.ops.render.render(write_still=True); log("locked render")
for o in (FU, PO, TA, FO):                                   # core-only pass (no cards) to show what the cards add
    if o is not None: o.hide_render = True
LB.hide_render = False
sc.render.filepath = REN + "MU1_locked_2x_nocards.png"; bpy.ops.render.render(write_still=True)
for o in PARTS: o.hide_render = False
sc.render.use_border = False; sc.render.resolution_percentage = 100
T = Matrix(REG["matrix_world_model_to_cam"]); Rn = T.to_3x3().normalized(); upw = Vector(up); c_w = Vector(cB)
lc_dir = (Rn.inverted() @ (Vector((0, 0, 0)) - c_w)).normalized()
views = [("front", Vector((0, -1, 0.12))), ("side", Vector((1, 0, 0.12))), ("rear", Vector((0, 1, 0.18))), ("his_rear34", lc_dir)]
tc = bpy.data.cameras.new("TurnCam"); tc.lens = 70; tco = bpy.data.objects.new("TurnCam", tc); sc.collection.objects.link(tco); sc.camera = tco
sc.render.resolution_x = sc.render.resolution_y = 760; sc.render.film_transparent = False
def look_at(pos, target, upv):
    z = (pos - target).normalized(); x = upv.cross(z).normalized(); y = z.cross(x)
    return Matrix(((x[0], y[0], z[0], pos[0]), (x[1], y[1], z[1], pos[1]), (x[2], y[2], z[2], pos[2]), (0, 0, 0, 1)))
lights = [o for o in sc.objects if o.type == "LIGHT"]; saved = {o.name: o.matrix_world.copy() for o in lights}
wbg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"); wbg.inputs[0].default_value = (0.45, 0.45, 0.47, 1)
dist = 3.3
for nm, dm in views:
    dw = (Rn @ dm.normalized()).normalized(); pos = c_w + dw * dist; tco.matrix_world = look_at(pos, c_w + upw * 0.12, upw); side = upw.cross(dw).normalized()
    for i, o in enumerate(lights):   # rig follows the view: key over the camera shoulder, others around
        offs = [(dw + side * 0.9 + upw * 0.8), (dw - side * 1.0 + upw * 0.2), (-dw + upw * 0.9 + side * 0.3)][i % 3]
        o.matrix_world = look_at(c_w + offs.normalized() * 2.5, c_w, upw)
    sc.render.filepath = REN + "MU1_TURN_" + nm + ".png"; bpy.ops.render.render(write_still=True); log("turn", nm)
for o in lights: o.matrix_world = saved[o.name]
sc.camera = bpy.data.objects["LockedCam"]
# --- 6. export in the O3 conventions (g03 model space minus pivot; same fit matrix as Mascot_O3v4)
MX = np.array(V4["blender"]["fit_matrix_world_model_to_cam"]); MXi = np.linalg.inv(MX); INFO["fit_det"] = float(np.linalg.det(MX[:3, :3]))
piv4 = {p["name"]: p["pivot_model"] for p in V4["parts"]}
MAP = [("O3_Body", LB, "O3_Body", "body", "MU1_Body: albedo MU1_Body_albedo.png (groom-baked) + normal MU1_Body_normal.png; opaque"),
       ("O3_BodyFur", FU, "O3_Body", "body", "MU1_FurCard_body.png alpha-clip / dithered fur cards x vertex colour Col (root dark -> tip light); normals = body normals"),
       ("O3_Hat", LH, "O3_Hat", "hat (or head)", "MU1_Hat_albedo.png + MU1_Hat_normal.png + MU1_Hat_ao.png (occlusion); opaque knit"),
       ("O3_Pom", PO, "O3_Pom", "hat (or hat_tip / pompom)", "MU1_FurCard_pom.png alpha-clip / dithered radial fibre cards x vertex colour Col; core ball uses the solid strip u .9-1"),
       ("O3_Tail", TA, "O3_Tail", "tail", "MU1_FurCard_body.png cards x Col + solid core"), ("O3_Foot", FO, "O3_Foot", "foot (screen-right)", "MU1_FurCard_body.png cards x Col + solid core")]
parts_json = []
for pn, o, pv, bone, matn in MAP:
    if o is None: continue
    Vc = mesh_np(o); box = proj(Vc); box = [int(box[:, 0].min()), int(box[:, 1].min()), int(box[:, 0].max()), int(box[:, 1].max())]
    piv = np.array(piv4[pv]); M = Matrix.Translation(Vector(-piv)) @ Matrix(MXi.tolist())
    ex = o.copy(); ex.data = o.data.copy(); ex.name = pn; sc.collection.objects.link(ex); ex.data.transform(M); ex.matrix_world = Matrix.Identity(4)
    for x in sc.objects: x.select_set(False)
    ex.select_set(True); bpy.context.view_layer.objects.active = ex
    kw = dict(filepath=OUT + pn + ".fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
              bake_space_transform=True, mesh_smooth_type="FACE", path_mode="STRIP", use_mesh_modifiers=True)
    try: bpy.ops.export_scene.fbx(colors_type="SRGB", **kw)
    except TypeError: bpy.ops.export_scene.fbx(**kw)
    tris = sum(len(pp.vertices) - 2 for pp in o.data.polygons)
    parts_json.append({"name": pn, "file": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU1/" + pn + ".fbx", "tris": tris, "verts": len(o.data.vertices),
                       "bone": bone, "pivot_model": [float(x) for x in piv], "box_px_locked_projected": box, "box_px_visible": box, "material": matn})
    bpy.data.objects.remove(ex, do_unlink=True); log("EXPORTED", pn, tris, box)
PJ = {"label": "MU1 (blender:mu1-build 2026-12-04): the owner's Meshy 'Ultra Fluffy Plush Mascot' -> Blender game parts (Meshy body + Meshy hat re-shaded, rebuilt fur cards / pom / tail / foot)",
      "created_by": "Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_stage1_split_bake.py + mu1_stage2_parts.py",
      "units": V4["units"], "source": "Captures/meshy_1204/ultra_fluffy/src/Meshy_AI_Ultra_Fluffy_Plush_Mascot_20261204_image-to-3d-texture.glb (unchanged)",
      "work_files": ["Tools/Blender/work/mascot_mu1/mu1_stage1.blend", "Tools/Blender/work/mascot_mu1/mu1_build.blend"],
      "replaces": "Mascot_O3v4 O3_Body / O3_Hat / O3_Pom / O3_Tail / O3_Foot; O3_Arm is NOT exported (both arms are part of the Meshy body mesh) -> no O3_Arm entry; NEW O3_BodyFur (body bone)",
      "parts": parts_json,
      "blender": {"camera": {"fx": FX, "fy": FY, "cy": CY, "w": W0, "h": H0}, "fit_matrix_world_model_to_cam": V4["blender"]["fit_matrix_world_model_to_cam"],
                  "note": "no hat_fit block on purpose: the v4 lip_pull / rib_smooth hat options are fitted to the v4 hat and must stay OFF for MU1"},
      "mu1": INFO}
json.dump(PJ, open(OUT + "O3_PARTS.json", "w"), indent=1, default=float)
bpy.ops.wm.save_as_mainfile(filepath=BL + "mu1_build.blend", compress=True)
print("DONE stage2", json.dumps({k: INFO[k] for k in ("hat", "pom")}, default=float)[:400], time.time() - t0)
