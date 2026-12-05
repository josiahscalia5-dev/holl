# MU2 build (blender:mu2-build 2026-12-04) - next step toward a CLONE of HIS approved mascot, starting from MU1 (mu1_build.blend):
#  1 HAT: new clean knitted beanie = the MU1 hat shape re-sampled on a (theta, profile) grid (Meshy ribs + crack slits smoothed away),
#    outline warped onto HIS hat outline, band edges (cuff bottom / stripe bottom / stripe top) fitted per column onto HIS curves,
#    REAL rib geometry at HIS rib spacing (4 verts per rib, deep V groove), rounded cuff roll tucked against the body, clean UV
#    (u around the head, v along the profile) + baked V-stitch albedo / normal / AO aligned to the ribs.
#  2 BODY: MU1 body warped onto HIS body outline, arm moved to HIS arm; interior streak cards removed; only a short fine rim fringe
#    (light tips, no dark roots); albedo = MU1 albedo x smooth HIS / it435 colour ratio (lighter lower-left); fine low-contrast normal.
#  3 POM: dense ball of radial pointed tuft clumps (solid tapered cones, dark root -> light tip) + a few stray fibre cards, HIS circle.
#  4 FOOT / 5 TAIL: body-attached plush ellipsoids at HIS spots with a short soft fringe.
# Renders (locked camera 2x RGBA, turnaround), Workbench part masks, FBX parts + O3_PARTS.json (O3 conventions) into Mascot_MU2/.
# Textures leave Blender as .npy (Tools/Blender/work/mascot_mu2/tex_*.npy); mu2_post.py writes the PNGs (exact sRGB encoding).
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mu2/mu2_build.py mu2_build
import bpy, bmesh, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
R = "C:/Users/josia/thanksgiving/"
BL1 = R + "Tools/Blender/work/mascot_mu1/"; BL = R + "Tools/Blender/work/mascot_mu2/"; WK1 = R + "Captures/meshy_1204/ultra_fluffy/work/"
OD = R + "Captures/meshy_1204/mu2/blender/"; REN = OD + "render/"; AS = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU2/"
for d in (BL, REN, AS): os.makedirs(d, exist_ok=True)
DEF = {
 "arm_shift_px": [-12, 27], "arm_sel_px": [700, 380, 640], "arm_r_lo": 1.04, "arm_r_hi": 1.22,
 "hat_NT": 360, "hat_NP": 150, "hat_phi": [-80.0, 89.6], "hat_hc": 0.30, "hat_smooth_deg": 4.5, "hat_rim_smooth_deg": 8.0,
 "warp_iters": 3, "warp_sigma_px": 22.0, "warp_eps": 0.3, "warp_dmax": 50.0, "warp_ymax_body": 712,
 "rib_px": 16.5, "rib_amp": {"roll": 0.004, "cuff": 0.011, "stripe": 0.010, "crown": 0.009}, "rib_pow": 0.45,
 "rows_mesh": {"cuff": 12, "stripe": 5, "crown": 22}, "rows_stitch": {"cuff": 10, "stripe": 5, "crown": 15},
 "roll_r": 0.018, "v_bands": [0.03, 0.40, 0.56], "band_min_m": [0.05, 0.02], "cuff_puff_m": 0.0,
 "hat_srgb": {"crown": [119, 40, 169], "cuff": [114, 38, 163], "stripe": [205, 150, 210]},
 "hat_tex": 2048, "stitch_leg": [0.45, 0.5, 0.9, 1.0, 0.67, 0.30], "hat_nrm_strength": 0.8, "hat_alb_floor": 0.58,
 "ratio_strength": 0.7, "albedo_cap": 0.92, "body_nrm_keep": 0.45, "body_nrm_blur": 4.0, "body_grain_amp": 0.35, "body_grain_sigma": 2.5,
 "body_clump_amp": 0.6, "body_clump_sigma": 9.0, "albedo_grain": 0.02,
 "rim_cards": 4500, "rim_facing": 0.42, "rim_lift": 0.55, "rim_len": [0.010, 0.017], "rim_w": [0.004, 0.007], "rim_tip_gain": 1.12,
 "card_normal_cam": 0.6, "card_alpha_clip": 0.35,
 "pom_px": [437, 298, 90], "pom_depth": None, "pom_tufts": 260, "pom_r0": 0.45, "pom_core": 0.6, "pom_w0": 0.085, "pom_flat": 0.6,
 "pom_len_jit": [0.97, 1.03], "pom_bend": 0.06, "pom_nside": 6, "pom_nring": 5,
 "pom_srgb": {"root": [40, 10, 80], "mid": [122, 52, 184], "tip": [206, 150, 244]}, "pom_mid_at": 0.55, "pom_face_dark": 0.5,
 "pom_gain": [0.85, 1.15], "pom_stray": 2,
 "tail_px": [541, 674, 31], "tail_srgb": [246, 135, 185], "tail_sink": 0.45, "tail_cards": 300, "tail_core": 0.82,
 "foot_px": [728, 688, 27, 33], "foot_srgb": [223, 108, 163], "foot_sink": 0.35, "foot_cards": 260, "foot_core": 0.86,
 "eevee_samples": 24, "render_turn": False,
 # r1 (blender:mu2-revise 2026-12-05, critic CRITIC_MU2.md fixes 1-5)
 "body_c3_size_m": [0.011, 0.0045], "body_c3_stretch": [2.2, 1.6], "body_c3_fine": 0.5, "body_c3_alb": 0.06, "body_c3_nrm": 1.4,
 "cuff_band": {"x0": 400, "x1": 445, "s": 0.55, "decay_px": 6.0, "d_lo": -22, "d_hi": 30, "blend_px": 10, "ref": [30, 60], "tint": [1.0, 0.84, 1.06], "ztol": 0.012},
 "rib_shape_pow": 0.35, "groove_u_tex": 0.8, "groove_dark_band": {"cuff": 0.60, "stripe": 0.74, "crown": 0.60}, "hat_crown_csmooth": 2.5,
 "rim_uv": [0.0, 0.29], "rim_taper": 0.8, "puff_uv": [0.0, 0.29], "puff_taper": 0.8,
 "pom_tuft_cards": 1500, "pom_tuft_r0": [0.74, 0.88], "pom_tuft_len": [0.30, 0.46], "pom_tuft_w": [0.16, 0.26], "pom_tuft_lift_deg": 7,
 "pom_rmax": 0.99, "pom_rim_rmax": 1.03, "pom_tuft_uv": [0.30, 0.49], "arm_push": 0.035, "arm_push_pow": 0.7,
 "pom_tuft_prof": [0.3, 1.0, 0.8, 0.4], "pom_tuft_round": 0.5, "pom_rim_uv": [0.30, 0.49], "tuftB_w": 0.034, "tuftB_pow": 0.6, "tuftB_lo": 0.9, "tuftB_edge": 0.5, "strandA_w": 0.011, "pom_halo_gain": [0.8, 1.25]
}
PF = OD + "mu2_params.json"; P = dict(DEF)
if os.path.exists(PF): P.update(json.load(open(PF)))
json.dump(P, open(PF, "w"), indent=1)
t0 = time.time(); INFO = {"params_file": PF}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
cam = json.load(open(R + "Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))["neon_stars"]["cam"]
FX, FY, CY = cam["fx"], cam["fy"], cam["cy"]; W0, H0 = 1536, 864
S1 = json.load(open(WK1 + "S1_stage1.json")); REG = json.load(open(WK1 + "B_register.json"))
V4 = json.load(open(R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_O3v4/O3_PARTS.json"))
TG = np.load(BL + "targets.npz"); HL = TG["lab"]; IDXB = TG["idx_body"]; IDXH = TG["idx_hat"]; PCX, PCY, PCR = [float(x) for x in TG["pom"]]
rng = np.random.default_rng(11)
def s2l(c): c = np.asarray(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def proj(Pc):
    Pc = np.atleast_2d(Pc); z = -Pc[:, 2]; return np.stack([W0 * (0.5 + FX * Pc[:, 0] / z), H0 * (CY - FY * Pc[:, 1] / z)], 1)
def shift(Pc, d):
    Pc = np.atleast_2d(Pc).astype(float); d = np.atleast_2d(d); z = -Pc[:, 2]; o = Pc.copy()
    o[:, 0] += d[:, 0] / W0 / FX * z; o[:, 1] -= d[:, 1] / H0 / FY * z; return o
def px2len(px, depth): return px * depth / (W0 * FX)
def ray_px(px, py): d = np.array([(px / W0 - 0.5) / FX, (CY - py / H0) / FY, -1.0]); return d / np.linalg.norm(d)
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def mesh_np(o):
    m = o.data; V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); return V.reshape(-1, 3).astype(np.float64)
def set_np(o, V): o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); o.data.update()
def gblur(a, s):
    if s <= 0: return a
    h, w = a.shape; fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.rfftfreq(w)[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * math.pi ** 2 * s * s * (fx ** 2 + fy ** 2)), s=a.shape).astype(np.float32)
def circ_smooth(a, sig, axis=0):   # circular gaussian along axis (numpy FFT), a may have NaN -> normalized
    m = np.isfinite(a).astype(float); x = np.where(m > 0, a, 0.0); n = a.shape[axis]
    f = np.fft.fftfreq(n); g = np.exp(-2 * math.pi ** 2 * sig * sig * f ** 2); sh = [1] * a.ndim; sh[axis] = n; g = g.reshape(sh)
    num = np.real(np.fft.ifft(np.fft.fft(x, axis=axis) * g, axis=axis)); den = np.real(np.fft.ifft(np.fft.fft(m, axis=axis) * g, axis=axis))
    return np.where(den > 1e-3, num / np.maximum(den, 1e-3), np.nan)
# ------------------------------------------------------------------ 0. open MU1 build, drop the parts MU2 rebuilds
bpy.ops.wm.open_mainfile(filepath=BL1 + "mu1_build.blend"); sc = bpy.context.scene
for nm in ("MU1_BodyFur", "MU1_Pom", "MU1_Tail", "MU1_Foot", "MU1_BodyGroom", "TurnCam"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)
try: bpy.data.orphans_purge(do_recursive=True)
except Exception as ex: log("purge", ex)
LB, LH, CAMO = bpy.data.objects["MU1_Body"], bpy.data.objects["MU1_Hat"], bpy.data.objects["LockedCam"]
LB.name = "MU2_Body"; sc.camera = CAMO
log("open", [o.name for o in sc.objects], "body mw identity", LB.matrix_world == Matrix.Identity(4))
cB = np.array(S1["body_centre_cam"]); UP = np.array(S1["up_cam"])
# ------------------------------------------------------------------ 1. body albedo / normal (positions baked BEFORE any deformation = the it435 state)
TS = 2048
def bake_positions(obj, size):
    img = bpy.data.images.new("MU2_pos", size, size, alpha=True, float_buffer=True)
    mat = bpy.data.materials.new("MU2_bakepos"); mat.use_nodes = True; nt = mat.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); geo = nt.nodes.new("ShaderNodeNewGeometry")
    va = nt.nodes.new("ShaderNodeVectorMath"); va.operation = "ADD"; va.inputs[1].default_value = (2.0, 2.0, 4.0)
    vs = nt.nodes.new("ShaderNodeVectorMath"); vs.operation = "SCALE"; vs.inputs[3].default_value = 0.2
    nt.links.new(geo.outputs["Position"], va.inputs[0]); nt.links.new(va.outputs[0], vs.inputs[0]); nt.links.new(vs.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"]); tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn; tn.select = True
    old = [s.material for s in obj.material_slots]; obj.data.materials.clear(); obj.data.materials.append(mat)
    sc.render.engine = "CYCLES"; sc.cycles.samples = 1
    try: sc.cycles.device = "CPU"
    except Exception: pass
    obj.hide_viewport = False; obj.hide_render = False; obj.hide_select = False; obj.hide_set(False)
    for x in sc.objects: x.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active = obj; bpy.context.view_layer.update()
    try: sc.render.bake.target = "IMAGE_TEXTURES"
    except Exception: pass
    log("bake sel", [x.name for x in bpy.context.selected_objects], obj.visible_get())
    sc.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="EMIT", margin=6, use_clear=True, use_selected_to_active=False)
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(size, size, 4)
    obj.data.materials.clear()
    for m_ in old: obj.data.materials.append(m_)
    bpy.data.images.remove(img); bpy.data.materials.remove(mat); return a
pos = bake_positions(LB, TS); valid = pos[..., :3].sum(-1) > 0.05; Pt = pos[..., :3] / 0.2 - np.array([2.0, 2.0, 4.0], np.float32); del pos
alb = np.load(BL + "mu1_body_albedo_lin.npy").astype(np.float32); ratio = TG["ratio"].astype(np.float32)
q = proj(Pt[valid]); xi = np.clip(q[:, 0].astype(int), 0, W0 - 1); yi = np.clip(q[:, 1].astype(int), 0, H0 - 1)
rat = ratio[yi, xi] ** P["ratio_strength"]; new = alb.copy(); new[valid] = alb[valid] * rat; del q, xi, yi, rat
# r1 (critic fix 5): directional fur CLUMPS = 3D value noise at the texel positions, elongated along the body up axis (fur flows down);
# view-independent (also right from the gameplay camera), low-contrast albedo + a tangent-space normal from its UV gradient
def vnoise3(Q):
    I = np.floor(Q).astype(np.int64); F = (Q - I).astype(np.float32); S_ = F * F * (3 - 2 * F); out = np.zeros(len(Q), np.float32)
    for dx_ in (0, 1):
        for dy_ in (0, 1):
            for dz_ in (0, 1):
                hh_ = ((I[:, 0] + dx_) * 73856093) ^ ((I[:, 1] + dy_) * 19349663) ^ ((I[:, 2] + dz_) * 83492791)
                hh_ = ((hh_ ^ (hh_ >> 13)) * 1274126177) & 0xFFFFFF
                wgt_ = (S_[:, 0] if dx_ else 1 - S_[:, 0]) * (S_[:, 1] if dy_ else 1 - S_[:, 1]) * (S_[:, 2] if dz_ else 1 - S_[:, 2])
                out += (hh_.astype(np.float32) / 8388607.5 - 1.0) * wgt_
    return out
UPn0 = UP / np.linalg.norm(UP); es1 = nrm(np.cross(UPn0, [0.0, 0.0, 1.0])[None])[0]; es2 = np.cross(es1, UPn0)
FRM = np.stack([es1, UPn0, es2], 1).astype(np.float32); Pv = Pt[valid]; hv = np.zeros(len(Pv), np.float32)
for sz, st, wt_ in ((P["body_c3_size_m"][0], P["body_c3_stretch"][0], 1.0), (P["body_c3_size_m"][1], P["body_c3_stretch"][1], P["body_c3_fine"])):
    for i0 in range(0, len(Pv), 400000):
        hv[i0:i0 + 400000] += wt_ * vnoise3((Pv[i0:i0 + 400000] @ FRM) / np.array([sz, sz * st, sz], np.float32))
hv /= hv.std() + 1e-6; del Pv, Pt
new[valid] *= (1 + P["body_c3_alb"] * np.clip(hv, -2.5, 2.5))[:, None]
Hm = np.zeros((TS, TS), np.float32); Hm[valid] = hv; vf_ = valid.astype(np.float32)
Hm = np.where(valid, Hm, gblur(Hm, 3.0) / np.maximum(gblur(vf_, 3.0), 1e-3)); del vf_, hv
g = gblur(rng.standard_normal((TS, TS)).astype(np.float32), 2.0); g /= g.std() + 1e-6; new *= (1 + P["albedo_grain"] * g)[..., None]
new = np.clip(new, 0, None)   # cap + lift are applied after the cuff-band repaint (section 5b)
INFO["body_albedo"] = {"valid_texels": int(valid.sum()), "mean_lin_before": alb[valid].mean(0).round(4).tolist(), "mean_lin_after": new[valid].mean(0).round(4).tolist()}
ALB = new; del alb, g
n1 = np.load(BL + "mu1_body_normal.npy").astype(np.float32) * 2 - 1
nb = np.stack([gblur(n1[..., c], P["body_nrm_blur"]) for c in range(3)], -1); del n1
nk = np.array([0, 0, 1.0], np.float32) + (nb - np.array([0, 0, 1.0], np.float32)) * P["body_nrm_keep"]; del nb
for amp, sg in ((P["body_grain_amp"], P["body_grain_sigma"]), (P["body_clump_amp"], P["body_clump_sigma"])):
    if amp <= 0: continue
    h = gblur(rng.standard_normal((TS, TS)).astype(np.float32), sg); h /= h.std() + 1e-6; gy, gx = np.gradient(h)
    nk[..., 0] -= gx * amp; nk[..., 1] -= gy * amp
gy, gx = np.gradient(Hm); nk[..., 0] -= gx * P["body_c3_nrm"]; nk[..., 1] -= gy * P["body_c3_nrm"]   # Hm kept for the cuff-band repaint
nk /= np.linalg.norm(nk, axis=-1, keepdims=True); np.save(BL + "tex_body_normal.npy", ((nk + 1) / 2).astype(np.float16)); del nk, gx, gy
log("body textures", INFO["body_albedo"])
# ------------------------------------------------------------------ 2. arm -> HIS arm (screen shift at constant depth, smooth weight)
Vb = mesh_np(LB); pb = proj(Vb); dB = np.linalg.norm(Vb - cB, axis=1); rr = dB / np.median(dB)
AX0, AY0, AY1 = P["arm_sel_px"]; cand = (pb[:, 0] > AX0) & (pb[:, 1] > AY0) & (pb[:, 1] < AY1)
w = np.clip((rr - P["arm_r_lo"]) / (P["arm_r_hi"] - P["arm_r_lo"]), 0, 1) * cand; w = w * w * (3 - 2 * w)
Vb = shift(Vb, np.outer(w, P["arm_shift_px"])); set_np(LB, Vb)
INFO["arm"] = {"verts_w>.5": int((w > 0.5).sum()), "centroid_px_before": pb[w > 0.5].mean(0).round(1).tolist(), "centroid_px_after": proj(Vb[w > 0.5]).mean(0).round(1).tolist()}
log("arm", INFO["arm"])
if P["body_smooth_iter"]:
    ed = np.empty(len(LB.data.edges) * 2, np.int64); LB.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); V0s = mesh_np(LB)
    from mathutils.kdtree import KDTree   # weld seam duplicates AND near-coincident verts (< weld_m) so smoothing never opens cracks
    kd = KDTree(len(V0s))
    for i_, v_ in enumerate(V0s): kd.insert(Vector(v_), i_)
    kd.balance(); par = np.arange(len(V0s))
    def _f(i_):
        while par[i_] != i_: par[i_] = par[par[i_]]; i_ = par[i_]
        return i_
    for i_ in range(len(V0s)):
        for _co, j_, _d in kd.find_range(Vector(V0s[i_]), P["weld_m"]):
            a_, b_ = _f(i_), _f(j_)
            if a_ != b_: par[b_] = a_
    roots = np.array([_f(i_) for i_ in range(len(V0s))]); _, first, gi_ = np.unique(roots, return_index=True, return_inverse=True); gi_ = gi_.ravel()
    Vs = V0s[first].copy(); ed = gi_[ed]; ed = ed[ed[:, 0] != ed[:, 1]]; ed = np.unique(np.sort(ed, 1), axis=0)
    wg = np.ones(len(Vs)); np.minimum.at(wg, gi_, 1 - 0.85 * w); wsm = wg[:, None]
    deg = np.zeros(len(Vs)); np.add.at(deg, ed[:, 0], 1); np.add.at(deg, ed[:, 1], 1)
    for _ in range(P["body_smooth_iter"]):
        for fct in (0.5, -0.53):
            acc = np.zeros_like(Vs); np.add.at(acc, ed[:, 0], Vs[ed[:, 1]]); np.add.at(acc, ed[:, 1], Vs[ed[:, 0]])
            Vs = Vs + fct * wsm * (acc / np.maximum(deg, 1)[:, None] - Vs)
    Vs = Vs[gi_]; INFO["body_smooth"] = {"iters": P["body_smooth_iter"], "welded_groups": int(len(first)), "verts": int(len(V0s)), "mean_move_m": float(np.linalg.norm(Vs - V0s, axis=1).mean())}
    set_np(LB, Vs); log("body smooth", INFO["body_smooth"])
