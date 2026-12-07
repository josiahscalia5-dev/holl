# VR_S1 opening - FOLDED TOWELS v3 (specialist B2, recon batch 2, lead 4aa64a05): t2c read as ONE SLAB in Unity (w8_recon). v3 = the same
# canonical space / placements / fit as v2 (towels_v2_folded.py, kept untouched) with each towel made to read SEPARATELY at the compare camera:
# a small air gap + dark lavender contact shadow between the layers, larger staggered offsets (pale-cyan towel peeks out further left, top pink
# shifted right), the rounded FOLD ROLL at the screen-left end with visible fold-layer grooves (two thin darker lines along the roll + layer lines
# on the end cap), stronger per-towel form shading (lit top, mid front, dark underside).
# VR_S1 opening - FOLDED TOWELS v2 above the golden door (specialist B, recon batch 1, lead 4aa64a05, owner brief 2026-12-06 21:25:
# "Actual folded fabric geometry. Pink and pale blue layers ... Rounded fabric edges. Fabric thickness. Soft textile texture. Positioning and
# proportions. Surrounding white foam. Do not substitute a simple rectangular block for realistic folded towels.").
# His approved frame / still (portal-top towels, 1536 box x 1022-1125, y 3-75): THREE folded towels seen from the front-left and slightly below -
# top PINK towel with a pale WHITE band across its left third, a thin pale-CYAN towel peeking out to the LEFT, a thicker PINK towel below;
# the rounded FOLD ROLLS face screen-left, the other ends sink into white foam on the right.
# Construction (procedural, no credits): each towel = a stadium (pill) cross-section in the length-thickness plane (full fold roll radius =
# half thickness) extruded through the depth with rounded depth edges, slightly bulged top, terry irregularity (fine normal displacement +
# vertex-colour noise), his colours per layer with baked soft top light / contact shade (the towels do not move); per-layer offsets.
# Same canonical object space / pivot convention as VR_TowelG1_m1 (towels1206_build.py: Unity local = (-x, z, -y), base at z 0), solved so the
# EXISTING PLACE PortalTop (pos 0.9781 2.7792 15.4897, yaw 160, scale 0.6 0.62 0.6) lands on his box at the locked compare camera.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/towels_v2_folded.py towels_v2_<tag>   (env TV2_TAG, TV2_EXPORT=1)
import bpy, json, math, os, time
import numpy as np
from mathutils import Matrix, Vector

T0 = time.time()
ROOT = "C:/Users/josia/thanksgiving"
OUT = ROOT + "/Captures/full_1206/recon_2125/batch2/b/towels"
ASSET = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/TowelsV3"
TAG = os.environ.get("TV3_TAG", "t3a")
DO_EXPORT = os.environ.get("TV3_EXPORT", "1") == "1"
BOX = json.loads(os.environ.get("TV2_BOX", "[1022, 1125, 3, 75]"))          # his towel box at 1536x864 (x0, x1, y0, y1)
os.makedirs(OUT, exist_ok=True); os.makedirs(ASSET, exist_ok=True)
rng = np.random.default_rng(1206)

C = np.array([2.2306, 1.0332, 7.8895]); LOOK = np.array([-2.0254, 1.0332, 16.9385])
FWD = (LOOK - C) / np.linalg.norm(LOOK - C); RIGHT = np.array([FWD[2], 0.0, -FWD[0]]); RIGHT /= np.linalg.norm(RIGHT); UP = np.array([0.0, 1.0, 0.0])
Bm = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])      # Unity -> Blender


def proj(P):
    d = P - C; z = d @ FWD
    return 768 + (d @ RIGHT) / z * 25 / 36 * 1536, 864 * (0.5 - ((d @ UP) / z) * 25 / 20.25 - 0.13), z


def Ry(t):
    t = math.radians(t); return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def nrm_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


PLACES = {"PortalTop": dict(pos=[0.9781, 2.7792, 15.4897], yaw=160, scale=[0.6, 0.62, 0.6]),
          "PhoneP1": dict(pos=[5.42, 3.736, 17.98], yaw=168, scale=[0.62, 0.42, 0.62]),
          "PhoneP3": dict(pos=[7.05, 5.189, 18.45], yaw=196, scale=[0.6, 0.5, 0.6])}


