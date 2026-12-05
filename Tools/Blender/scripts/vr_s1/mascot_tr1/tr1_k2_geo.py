# TR1 build K2 (Blender headless): game meshes from the K1 full-res parts.
#  body (body + arms + feet + tail): Decimate collapse -> <= 25k tris, light Taubin (no flaky lumps), cap of the hidden top opening under the hat
#  hat (crown + stripe + cuff, one welded surface): Decimate collapse, then the stripe is CUT out along TR1's smoothed band edges (level-set cut,
#    crossing vertices shared by both sides = no gap, clean straight-ish band edge), cap of the hidden pom opening
#  fresh Smart UV layouts (few islands, even texel density), custom normals (hat + stripe from the joined surface = no shading step at the band),
#  MikkTSpace tangents for the normal-map bake. Writes Tools/Blender/work/mascot_tr1/tr1_k2.npz (+ cache tr1_k2_dec.npz) and Captures/tripo_1205/build/k2_info.json.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_k2_geo.py tr1_k2
import bpy, json, math, os, time
import numpy as np
R = "C:/Users/josia/thanksgiving/"; WK = R + "Tools/Blender/work/mascot_tr1/"; OUT = R + "Captures/tripo_1205/build/"
t0 = time.time(); INFO = {}
def log(*a): print("CHECK %.0fs" % (time.time() - t0), *a, flush=True)
def nrm(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def new_mesh(name, V, F):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F))
    m.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); m.update(calc_edges=True)
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
def mesh_np(o): m = o.data; V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); return V.reshape(-1, 3).astype(np.float64)
def faces_np(o):
    m = o.data; assert len(m.loops) == 3 * len(m.polygons), "not all triangles"
    L = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", L); return L.reshape(-1, 3).astype(np.int64)
D = np.load(WK + "tr1_k1.npz")
CACHE = WK + "tr1_k2_dec.npz"; TGT = {"body": 24500, "hat": 38000}   # hat + stripe ~40k: lead 13:35 = keep the knit ribs as geometry
# ------------------------------------------------------------------ helpers (numpy only)
def edges_und(F): return np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)
def boundary_directed(F):
    de = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; es = np.sort(de, 1); uk, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True)
    return de[cnt[inv.ravel()] == 1]
def taubin_np(V, F, iters, lam=0.5, mu=-0.53):
    n = len(V); e = edges_und(F); bv = np.zeros(n, bool); bd = boundary_directed(F); bv[bd.ravel()] = True
    deg = np.bincount(e.ravel(), minlength=n).astype(np.float64)[:, None]; fr = (~bv)[:, None]
    for _ in range(iters):
        for f in (lam, mu):
            s = np.zeros_like(V); np.add.at(s, e[:, 0], V[e[:, 1]]); np.add.at(s, e[:, 1], V[e[:, 0]]); V = V + f * (s / np.maximum(deg, 1) - V) * fr
    return V
def dihedral(V, F):    # angle between normals of neighbouring faces (deg), p50 / p90 / p99 = lumpiness of the low mesh
    fn = nrm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); de = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
    fi = np.tile(np.arange(len(F)), 3); es = np.sort(de, 1); o = np.lexsort((es[:, 1], es[:, 0])); es, fi = es[o], fi[o]
    same = np.all(es[1:] == es[:-1], 1); a, b = fi[:-1][same], fi[1:][same]
    ang = np.degrees(np.arccos(np.clip((fn[a] * fn[b]).sum(1), -1, 1))); return [round(float(x), 2) for x in np.percentile(ang, [50, 90, 99])]
def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    return nrm(vn)
def band_s(V, which):
    a, c, e1, e2 = D["band_axis"], D["band_c"], D["band_e1"], D["band_e2"]; curve = D["band_lo"] if which == "lo" else D["band_hi"]; NB = len(curve)
    rel = V - c; h = rel @ a; th = np.arctan2(rel @ e2, rel @ e1); pos = (th + np.pi) / (2 * np.pi) * NB - 0.5
    i0 = np.floor(pos).astype(int) % NB; i1 = (i0 + 1) % NB; fr = pos - np.floor(pos); return h - (curve[i0] * (1 - fr) + curve[i1] * fr)