# ------------------------------------------------------------------ 3. hat: smooth (theta, phi) surface from the MU1 hat
dg = bpy.context.evaluated_depsgraph_get(); bvh_hat = BVHTree.FromObject(LH, dg); Vh = mesh_np(LH)
UPn = UP / np.linalg.norm(UP); hh = (Vh - Vh.mean(0)) @ UPn; lo_ = Vh[hh < np.percentile(hh, 8)]; hi_ = Vh[hh > np.percentile(hh, 97)]
ax = nrm((hi_.mean(0) - lo_.mean(0))[None])[0]; rim = []
if ax @ UPn < math.cos(math.radians(30)): log("hat axis tilt > 30 deg, using body up", float(ax @ UPn)); ax = UPn
cm_ = Vh.mean(0); c0 = cm_ + ax * float((lo_.mean(0) - cm_) @ ax)
hmax = float(((Vh - c0) @ ax).max()); O = c0 + ax * hmax * P["hat_hc"]
e1 = nrm(O / np.linalg.norm(O) - (O / np.linalg.norm(O) @ ax) * ax); e2 = np.cross(ax, e1)   # theta 0 = away from the camera (seam hidden)
NT, NP = P["hat_NT"], P["hat_NP"]; TH = 2 * math.pi * np.arange(NT) / NT; PH = np.radians(np.linspace(P["hat_phi"][0], P["hat_phi"][1], NP))
RH = np.cos(TH)[:, None] * e1 + np.sin(TH)[:, None] * e2
DIRS = np.cos(PH)[None, :, None] * RH[:, None, :] + np.sin(PH)[None, :, None] * ax
rho = np.full((NT, NP), np.nan); Ov = Vector(O)
for j in range(NT):
    for k in range(NP):
        hit = bvh_hat.ray_cast(Ov, Vector(DIRS[j, k]), 3.0)
        if hit[0] is not None: rho[j, k] = hit[3]
fin = np.isfinite(rho); kmin = np.array([np.nonzero(fin[j])[0].min() if fin[j].any() else NP for j in range(NT)])
for j in range(NT):   # fill holes inside each column's range
    ks = np.nonzero(fin[j])[0]
    if len(ks) > 1: kk = np.arange(ks[0], ks[-1] + 1); rho[j, kk] = np.interp(kk, ks, rho[j, ks])
rim_phi = circ_smooth(PH[np.clip(kmin, 0, NP - 1)].astype(float), P["hat_rim_smooth_deg"] / 360.0 * NT)
rho_s = circ_smooth(rho, P["hat_smooth_deg"] / 360.0 * NT, 0)
for _ in range(2):
    pad = np.pad(rho_s, ((0, 0), (1, 1)), mode="edge"); m_ = np.isfinite(pad); x_ = np.where(m_, pad, 0)
    num = x_[:, :-2] + 2 * x_[:, 1:-1] + x_[:, 2:]; den = m_[:, :-2] + 2 * m_[:, 1:-1] + m_[:, 2:]
    rho_s = np.where(np.isfinite(rho_s), num / np.maximum(den, 1), np.nan)
VAL = np.isfinite(rho_s) & (PH[None, :] >= rim_phi[:, None] - 1e-6)
for j in range(NT):   # extend down to the smoothed rim where the raw rim was higher (nearest valid)
    ks = np.nonzero(np.isfinite(rho_s[j]))[0]
    if not len(ks): continue
    lo = np.nonzero(PH >= rim_phi[j] - 1e-6)[0]; lo = lo[0] if len(lo) else ks[0]
    if lo < ks[0]: rho_s[j, lo:ks[0]] = rho_s[j, ks[0]]
    VAL[j] = (np.arange(NP) >= lo) & (np.arange(NP) <= ks[-1]) & np.isfinite(rho_s[j])