def can_to_unity(V, P):
    Vl = np.stack([-V[:, 0], V[:, 2], -V[:, 1]], 1)
    return (Vl * np.array(P["scale"])) @ Ry(P["yaw"]).T + np.array(P["pos"])


def unity_to_can(W, P):
    Vl = ((np.asarray(W, float) - np.array(P["pos"])) @ Ry(P["yaw"])) / np.array(P["scale"])
    return np.stack([-Vl[..., 0], -Vl[..., 2], Vl[..., 1]], -1)


# ------------------------------------------------------------------ design frame: u = long axis (+ = screen right), v = toward camera, z up
PT_ = PLACES["PortalTop"]
cam_can = unity_to_can(C[None], PT_)[0]
vdir = cam_can[:2] / np.linalg.norm(cam_can[:2])
udir = np.array([vdir[1], -vdir[0]])
# +u must go screen-right
p0 = can_to_unity(np.array([[0, 0, 0.5], [udir[0], udir[1], 0.5]]), PT_); xs = proj(p0)[0]
if xs[1] < xs[0]:
    udir = -udir
print("CHECK camera in canonical", cam_can.round(2).tolist(), "vdir", vdir.round(3).tolist(), "udir", udir.round(3).tolist())


def _c(*v):
    return np.array(v, float) / 255.0


PINK = [_c(206, 112, 170), _c(240, 142, 200), _c(252, 188, 228)]       # shadow / mid / highlight (his frame + approved still)
PINK2 = [_c(198, 104, 162), _c(234, 134, 192), _c(250, 180, 222)]
CYAN = [_c(118, 172, 204), _c(168, 222, 236), _c(218, 246, 251)]
WHITE = [_c(214, 190, 222), _c(250, 232, 246), _c(255, 248, 254)]