def cut(V, F, which, eps=0.0005):
    """level-set cut of a triangle mesh along s = 0 (s = band_s); crossing vertices are created once per edge and shared by both sides.
    Vertices closer than eps to the cut are first nudged along the hat axis to |s| = eps (< 0.3 px) so no slivers form."""
    V = V.copy(); s = band_s(V, which); near = np.abs(s) < eps; sg_ = np.where(s >= 0, 1.0, -1.0)
    V[near] += D["band_axis"][None] * (sg_[near] * eps - s[near])[:, None]; s = band_s(V, which); s = np.where(np.abs(s) < 1e-9, 1e-9, s)
    sg = s > 0; allp = sg[F].all(1); alln = (~sg[F]).all(1); cr = ~(allp | alln); Fn = F[~cr]; side_n = sg[Fn[:, 0]]; par_n = np.where(~cr)[0]
    Fc = F[cr]; m = len(Fc); sgc = sg[Fc]; maj = sgc.sum(1) >= 2; lone = np.argmax(sgc != maj[:, None], axis=1); r_ = np.arange(m)
    A_ = Fc[r_, lone]; B_ = Fc[r_, (lone + 1) % 3]; C_ = Fc[r_, (lone + 2) % 3]
    E = np.r_[np.sort(np.stack([A_, B_], 1), 1), np.sort(np.stack([A_, C_], 1), 1)]; uE, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel()
    t = s[uE[:, 0]] / (s[uE[:, 0]] - s[uE[:, 1]]); Pn = V[uE[:, 0]] + t[:, None] * (V[uE[:, 1]] - V[uE[:, 0]]); nb = len(V); iab = nb + inv[:m]; iac = nb + inv[m:]
    F2 = np.r_[Fn, np.stack([A_, iab, iac], 1), np.stack([iab, B_, C_], 1), np.stack([iab, C_, iac], 1)]
    side = np.r_[side_n, sg[A_], maj, maj]; par = np.r_[par_n, np.where(cr)[0], np.where(cr)[0], np.where(cr)[0]]
    return np.r_[V, Pn], F2, side, par, {"crossing_faces": int(m), "new_verts": int(len(uE)), "nudged_verts": int(near.sum()), "t_min": round(float(t.min()), 3)}
def compact(V, F):
    u, inv = np.unique(F, return_inverse=True); return V[u], inv.reshape(-1, 3), u
def components(n, pairs):
    par = np.arange(n)
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a_, b_ in pairs:
        ra, rb = find(a_), find(b_)
        if ra != rb: par[ra] = rb
    return np.array([find(i) for i in range(n)])
def caps(V, F, want):
    """fan caps on boundary loops for which want(loop_vertex_ids, centroid) is True; cap faces use the reversed boundary direction (consistent winding)."""
    bd = boundary_directed(F)
    if not len(bd): return V, F, np.zeros(len(F), bool), []
    vids = np.unique(bd); idx = {v: i for i, v in enumerate(vids)}; comp = components(len(vids), [(idx[a_], idx[b_]) for a_, b_ in bd])
    ecomp = comp[np.array([idx[a_] for a_ in bd[:, 0]])]; newV, newF, rep = [], [], []
    for cc in np.unique(ecomp):
        es = bd[ecomp == cc]; lv = np.unique(es); ctr = V[lv].mean(0)
        if not want(lv, ctr, len(es)): rep.append({"edges": int(len(es)), "capped": False}); continue
        ci = len(V) + len(newV); newV.append(ctr); newF += [(b_, a_, ci) for a_, b_ in es]; rep.append({"edges": int(len(es)), "capped": True})
    if not newV: return V, F, np.zeros(len(F), bool), rep
    V2 = np.r_[V, np.array(newV)]; F2 = np.r_[F, np.array(newF, np.int64)]; capm = np.r_[np.zeros(len(F), bool), np.ones(len(newF), bool)]; return V2, F2, capm, rep