S = O + rho_s[..., None] * DIRS; S[~VAL] = np.nan
INFO["hat_frame"] = {"c0": c0.tolist(), "axis": ax.tolist(), "hmax": hmax, "O": O.tolist(), "rim_loop_verts": len(rim), "valid_frac": float(VAL.mean())}
log("hat surface", INFO["hat_frame"])
def grid_object(name, G, M):   # temporary quad grid from (NT, NP) points with validity
    idx = -np.ones(M.shape, int); idx[M] = np.arange(M.sum()); F = []
    for j in range(G.shape[0]):
        j2 = (j + 1) % G.shape[0]
        for k in range(G.shape[1] - 1):
            a_, b_, c_, d_ = idx[j, k], idx[j2, k], idx[j2, k + 1], idx[j, k + 1]
            if min(a_, b_, c_, d_) >= 0: F.append((a_, b_, c_, d_))
    me = bpy.data.meshes.new(name); me.from_pydata(G[M].tolist(), [], F); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
HS = grid_object("MU2_HatSmooth", S, VAL)
# ------------------------------------------------------------------ 4. Workbench part masks + 2D outline warp onto HIS outline
def mask_render(items, path, ctype="OBJECT"):
    sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "FLAT"; sh.color_type = ctype
    for a_, v_ in (("show_cavity", False), ("show_shadows", False), ("show_object_outline", False), ("show_specular_highlight", False), ("show_xray", False)):
        try: setattr(sh, a_, v_)
        except Exception: pass
    sc.display.render_aa = "OFF"; sc.world.color = (0, 0, 0); sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W0, H0, 100; sc.render.use_border = False
    keep = {o.name: o.hide_render for o in sc.objects}
    for o in sc.objects:
        if o.type == "MESH": o.hide_render = True
    for o, col in items:
        o.hide_render = False
        if col is not None: o.color = (col[0], col[1], col[2], 1)
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in sc.objects: o.hide_render = keep[o.name]
    im = bpy.data.images.load(path); a = np.empty(W0 * H0 * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(H0, W0, 4)[::-1]; lab = np.zeros((H0, W0), np.uint8)
    lab[a[..., 0] > 0.5] = 1; lab[a[..., 1] > 0.5] = 2; lab[a[..., 2] > 0.5] = 3; return lab
def adj_to(lab, which, okset):
    m = lab == which; ok = np.isin(lab, okset); nb = np.zeros_like(m)
    nb[1:] |= ok[:-1]; nb[:-1] |= ok[1:]; nb[:, 1:] |= ok[:, :-1]; nb[:, :-1] |= ok[:, 1:]; return m & nb
def samples(lab, which, idx, ymax=10 ** 5, excl=None, step=3):
    ys, xs = np.nonzero(adj_to(lab, which, [0])); k = ys < ymax
    if excl is not None: k &= excl(xs, ys)
    xs, ys = xs[k][::step], ys[k][::step]; ty, tx = idx[0][ys, xs], idx[1][ys, xs]
    d = np.stack([tx - xs, ty - ys], 1).astype(float); ok = np.hypot(d[:, 0], d[:, 1]) < P["warp_dmax"]
    return np.stack([xs, ys], 1)[ok].astype(float), d[ok]
def warp_field(pp, B, D):
    out = np.zeros((len(pp), 2)); s2 = 2 * P["warp_sigma_px"] ** 2
    if not len(B): return out
    for i0 in range(0, len(pp), 3000):
        p = pp[i0:i0 + 3000]; wgt = np.exp(-((p[:, None, :] - B[None]) ** 2).sum(-1) / s2); out[i0:i0 + 3000] = (wgt @ D) / (wgt.sum(1)[:, None] + P["warp_eps"])
    return out
HISB, HISH = np.isin(HL, [5, 6, 7, 8, 9]), np.isin(HL, [2, 3, 4]); yy, xx = np.mgrid[0:H0, 0:W0]; NOPOM = np.hypot(xx - PCX, yy - PCY) > PCR + 8
def ious(lab):
    mb, mh = lab == 1, lab == 2
    return {"body": round(float((mb & HISB).sum() / max(1, (mb | HISB).sum())), 4), "hat_outside_pom": round(float((mh & HISH & NOPOM).sum() / max(1, ((mh | HISH) & NOPOM).sum())), 4)}
INFO["warp"] = []
for it in range(P["warp_iters"] + 1):
    lab = mask_render([(LB, (1, 0, 0)), (HS, (0, 1, 0))], BL + "mask_w%d.png" % it); iu = ious(lab)
    Bb, Db = samples(lab, 1, IDXB, ymax=P["warp_ymax_body"]); Bh, Dh = samples(lab, 2, IDXH, excl=lambda xs, ys: np.hypot(xs - PCX, ys - PCY) > PCR + 8)
    rec = {"it": it, "iou": iu, "body_n": len(Bb), "body_mean_px": round(float(np.hypot(*Db.T).mean()) if len(Db) else 0, 2),
           "hat_n": len(Bh), "hat_mean_px": round(float(np.hypot(*Dh.T).mean()) if len(Dh) else 0, 2)}
    INFO["warp"].append(rec); log("warp", rec)
    if it == P["warp_iters"]: break
    Vb = mesh_np(LB); Vb = shift(Vb, warp_field(proj(Vb), Bb, Db)); set_np(LB, Vb)
    Sf = S[VAL]; Sf = shift(Sf, warp_field(proj(Sf), Bh, Dh)); S[VAL] = Sf; set_np(HS, Sf)
# r1 (critic fix 5): arm volume - push the arm's camera-facing side toward the camera ALONG the view rays (outline + screen position unchanged)
if P["arm_push"]:
    Vb = mesh_np(LB); bfa = np.array([p_.vertices[:3] for p_ in LB.data.polygons]); fn_ = np.cross(Vb[bfa[:, 1]] - Vb[bfa[:, 0]], Vb[bfa[:, 2]] - Vb[bfa[:, 0]])
    vn_ = np.zeros_like(Vb)
    for kk in range(3): np.add.at(vn_, bfa[:, kk], fn_)
    vn_ = nrm(vn_)
    if (vn_ * nrm(Vb - cB)).sum(1).mean() < 0: vn_ = -vn_
    vv_ = nrm(-Vb); fa_ = np.clip((vn_ * vv_).sum(1), 0, 1) ** P["arm_push_pow"]; wa_ = w * fa_
    Vb = Vb + vv_ * (P["arm_push"] * wa_)[:, None]; set_np(LB, Vb)
    INFO["arm_push"] = {"verts_moved": int((wa_ > 0.05).sum()), "max_m": float(P["arm_push"] * wa_.max())}; log("arm push", INFO["arm_push"]); del bfa, fn_, vn_, vv_
if P.get("cuff_crease_smooth"):   # r2: Taubin-smooth the old MU1 hat-junction shelf right under the cuff (its crease read as a torn light / dark band)
    it_, d1_ = P["cuff_crease_smooth"]; ycs_ = TG["ycb"]; xds_ = np.nonzero(np.isfinite(ycs_))[0]; Vb = mesh_np(LB); qv_ = proj(Vb)
    dv_ = qv_[:, 1] - np.interp(qv_[:, 0], xds_, ycs_[xds_]); x0s_ = xds_.min() + 6
    wv_ = np.clip((qv_[:, 0] - x0s_) / 12, 0, 1) * np.clip((xds_.max() - qv_[:, 0]) / 12, 0, 1) * np.clip((dv_ + 50) / 15, 0, 1) * np.clip((d1_ - dv_) / 25, 0, 1)
    ed_ = np.empty(len(LB.data.edges) * 2, np.int64); LB.data.edges.foreach_get("vertices", ed_); ed_ = ed_.reshape(-1, 2)
    cnt_ = np.zeros(len(Vb)); np.add.at(cnt_, ed_[:, 0], 1); np.add.at(cnt_, ed_[:, 1], 1); cnt_ = np.maximum(cnt_, 1)[:, None]
    for k_ in range(2 * int(it_)):
        acc_ = np.zeros_like(Vb); np.add.at(acc_, ed_[:, 0], Vb[ed_[:, 1]]); np.add.at(acc_, ed_[:, 1], Vb[ed_[:, 0]])
        Vb = Vb + (0.5 if k_ % 2 == 0 else -0.53) * wv_[:, None] * (acc_ / cnt_ - Vb)
    set_np(LB, Vb); INFO["cuff_crease_smooth"] = {"verts": int((wv_ > 0.05).sum()), "iters": int(it_)}; log("cuff crease smooth", INFO["cuff_crease_smooth"])
INFO["body_custom_normals"] = bool(LB.data.has_custom_normals); log("body custom normals", INFO["body_custom_normals"])
if P.get("body_clear_custom_normals") and LB.data.has_custom_normals:   # r2: the MU1 custom normals did not follow the warp (lit shelf band under the cuff)
    try:
        with bpy.context.temp_override(object=LB, active_object=LB, selected_objects=[LB], selected_editable_objects=[LB]): bpy.ops.mesh.customdata_custom_splitnormals_clear()
        log("body custom normals cleared", LB.data.has_custom_normals)
    except Exception as ex: log("custom normal clear failed", ex)
# ------------------------------------------------------------------ 5. band edges per column on HIS curves -> final ribbed hat mesh
stp, sbt, sx = TG["stripe_top"], TG["stripe_bot"], TG["stripe_x"]; ycb = TG["ycb"]; xd = np.nonzero(np.isfinite(ycb))[0]
def f_top(x): return np.polyval(stp, x)
def f_bot(x): return np.polyval(sbt, x)
def f_cb(x): return np.interp(x, xd, ycb[xd])
ok_s = lambda x: (x >= sx[0]) & (x <= sx[1]); ok_c = lambda x: (x >= xd.min()) & (x <= xd.max())
PROF = []; Lcol = np.zeros(NT)
for j in range(NT):
    ks = np.nonzero(VAL[j])[0]; Pj = S[j, ks]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pj, axis=0), axis=1))]
    T0 = nrm(Pj[0] - Pj[min(4, len(Pj) - 1)]); et = -np.linspace(0.09, 0.01, 9); eP = Pj[0] + np.outer(-et, T0)
    PROF.append((np.r_[et, t], np.r_[eP, Pj])); Lcol[j] = t[-1]
vcam = -O / np.linalg.norm(O); FAC = RH @ vcam
def crossing(tt, PP, fy, okx):
    q_ = proj(PP); gg = q_[:, 1] - fy(q_[:, 0]); ox = okx(q_[:, 0]); i = np.nonzero((gg[:-1] > 0) & (gg[1:] <= 0) & ox[:-1] & ox[1:])[0]
    if not len(i): return np.nan
    i = i[0]; f = gg[i] / (gg[i] - gg[i + 1]); return tt[i] + f * (tt[i + 1] - tt[i])
EDG = {}
for key, fy, okx, fmin in (("cb", f_cb, ok_c, 0.2), ("sb", f_bot, ok_s, 0.15), ("st", f_top, ok_s, 0.15)):
    v_ = np.array([crossing(*PROF[j], fy, okx) if FAC[j] > fmin else np.nan for j in range(NT)]); EDG[key] = v_
def plane_fill(key):   # hidden columns: the band edge = a tilted plane fitted (regularized toward the hat axis) through the visible crossings
    tv = EDG[key]; ok = np.isfinite(tv); jv = np.nonzero(ok)[0]
    X = np.array([[np.interp(tv[j], PROF[j][0], PROF[j][1][:, c]) for c in range(3)] for j in jv])
    A = np.c_[X @ e1, X @ e2, -np.ones(len(X))]; b = -(X @ ax); lam = 0.05 * len(X)
    c = np.linalg.solve(A.T @ A + np.diag([lam, lam, 0.0]), A.T @ b); n_ = ax + c[0] * e1 + c[1] * e2; d_ = c[2]; out = tv.copy()
    for j in np.nonzero(~ok)[0]:
        tt, PP = PROF[j]; g_ = PP @ n_ - d_; i = np.nonzero((g_[:-1] < 0) & (g_[1:] >= 0))[0]
        if len(i): i = i[0]; out[j] = tt[i] + g_[i] / (g_[i] - g_[i + 1]) * (tt[i + 1] - tt[i])
    jj = np.nonzero(np.isfinite(out))[0]; out = np.interp(np.arange(NT), np.r_[jj - NT, jj, jj + NT], np.r_[out[jj], out[jj], out[jj]])
    return circ_smooth(out, 2.0), (n_ / np.linalg.norm(n_)).round(3).tolist(), float(np.degrees(np.arccos(np.clip((n_ / np.linalg.norm(n_)) @ ax, -1, 1))))