def towel(L, D, T, uoff, voff, z0, bulge, band=None, crease=False):
    """one folded towel: stadium cross-section (u, z) radius T/2 extruded along v with rounded depth edges rv"""
    a = L / 2; r = T / 2; rv = min(0.38 * T, D / 4)
    NS, NW = 64, 22
    # stadium perimeter param: straight top, round right, straight bottom, round left (the FOLD ROLL, screen-left)
    per = 2 * (L - 2 * r) + 2 * math.pi * r
    s = (np.arange(NS) / NS) * per
    U = np.zeros(NS); Z = np.zeros(NS); NU = np.zeros(NS); NZ = np.zeros(NS)
    l1 = L - 2 * r
    for k, sv in enumerate(s):
        if sv < l1:                                   # top, left -> right
            U[k], Z[k], NU[k], NZ[k] = -a + r + sv, r, 0, 1
        elif sv < l1 + math.pi * r:                   # right end
            th = (sv - l1) / r; U[k], Z[k], NU[k], NZ[k] = a - r + r * math.sin(th), r * math.cos(th), math.sin(th), math.cos(th)
        elif sv < 2 * l1 + math.pi * r:               # bottom, right -> left
            U[k], Z[k], NU[k], NZ[k] = a - r - (sv - l1 - math.pi * r), -r, 0, -1
        else:                                         # left end = fold roll
            th = (sv - 2 * l1 - math.pi * r) / r; U[k], Z[k], NU[k], NZ[k] = -a + r - r * math.sin(th), -r * math.cos(th), -math.sin(th), -math.cos(th)
    # depth with rounded edges: inset of the section along its normal near the v ends
    w = np.linspace(-1, 1, NW)
    vv = w * (D / 2)
    edge = np.clip(np.abs(vv) - (D / 2 - rv), 0, None)
    inset = rv - np.sqrt(np.maximum(rv * rv - edge * edge, 0))
    P = np.zeros((NW, NS, 3)); N = np.zeros((NW, NS, 3))
    for i_ in range(NW):
        P[i_, :, 0] = U - NU * inset[i_]; P[i_, :, 2] = Z - NZ * inset[i_]; P[i_, :, 1] = vv[i_]
        dv = np.sign(vv[i_]) * edge[i_] / max(rv, 1e-6)
        N[i_, :, 0] = NU * math.sqrt(max(1 - dv * dv, 0)); N[i_, :, 2] = NZ * math.sqrt(max(1 - dv * dv, 0)); N[i_, :, 1] = dv
    N = nrm_rows(N)
    # top bulge (soft fabric), slight sag of the bottom, crease groove across the front face (bottom towel)
    top = N[..., 2] > 0.3
    P[..., 2] += np.where(top, bulge * (1 - (P[..., 0] / a) ** 2) * (1 - (P[..., 1] / (D / 2)) ** 4), 0.0)
    if crease:
        g = np.exp(-((P[..., 2] - 0.0) / (0.12 * T)) ** 2) * np.clip(N[..., 1], 0, 1) * np.clip(1 - np.abs(N[..., 2]), 0, 1)
        P -= N * (0.05 * T * g)[..., None]
    # terry: fine irregular normal displacement (vertex noise smoothed once along both directions)
    nz = rng.normal(0, 1, (NW, NS)); nz = (nz + np.roll(nz, 1, 1) + np.roll(nz, -1, 1)) / 3
    nz[1:-1] = (nz[1:-1] + nz[:-2] + nz[2:]) / 3
    P += N * (0.006 * T * nz)[..., None]
    # colours: base by layer, soft top-front light, darker underside / contact, per-vertex terry value noise, white band
    base = np.empty((NW, NS, 3)); col3 = band
    Ld = nrm_rows(np.array([[-0.25, 0.55, 0.8]]))[0]                 # light from up-front-left (design frame u, v, z)
    lam = np.clip((N * Ld).sum(-1), -1, 1)
    sh = np.where(lam > 0, 0.5 + 0.5 * lam, 0.5 + 0.35 * lam)
    for i_ in range(NW):
        for k in range(NS):
            st = col3
            q = sh[i_, k]
            c = st[0] + (st[1] - st[0]) * np.clip(q / 0.75, 0, 1) if q < 0.75 else st[1] + (st[2] - st[1]) * ((q - 0.75) / 0.25)
            base[i_, k] = c
    contact = np.clip((P[..., 2] + r) / (0.30 * T), 0, 1) ** 0.55 * 0.40 + 0.60          # v3: dark contact band at each towel's underside
    base *= contact[..., None]
    base = base * (1 - 0.35 * (1 - contact[..., None]) * np.array([0.35, 0.5, 0.0]))      # ... tinted lavender (less red / green)
    # v3: fold-layer grooves on the screen-left roll: two thin darker lines along the roll + layer lines on the end caps
    endL = NU[None, :] < -0.2
    th = np.arctan2(-NZ, -NU)[None, :] * np.ones((NW, 1))
    groove = np.exp(-((th - 0.55) / 0.10) ** 2) + np.exp(-((th + 0.45) / 0.10) ** 2)
    base *= (1 - 0.28 * np.where(endL, groove, 0.0))[..., None]
    zl = (P[..., 2] / max(r, 1e-6))
    capw = np.clip(np.abs(N[..., 1]), 0, 1) ** 2
    layer = np.exp(-((zl - 0.33) / 0.09) ** 2) + np.exp(-((zl + 0.33) / 0.09) ** 2)
    base *= (1 - 0.22 * capw * layer)[..., None]
    base *= (1 + 0.05 * rng.normal(0, 1, (NW, NS)))[..., None]
    P[..., 0] += uoff; P[..., 1] += voff; P[..., 2] += z0 + r
    # quads -> tris (wrap along s), caps at v ends (fan to the centre)
    V = P.reshape(-1, 3); Cc = base.reshape(-1, 3)
    i, k = np.meshgrid(np.arange(NW - 1), np.arange(NS), indexing='ij')
    a0 = (i * NS + k).ravel(); a1 = (i * NS + (k + 1) % NS).ravel(); b0 = a0 + NS; b1 = a1 + NS
    Tt = [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]
    extra_v, extra_c = [], []
    for ring_i, sgn in ((0, -1.0), (NW - 1, 1.0)):
        ring = P[ring_i]; spine = ring.copy()
        spine[:, 0] = np.clip(ring[:, 0], uoff - a + r, uoff + a - r); spine[:, 2] = z0 + r                      # t2c: top + bottom halves meet on the spine (t2b left a 0.3 r slit)
        prev = ring_i * NS + np.arange(NS)
        for f in (0.66, 0.33, 0.0):
            pts = spine + (ring - spine) * f
            pts[:, 1] += sgn * 0.035 * T * (1 - f) ** 0.5           # soft fabric bulge of the front / back face
            idx0 = len(V) + len(extra_v); extra_v += list(pts); extra_c += list(base[ring_i] * (1.0 if sgn > 0 else 0.92))
            cur = idx0 + np.arange(NS); kk = np.arange(NS)
            Tt.append(np.stack([prev, prev[(kk + 1) % NS], cur[(kk + 1) % NS]], 1)); Tt.append(np.stack([prev, cur[(kk + 1) % NS], cur], 1))
            prev = cur
    V = np.concatenate([V, np.array(extra_v)]); Cc = np.concatenate([Cc, np.array(extra_c)])
    T_ = np.concatenate(Tt)
    # orientation: outward = away from the towel centre
    cen = np.array([uoff, voff, z0 + r])
    fn = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]); fc = V[T_].mean(1)
    flip = (fn * (fc - cen)).sum(1) < 0; T_[flip] = T_[flip][:, [0, 2, 1]]
    return V, Cc, T_, (U, P)