# ------------------------------------------------------------------ voxel remesh (watertight, removes TR1's flake folds that made Blender's decimator
# leave folded slivers: decimated body dihedral p50 17 / p90 110 deg) -> Decimate collapse
VOX = {"body": 0.004, "hat": 0.003}                       # camera units (1 px at 1536 ~ 0.0019): body ~2 px, hat ~1.6 px (keeps the 27-33 px ribs)
def remesh_dec(name, V, F, voxel, target):
    V, F, _, rep = caps(V, F, lambda lv, ctr, ne: True)
    o = new_mesh(name + "_hi", V, F); n0 = len(F)
    r = o.modifiers.new("rm", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.adaptivity = 0.0
    dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.remove(r); old = o.data; o.data = m; bpy.data.meshes.remove(old)
    nrem = len(m.polygons)
    for x in sc.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
    parts = [x for x in sc.objects if x.type == "MESH" and x.name.startswith(name + "_hi")]; o = max(parts, key=lambda x: len(x.data.polygons))
    dropped = sum(len(x.data.polygons) for x in parts if x is not o)
    for x in parts:
        if x is not o: bpy.data.objects.remove(x, do_unlink=True)
    for it in range(4):
        n = len(o.data.polygons); mod = o.modifiers.new("dec", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.use_collapse_triangulate = True
        mod.ratio = min(1.0, target / (2 * n if it == 0 else n) * (0.995 if it == 0 else 0.985))
        tri = o.modifiers.new("tri", "TRIANGULATE")
        dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.remove(mod); o.modifiers.remove(tri); old = o.data; o.data = m; bpy.data.meshes.remove(old); log("decimate", name, it, n, "->", len(m.polygons))
        if len(m.polygons) <= target: break
    out = (mesh_np(o), faces_np(o)); INFO["remesh_" + name] = {"from_tris": n0, "voxel": voxel, "remesh_quads": nrem, "dropped_loose_faces": dropped, "caps_before": len(rep), "to_tris": len(out[1])}
    bpy.data.objects.remove(o, do_unlink=True)
    for mm in list(bpy.data.meshes):
        if mm.users == 0: bpy.data.meshes.remove(mm)
    return out
if os.path.exists(CACHE):
    C = np.load(CACHE); LOW = {k: (C[k + "_V"].astype(np.float64), C[k + "_F"].astype(np.int64)) for k in TGT}; log("decimated meshes from cache")
else:
    LOW = {nm: remesh_dec(nm, D[nm + "_V"].astype(np.float64), D[nm + "_F"].astype(np.int64), VOX[nm], TGT[nm]) for nm in ("body", "hat")}
    np.savez(CACHE, body_V=LOW["body"][0], body_F=LOW["body"][1], hat_V=LOW["hat"][0], hat_F=LOW["hat"][1])
# ------------------------------------------------------------------ body
VB, FB = LOW["body"]; INFO["body_dihedral_deg_p50_p90_p99_decimated"] = dihedral(VB, FB)
ARM = WK + "tr1_k2_arm.npz"
if os.path.exists(ARM):
    A_ = np.load(ARM); assert len(A_["V"]) == len(VB); VB = A_["V"].astype(np.float64); INFO["arm"] = json.load(open(OUT + "k2a_arm.json")).get("chosen")
else: VB = taubin_np(VB, FB, 8)
INFO["body_dihedral_deg_p50_p90_p99_final"] = dihedral(VB, FB); NBv = vnormals(VB, FB)
VB, FB, capB, repB = caps(VB, FB, lambda lv, ctr, ne: True); INFO["body_caps"] = repB
NB_ = np.r_[NBv, np.zeros((len(VB) - len(NBv), 3))]
for i in range(len(NBv), len(VB)):     # cap centre normal = mean of its cap face normals
    fm = capB & np.any(FB == i, 1); NB_[i] = nrm(np.cross(VB[FB[fm, 1]] - VB[FB[fm, 0]], VB[FB[fm, 2]] - VB[FB[fm, 0]]).sum(0))
# ------------------------------------------------------------------ hat: light clean-up, stripe cut, split, pom-hole cap
VH, FH = LOW["hat"]; INFO["hat_dihedral_deg_p50_p90_p99_decimated"] = dihedral(VH, FH); VH = taubin_np(VH, FH, 1)
V1, F1, s1, p1, i1 = cut(VH, FH, "lo"); V2, F2, s2, p2, i2 = cut(V1, F1, "hi"); s1f = s1[p2]
lab = np.where(s2, 2, np.where(s1f, 3, 4)).astype(np.uint8); INFO["stripe_cut"] = {"lo": i1, "hi": i2, "faces_crown_stripe_cuff": [int((lab == k).sum()) for k in (2, 3, 4)]}
NHv = vnormals(V2, F2)                                     # joined surface normals (shared at the band edges)
pc = D["pom_c"]; mh = lab != 3; VHh, FHh, uh = compact(V2, F2[mh]); NHh = NHv[uh]; labh = lab[mh]
VS, FS, us = compact(V2, F2[~mh]); NS = NHv[us]
def want_hat(lv, ctr, ne):
    sl = np.abs(band_s(VHh[lv], "lo")); sh = np.abs(band_s(VHh[lv], "hi"))
    if np.median(np.minimum(sl, sh)) < 0.002: return False      # stripe band edge (shared with O3_HatStripe): never capped
    return ne < 16 or np.linalg.norm(ctr - pc) < 0.25          # pom opening (+ tiny pinholes)
nh0 = len(VHh); VHh, FHh, capH, repH = caps(VHh, FHh, want_hat); INFO["hat_caps"] = repH
labh = np.r_[labh, np.full(int(capH.sum()), 2, np.uint8)]; NHh = np.r_[NHh, np.zeros((len(VHh) - nh0, 3))]
for i in range(nh0, len(VHh)):
    fm = capH & np.any(FHh == i, 1); NHh[i] = nrm(np.cross(VHh[FHh[fm, 1]] - VHh[FHh[fm, 0]], VHh[FHh[fm, 2]] - VHh[FHh[fm, 0]]).sum(0))
INFO["stripe_boundary_loops"] = [int(len(x)) for x in [boundary_directed(FS)]]
INFO["tris"] = {"O3_Body": int(len(FB)), "O3_Hat": int(len(FHh)), "O3_HatStripe": int(len(FS))}; log("tris", INFO["tris"], "caps body", repB, "hat", repH)
# ------------------------------------------------------------------ Blender: custom normals, Smart UV, tangents
def unwrap(o, ang, margin):
    for x in sc.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
SAVE = {}
for pn, V, F, N, ang, mg in (("O3_Body", VB, FB, NB_, 66, 0.006), ("O3_Hat", VHh, FHh, NHh, 66, 0.006), ("O3_HatStripe", VS, FS, NS, 66, 0.01)):
    o = new_mesh(pn, V, F); me = o.data; me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    me.normals_split_custom_set_from_vertices(nrm(N).tolist()); unwrap(o, ang, mg); me.calc_tangents(uvmap=me.uv_layers.active.name)
    nl = len(me.loops); uv = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv)
    tg = np.empty(nl * 3, np.float32); me.loops.foreach_get("tangent", tg); bs = np.empty(nl, np.float32); me.loops.foreach_get("bitangent_sign", bs)
    ln = np.empty(nl * 3, np.float32); me.loops.foreach_get("normal", ln)
    SAVE.update({pn + "_V": V.astype(np.float32), pn + "_F": F.astype(np.int32), pn + "_UV": uv.reshape(-1, 3, 2), pn + "_LT": tg.reshape(-1, 3, 3), pn + "_LS": bs.reshape(-1, 3),
                 pn + "_LN": ln.reshape(-1, 3, 3)})
    log("uv", pn, len(F), "uv range", float(uv.min()), float(uv.max()))
SAVE["O3_Body_cap"] = capB; SAVE["O3_Hat_cap"] = capH; SAVE["O3_Hat_lab"] = labh
np.savez(WK + "tr1_k2.npz", **SAVE)
json.dump(INFO, open(OUT + "k2_info.json", "w"), indent=1, default=float)
print("DONE K2 %.0fs" % (time.time() - t0), json.dumps(INFO["tris"]))