cnt = {k: int(np.isfinite(v).sum()) for k, v in EDG.items()}
if min(cnt.values()) < 6: raise RuntimeError("band fit: too few visible columns %s" % cnt)
(tcb, ncb, gcb), (tsb, nsb, gsb), (tst, nst, gst) = plane_fill("cb"), plane_fill("sb"), plane_fill("st")
tsb = np.maximum(tsb, tcb + P["band_min_m"][0]); tst = np.maximum(tst, tsb + P["band_min_m"][1]); tst = np.minimum(tst, Lcol - 0.06)
INFO["bands"] = {"visible_cols": cnt, "plane_tilt_deg": [round(gcb, 1), round(gsb, 1), round(gst, 1)], "t_cb_m": [float(np.nanmin(tcb)), float(np.nanmax(tcb))], "t_sb_m": [float(tsb.min()), float(tsb.max())],
                 "t_st_m": [float(tst.min()), float(tst.max())], "L_m": [float(Lcol.min()), float(Lcol.max())]}
log("bands", INFO["bands"])
NC, NS, NK = P["rows_mesh"]["cuff"], P["rows_mesh"]["stripe"], P["rows_mesh"]["crown"]; rr_ = P["roll_r"]
vb0, vsb, vst = P["v_bands"]
VROW = np.r_[np.linspace(vb0, vsb, NC + 1), np.linspace(vsb, vst, NS + 1)[1:], np.linspace(vst, 0.985, NK + 1)[1:]]
BAND = np.r_[["cuff"] * (NC + 1), ["stripe"] * NS, ["crown"] * NK]
G = np.zeros((NT, len(VROW), 3)); TROW = np.zeros((NT, len(VROW)))
for j in range(NT):
    tt, PP = PROF[j]
    tr = np.r_[np.linspace(tcb[j] + 0.6 * rr_, tsb[j], NC + 1), np.linspace(tsb[j], tst[j], NS + 1)[1:], np.linspace(tst[j], Lcol[j] * 0.985, NK + 1)[1:]]
    TROW[j] = tr; G[j] = np.stack([np.interp(tr, tt, PP[:, c]) for c in range(3)], 1)
csig = np.where(BAND == "crown", P["hat_crown_csmooth"], 1.2)   # r1: stronger sideways smoothing on the crown (no rib ripple)
for k_ in range(G.shape[1]):
    for c in range(3): G[:, k_, c] = circ_smooth(G[:, k_, c], float(csig[k_]))
# rib count from the projected spacing at the cuff middle row on the visible front
qm = proj(G[:, NC // 2]); dpx = np.hypot(*np.diff(np.r_[qm, qm[:1]], axis=0).T) / (2 * math.pi / NT)
front = dpx[FAC > 0.3]; pxrad = float(np.percentile(front, 90)) if len(front) else 190.0
NRIB = int(max(32, round(2 * math.pi * pxrad / P["rib_px"] / 4.0) * 4)); NU = NRIB * 4
INFO["ribs"] = {"px_per_rad_front": round(pxrad, 1), "ribs": NRIB, "rib_px_front": round(2 * math.pi * pxrad / NRIB, 2), "columns": NU}
log("ribs", INFO["ribs"])
thu = 2 * math.pi * np.arange(NU + 1) / NU; jf = thu / (2 * math.pi) * NT; j0 = np.floor(jf).astype(int) % NT; j1 = (j0 + 1) % NT; fr = (jf - np.floor(jf))[:, None, None]
GU = G[j0] * (1 - fr) + G[j1] * fr   # (NU+1, rows, 3)
# r1 (critic fixes 2+3): UV v = world arc length along the profile, so every V-stitch row has ONE world height (no stretched crown /
# right-end chevrons); stitch height from HIS cuff (rows_stitch cuff rows over the front cuff)
TRU = TROW[j0] * (1 - fr[:, :, 0]) + TROW[j1] * fr[:, :, 0]
fcol = FAC > 0.5; HSTITCH = float(np.median(((tsb - (tcb + 0.6 * rr_)) / P["rows_stitch"]["cuff"])[fcol]))
T0 = float(TRU[:, 0].min() - 1.2 * HSTITCH); TSP = float(TRU[:, -1].max() - T0 + 1e-3)
INFO["stitch"] = {"h_m": HSTITCH, "T0": T0, "TSP": TSP, "rows_total": TSP / HSTITCH}; log("stitch", INFO["stitch"])
def grid_normals(Gr):
    dth = np.roll(Gr[:-1], -1, 0) - np.roll(Gr[:-1], 1, 0); dth = np.concatenate([dth, dth[:1]], 0)
    dt = np.zeros_like(Gr); dt[:, 1:-1] = Gr[:, 2:] - Gr[:, :-2]; dt[:, 0] = Gr[:, 1] - Gr[:, 0]; dt[:, -1] = Gr[:, -1] - Gr[:, -2]
    n_ = nrm(np.cross(dth, dt)); sgn = np.sign(((n_ * (Gr - O)).sum(-1)).mean()); return n_ * sgn
N0 = grid_normals(GU)
sfr = (np.arange(NU + 1) % 4) / 4.0; prof_r = np.clip(np.sin(math.pi * sfr), 0, 1) ** P["rib_pow"]; prof_r = prof_r - prof_r[:4].mean()
amp = np.array([P["rib_amp"][b] for b in BAND]); kc = np.nonzero(BAND == "crown")[0]
amp[kc] *= np.clip((len(kc) - 1 - np.arange(len(kc))) / (0.3 * len(kc)), 0, 1)   # ribs fade out toward the apex (under the pom)
GR = GU + N0 * (prof_r[:, None] * amp[None, :])[..., None] + N0 * np.where(BAND == "cuff", P["cuff_puff_m"], 0.0)[None, :, None]
NR_ = grid_normals(GR)
Td = nrm(GR[:, 0] - GR[:, 1]); n0 = NR_[:, 0]; ar = (prof_r * P["rib_amp"]["roll"])[:, None]
Pb = GR[:, 0] + Td * 0.45 * rr_ - n0 * 0.25 * rr_ + n0 * ar; Pc = GR[:, 0] + Td * 0.6 * rr_ - n0 * 0.9 * rr_ + n0 * ar * 0.5; Pd = GR[:, 0] + Td * 0.3 * rr_ - n0 * 1.9 * rr_
GF = np.concatenate([Pd[:, None], Pc[:, None], Pb[:, None], GR], 1); VF = np.r_[0.0, 0.012, 0.024, VROW]; BF = np.r_[["roll"] * 3, BAND]
NF = grid_normals(GF); apex = GF[:, -1].mean(0) + ax * 0.004
nr, nc_ = GF.shape[1], NU + 1
V = np.concatenate([GF.transpose(1, 0, 2).reshape(-1, 3), apex[None]]); vid = lambda i, c: i * nc_ + c; AP = nr * nc_
F = [(vid(i, c), vid(i, c + 1), vid(i + 1, c + 1), vid(i + 1, c)) for i in range(nr - 1) for c in range(NU)] + [(vid(nr - 1, c), vid(nr - 1, c + 1), AP) for c in range(NU)]
VV = np.zeros((nr, nc_)); VV[3:] = ((TRU - T0) / TSP).T; VV[:3] = VV[3][None] - (np.array([3.0, 2.0, 1.0]) * (HSTITCH / 3) / TSP)[:, None]
UVv = np.concatenate([np.stack([np.broadcast_to(np.arange(nc_) / NU, (nr, nc_)), VV], -1).reshape(-1, 2), [[0.5, 1.0]]])
NV = np.concatenate([NF.transpose(1, 0, 2).reshape(-1, 3), ax[None]])
def make_mesh(name, V, F, UVv, C=None, N=None, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, f)) for f in F]); me.update()
    li = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", li)
    lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", np.asarray(UVv)[li].astype(np.float32).ravel())
    if C is not None:
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if N is not None:
        try: me.normals_split_custom_set_from_vertices([tuple(x) for x in N])
        except Exception as ex: log("custom normals failed", name, ex)
    if mat is not None: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
HAT = make_mesh("MU2_Hat", V, F, UVv, N=NV)
fn = np.array([p.normal[:] for p in HAT.data.polygons[:2000]]); fc = np.array([p.center[:] for p in HAT.data.polygons[:2000]])
if ((fn * (fc - O)).sum(1) < 0).mean() > 0.5:   # faces point inward -> flip all
    HAT.data.flip_normals(); HAT.data.normals_split_custom_set_from_vertices([tuple(x) for x in NV]); log("hat faces flipped")
INFO["hat"] = {"verts": len(V), "tris": sum(len(f) - 2 for f in F), "rows": nr, "cols": NU, "v_rows": VF.round(4).tolist()}
bpy.data.objects.remove(HS, do_unlink=True); LH.hide_render = True; LH.hide_set(True)
INFO["hat"]["box_px"] = [int(v) for v in np.r_[proj(V).min(0), proj(V).max(0)]]; log("hat mesh", INFO["hat"])
# hat textures: V-stitch columns (stockinette V in every rib), deep purl grooves, band colours, AO; normal in tangent space (u around, v up)
HT = P["hat_tex"]; u = (np.arange(HT, dtype=np.float32) + 0.5) / HT; v = (np.arange(HT, dtype=np.float32) + 0.5) / HT
ju = u * NT; cwrap = lambda a_: np.interp(ju, np.r_[np.arange(NT), NT], np.r_[a_, a_[:1]])
tC0, tSB, tST = cwrap(tcb + 0.6 * rr_), cwrap(tsb), cwrap(tst); tg = (T0 + v * TSP)[:, None]
band_id = np.where(tg < tSB[None, :], 0, np.where(tg < tST[None, :], 1, 2)).astype(np.int8)
Rg = ((tg - np.where(band_id == 0, tC0[None, :], np.where(band_id == 1, tSB[None, :], tST[None, :]))) / HSTITCH).astype(np.float32)   # rows restart at each band edge
s_u = (u * NRIB) % 1.0
Sg = np.ascontiguousarray(np.broadcast_to(s_u[None, :].astype(np.float32), (HT, HT))); Qg = Rg % 1.0; Xg = (Sg - 0.5) * 2.0
lcx, lcy, ldx, ldy, lhl, lhw = P["stitch_leg"]; hs = np.zeros_like(Sg)
for kk in (-1, 0, 1):
    Y = Qg - kk
    for sx_ in (-1.0, 1.0):
        a_ = np.array([sx_ * ldx, ldy]); a_ /= np.linalg.norm(a_); b_ = np.array([a_[1], -a_[0]])
        al = (Xg - sx_ * lcx) * a_[0] + (Y - lcy) * a_[1]; ac = (Xg - sx_ * lcx) * b_[0] + (Y - lcy) * b_[1]
        hs = np.maximum(hs, np.sqrt(np.clip(1 - (al / lhl) ** 2 - (ac / lhw) ** 2, 0, 1)))