def stack():
    parts = []
    # bottom pink (thick, a crease across its front), thin pale-cyan towel peeking out LEFT, top pink with a WHITE band on its left third
    V1, C1, T1, _ = towel(1.00, 0.66, 0.265, 0.00, 0.00, 0.000, 0.016, band=PINK2, crease=True)
    V2, C2, T2, _ = towel(0.93, 0.62, 0.100, -0.115, 0.022, 0.277, 0.006, band=CYAN)          # v3: air gap 0.012, peeks out further left
    V3, C3, T3, _ = towel(0.88, 0.63, 0.250, 0.035, -0.015, 0.389, 0.020, band=PINK)          # v3: gap 0.012, staggered right
    # white band across the top towel: u in [-0.27, -0.12] (his approved still: 23-38 % of the towel length from the left fold)
    ub = V3[:, 0] - 0.035 + 0.010
    wb = np.clip(1 - np.abs((ub - (-0.18)) / 0.085) ** 3, 0, 1)
    shade = C3 / np.maximum(_c(232, 128, 188)[None], 1e-3)
    lum = np.clip(shade.mean(1, keepdims=True), 0.6, 1.2)
    C3 = C3 * (1 - wb[:, None]) + (WHITE[1][None] * lum) * wb[:, None]
    off = 0
    for V, Cc, T_ in ((V1, C1, T1), (V2, C2, T2), (V3, C3, T3)):
        parts.append((V, Cc, T_ + off)); off += len(V)
    V = np.concatenate([p[0] for p in parts]); Cc = np.concatenate([p[1] for p in parts]); T_ = np.concatenate([p[2] for p in parts])
    return V, Cc, T_


Vd, Cd, Td = stack()                                    # design frame (u, v, z)
R2 = np.array([[udir[0], vdir[0], 0], [udir[1], vdir[1], 0], [0, 0, 1.0]])


def design_to_can(Vd_, s, o):
    return (Vd_ * s) @ R2.T + o


# fit uniform scale s + canonical offset o so the PortalTop projection fills his box (x0..x1 width, y0..y1)
s = 1.0; o = np.array([0.0, 0.0, 0.0])
for it in range(30):
    W_ = can_to_unity(design_to_can(Vd, s, o), PT_); px, py, z = proj(W_)
    s *= (BOX[1] - BOX[0]) / (px.max() - px.min())
    W_ = can_to_unity(design_to_can(Vd, s, o), PT_); px, py, z = proj(W_); zm = float(np.median(z))
    dx = ((BOX[0] + BOX[1]) / 2 - (px.max() + px.min()) / 2) / (25 / 36 * 1536) * zm
    dyu = -((BOX[2] + BOX[3]) / 2 - (py.max() + py.min()) / 2) / (25 / 20.25 * 864) * zm
    dW = RIGHT * dx + UP * dyu
    o = o + unity_to_can(np.array(PT_["pos"])[None] + dW[None], PT_)[0] - unity_to_can(np.array(PT_["pos"])[None], PT_)[0]