del Y, al, ac
hr1 = np.clip(1 - (2 * s_u.astype(float) - 1) ** 2, 0, 1) ** P["rib_shape_pow"]   # r1: plump round rib, narrow U groove (slightly blurred bottom)
hrib = circ_smooth(hr1, P["groove_u_tex"]).astype(np.float32)[None, :]; Hh = hrib * (P["stitch_base"] + (1 - P["stitch_base"]) * hs); del hs
sid = np.floor(Rg).astype(np.int64) * 7919 + np.floor(u * NRIB).astype(np.int64)[None, :] * 104729
var = 1 + 0.035 * np.sin(sid * 12.9898 % (2 * math.pi) * 43758.5453 % (2 * math.pi)).astype(np.float32); del sid
yn = gblur(rng.standard_normal((HT, HT)).astype(np.float32), 1.0); yn /= yn.std() + 1e-6
cl = np.stack([s2l(P["hat_srgb"]["cuff"]), s2l(P["hat_srgb"]["stripe"]), s2l(P["hat_srgb"]["crown"])]).astype(np.float32)
gdb = np.array([P["groove_dark_band"][b_] for b_ in ("cuff", "stripe", "crown")], np.float32)[band_id]
fl = P["hat_alb_floor"]; shade = (fl + (1 - fl) * np.power(Hh, 0.7)) * (gdb + (1 - gdb) * np.power(hrib, 0.5)) * var * (1 + 0.03 * yn); del gdb
HALB = cl[band_id] * shade[..., None]; HAO = np.clip(0.32 + 0.80 * np.power(Hh, 0.8), 0, 1)
dX = 2.0 * NRIB / HT; dR = TSP / HT / HSTITCH; gy_, gx_ = np.gradient(Hh); k_ = 0.25 * P["hat_nrm_strength"]
HN = np.stack([-gx_ / dX * k_, -gy_ / dR * k_, np.ones_like(Hh)], -1); HN /= np.linalg.norm(HN, axis=-1, keepdims=True)
del gx_, gy_, shade, yn, var, Sg, Rg, Qg, Xg, band_id, Hh
np.save(BL + "tex_hat_albedo_lin.npy", HALB.astype(np.float16)); np.save(BL + "tex_hat_normal.npy", ((HN + 1) / 2).astype(np.float16)); np.save(BL + "tex_hat_ao.npy", HAO.astype(np.float16))
INFO["hat_tex"] = {"size": HT, "ribs": NRIB, "stitch_h_m": HSTITCH, "albedo_mean_lin": HALB.reshape(-1, 3).mean(0).round(4).tolist()}
log("hat textures", INFO["hat_tex"])
# ------------------------------------------------------------------ 5b. r1 (critic fix 4): repaint the body albedo band under the cuff
# (it held a grey-brown torn strip): light fur on the left, a soft pink-magenta contact shadow in the middle fading over ~10-15 px.
# Texel screen positions come from a second position bake of the FINAL (warped) body; a z-buffer keeps it to the camera-facing surface.
pos = bake_positions(LB, TS); vb2 = pos[..., :3].sum(-1) > 0.05; iv = np.nonzero(vb2.ravel())[0]
Pq = (pos[..., :3] / 0.2 - np.array([2.0, 2.0, 4.0], np.float32)).reshape(-1, 3)[iv]; del pos, vb2
qq = proj(Pq); zz = (-Pq[:, 2]).astype(np.float32); del Pq
ixq = np.clip(np.round(qq[:, 0]).astype(int), 0, W0 - 1); iyq = np.clip(np.round(qq[:, 1]).astype(int), 0, H0 - 1); pix = iyq * W0 + ixq
zb = np.full(H0 * W0, np.inf, np.float32); np.minimum.at(zb, pix, zz); CBp = P["cuff_band"]; visq = zz <= zb[pix] + CBp["ztol"]; del zb, pix, ixq, iyq
xr = (qq[:, 0] >= xd.min()) & (qq[:, 0] <= xd.max()); xs_ = np.arange(xd.min(), xd.max() + 1); kz_ = np.exp(-0.5 * (np.arange(-40, 41) / P["cuff_band"].get("cb_sigma", 0.01)) ** 2); kz_ /= kz_.sum()
ys_ = np.convolve(np.pad(f_cb(xs_), 40, mode="edge"), kz_, mode="valid")   # r2: smoothed cuff curve (no steps in the shadow)
dd_ = np.full(len(qq), np.nan); dd_[xr] = qq[xr, 1] - np.interp(qq[xr, 0], xs_, ys_)
A1 = ALB.reshape(-1, 3); bins = np.arange(int(xd.min()), int(xd.max()) + 9, 8); bi = np.clip(np.digitize(qq[:, 0], bins) - 1, 0, len(bins) - 2)
refm = visq & xr & (dd_ >= CBp["ref"][0]) & (dd_ <= CBp["ref"][1]); refc = np.full((len(bins) - 1, 3), np.nan)
for b_ in range(len(bins) - 1):
    m_ = refm & (bi == b_)
    if m_.sum() > 20: refc[b_] = np.median(A1[iv[m_]], 0)
okb = np.isfinite(refc[:, 0]); bc_ = np.arange(len(bins) - 1); kg_ = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); kg_ /= kg_.sum()
for c in range(3): refc[:, c] = np.convolve(np.pad(np.interp(bc_, bc_[okb], refc[okb, c]), 4, mode="edge"), kg_, mode="valid")
band = visq & xr & (dd_ >= CBp["d_lo"]) & (dd_ <= CBp["d_hi"]); sel = np.nonzero(band)[0]
s_x = CBp.get("s_left", 0.0) + (CBp["s"] - CBp.get("s_left", 0.0)) * np.clip((qq[sel, 0] - CBp["x0"]) / max(1.0, CBp["x1"] - CBp["x0"]), 0, 1); fsh = 1 - s_x * np.exp(-np.clip(dd_[sel], 0, None) / CBp["decay_px"])
Tm = 1 + ((1 - fsh) / max(CBp["s"], 1e-3))[:, None] * (np.array(CBp["tint"], np.float32) - 1); rep = refc[bi[sel]] * fsh[:, None] * Tm * (1 + P["body_c3_alb"] * np.clip(Hm.ravel()[iv[sel]], -2.5, 2.5))[:, None]   # keep the fur-clump texture
wbl = np.clip((CBp["d_hi"] - dd_[sel]) / CBp["blend_px"], 0, 1)[:, None]; A1[iv[sel]] = A1[iv[sel]] * (1 - wbl) + rep * wbl
ALB = A1.reshape(TS, TS, 3); INFO["cuff_band"] = {"texels": int(len(sel)), "ref_bins_ok": int(okb.sum()), "bins": int(len(okb))}; log("cuff band", INFO["cuff_band"])
del qq, zz, dd_, visq, xr, bi, refm, band, sel, iv, A1, Hm
cap = P["albedo_cap"]; lift = np.clip((ALB.max(-1) - cap) / 0.5, 0, 1); ALB = np.clip(ALB, 0, cap); INFO["body_albedo"]["lift_texels"] = int((lift > 0.01).sum())
np.save(BL + "tex_body_albedo_lin.npy", ALB.astype(np.float16)); np.save(BL + "tex_body_lift.npy", lift.astype(np.float16)); del lift
# ------------------------------------------------------------------ 6. fur atlas (r1: A fine strands u 0-.29, B soft tufts u .30-.49, opaque streaks u .50-.86, solid u .90-1)
AT = 1024; atl = np.zeros((AT, AT, 4), np.float32); ua = (np.arange(AT) + 0.5) / AT; va = (np.arange(AT) + 0.5) / AT
Uq, Vq = np.meshgrid(ua, va)
for sidx in range(9):   # A: 9 fine tapered strands per card (soft fringes: body rim, pom halo, tail, foot)
    uc = 0.018 + sidx * 0.031 + rng.uniform(-0.005, 0.005); lenf = rng.uniform(0.75, 1.0); wv = P["strandA_w"] * np.clip(1 - Vq / lenf, 0, 1) ** 0.8 + 0.001
    wav = 0.004 * np.sin(Vq * rng.uniform(5, 9) + rng.uniform(0, 6)); dd = np.abs(Uq - uc - wav)
    al_ = np.clip(1 - dd / wv, 0, 1) * (Vq < lenf) * (Uq < 0.29)
    atl[..., 3] = np.maximum(atl[..., 3], al_); atl[..., :3] = np.maximum(atl[..., :3], (al_ > 0)[..., None] * (0.88 + 0.12 * Vq)[..., None])
nB_ = int(P.get("tuftB_n", 7))
for sidx in range(nB_):   # B: soft tuft = 7 strands fused at the root, separating into soft pointed tips, brighter fibre centres (pom clumps)
    uc = 0.31 + sidx * (0.17 / (nB_ - 1)) + rng.uniform(-0.003, 0.003); lenf = rng.uniform(0.8, 1.0); wv = P["tuftB_w"] * np.clip(1 - Vq / lenf, 0, 1) ** P["tuftB_pow"] + 0.0015
    wav = 0.003 * np.sin(Vq * rng.uniform(4, 7) + rng.uniform(0, 6)); dd = np.abs(Uq - uc - wav); cc_ = np.clip(1 - dd / wv, 0, 1)
    al_ = cc_ * (Vq < lenf) * (Uq >= 0.30) * (Uq < 0.49); up_ = al_ > atl[..., 3]
    atl[..., :3] = np.where(up_[..., None], ((P["tuftB_lo"] + (1 - P["tuftB_lo"]) * cc_) * (P["tuftB_edge"] + (1 - P["tuftB_edge"]) * (1 - (2 * (Uq - 0.30) / 0.19 - 1) ** 2)) * (al_ > 0))[..., None], atl[..., :3]); atl[..., 3] = np.maximum(atl[..., 3], al_)
strk = gblur(rng.standard_normal((AT, AT)).astype(np.float32), 0.5); strk = np.repeat(strk[:1], AT, 0) * 0.7 + gblur(rng.standard_normal((AT, AT)).astype(np.float32), 3.0) * 0.3
strk = (strk - strk.min()) / (strk.max() - strk.min() + 1e-6); reg = (Uq >= 0.50) & (Uq < 0.86)
atl[reg, :3] = (P["streak_lo"] + (1 - P["streak_lo"]) * strk[reg])[:, None]; atl[reg, 3] = 1; sol = Uq >= 0.90; atl[sol, :3] = 1; atl[sol, 3] = 1
PATG = None   # r2: soft radial clump pattern (his pom: pointed fibre clumps radiating from the camera-facing pole, dark crevices, light tips)
def sblur(a, s_, wrap_axis=1):
    if s_ <= 0: return a
    r_ = int(3 * s_ + 1); k_ = np.exp(-0.5 * (np.arange(-r_, r_ + 1) / s_) ** 2); k_ /= k_.sum()
    a = np.apply_along_axis(lambda z: np.convolve(np.r_[z[-r_:], z, z[:r_]], k_, mode="valid"), wrap_axis, a)
    return np.apply_along_axis(lambda z: np.convolve(np.pad(z, r_, mode="edge"), k_, mode="valid"), 1 - wrap_axis, a)
if P.get("pom_pat"):
    pp_ = P["pom_pat"]; NA_, NT_ = 720, 360; azg = (np.arange(NA_) + 0.5) / NA_ * 2 * math.pi; tg_ = (np.arange(NT_) + 0.5) / NT_ * 2.0
    rr_g = np.sin(np.clip(tg_, 0, 1) * math.pi / 2)[:, None]; acc = np.zeros((NT_, NA_)); rngp = np.random.default_rng(pp_.get("seed", 7))
    for (t0, ln, kk) in pp_["rings"]:
        for _ in range(int(kk)):
            a0 = rngp.uniform(0, 2 * math.pi); s0 = t0 + rngp.uniform(-0.04, 0.04); s1 = s0 + ln * rngp.uniform(0.8, 1.2); tt = (tg_[:, None] - s0) / (s1 - s0)
            wr = pp_["w"] * rngp.uniform(0.75, 1.25) * np.clip(1 - tt, 0, 1) ** pp_["point"] + 0.004
            da = np.angle(np.exp(1j * (azg[None, :] - a0))); prof = np.exp(-(da * np.maximum(rr_g, 0.04) / wr) ** 2)
            along = (pp_["root"] + (1 - pp_["root"]) * np.clip(tt, 0, 1) ** 0.7) * np.clip(tt / 0.12, 0, 1) * ((tt >= 0) & (tt <= 1))
            acc = 1 - (1 - acc) * (1 - prof * along)
    base_ = pp_["crev"][0] + (pp_["crev"][1] - pp_["crev"][0]) * np.clip(tg_, 0, 1)[:, None]
    PATG = sblur(base_ + (1 - base_) * acc, pp_["blur"]) * (1 + pp_["fib"] * sblur(rngp.standard_normal((NT_, NA_)), 0.6))
    PATG[tg_ > 1.0] = pp_["crev"][1]; PATG = np.clip(PATG, 0, 1).astype(np.float32)
    def patv(az, t):
        ia = (np.mod(az, 2 * math.pi) / (2 * math.pi) * NA_).astype(int) % NA_; it = np.clip((np.asarray(t) / 2.0 * NT_).astype(int), 0, NT_ - 1); return PATG[it, ia]
    c0_, c1_ = int(0.50 * AT), int(0.86 * AT); azc = np.clip(((np.arange(c0_, c1_) + 0.5) / AT - 0.52) / 0.32, 0, 1) * 2 * math.pi
    atl[:, c0_:c1_, :3] = patv(azc[None, :], ((np.arange(AT) + 0.5) / AT * 2.0)[:, None])[..., None]; atl[:, c0_:c1_, 3] = 1
    log("pom pattern", {"mean": round(float(PATG[tg_ <= 1].mean()), 3), "p5": round(float(np.percentile(PATG[tg_ <= 1], 5)), 3), "p95": round(float(np.percentile(PATG[tg_ <= 1], 95)), 3)})
np.save(BL + "tex_fur_atlas.npy", atl.astype(np.float16)); del Uq, Vq, strk
# ------------------------------------------------------------------ 7. materials (Eevee preview; Unity recipe in MU2_UNITY_RECIPE.md)
def fimg(name, arr, noncolor):   # float image from a bottom-up array (linear albedo or raw data)
    h_, w_ = arr.shape[:2]; im = bpy.data.images.new(name, w_, h_, alpha=True, float_buffer=True); rgba = np.ones((h_, w_, 4), np.float32)
    if arr.ndim == 2: rgba[..., :3] = arr[..., None]
    else: rgba[..., :arr.shape[2]] = arr
    im.colorspace_settings.name = "Non-Color" if noncolor else "Linear Rec.709"; im.pixels.foreach_set(rgba.ravel()); im.update()
    try: im.pack()
    except Exception as ex: log("pack", name, ex)
    return im
def mat_solid(name, alb, nor, ao=None, rough=0.85, nstr=1.0, spec=0.15):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n_ for n_ in nt.nodes if n_.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = alb; col = t.outputs["Color"]
    if ao is not None:
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = ao; mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"
        mu.inputs[0].default_value = 0.5; nt.links.new(col, mu.inputs[6]); nt.links.new(ta.outputs["Color"], mu.inputs[7]); col = mu.outputs[2]
    nt.links.new(col, bs.inputs["Base Color"]); tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nor; nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = nstr; nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rough
    try: bs.inputs["Specular IOR Level"].default_value = spec
    except Exception: pass
    return m
def mat_card(name, atlas_img, clip):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n_ for n_ in nt.nodes if n_.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = atlas_img; vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0
    nt.links.new(t.outputs["Color"], mu.inputs[6]); nt.links.new(vc.outputs["Color"], mu.inputs[7]); nt.links.new(mu.outputs[2], bs.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = clip
    nt.links.new(t.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs["Alpha"]); bs.inputs["Roughness"].default_value = 0.8
    try: bs.inputs["Specular IOR Level"].default_value = 0.0
    except Exception: pass
    for a_, v_ in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED"), ("use_backface_culling", False)):
        try: setattr(m, a_, v_)
        except Exception: pass
    return m
I_BA = fimg("MU2_Body_albedo", ALB, False); I_BN = fimg("MU2_Body_normal", np.load(BL + "tex_body_normal.npy").astype(np.float32), True)
I_HA = fimg("MU2_Hat_albedo", HALB, False); I_HN = fimg("MU2_Hat_normal", (HN + 1) / 2, True); I_HO = fimg("MU2_Hat_ao", HAO, True)
I_AT = fimg("MU2_Fur_atlas", atl, False); del HALB, HN, HAO
LB.data.materials.clear(); LB.data.materials.append(mat_solid("MU2_Body", I_BA, I_BN, rough=0.9, nstr=1.0, spec=0.15))
HAT.data.materials.append(mat_solid("MU2_Hat", I_HA, I_HN, I_HO, rough=0.95, nstr=1.0, spec=0.05)); MCARD = mat_card("MU2_FurCard", I_AT, P["card_alpha_clip"])
# ------------------------------------------------------------------ 8. body rim fringe (silhouette only), pom tufts, tail, foot
dg = bpy.context.evaluated_depsgraph_get(); bvh_hat = BVHTree.FromObject(HAT, dg); bvh_body = BVHTree.FromObject(LB, dg)
mb = LB.data; bv = mesh_np(LB); bf = np.array([p.vertices[:] for p in mb.polygons]); ls = np.empty(len(mb.polygons), np.int64); mb.polygons.foreach_get("loop_start", ls)
uvl = np.empty(len(mb.loops) * 2, np.float32); mb.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
A0, B0, C0 = bv[bf[:, 0]], bv[bf[:, 1]], bv[bf[:, 2]]; fnr = np.cross(B0 - A0, C0 - A0); fa = np.linalg.norm(fnr, axis=1) / 2; fnr = nrm(fnr)
vn = np.zeros_like(bv)
for kk in range(3): np.add.at(vn, bf[:, kk], fnr * fa[:, None])
vn = nrm(vn)
class Part:
    def __init__(s): s.V, s.F, s.UV, s.C, s.N = [], [], [], [], []; s.n = 0
    def add(s, V, F, UV, C, N):
        o_ = s.n; s.V.append(np.asarray(V, float)); s.F.extend([tuple(int(x) + o_ for x in f) for f in (F.tolist() if hasattr(F, 'tolist') else F)])
        s.UV.append(np.asarray(UV, float)); s.C.append(np.asarray(C, float)); s.N.append(np.asarray(N, float)); s.n += len(V)
    def cards(s, Pp, D, B, L, w, croot, ctip, N, u0=0.0, u1=0.29, taper=0.85):
        B = np.where((np.cross(B, D) * -np.asarray(Pp)).sum(1)[:, None] < 0, -B, B)   # front face toward the camera (no back-face darkening)
        n_ = len(Pp); bw = B * (w / 2)[:, None]; tip = Pp + D * L[:, None]; V = np.concatenate([Pp - bw, Pp + bw, tip + bw * taper, tip - bw * taper]); i = np.arange(n_)
        F = np.stack([i, i + n_, i + 2 * n_, i + 3 * n_], 1); fl_ = rng.random(n_) < 0.5; ua_ = np.where(fl_, u1, u0); ub_ = u0 + u1 - ua_
        UV = np.concatenate([np.c_[ua_, np.zeros(n_)], np.c_[ub_, np.zeros(n_)], np.c_[ub_, np.ones(n_)], np.c_[ua_, np.ones(n_)]])
        s.add(V, F, UV, np.concatenate([croot, croot, ctip, ctip]), np.concatenate([N, N, N, N]))
    def ball(s, c, radii, col, axes=np.eye(3), sub=3):
        bm_ = bmesh.new(); bmesh.ops.create_icosphere(bm_, subdivisions=sub, radius=1.0)
        U_ = np.array([v_.co[:] for v_ in bm_.verts]); F_ = np.array([[v_.index for v_ in f_.verts] for f_ in bm_.faces]); bm_.free()
        V = c + (U_ * radii) @ axes; Nn = nrm((U_ / np.asarray(radii)) @ axes); s.add(V, F_, np.tile([0.95, 0.5], (len(V), 1)), np.tile(col, (len(V), 1)), Nn); return V, Nn
def pbuild(part, name):
    return make_mesh(name, np.concatenate(part.V), part.F, np.concatenate(part.UV), np.concatenate(part.C), np.concatenate(part.N), MCARD)
def perp(D):
    a_ = np.where(np.abs(D[:, 0:1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]])); b_ = nrm(np.cross(D, a_)); c_ = np.cross(D, b_)
    th = rng.uniform(0, math.pi, len(D))[:, None]; return b_ * np.cos(th) + c_ * np.sin(th)
def sample_body(n_):
    fi = rng.choice(len(bf), n_, p=fa / fa.sum()); a_, b_ = rng.random(n_), rng.random(n_); sw = a_ + b_ > 1; a_[sw], b_[sw] = 1 - a_[sw], 1 - b_[sw]
    p = A0[fi] + (B0[fi] - A0[fi]) * a_[:, None] + (C0[fi] - A0[fi]) * b_[:, None]
    nn = nrm(vn[bf[fi, 0]] * (1 - a_ - b_)[:, None] + vn[bf[fi, 1]] * a_[:, None] + vn[bf[fi, 2]] * b_[:, None])
    uv = uvl[ls[fi]] * (1 - a_ - b_)[:, None] + uvl[ls[fi] + 1] * a_[:, None] + uvl[ls[fi] + 2] * b_[:, None]; return p, nn, uv
def exposed(p, n_, bvh, dist=0.12): return np.array([bvh.ray_cast(Vector(p[i] + n_[i] * 0.002), Vector(n_[i]), dist)[0] is None for i in range(len(p))])
p, n_, uv = sample_body(int(P["rim_cards"] * 6)); vv = nrm(-p); fac = np.abs((n_ * vv).sum(1)); k = fac < P["rim_facing"]; p, n_, uv, vv = p[k], n_[k], uv[k], vv[k]
if P.get("rim_skip_under_cuff_px"):   # r2: no fringe cards on the edge-on body strip right under the cuff (they formed a dark card mat / violet strands there)
    q_r = proj(p); ddr_ = q_r[:, 1] - np.interp(q_r[:, 0], xd, ycb[xd]); okx_ = (q_r[:, 0] >= xd.min() + P.get("rim_skip_x_in_px", 8)) & (q_r[:, 0] <= xd.max() + 10)
    k = ~(okx_ & (ddr_ > -40) & (rng.random(len(ddr_)) < np.clip((P["rim_skip_under_cuff_px"] - ddr_) / P.get("rim_skip_fade_px", 1.0), 0, 1)))   # density fades in below the cuff; INFO["rim_skip_under_cuff"] = int((~k).sum()); p, n_, uv, vv = p[k], n_[k], uv[k], vv[k]