W_ = can_to_unity(design_to_can(Vd, s, o), PT_); px, py, z = proj(W_)
Vc = design_to_can(Vd, s, o)
fit = {"scale": round(float(s), 4), "offset": o.round(4).tolist(), "px": [round(float(px.min())), round(float(px.max()))],
       "py": [round(float(py.min())), round(float(py.max()))], "his_box": BOX, "dims_can": (Vc.max(0) - Vc.min(0)).round(3).tolist(),
       "min_can": Vc.min(0).round(3).tolist(), "tris": int(len(Td)), "verts": int(len(Vc))}
print("CHECK fit", json.dumps(fit))

# ------------------------------------------------------------------ Blender scene: mesh, holdouts, previews
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new("VR_TowelV3_Stack")
me.vertices.add(len(Vc)); me.vertices.foreach_set("co", np.ascontiguousarray(Vc, np.float32).ravel())
me.loops.add(len(Td) * 3); me.loops.foreach_set("vertex_index", np.ascontiguousarray(Td, np.int32).ravel())
me.polygons.add(len(Td)); me.polygons.foreach_set("loop_start", np.arange(0, len(Td) * 3, 3, dtype=np.int32))
me.update(calc_edges=True)
me.polygons.foreach_set("use_smooth", np.ones(len(Td), bool)); me.update()
li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
KT = np.ones(3)
try:
    KT = np.array(json.load(open(ROOT + "/Captures/full_1206/recon_2125/b/brush/v9a_info.json"))["transfer_k_linear"])
except Exception as e:
    print("CHECK no brush transfer, k = 1", e)