k = exposed(p, n_, bvh_hat); p, n_, uv, vv = p[k][:P["rim_cards"]], n_[k][:P["rim_cards"]], uv[k][:P["rim_cards"]], vv[k][:P["rim_cards"]]
tx_ = np.clip((uv[:, 0] * TS).astype(int), 0, TS - 1); ty_ = np.clip((uv[:, 1] * TS).astype(int), 0, TS - 1); croot = ALB[ty_, tx_]
comb = -UP + 0.25 * np.cross(UP, nrm(p - cB)); comb = comb - (comb * n_).sum(1)[:, None] * n_; comb = nrm(comb + 1e-9)
D = nrm(n_ * P["rim_lift"] + comb * 0.8 + rng.normal(size=n_.shape) * P["rim_noise"]); Bq = nrm(np.cross(n_, D))
fur = Part(); NN = nrm(n_ + P["card_normal_cam"] * vv)
fur.cards(p - n_ * 0.003, D, Bq, rng.uniform(*P["rim_len"], len(p)), rng.uniform(*P["rim_w"], len(p)), croot, np.clip(croot * P["rim_tip_gain"], 0, 1), NN, *P["rim_uv"], P["rim_taper"])
FUR = pbuild(fur, "MU2_BodyFur"); INFO["body_fur"] = {"rim_cards": len(p), "len_m": P["rim_len"], "lift": P["rim_lift"]}; log("rim cards", len(p))
# POM: radial pointed tuft clumps on a dark core at HIS circle; depth = on top of the hat apex
pxx, pyy, prr = P["pom_px"]
if P["pom_depth"]: pdep = float(P["pom_depth"])
else: pdep = float(-(apex + ax * px2len(prr, -apex[2]) * 0.55)[2])
pc = ray_px(pxx, pyy) * pdep / -ray_px(pxx, pyy)[2]; Rp = px2len(prr, pdep)
pom = Part(); Rcol = s2l(P["pom_srgb"]["root"]); Mcol = s2l(P["pom_srgb"]["mid"]); Tcol = s2l(P["pom_srgb"]["tip"])
vq = nrm(-pc[None])[0]; q1 = nrm(np.cross(vq, [0.0, 1.0, 0.0])[None])[0]; q2 = np.cross(vq, q1); naz, npo = 48, 24   # core = fibre-streaked ball, UV u = azimuth around
az = 2 * math.pi * np.arange(naz + 1) / naz; po = math.pi * np.arange(npo + 1) / npo                                       # the camera-facing pole -> radial starburst of streaks
dg_ = np.cos(po)[:, None, None] * vq + np.sin(po)[:, None, None] * (np.cos(az)[None, :, None] * q1 + np.sin(az)[None, :, None] * q2)
Vcg = pc + Rp * P["pom_core"] * dg_; uvc = np.stack(np.meshgrid(0.52 + 0.32 * az / (2 * math.pi), po / math.pi), -1)
kc_ = np.clip(po / (math.pi / 2), 0, 1)[:, None, None]; Ccg = np.broadcast_to(s2l(P["pom_core_pole"]) * (1 - kc_) + s2l(P["pom_core_rim"]) * kc_, Vcg.shape)
Fcg = [(i * (naz + 1) + j, i * (naz + 1) + j + 1, (i + 1) * (naz + 1) + j + 1, (i + 1) * (naz + 1) + j) for i in range(npo) for j in range(naz)]
pom.add(Vcg.reshape(-1, 3), Fcg, uvc.reshape(-1, 2), np.ascontiguousarray(Ccg).reshape(-1, 3), dg_.reshape(-1, 3))
# r1 (critic fix 1): SOFT FIBROUS TUFTS instead of solid leaves - each clump = one soft-tuft card (atlas region B: strands fused at the root,
# separating into soft pointed tips) lying on the ball, combed away from the camera-facing pole and bent along the sphere (great-circle arc);
# every vertex is clamped inside pom_rmax * Rp, so nothing pokes out of the round outline; fine strand cards (region A) make a soft halo.
NCL = P["pom_tuft_cards"]; gi = np.arange(NCL) + 0.5; phi = np.arccos(1 - 2 * gi / NCL); thf = math.pi * (1 + 5 ** 0.5) * gi
Drd = nrm(np.c_[np.cos(thf) * np.sin(phi), np.sin(thf) * np.sin(phi), np.cos(phi)] + rng.normal(size=(NCL, 3)) * 0.04)
vpc = nrm(-pc[None])[0]; cosv = Drd @ vpc; tng = -(vpc[None] - cosv[:, None] * Drd); rnd_t = perp(Drd)
tng = nrm(np.where((np.linalg.norm(tng, axis=1) < 0.12)[:, None], rnd_t, tng) + rnd_t * 0.12); tng = nrm(tng - (tng * Drd).sum(1)[:, None] * Drd)
Wd = nrm(np.cross(Drd, tng)); r0_ = Rp * rng.uniform(*P["pom_tuft_r0"], NCL); Ll = Rp * rng.uniform(*P["pom_tuft_len"], NCL); Wl = Rp * rng.uniform(*P["pom_tuft_w"], NCL)
rtip = np.minimum(r0_ + Ll * math.sin(math.radians(P["pom_tuft_lift_deg"])), Rp * P["pom_rmax"] * 0.985)
gain = rng.uniform(*P["pom_gain"], NCL); fcam = np.clip(cosv, 0, 1) ** 2 * P["pom_face_dark"]
tipc = (Tcol[None] * (1 - fcam[:, None]) + Mcol[None] * fcam[:, None]) * gain[:, None]
NSEG = 3; Vt, Ct, Nt, UVt = [], [], [], []; flip = rng.random(NCL) < 0.5; isA_ = (rng.random(NCL) < P.get("pom_tuft_fracA", 0.0)) | (cosv < P.get("pom_limbA_cos", -2.0)); uA = np.where(isA_, 0.0, P["pom_tuft_uv"][0]); uB = np.where(isA_, 0.29, P["pom_tuft_uv"][1])   # r2: some clumps of fine strands (atlas A) soften the tuft edges
for f_ in np.linspace(0, 1, NSEG + 1):
    ang = (Ll * f_) / r0_; dirf = nrm(Drd * np.cos(ang)[:, None] + tng * np.sin(ang)[:, None]); rad = r0_ + (rtip - r0_) * f_
    ctr = pc + dirf * rad[:, None]; half = (Wl / 2) * float(np.interp(f_, [0, 1 / 3, 2 / 3, 1], P["pom_tuft_prof"]))   # spindle: narrow root, no straight root edge
    Vt += [ctr - Wd * half[:, None], ctr + Wd * half[:, None]]
    col_f = (Rcol[None] * max(0.0, 1 - 2 * f_) + Mcol[None] * (1 - abs(2 * f_ - 1))) * gain[:, None] + tipc * max(0.0, 2 * f_ - 1)
    if PATG is not None:   # r2: strand colour = the radial clump pattern at the strand point x the pole -> rim base colour
        tq_ = np.arccos(np.clip(dirf @ vpc, -1, 1)) / (math.pi / 2); aq_ = np.arctan2(dirf @ q2, dirf @ q1); kq_ = np.clip(tq_, 0, 1)[:, None]
        cb_ = s2l(P["pom_core_pole"])[None] * (1 - kq_) + s2l(P["pom_core_rim"])[None] * kq_; st_ = P["pom_pat"]["strand"]
        col_f = cb_ * patv(aq_, tq_)[:, None] * gain[:, None] * (st_[0] + (st_[1] - st_[0]) * f_)
    Ct += [col_f, col_f]; Nt += [nrm(dirf - Wd * P["pom_tuft_round"] + vpc[None] * 0.15), nrm(dirf + Wd * P["pom_tuft_round"] + vpc[None] * 0.15)]   # rounded tuft shading
    UVt += [np.c_[np.where(flip, uB, uA), np.full(NCL, f_)], np.c_[np.where(flip, uA, uB), np.full(NCL, f_)]]
Vt = np.stack(Vt, 1); dv_ = Vt - pc; rn_ = np.linalg.norm(dv_, axis=2, keepdims=True); Vt = pc + dv_ * np.minimum(1.0, Rp * P["pom_rmax"] / rn_)
Ct, Nt, UVt = np.stack(Ct, 1), np.stack(Nt, 1), np.stack(UVt, 1); K_ = 2 * (NSEG + 1)
Ft = [(i * K_ + 2 * s_, i * K_ + 2 * s_ + 1, i * K_ + 2 * s_ + 3, i * K_ + 2 * s_ + 2) for i in range(NCL) for s_ in range(NSEG)]
pom.add(Vt.reshape(-1, 3), Ft, UVt.reshape(-1, 2), np.clip(Ct.reshape(-1, 3), 0, 1), Nt.reshape(-1, 3)); NTF = NCL
if P["pom_rim_cards"]:   # soft halo: fine strands lying along the outline, clamped inside pom_rim_rmax * Rp
    Dr = nrm(rng.normal(size=(P["pom_rim_cards"] * 4, 3))); fr_ = np.abs(Dr @ vpc); Dr = Dr[fr_ < 0.5][:P["pom_rim_cards"]]
    rr0 = pc + Dr * (Rp * rng.uniform(*P["pom_rim_r"], len(Dr)))[:, None]
    ta_ = nrm(-(vpc[None] - (Dr @ vpc)[:, None] * Dr) + 1e-9); bt_ = np.radians(P["pom_rim_tilt_deg"]); Drc = nrm(np.cos(bt_) * Dr + np.sin(bt_) * ta_ + rng.normal(size=Dr.shape) * 0.10)
    pom.cards(rr0, Drc, perp(Drc), Rp * rng.uniform(*P["pom_rim_len"], len(Dr)), Rp * rng.uniform(*P["pom_rim_w"], len(Dr)),
              np.tile(Tcol * P["pom_halo_gain"][0], (len(Dr), 1)), np.tile(np.clip(Tcol * P["pom_halo_gain"][1], 0, 1), (len(Dr), 1)), nrm(Dr + vpc[None] * 0.3), *P["pom_rim_uv"], P["rim_taper"])
    dv_ = pom.V[-1] - pc; rn_ = np.linalg.norm(dv_, axis=1, keepdims=True); pom.V[-1] = pc + dv_ * np.minimum(1.0, Rp * P["pom_rim_rmax"] / rn_)
POM = pbuild(pom, "MU2_Pom"); INFO["pom"] = {"centre_px": proj(pc)[0].round(1).tolist(), "depth": pdep, "R_m": Rp, "tufts": NTF, "apex_px": proj(apex)[0].round(1).tolist(), "tris": sum(len(f.vertices) - 2 for f in POM.data.polygons)}
log("pom", INFO["pom"])
def anchor(px, py):
    hit = bvh_body.ray_cast(Vector((0, 0, 0)), Vector(ray_px(px, py)), 10.0)
    if hit[0] is not None:
        hp, hn = np.array(hit[0][:]), np.array(hit[1][:]); hn = -hn if hn @ hp > 0 else hn; return hp, hn, True
    best = None
    for z in np.arange(1.5, 2.8, 0.01):
        q_ = ray_px(px, py) * z / -ray_px(px, py)[2]; nr0 = bvh_body.find_nearest(Vector(q_))
        if nr0[0] is not None and (best is None or nr0[3] < best[0]): best = (nr0[3], q_, nrm((q_ - np.array(nr0[0][:]))[None])[0])
    return best[1], best[2], False
def plush_ball(name, px, py, rx_px, ry_px, sink, core, col_srgb, ncards, clen=(0.22, 0.34)):
    hp, hn, hit = anchor(px, py); dep = -hp[2]; rx, ry = px2len(rx_px * core, dep), px2len(ry_px * core, dep); rz = (rx + ry) / 2 * 0.9
    c = hp + hn * rz * (1 - sink); c = shift(c, np.array([[px, py]]) - proj(c))[0]
    prt = Part(); col = s2l(col_srgb); Vball, Nball = prt.ball(c, [rx, ry, rz], col)
    dd = nrm(rng.normal(size=(ncards * 3, 3))); pp = c + dd * np.array([rx, ry, rz]); vv_ = nrm(-pp); fc_ = np.abs((dd * vv_).sum(1))
    keep = (fc_ < P["puff_rim_facing"]) | (rng.random(len(dd)) < P["puff_front_frac"]); dd, pp, vv_ = dd[keep][:ncards], pp[keep][:ncards], vv_[keep][:ncards]
    comb_ = nrm(np.cross(dd, rng.normal(size=dd.shape))); Dc = nrm(dd * P["puff_lift"] + comb_ * (1 - P["puff_lift"])); r_m = (rx + ry) / 2
    prt.cards(pp - dd * 0.002, Dc, nrm(np.cross(dd, Dc)), r_m * rng.uniform(*clen, len(dd)), r_m * rng.uniform(0.10, 0.16, len(dd)),
              np.tile(col * 0.97, (len(dd), 1)), np.tile(np.clip(col * 1.12, 0, 1), (len(dd), 1)), nrm(dd + P["card_normal_cam"] * vv_), *P["puff_uv"], P["puff_taper"])
    o = pbuild(prt, name); INFO[name] = {"centre_px": proj(c)[0].round(1).tolist(), "radii_m": [rx, ry, rz], "hit_body": bool(hit), "cards": len(dd)}; log(name, INFO[name]); return o
tpx, tpy, tpr = P["tail_px"]; TAIL = plush_ball("MU2_Tail", tpx, tpy, tpr, tpr, P["tail_sink"], P["tail_core"], P["tail_srgb"], P["tail_cards"], P["tail_card_len"])
fpx, fpy, frx, fry = P["foot_px"]; FOOT = plush_ball("MU2_Foot", fpx, fpy, frx, fry, P["foot_sink"], P["foot_core"], P["foot_srgb"], P["foot_cards"], P["foot_card_len"])
for o in (FUR, POM, TAIL, FOOT, HAT) + ((LB,) if P.get("body_no_shadow") else ()):   # r2: optional no body self-shadow (its hard edge made the dark block under the cuff); r1: the hat casts no shadow (Unity it435 shows none; the contact shadow is painted into the body albedo)
    try: o.visible_shadow = False
    except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=BL + "mu2_build.blend", compress=True); log("saved blend")
# ------------------------------------------------------------------ 9. final masks (solid parts) -> IoU vs HIS
lab = mask_render([(LB, (1, 0, 0)), (FOOT, (1, 0, 0)), (TAIL, (1, 0, 0)), (HAT, (0, 1, 0)), (POM, (0, 0, 1))], REN + "MU2_mask.png")
pm = lab == 3; hp_ = np.hypot(xx - PCX, yy - PCY) <= PCR
INFO["final_iou"] = dict(ious(lab), pom=round(float((pm & hp_).sum() / max(1, (pm | hp_).sum())), 4), all=round(float(((lab > 0) & (HL > 0)).sum() / max(1, ((lab > 0) | (HL > 0)).sum())), 4))
log("final IoU", INFO["final_iou"])
def band_mask():
    cols = {"body": (1, 0, 0), "cuff": (0, 1, 0), "stripe": (0, 0, 1), "crown": (1, 1, 0), "pom": (0, 1, 1)}; mats = {}
    for k_, c_ in cols.items(): m_ = bpy.data.materials.new("MASK_" + k_); m_.diffuse_color = (c_[0], c_[1], c_[2], 1); mats[k_] = m_
    hc = HAT.copy(); hc.data = HAT.data.copy(); sc.collection.objects.link(hc); hc.data.materials.clear()
    for k_ in ("cuff", "stripe", "crown"): hc.data.materials.append(mats[k_])
    vm_ = (VF[:-1] + VF[1:]) / 2; rowband = np.where(vm_ < vsb, 0, np.where(vm_ < vst, 1, 2)); fi_ = np.r_[np.repeat(rowband, NU), np.full(NU, 2)]
    hc.data.polygons.foreach_set("material_index", fi_.astype(np.int32)); hc.data.update()
    objs = [(LB, "body"), (FOOT, "body"), (TAIL, "body"), (POM, "pom")]; saved_ = {}
    for o_, k_ in objs: saved_[o_.name] = [sl.material for sl in o_.material_slots]; o_.data.materials.clear(); o_.data.materials.append(mats[k_])
    sh = sc.display.shading; sh.color_type = "MATERIAL"
    lab_ = mask_render([(LB, None), (FOOT, None), (TAIL, None), (hc, None), (POM, None)], REN + "MU2_bandmask.png", "MATERIAL")
    im = bpy.data.images.load(REN + "MU2_bandmask.png"); a_ = np.empty(W0 * H0 * 4, np.float32); im.pixels.foreach_get(a_); bpy.data.images.remove(im); a_ = a_.reshape(H0, W0, 4)[::-1] > 0.5
    L_ = np.zeros((H0, W0), np.uint8); r_, g_, b_ = a_[..., 0], a_[..., 1], a_[..., 2]
    L_[r_ & ~g_ & ~b_] = 5; L_[~r_ & g_ & ~b_] = 4; L_[~r_ & ~g_ & b_] = 3; L_[r_ & g_ & ~b_] = 2; L_[~r_ & g_ & b_] = 1
    for o_, k_ in objs:
        o_.data.materials.clear()
        for m_ in saved_[o_.name]: o_.data.materials.append(m_)
    bpy.data.objects.remove(hc, do_unlink=True); sh.color_type = "OBJECT"
    res = {}
    for nm_, lv in (("pom", 1), ("crown", 2), ("stripe", 3), ("cuff", 4)):
        A_, B_ = L_ == lv, HL == lv; res[nm_] = round(float((A_ & B_).sum() / max(1, (A_ | B_).sum())), 4)
    st_ = L_ == 3; hs_ = []
    for x_ in (360, 400, 440, 480, 520, 560, 590, 600, 620, 640, 650, 680):
        mine = np.nonzero(st_[:, x_])[0]; his_ = np.nonzero(HL[:, x_] == 3)[0]
        hs_.append([x_, [int(mine.min()), int(mine.max())] if len(mine) else None, [int(his_.min()), int(his_.max())] if len(his_) else None])
    cb_ = []
    for x_ in (400, 460, 520, 580, 640, 700):
        mine = np.nonzero(L_[:, x_] == 4)[0]; his_ = np.nonzero(HL[:, x_] == 4)[0]
        cb_.append([x_, int(mine.max()) if len(mine) else None, int(his_.max()) if len(his_) else None])
    res["stripe_rows_x_mine_his"] = hs_; res["cuff_bottom_x_mine_his"] = cb_; return res
INFO["band_iou"] = band_mask(); log("band IoU", INFO["band_iou"])
# ------------------------------------------------------------------ 10. Eevee renders: locked camera 2x RGBA (mascot box) + turnaround
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = P["eevee_samples"]
except Exception: pass
sc.camera = CAMO; sc.render.resolution_x, sc.render.resolution_y = W0, H0; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
x0, y0, x1, y1 = 290, 170, 900, 810; sc.render.resolution_percentage = 200; sc.render.use_border = True; sc.render.use_crop_to_border = False
sc.render.border_min_x, sc.render.border_max_x = x0 / W0, x1 / W0; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H0, 1 - y0 / H0
sc.view_settings.exposure = P["preview_exposure"]; sc.render.filepath = REN + "MU2_locked_2x.png"; bpy.ops.render.render(write_still=True); log("locked render"); sc.view_settings.exposure = 0
sc.render.use_border = False; sc.render.resolution_percentage = 100
if P["render_turn"]:
    T = Matrix(REG["matrix_world_model_to_cam"]); Rn = T.to_3x3().normalized(); upw = Vector(UP); c_w = Vector(cB)
    tc = bpy.data.cameras.new("TurnCam"); tc.lens = 70; tco = bpy.data.objects.new("TurnCam", tc); sc.collection.objects.link(tco); sc.camera = tco
    sc.render.resolution_x = sc.render.resolution_y = 640; sc.render.film_transparent = False
    def look_at(pos_, target, upv):
        z = (pos_ - target).normalized(); x = upv.cross(z).normalized(); y = z.cross(x)
        return Matrix(((x[0], y[0], z[0], pos_[0]), (x[1], y[1], z[1], pos_[1]), (x[2], y[2], z[2], pos_[2]), (0, 0, 0, 1)))
    lights = [o for o in sc.objects if o.type == "LIGHT"]; saved = {o.name: o.matrix_world.copy() for o in lights}
    wbg = next(n_ for n_ in sc.world.node_tree.nodes if n_.type == "BACKGROUND"); wbg.inputs[0].default_value = (0.45, 0.45, 0.47, 1)
    for nm, dm in (("front", Vector((0, -1, 0.12))), ("side", Vector((1, 0, 0.12))), ("rear", Vector((0, 1, 0.18)))):
        dw = (Rn @ dm.normalized()).normalized(); pos_ = c_w + dw * 3.3; tco.matrix_world = look_at(pos_, c_w + upw * 0.12, upw); side = upw.cross(dw).normalized()
        for i, o in enumerate(lights):
            offs = [(dw + side * 0.9 + upw * 0.8), (dw - side * 1.0 + upw * 0.2), (-dw + upw * 0.9 + side * 0.3)][i % 3]; o.matrix_world = look_at(c_w + offs.normalized() * 2.5, c_w, upw)
        sc.render.filepath = REN + "MU2_TURN_" + nm + ".png"; bpy.ops.render.render(write_still=True); log("turn", nm)
    for o in lights: o.matrix_world = saved[o.name]
    sc.camera = CAMO
# ------------------------------------------------------------------ 11. export (O3 conventions: g03 model space minus the v4 pivots, same fit matrix)
MX = np.array(V4["blender"]["fit_matrix_world_model_to_cam"]); MXi = np.linalg.inv(MX); piv4 = {p_["name"]: p_["pivot_model"] for p_ in V4["parts"]}
MAP = [("O3_Body", LB, "O3_Body", "body", "VRM_MU2_Body (URP Lit): MU2_Body_albedo.png + MU2_Body_normal.png"),
       ("O3_BodyFur", FUR, "O3_Body", "body", "VRM_MU2_FurCard: MU2_Fur_atlas.png x vertex colour Col (sRGB), alpha clip, no specular, no shadow casting"),
       ("O3_Hat", HAT, "O3_Hat", "hat (or head)", "VRM_MU2_Hat (URP Lit): MU2_Hat_albedo.png + MU2_Hat_normal.png + MU2_Hat_ao.png, no tiling"),
       ("O3_Pom", POM, "O3_Pom", "hat (or hat_tip / pompom)", "VRM_MU2_FurCard (same as body fur): solid tuft cones use the opaque streak region, stray fibres the strand region"),
       ("O3_Tail", TAIL, "O3_Tail", "tail", "VRM_MU2_FurCard: solid core (u .95) + short fringe cards"),
       ("O3_Foot", FOOT, "O3_Foot", "foot (screen-right)", "VRM_MU2_FurCard: solid core (u .95) + short fringe cards")]
parts_json = []
for pn, o, pv, bone, matn in MAP:
    Vc = mesh_np(o); bx = proj(Vc); bx = [int(bx[:, 0].min()), int(bx[:, 1].min()), int(bx[:, 0].max()), int(bx[:, 1].max())]
    piv = np.array(piv4[pv]); M = Matrix.Translation(Vector(-piv)) @ Matrix(MXi.tolist())
    ex = o.copy(); ex.data = o.data.copy(); ex.name = pn; sc.collection.objects.link(ex); ex.data.transform(M); ex.matrix_world = Matrix.Identity(4)
    for x in sc.objects: x.select_set(False)
    ex.select_set(True); bpy.context.view_layer.objects.active = ex
    kw = dict(filepath=AS + pn + ".fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
              bake_space_transform=True, mesh_smooth_type="FACE", path_mode="STRIP", use_mesh_modifiers=True)
    try: bpy.ops.export_scene.fbx(colors_type="SRGB", **kw)
    except TypeError: bpy.ops.export_scene.fbx(**kw)
    tris = sum(len(pp.vertices) - 2 for pp in o.data.polygons)
    parts_json.append({"name": pn, "file": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU2/" + pn + ".fbx", "tris": tris, "verts": len(o.data.vertices), "bone": bone,
                       "pivot_model": [float(x) for x in piv], "box_px_locked_projected": bx, "box_px_visible": bx, "material": matn})
    bpy.data.objects.remove(ex, do_unlink=True); log("EXPORTED", pn, tris, bx)
INFO["tris_total"] = sum(p_["tris"] for p_ in parts_json)
PJ = {"label": "MU2 (blender:mu2-build 2026-12-04): clone step 2 of HIS approved mascot - new ribbed knit hat (V-stitch maps), MU1 body warped onto HIS outline with a rim fringe only, radial tuft pom, plush tail + foot",
      "created_by": "Tools/Blender/scripts/vr_s1/mascot_mu2/mu2_build.py (+ mu2_targets.py, mu2_prep.py, mu2_post.py)",
      "units": V4["units"], "source": "MU1 (Tools/Blender/work/mascot_mu1/mu1_build.blend, read only) + HIS part labels Captures/meshy_1204/mu2/measure/his_parts.png",
      "work_files": ["Tools/Blender/work/mascot_mu2/mu2_build.blend"], "replaces": "Mascot_O3v4 / MU1 O3_Body, O3_Hat, O3_Pom, O3_Tail, O3_Foot (+ O3_BodyFur = rim fringe only); no O3_Arm (arm is part of O3_Body)",
      "parts": parts_json, "blender": {"camera": {"fx": FX, "fy": FY, "cy": CY, "w": W0, "h": H0}, "fit_matrix_world_model_to_cam": V4["blender"]["fit_matrix_world_model_to_cam"],
      "note": "no hat_fit block on purpose: the v4 lip_pull / rib_smooth hat options must stay OFF for MU2"}, "mu2": INFO}
json.dump(PJ, open(AS + "O3_PARTS.json", "w"), indent=1, default=float); json.dump(INFO, open(OD + "mu2_build_info.json", "w"), indent=1, default=float)
bpy.ops.wm.save_as_mainfile(filepath=BL + "mu2_build.blend", compress=True)
if P.get("debug_tex_render"):   # r2 diagnosis: body albedo / normal map seen flat from the locked camera
    try:
        nts = LB.data.materials[0].node_tree
        for nm_, fn_ in (("MU2_Body_albedo", "MU2_debug_albedo.png"), ("MU2_Body_normal", "MU2_debug_normal.png")):
            nts.nodes.active = next(n for n in nts.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name == nm_); mask_render([(LB, None)], REN + fn_, ctype="TEXTURE")
        log("debug tex renders")
    except Exception as ex: log("debug tex render failed", ex)
print("DONE mu2_build tris", INFO["tris_total"], "iou", INFO.get("final_iou"), "%.0fs" % (time.time() - t0))