for name, cv in (("Prev", lin(np.clip(Cd, 0, 1))), ("Col", np.clip(lin(np.clip(Cd, 0, 1)) * KT[None], 0, 1))):
    ca = np.ones((len(li), 4), np.float32); ca[:, :3] = cv[li]
    me.color_attributes.new(name, 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", ca.ravel())
ob = bpy.data.objects.new("VR_TowelV3_Stack", me); sc.collection.objects.link(ob)
mat = bpy.data.materials.new("VRM_TowelV3"); me.materials.append(mat)


def nodes_clear(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    return m.node_tree


nt = nodes_clear(mat); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Prev"
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(at.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], o_.inputs[0])
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.view_settings.view_transform = 'Standard'
wd = bpy.data.worlds.new("w"); sc.world = wd
try:
    wd.use_nodes = True
except Exception:
    pass
bg = [n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'][0]; bg.inputs[0].default_value = (0.62, 0.55, 0.78, 1); bg.inputs[1].default_value = 0.8
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
# holdouts = the door rim / casing (as in towels1206_build.py) so the base hidden inside the housing band stays hidden
for f in ("VideoRebuild_S1/DoorV3/VR_DoorV3.fbx", "Projected/Gen1206/Towels/VR_DoorCasingG1.fbx", "VideoRebuild_S1/PortalTunnelV1/VR_PT1_PortalBulbs.fbx"):
    pre = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.fbx(filepath=ROOT + "/Assets/BubbleWashKingdom/Art/" + f)
    except Exception as e:
        print("CHECK holdout import failed", f, e); continue
    for o2 in [o2 for o2 in bpy.data.objects if o2 not in pre]:
        if o2.type != 'MESH':
            continue
        o2.is_holdout = True
        if any(o2.name.startswith(h) for h in ("VRD2_DoorRim", "VRD2_DoorBulbs", "VRD2_DoorLip", "VRDR3_Bulbs")):
            o2.hide_render = True
ob.hide_render = True
cps = []
for k, P in PLACES.items():
    o2 = ob.copy(); sc.collection.objects.link(o2); o2.name = "PV_" + k; o2.hide_render = False
    M = Bm @ Ry(P["yaw"]) @ np.diag(P["scale"]) @ Bm.T      # Bm.T = canonical -> Unity local (-x, z, -y)
    t = Bm @ np.array(P["pos"])
    o2.matrix_world = Matrix(((M[0, 0], M[0, 1], M[0, 2], t[0]), (M[1, 0], M[1, 1], M[1, 2], t[1]), (M[2, 0], M[2, 1], M[2, 2], t[2]), (0, 0, 0, 1)))
    cps.append(o2)
# sanity: the Blender world position of a canonical vertex must equal can_to_unity (Unity) -> B
bpy.context.view_layer.update()
mw = np.array(cps[0].matrix_world); test = (Vc[:5] @ mw[:3, :3].T + mw[:3, 3]); ref = (can_to_unity(Vc[:5], PT_) @ Bm.T)
print("CHECK placement matrix err", float(np.abs(test - ref).max()))


def cam(name, pos, fwd, upv, compare=False, vfov=None):
    cd = bpy.data.cameras.new(name)
    if compare:
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.sensor_height = 20.25; cd.lens = 25.0; cd.shift_y = -0.13 * 20.25 / 36.0
    else:
        cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(vfov)
    cd.clip_start, cd.clip_end = 0.05, 300.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co)
    fwd = fwd / np.linalg.norm(fwd); rg = np.cross(upv, fwd); rg /= np.linalg.norm(rg); u2 = np.cross(fwd, rg)
    rb, ub, bb = Bm @ rg, Bm @ u2, -(Bm @ fwd)
    co.matrix_world = Matrix.Translation(Vector(Bm @ pos)) @ Matrix(((rb[0], ub[0], bb[0]), (rb[1], ub[1], bb[1]), (rb[2], ub[2], bb[2]))).to_4x4()
    return co


def render(path, w, h, co, samples=16):
    sc.camera = co; sc.render.resolution_x, sc.render.resolution_y = w, h
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("PREVIEW", path, round(time.time() - T0, 1))


render(OUT + "/%s_compare_rgba.png" % TAG, 1536, 864, cam("cc", C, FWD, UP, compare=True))
pp = np.array([1.3527, 2.633, 5.6678]); pl = np.array([1.9767, 0.35, 15.3838]); pu = np.array([0.0198, 0.9736, 0.2275])
render(OUT + "/%s_phone_rgba.png" % TAG, 1080, 1920, cam("cp", pp, pl - pp, pu / np.linalg.norm(pu), vfov=70.0), samples=12)
# close-up of the PortalTop stack from a camera on the compare ray (same view direction, 4x closer)
ctrW = can_to_unity(Vc, PT_).mean(0)
dvec = (ctrW - C) / np.linalg.norm(ctrW - C)
render(OUT + "/%s_closeup_rgba.png" % TAG, 900, 640, cam("cz", ctrW - dvec * 1.8, dvec, UP, vfov=30.0), samples=16)
if DO_EXPORT:
    for o2 in list(sc.objects):
        o2.select_set(False)
    nodes_clear(mat); p_ = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); o3 = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(p_.outputs[0], o3.inputs[0])
    me.color_attributes.remove(me.color_attributes["Prev"]); me.color_attributes.active_color = me.color_attributes["Col"]
    ob.hide_render = False; ob.select_set(True); bpy.context.view_layer.objects.active = ob
    path = ASSET + "/VR_TowelV3_%s.fbx" % TAG
    kw = dict(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
              axis_forward='-Z', axis_up='Y', bake_space_transform=True, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
              add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False, colors_type='SRGB')
    try:
        bpy.ops.export_scene.fbx(prioritize_active_color=True, **kw)
    except TypeError:
        bpy.ops.export_scene.fbx(**kw)
    fit["fbx"] = path; print("EXPORTED", path, round(os.path.getsize(path) / 1e6, 2), "MB")
fit["transfer_k"] = KT.round(4).tolist(); fit["udir"] = udir.round(4).tolist(); fit["vdir"] = vdir.round(4).tolist()
json.dump(fit, open(OUT + "/%s_info.json" % TAG, "w"), indent=1)
print("DONE", round(time.time() - T0, 1))
