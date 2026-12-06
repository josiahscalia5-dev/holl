# cyan_arch_v3 (scenery writer 12-05 20:45, owner opening kit crop 04): = cyan_arch_v2 + R4 strip fix ON + wider neon strips (his lines ~6 / 3.5 px) -> NEW folder CyanArchV3 (v2 untouched)
# VR_S1 CYAN ARCH V2 (owner checklist A10 "Thick luminous blue/cyan nested tube arch with connected gold hardware"; gap "Arch too
# thin/sparse"; owner brief: "thicker cyan emissive or translucent arch with an inner bright core, outer blue shell and polished gold
# fittings"). Replaces VRB1_ArchNeon (back-wall v1: two parallel thin tubes that Unity renders as one flat pale band) with ONE thick
# round glass-neon tube (VRA2_Shell, BWK/Emissive with a facing gradient: deep-blue rim -> saturated cyan body), camera-facing glint
# strips (VRA2_Core: white-hot core line + two thin cyan reflection lines, like the approved glass tube), a nested thinner blue-violet
# arch inside it (VRA2_Inner) and polished gold sockets / flanges / collars at the feet (VRA2_Fittings).
# Measured on the owner's approved scenery-only frame (Captures/vr_s1/scenery_ref/scenery_aligned_1536.png, 1536 x 864, locked compare
# camera): left leg outer edge x 380 .. inner edge x 460 (row 90; dark-blue rims 378-394 / 454-462, white core x 422-430, thin bright
# lines x 406 and 450), top of the tube above the frame (white core at y 8-12 for x 470-520, inner edge y ~48-56), gold flange top
# y ~140 spanning x ~392-470; right leg hidden behind the roller arm / hub (x ~550-625); nested blue-violet band x ~457-480 inside it.
# Unity world metres via B() (same convention as backwall_v1 / drum_v3): place at pos 0 / rot 0 / scale 1. Unity is never opened here.
# Run (headless, heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/cyan_arch_v2.py cyan_arch_v2
#   env ARCH2_TAG=<name> preview names (default final)   ARCH2_EXPORT=0 preview only   ARCH2_VIEW2=0 no 3/4 view
import bpy, bmesh, math, json, os, re, time
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
FBX_DIR = ART + "/CyanArchV3"
CAP = ROOT + "/Captures/opening_1205/scenery/arch_v3"
CFG = json.load(open(ROOT + "/Captures/step1_1130/build/vr2_config.json", encoding="utf-8"))     # read only (it111 config)
TAG = os.environ.get("ARCH2_TAG", "final")
EXPORT = os.environ.get("ARCH2_EXPORT", "1") == "1"
VIEW2 = os.environ.get("ARCH2_VIEW2", "1") == "1"
R4 = os.environ.get("ARCH2_R4", "1") == "1"   # UNTESTED fix for the dashed glint strips at the top right (see NOTES "Open issues");
                                              # default 0 reproduces the delivered r3 FBX
os.makedirs(CAP, exist_ok=True)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


def U_v(bv):
    return Vector((-bv.x, bv.z, -bv.y))


# ================================================================== locked compare camera (Unity world) - identical to backwall_v1
CAM_C = Vector((2.2306, 1.0332, 7.8895))
CAM_L = Vector((-2.0254, 1.0332, 16.9385))
FWD = (CAM_L - CAM_C).normalized()
RIGHT = Vector((FWD.z, 0.0, -FWD.x)).normalized()
UPV = Vector((0.0, 1.0, 0.0))
FX, FY, CY = 25.0 / 36.0, 25.0 / 20.25, 0.37
W_IMG, H_IMG = 1536, 864
FPX = W_IMG * FX


def proj(P):
    d = Vector(P) - CAM_C
    zc = d.dot(FWD)
    return (0.5 + FX * d.dot(RIGHT) / zc, CY - FY * d.dot(UPV) / zc, zc)


def ray_dir(u, v):
    return (FWD + RIGHT * ((u - 0.5) / FX) + UPV * ((CY - v) / FY)).normalized()


def back(u, v, zc):
    return CAM_C + FWD * zc + RIGHT * ((u - 0.5) / FX * zc) + UPV * ((CY - v) / FY * zc)


def px(x, y, zc):
    return back(x / W_IMG, y / H_IMG, zc)


# ================================================================== gameplay track (Unity spline, AutoSmooth) - as backwall_v1
class Track:
    def __init__(self, path, extend_to=140.0, sub=48):
        pts = [Vector((p["x"], p["y"], p["z"])) for p in json.load(open(path, encoding="utf-8"))["track"]["centerline"]]
        L = sum((pts[i] - pts[i - 1]).length for i in range(1, len(pts)))
        d = (pts[-1] - pts[-2]).normalized()
        while L < extend_to:
            pts.append(pts[-1] + d * 4.0)
            L += 4.0
        n = len(pts)
        tan = []
        for i in range(n):
            prev = pts[i - 1] if i > 0 else pts[i]
            nxt = pts[i + 1] if i < n - 1 else pts[i]
            tan.append(self.auto_tangent(prev, pts[i], nxt))
        self.P, self.S = [pts[0].copy()], [0.0]
        for i in range(n - 1):
            p0, p3 = pts[i], pts[i + 1]
            p1, p2 = p0 + tan[i], p3 - tan[i + 1]
            for k in range(1, sub + 1):
                t = k / sub
                q = p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3
                self.S.append(self.S[-1] + (q - self.P[-1]).length)
                self.P.append(q)
        self.length = self.S[-1]

    @staticmethod
    def auto_tangent(prev, cur, nxt, tension=1.0 / 3.0):
        d1, d2 = (cur - prev).length, (nxt - cur).length
        if d1 < 1e-6:
            return (nxt - cur) * 0.1
        if d2 < 1e-6:
            return (cur - prev) * 0.1
        a = tension
        d1a, d2a, d12, d22 = d1 ** a, d2 ** a, d1 ** (2 * a), d2 ** (2 * a)
        return (nxt * d12 - prev * d22 + cur * (d22 - d12)) / (3.0 * d1a * (d1a + d2a))

    def _idx(self, s):
        lo, hi = 0, len(self.S) - 1
        s = max(0.0, min(self.length, s))
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.S[m] <= s:
                lo = m
            else:
                hi = m
        return lo, s

    def point(self, s):
        i, s = self._idx(s)
        t = (s - self.S[i]) / max(1e-9, self.S[i + 1] - self.S[i])
        return self.P[i].lerp(self.P[i + 1], t)

    def frame(self, s):
        p = self.point(s)
        a, b = self.point(s - 0.25), self.point(s + 0.25)
        t = b - a
        t.y = 0.0
        t.normalize()
        return p, t, Vector((t.z, 0.0, -t.x)).normalized()


TR = Track(CFG["layout"])


def edge_lat(name, s):
    pts = CFG["slide"]["edges"][name]
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, l0), (s1, l1) in zip(pts, pts[1:]):
        if s0 <= s <= s1:
            return l0 + (l1 - l0) * (s - s0) / max(1e-9, s1 - s0)
    return pts[-1][1]


def locate_fast_factory():
    kd = KDTree(len(TR.P))
    for i, p in enumerate(TR.P):
        kd.insert(Vector((p.x, 0.0, p.z)), i)
    kd.balance()

    def loc(P):
        _, idx, _ = kd.find(Vector((P.x, 0.0, P.z)))
        s = TR.S[idx]
        for _ in range(3):
            p, t, r = TR.frame(s)
            s += Vector((P.x - p.x, 0.0, P.z - p.z)).dot(t)
        p, t, r = TR.frame(s)
        d = Vector((P.x - p.x, 0.0, P.z - p.z))
        return s, d.dot(r)
    return loc


# ================================================================== read-only context = the it111 config assets around the arch
STUDY_T, STUDY_YAW, STUDY_S = (2.2306, 0.0342, 7.8895), math.radians(154.8085), 0.37
_c, _s = math.cos(STUDY_YAW), math.sin(STUDY_YAW)
M_U = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
M_B = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
M_STUDY = (M_B @ Matrix.Translation(STUDY_T) @ Matrix(((_c, 0, _s, 0), (0, 1, 0, 0), (-_s, 0, _c, 0), (0, 0, 0, 1)))
           @ Matrix.Diagonal((STUDY_S, STUDY_S, STUDY_S, 1.0)) @ M_U)
CONTEXT_ASSETS = ["VRS_Flume", "VRS_Console", "VRS_Hall", "VRS_Medallions", "VR_TowelStacks", "VR_DrumV2_Door",
                  "VR_DrumV2_RightMachine", "VR_DrumV3_Shell", "VR_BackWallV1", "VR_RollerV3", "VR_DoorV3", "VR_DoorV3_StarFix",
                  "VR_DrumSlotsA", "VR_ConsoleV2"]
PROTECT_ASSETS = ("VRS_Console", "VR_ConsoleV2", "VR_TowelStacks", "VR_RollerV3")
REPLACES = {"VRB1_ArchNeon": "double thin cyan neon tube (r 0.098 m x2) that Unity renders as one flat pale ~30 px band without tube "
                             "shading; VRA2_Shell + VRA2_Core + VRA2_Inner take its place on the same centre-line"}
HIDE_PREFIXES = list(CFG.get("hide_prefixes", []))
HIDE_EXACT = set(CFG.get("hide_exact", [])) | set(REPLACES)


def import_context():
    owner = {}
    assets = {a["name"]: a for a in CFG["assets"]}
    for an in CONTEXT_ASSETS:
        a = assets.get(an)
        if a is None or not os.path.exists(a["fbx"] if os.path.isabs(a["fbx"]) else ROOT + "/" + a["fbx"]):
            print("CHECK context missing", an)
            continue
        path = a["fbx"] if os.path.isabs(a["fbx"]) else ROOT + "/" + a["fbx"]
        study = abs(a.get("scale", 1) - 0.37) < 1e-3
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.parent is None and study:
                o.matrix_world = M_STUDY @ o.matrix_world
            owner[o.name] = an
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
    bpy.context.view_layer.update()
    hidden = 0
    for o in list(bpy.data.objects):
        nm = re.sub(r"\.\d{3}$", "", o.name)
        if o.type != "MESH" or nm in HIDE_EXACT or any(nm.startswith(p) for p in HIDE_PREFIXES) or "bubble" in nm.lower():
            hidden += o.type == "MESH"
            owner.pop(o.name, None)
            bpy.data.objects.remove(o, do_unlink=True)
    print("CHECK context imported: %d mesh objects, %d hidden (it111 config + VRB1_ArchNeon)" % (len(owner), hidden))
    return owner


def s2l(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def gold_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*s2l((1.0, 0.74, 0.27)), 1)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.3
    bsdf.inputs["Emission Color"].default_value = (*s2l((1.0, 0.62, 0.18)), 1)
    bsdf.inputs["Emission Strength"].default_value = 0.85
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m


def ctx_style(objs):
    """Unity-like preview colours for the read-only context (config values where the name maps) - as backwall_v1."""
    M = CFG["materials"]
    cache = {}
    hints = [(("brass", "gold", "gilt", "gilded"), "gold"), (("foam", "suds", "sud", "soap", "milk", "froth"), "foam"),
             (("neon", "ice-blue", "turquoise strip", "aqua strip"), "cyan"), (("golden yellow",), "yellow"), (("lagoon",), "blue")]
    for o in objs:
        me = o.data
        ca = me.color_attributes[0].name if len(me.color_attributes) else None
        for slot in o.material_slots:
            m0 = slot.material
            if m0 is None:
                continue
            base = re.sub(r"\.\d{3}$", "", m0.name)
            key = (base, ca)
            if key in cache:
                slot.material = cache[key]
                continue
            cfgk = base if base in M else ("VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_"))
            ent = M.get(cfgk)
            kind, col, emc, es, rough = "lit", None, None, 0.0, 0.5
            if ent is not None:
                sh = ent.get("shader", "")
                cc = ent.get("colors", {})
                if sh == "BWK/Gold":
                    kind = "gold"
                elif sh == "BWK/Emissive":
                    kind, emc = "emit", cc.get("_Color", [1, 1, 1])[:3]
                    es = min(6.0, ent.get("floats", {}).get("_Intensity", 3.0)) * 0.6
                elif sh.startswith("Universal"):
                    col = cc.get("_BaseColor", [0.8, 0.8, 0.8])[:3]
                    emc = cc.get("_EmissionColor", [0, 0, 0])[:3]
                    es, rough = 1.0, 1.0 - ent.get("floats", {}).get("_Smoothness", 0.5) * 0.6
                else:
                    col = [min(1.0, c) for c in cc.get("_ColorA", [0.9, 0.9, 0.9])[:3]]
                    emc, es = col, 0.45
            else:
                low = base.lower()
                hint = next((h for (keys, h) in hints if any(k in low for k in keys)), None)
                if hint == "gold":
                    kind = "gold"
                elif hint == "foam":
                    col, emc, es = (0.95, 0.93, 1.0), (0.95, 0.93, 1.0), 0.55
                elif hint == "cyan":
                    kind, emc, es = "emit", (0.1, 0.8, 1.0), 4.0
                elif hint == "yellow":
                    col, emc, es = (1.0, 0.82, 0.1), (1.0, 0.75, 0.1), 0.5
                elif hint == "blue":
                    col, emc, es = (0.15, 0.45, 1.0), (0.12, 0.4, 1.0), 0.5
                else:
                    bsdf = next((n for n in m0.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m0.use_nodes else None
                    c = list(bsdf.inputs["Base Color"].default_value)[:3] if bsdf else list(m0.diffuse_color)[:3]
                    col = [x ** (1 / 2.2) for x in c]
                    emc, es = col, 0.4
            if kind == "gold":
                m = gold_mat("CTX_gold")
            else:
                m = bpy.data.materials.new("CTX_" + base + ("_vc" if ca else ""))
                m.use_nodes = True
                nt = m.node_tree
                for nd in list(nt.nodes):
                    nt.nodes.remove(nd)
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                if kind == "emit":
                    em = nt.nodes.new("ShaderNodeEmission")
                    em.inputs["Color"].default_value = (*s2l(emc), 1)
                    em.inputs["Strength"].default_value = es
                    nt.links.new(em.outputs[0], out.inputs[0])
                else:
                    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                    bsdf.inputs["Base Color"].default_value = (*s2l(col), 1)
                    bsdf.inputs["Roughness"].default_value = max(0.15, min(0.9, rough))
                    bsdf.inputs["Emission Color"].default_value = (*s2l([max(a, 0.42 * b) for a, b in zip(emc, col)]), 1)
                    bsdf.inputs["Emission Strength"].default_value = max(es, 0.42)
                    if ca:
                        at = nt.nodes.new("ShaderNodeVertexColor")
                        at.layer_name = ca
                        nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
                        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
                        bsdf.inputs["Emission Strength"].default_value = 0.55
                    nt.links.new(bsdf.outputs[0], out.inputs[0])
            cache[key] = m
            slot.material = m
    return len(cache)


# ================================================================== new materials (Unity BWK/Emissive values; sRGB colours)
# BWK/Emissive frag: facing = saturate(dot(N, V)); edge = lerp(C, C*C/max(C), EdgeSaturate);
#                    col = lerp(edge * (1 + Halo * (1 - facing)), Core, facing^CorePower * CoreWhite) * Intensity   (linear space)
# Colours below are sRGB (Unity linear project converts them); targets = approved tube samples (row 90 / column 480):
#   rim (45,97,165) / (62,76,143), body (1,184,248) / (0,203,252), white core (252,254,254), reflection lines (67,253,254).
A2 = {
    "VRM_A2_Shell": {"_Color": [0.17, 0.36, 0.66], "_CoreColor": [0.02, 0.76, 0.99], "_Intensity": 1.0, "_CoreWhite": 1.0,
                     "_CorePower": 2.0, "_HaloBoost": 0.0, "_EdgeSaturate": 0.0},
    "VRM_A2_Core": {"_Color": [0.62, 0.97, 1.0], "_CoreColor": [1.0, 1.0, 1.0], "_Intensity": 1.25, "_CoreWhite": 0.8,
                    "_CorePower": 2.0, "_HaloBoost": 0.0, "_EdgeSaturate": 0.0},
    "VRM_A2_Glint": {"_Color": [0.10, 0.86, 1.0], "_CoreColor": [0.40, 1.0, 1.0], "_Intensity": 1.05, "_CoreWhite": 0.5,
                     "_CorePower": 2.0, "_HaloBoost": 0.0, "_EdgeSaturate": 0.0},
    "VRM_A2_Inner": {"_Color": [0.30, 0.24, 0.58], "_CoreColor": [0.36, 0.47, 0.78], "_Intensity": 1.0, "_CoreWhite": 0.9,
                     "_CorePower": 1.6, "_HaloBoost": 0.0, "_EdgeSaturate": 0.0},
}
UNITY_INTENSITY_K = 1.2      # Unity post = Neutral tonemap + exposure -0.15 (x0.90) -> slightly higher intensity than the Standard preview
GOLD = "VRM_Gold"


def emissive_mat(name, p):
    """Blender replica of BWK/Emissive (unlit) for the preview."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    C = s2l(p["_Color"])
    mx = max(max(C), 1e-3)
    edge = [c + (c * c / mx - c) * p["_EdgeSaturate"] for c in C]
    core = s2l(p["_CoreColor"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    cl = nt.nodes.new("ShaderNodeMath")
    cl.operation = "MAXIMUM"
    cl.inputs[1].default_value = 0.0
    nt.links.new(dot.outputs["Value"], cl.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = p["_CorePower"]
    nt.links.new(cl.outputs[0], pw.inputs[0])
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.inputs[1].default_value = p["_CoreWhite"]
    mu.use_clamp = True
    nt.links.new(pw.outputs[0], mu.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(mu.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value = (*edge, 1)
    mix.inputs[7].default_value = (*core, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = p["_Intensity"]
    nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (*p["_CoreColor"], 1)
    return m


# ================================================================== mesh builder (Unity-space input) - as backwall_v1
class MB:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def v(self, pu):
        return self.bm.verts.new(B(pu))

    def face(self, verts, m, uvs=None, expect=None, smooth=True):
        f = self.bm.faces.new(verts)
        f.material_index = self.mi(m)
        f.smooth = smooth
        if uvs is not None:
            for l, uv in zip(f.loops, uvs):
                l[self.uv].uv = uv
        if expect is not None:
            f.normal_update()
            if f.normal.dot(B(expect)) < 0:
                f.normal_flip()
        return f

    def finish(self):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(bpy.data.materials[mn])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def revolve(mb, c, e1, e2, n, prof, m, nseg=32, smooth=True):
    phis = [2 * math.pi * k / nseg for k in range(nseg)]
    pc = (sum(p[0] for p in prof) / len(prof), sum(p[1] for p in prof) / len(prof))
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z) for ph in phis] for (r, z) in prof]
    npf = len(prof)
    for j in range(npf - 1):
        j2 = j + 1
        for k in range(nseg):
            k2 = (k + 1) % nseg
            ph = 0.5 * (phis[k] + (phis[k2] if k2 else 2 * math.pi))
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            mid = ((prof[j][0] + prof[j2][0]) * 0.5, (prof[j][1] + prof[j2][1]) * 0.5)
            out = er * (mid[0] - pc[0]) + n * (mid[1] - pc[1])
            if out.length < 1e-6:
                out = n * (1 if mid[1] >= pc[1] else -1)
            if prof[j][0] < 1e-6 and prof[j2][0] < 1e-6:
                continue
            if prof[j][0] < 1e-6 or prof[j2][0] < 1e-6:
                vs = (V[j][k], V[j2][k2], V[j2][k]) if prof[j][0] < 1e-6 else (V[j][k], V[j][k2], V[j2][k])
                if len(set(vs)) == 3:
                    mb.face(vs, m, None, out, smooth)
                continue
            mb.face((V[j][k], V[j][k2], V[j2][k2], V[j2][k]), m,
                    [(k / nseg, j / npf), ((k + 1) / nseg, j / npf), ((k + 1) / nseg, (j + 1) / npf), (k / nseg, (j + 1) / npf)],
                    out, smooth)
    return V


def basis_from_normal(n):
    n = n.normalized()
    ref = UPV if abs(n.y) < 0.9 else Vector((1, 0, 0))
    e1 = ref.cross(n).normalized()
    e2 = n.cross(e1).normalized()
    return e1, e2


def disc(mb, c, n, r, h, m, nseg=40, bevel=0.0, r_in=0.0):
    """closed (or annular, r_in > 0) bevelled disc / sleeve along axis n, centred at c."""
    e1, e2 = basis_from_normal(n)
    b = min(bevel, 0.45 * h, 0.45 * (r - r_in))
    if r_in > 0:
        prof = [(r_in, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (r_in, h / 2), (r_in, -h / 2)]
    else:
        prof = [(0.0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (0.0, h / 2)]
    return revolve(mb, c, e1, e2, n, prof, m, nseg, True)


def tube_path(mb, pts, radius, m, sides=16, caps=True):
    n = len(pts)
    rings, a_prev = [], None
    for i in range(n):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = (UPV if abs(t.y) < 0.9 else Vector((1, 0, 0))) if a_prev is None else a_prev
        a = (ref - t * ref.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        rings.append([pts[i] + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * radius
                      for k in range(sides)])
    V = [[mb.v(p) for p in r] for r in rings]
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            out = (rings[i][k] + rings[i + 1][k]) * 0.5 - (pts[i] + pts[i + 1]) * 0.5
            mb.face((V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]), m,
                    [(k / sides, acc[i]), ((k + 1) / sides, acc[i]), ((k + 1) / sides, acc[i + 1]), (k / sides, acc[i + 1])], out, True)
    if caps:
        mb.face(V[0], m, None, (pts[0] - pts[1]).normalized(), False)
        mb.face(V[-1], m, None, (pts[-1] - pts[-2]).normalized(), False)


def rounded_u(xl, xr, ytop, rcl, rcr, yfl, yfr, narc=12, nleg=6):
    """inverted-U centre-line in image pixels, separate left / right corner radii (legs subdivided so the strips follow)."""
    pts = [(xl, yfl + (ytop + rcl - yfl) * k / nleg) for k in range(nleg)]
    for k in range(0, narc + 1):
        a = math.pi - (math.pi / 2) * k / narc
        pts.append((xl + rcl + rcl * math.cos(a), ytop + rcl - rcl * math.sin(a)))
    nst = max(1, int((xr - rcr - xl - rcl) / 12.0))
    pts += [(xl + rcl + (xr - rcr - xl - rcl) * k / nst, ytop) for k in range(1, nst + 1)]
    for k in range(1, narc + 1):
        a = math.pi / 2 - (math.pi / 2) * k / narc
        pts.append((xr - rcr + rcr * math.cos(a), ytop + rcr - rcr * math.sin(a)))
    pts += [(xr, ytop + rcr + (yfr - ytop - rcr) * k / nleg) for k in range(1, nleg + 1)]
    return pts


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ================================================================== layout (approved pixels, compare camera depth zc along FWD)
Z_SH = 6.15                   # same plane as VRB1_ArchNeon / its gold flanges; machine block front at zc 6.40
R_PX = 40.0                   # approved left leg 380 .. 460 px wide at rows 90-130 -> radius 40 px
# r3 (edge fit, tools/edges.py): approved outer edge x 376-385 for y 120..40, 390 @30, 408 @10, 414 @0; inner edge 457 @120, 466 @80,
# 481 @60; bottom of the top run y 50 at x 500-515, 57 @530, 64 @545 -> the arch is a SEMICIRCLE centred ~(508, 100) px, centre-line
# radius 90, tube radius 40: left leg x 418, right leg x 598 (behind the roller arm / hub), top centre-line y 10 (= white core y 8-12).
# r1 (one radius 80, straight top) and r2 (left r 112 / right r 45) did not follow it. Clearance: each centre-line point is pushed
# back along its camera ray (same pixel, deeper) only as far as needed for >= 0.43 m to slide.edges L2 (adaptive, smoothed).
SH = dict(xl=418.0, xr=598.0, yt=10.0, rcl=90.0, rcr=90.0, yfl=142.5, yfr=182.0)
SETBACK = 0.42                # inner arch right-half ramp (along the rays)
CLEAR_MIN = 0.43
Z_IN = 6.24
R_IN_PX = 9.5                 # approved blue-violet band x ~457-480 inside the tube
IN = dict(xl=468.0, xr=548.0, yt=60.0, rcl=40.0, rcr=40.0, yfl=148.0, yfr=176.0)
STRIPS = [  # (name, material, lateral share toward the arch inside (-1..1, projected offset / R), radius px)
    ("core", "VRM_A2_Core", 0.18, 6.0),       # approved white core x 422-430 (centre 420 -> +0.15 R); r1 5.0 px read too wide / white
    ("glint_in", "VRM_A2_Glint", 0.72, 3.4),  # approved bright line x ~450
    ("glint_out", "VRM_A2_Glint", -0.40, 3.0),  # approved bright line x ~406
]


def arch_pts(d, zc, setback=0.0):
    pix = rounded_u(d["xl"], d["xr"], d["yt"], d["rcl"], d["rcr"], d["yfl"], d["yfr"], 18, 8)
    n = len(pix)
    out = []
    for i, (x, y) in enumerate(pix):
        t = min(1.0, max(0.0, (i / (n - 1) - 0.5) / 0.35))
        out.append(px(x, y, zc + setback * t * t * (3 - 2 * t)))   # along the camera ray: same pixel, deeper
    return out


def inward_vectors(pts, d, zc):
    C0 = px(0.5 * (d["xl"] + d["xr"]), d["yt"] + d["rcl"] * 1.3, zc)
    res = []
    n = len(pts)
    for i in range(n):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        w = C0 - pts[i]
        w = w - t * w.dot(t)
        w = w - FWD * w.dot(FWD)
        res.append(w.normalized())
    return res


def build():
    for nm, p in A2.items():
        emissive_mat(nm, p)
    gold_mat(GOLD)
    owner = import_context()
    ctx = [bpy.data.objects[n] for n in owner if n in bpy.data.objects]
    rep = {"tag": TAG, "replaces": REPLACES}
    R = R_PX * Z_SH / FPX
    # ---------------------------------------------------------------- A. shell = one thick round tube on the v1 centre-line
    msh = MB("VRA2_Shell")
    loc = locate_fast_factory()
    pix = rounded_u(SH["xl"], SH["xr"], SH["yt"], SH["rcl"], SH["rcr"], SH["yfl"], SH["yfr"], 18, 8)
    n = len(pix)
    dset = [0.0] * n

    def worst_clear(P, t):
        a = (UPV - t * UPV.dot(t)) if abs(t.y) < 0.9 else (RIGHT - t * RIGHT.dot(t))
        a.normalize()
        b = t.cross(a).normalized()
        best = 9.0
        for k in range(16):
            ph = 2 * math.pi * k / 16
            Q = P + (a * math.cos(ph) + b * math.sin(ph)) * (R + 0.012)
            s_, lat = loc(Q)
            best = min(best, edge_lat("L2", s_) - lat)
        return best
    for it in range(45):
        sp = [px(x, y, Z_SH + dset[i]) for i, (x, y) in enumerate(pix)]
        moved = False
        for i in range(n):
            t = (sp[min(n - 1, i + 1)] - sp[max(0, i - 1)]).normalized()
            if worst_clear(sp[i], t) < CLEAR_MIN and dset[i] < 0.9:
                dset[i] += 0.03
                moved = True
        if not moved:
            break
    hw = 8 if R4 else 3
    d2 = [max(dset[max(0, i - 3):i + 4]) for i in range(n)]
    dset = [sum(d2[max(0, i - hw):i + hw + 1]) / len(d2[max(0, i - hw):i + hw + 1]) for i in range(n)]
    dset = [max(a_, b_) for a_, b_ in zip(dset, d2)]
    sp = [px(x, y, Z_SH + dset[i]) for i, (x, y) in enumerate(pix)]
    rep["shell_setback_along_rays_m"] = {"max": round(max(dset), 3), "first_moved_index": next((i for i, d in enumerate(dset) if d > 0), None),
                                         "points": n, "profile": [round(d, 3) for d in dset]}
    foot_l, foot_r_set = sp[0].copy(), sp[-1].copy()
    tube_path(msh, sp, R, "VRM_A2_Shell", sides=36, caps=True)
    # ---------------------------------------------------------------- B. core / glint strips (camera-facing lines on the tube front)
    mco = MB("VRA2_Core")
    inw = inward_vectors(sp, SH, Z_SH)
    strip_rep = []
    for (nm, mat, share, rpx) in STRIPS:
        rs = rpx * Z_SH / FPX
        cf = math.sqrt(max(0.0, 1.0 - share * share))
        sink = 0.55 * rs
        pts = []
        for i, p in enumerate(sp):
            o = inw[i] * share + (-FWD) * cf
            if R4:   # keep the offset in the local ring plane so the strip cannot sink into a tilted ring
                tt = (sp[min(n - 1, i + 1)] - sp[max(0, i - 1)]).normalized()
                o = o - tt * o.dot(tt)
            pts.append(p + o.normalized() * (R - sink))
        pts[0] = pts[0] + UPV * 0.03                       # start just above the flange
        tube_path(mco, pts[:-3], rs, mat, sides=10, caps=True)  # ends where the right leg disappears behind the hub
        strip_rep.append({"strip": nm, "radius_m": round(rs, 4), "share": share, "sink_m": round(sink, 4)})
    rep["strips"] = strip_rep
    # ---------------------------------------------------------------- C. nested blue-violet inner arch
    r_in = R_IN_PX * Z_IN / FPX
    mi = MB("VRA2_Inner")
    ip = arch_pts(IN, Z_IN, SETBACK)
    tube_path(mi, ip, r_in, "VRM_A2_Inner", sides=18, caps=True)
    # ---------------------------------------------------------------- D. polished gold fittings (sockets, flanges, collars)
    mf = MB("VRA2_Fittings")
    for (c, rf) in ((foot_l, 0.27), (foot_r_set, 0.24)):
        disc(mf, c + UPV * 0.005, UPV, rf, 0.085, GOLD, 48, bevel=0.022)                 # flange over the v1 disc (r 0.24 / 0.17)
        disc(mf, c + UPV * 0.062, UPV, R * 1.07, 0.04, GOLD, 48, bevel=0.012, r_in=R * 0.9)  # socket lip hugging the tube
        disc(mf, c - UPV * 0.07, UPV, rf * 0.72, 0.07, GOLD, 40, bevel=0.012)            # stepped base boss
    for c in (ip[0], ip[-1]):                                                             # inner arch foot collars + caps
        disc(mf, c + UPV * 0.05, UPV, r_in * 1.55, 0.035, GOLD, 24, bevel=0.008, r_in=r_in * 0.85)
        disc(mf, c, UPV, r_in * 1.35, 0.05, GOLD, 24, bevel=0.01)
    mid = len(sp) // 2
    kit = [msh.finish(), mco.finish(), mi.finish(), mf.finish()]
    rep["geometry"] = {"shell_plane_zc": Z_SH, "shell_radius_m": round(R, 4), "shell_radius_px": R_PX, "shell_centreline_px": SH,
                       "inner_plane_zc": Z_IN, "inner_radius_m": round(r_in, 4), "inner_centreline_px": IN,
                       "left_foot": [round(c, 3) for c in foot_l], "right_foot": [round(c, 3) for c in foot_r_set], "inner_right_half_setback_m": SETBACK,
                       "top_centre_y": round(sp[mid].y, 3)}
    return kit, ctx, owner, rep


def build_bvh(objs):
    verts, polys, own = [], [], []
    for k, o in enumerate(objs):
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            polys.append([base + i for i in p.vertices])
            own.append(k)
    return BVHTree.FromPolygons(verts, polys), own


def checks(kit, ctx, owner, rep):
    loc = locate_fast_factory()
    worst, per = None, {}
    for ob in kit:
        mo = None
        for v in ob.data.vertices:
            P = U_v(ob.matrix_world @ v.co)
            s, lat = loc(P)
            m = edge_lat("L2", s) - lat
            if mo is None or m < mo[0]:
                mo = (m, s, lat)
        per[ob.name] = {"min_clear_to_L2_m": round(mo[0], 3), "at_s": round(mo[1], 2), "lateral": round(mo[2], 3)}
        if worst is None or mo[0] < worst[0]:
            worst = (mo[0], ob.name)
    rep["clearance"] = {"rule": "every kit vertex lateral <= slide.edges L2(s) - 0.4 m", "min_clear_to_L2_m": round(worst[0], 3),
                        "worst_object": worst[1], "per_object": per, "pass": worst[0] >= 0.4}
    print("CHECK clearance to L2: min %.3f m (%s) -> %s" % (worst[0], worst[1], "PASS" if worst[0] >= 0.4 else "FAIL"))
    kb, _ = build_bvh(kit)
    cb, cown = build_bvh(ctx)
    occl, kit_px, n = {}, 0, 0
    for py in range(0, int(0.32 * H_IMG), 3):
        for pxx in range(int(0.14 * W_IMG), int(0.46 * W_IMG), 3):
            u, v = (pxx + 0.5) / W_IMG, (py + 0.5) / H_IMG
            o, d = B(CAM_C), B(ray_dir(u, v))
            hk, hc = kb.ray_cast(o, d, 200.0), cb.ray_cast(o, d, 200.0)
            n += 1
            if hk[0] is None:
                continue
            if hc[0] is None or hk[3] < hc[3] - 1e-3:
                kit_px += 1
                if hc[0] is not None:
                    an = owner.get(ctx[cown[hc[2]]].name)
                    if an in PROTECT_ASSETS:
                        occl[an] = occl.get(an, 0) + 1
    rep["occlusion"] = {"region": "u .14-.46 v 0-.32, step 3 px", "samples": n, "kit_first_visible_fraction": round(kit_px / n, 3),
                        "protected_samples_covered_by_kit": occl}
    print("CHECK kit visible in %.1f %% of the crop; protected samples covered by the kit: %s" % (100.0 * kit_px / n, occl))
    rep["tris"] = {ob.name: tris(ob) for ob in kit}
    rep["tris_total"] = sum(rep["tris"].values())
    print("CHECK tris", rep["tris_total"], rep["tris"])


def render(kit, ctx, rep):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("A2_World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None) or wnt.nodes.new("ShaderNodeBackground")
    wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None) or wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(bg.outputs[0], wout.inputs[0])
    bg.inputs[0].default_value = (*s2l((0.2, 0.1, 0.38)), 1.0)

    def add_light(name, pu, energy, color, radius=0.3):
        ld = bpy.data.lights.new(name, "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = energy, color, radius
        try:
            ld.use_shadow = False
        except Exception:
            pass
        lo = bpy.data.objects.new(name, ld)
        lo.location = B(pu)
        scene.collection.objects.link(lo)

    add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.5 + RIGHT * 0.8, 220.0, (1.0, 0.9, 0.85), 1.5)
    add_light("L_hall18", Vector((0.576, 3.734, 7.929)), 300.0, (1.0, 0.93, 0.99), 1.0)
    add_light("L_hall19", Vector((2.802, 2.994, 11.021)), 260.0, (1.0, 0.84, 0.67), 1.0)
    add_light("L_hall08", Vector((-1.826, 2.069, 11.297)), 160.0, (0.69, 0.91, 1.0), 1.0)
    add_light("L_arch", px(505.0, 95.0, Z_SH - 0.45), 35.0, (0.2, 0.8, 1.0))          # VR_BW1_ArchCyan (back-wall v1 suggestion)
    camd = bpy.data.cameras.new("A2_Cam")
    camd.sensor_fit = "HORIZONTAL"
    camd.sensor_width, camd.sensor_height, camd.lens = 36.0, 20.25, 25.0
    camd.shift_y = -0.13 * 20.25 / 36.0
    camd.clip_start, camd.clip_end = 0.05, 300.0
    cam = bpy.data.objects.new("A2_Cam", camd)
    scene.collection.objects.link(cam)
    cam.location = B(CAM_C)
    cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W_IMG, H_IMG, 100
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    P = px(423.5, 100.0, Z_SH)
    wc = world_to_camera_view(scene, cam, B(P))
    rep["camera_verify"] = [round(wc.x, 4), round(1 - wc.y, 4), round(423.5 / W_IMG, 4), round(100.0 / H_IMG, 4)]
    print("VERIFY camera (blender u, v | target u, v):", rep["camera_verify"])
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = CAP + "/preview_%s.png" % TAG
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath, "%.0f s" % (time.time() - t0))
    if VIEW2:
        cam2d = bpy.data.cameras.new("A2_Cam2")
        cam2d.lens, cam2d.clip_start, cam2d.clip_end = 17.0, 0.05, 300.0
        cam2 = bpy.data.objects.new("A2_Cam2", cam2d)
        scene.collection.objects.link(cam2)
        eye = TR.point(12.6) + UPV * 1.55 + Vector((0.25, 0.0, 0.0))
        look = Vector((-2.75, 1.85, 12.55))
        cam2.location = B(eye)
        cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam2
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        scene.render.filepath = CAP + "/view34_%s.png" % TAG
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", scene.render.filepath)
        rep["view34_camera"] = {"eye": [round(c, 3) for c in eye], "look": [round(c, 3) for c in look], "lens_mm": 17}
        scene.camera = cam


def export_and_patch(kit, rep):
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in kit:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kit[0]
    path = FBX_DIR + "/VR_CyanArchV3.fbx"
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(kit), "tris", sum(tris(o) for o in kit))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bad = []
    for o in new:
        src = bpy.data.objects.get(re.sub(r"\.\d{3}$", "", o.name))
        if src is None or len(src.data.vertices) != len(o.data.vertices):
            bad.append(o.name)
            continue
        st_ = max(1, len(o.data.vertices) // 50)
        if max(((o.matrix_world @ o.data.vertices[i].co) - (src.matrix_world @ src.data.vertices[i].co)).length
               for i in range(0, len(o.data.vertices), st_)) > 1e-3:
            bad.append(o.name)
    rep["fbx_reimport_check"] = {"objects": len(new), "mismatch": bad}
    print("CHECK FBX re-import: %d mesh objects, mismatches %s" % (len(new), bad))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    used = sorted({m.name for ob in kit for m in ob.data.materials})
    mats = {}
    for nm, p in A2.items():
        if nm in used:
            mats[nm] = {"shader": "BWK/Emissive", "colors": {"_Color": p["_Color"] + [1], "_CoreColor": p["_CoreColor"] + [1]},
                        "floats": {"_Intensity": round(p["_Intensity"] * UNITY_INTENSITY_K, 3), "_CoreWhite": p["_CoreWhite"],
                                   "_CorePower": p["_CorePower"], "_HaloBoost": p["_HaloBoost"], "_EdgeSaturate": p["_EdgeSaturate"],
                                   "_PulseAmount": 0.0}}
    patch = {
        "assets": [{"name": "VR_CyanArchV2", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/CyanArchV2/VR_CyanArchV2.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": mats,
        "materials_kept_from_unity": [m for m in used if not m.startswith("VRM_A2_")],
        "hide_prefixes": [],
        "hide_exact": sorted(REPLACES),
        "hide_exact_reasons": REPLACES,
        "drop_assets": [],
        "notes": ("Cyan arch v2: ONE thick round glass-neon tube (VRA2_Shell r %.3f m = 40 px at the compare camera, BWK/Emissive "
                  "facing gradient deep-blue rim -> cyan body, _HaloBoost 0 so the rim stays dark) on the VRB1_ArchNeon centre-line, "
                  "camera-facing white core + two cyan glint lines (VRA2_Core), nested blue-violet arch (VRA2_Inner) and polished gold "
                  "flanges / socket lips / collars (VRA2_Fittings, VRM_Gold kept from Unity). Keep VRB1_ArchGold / VRB1_ArchCopper "
                  "(outer gold arch, flanges, feed pipe, copper arch). _Intensity = preview x %.2f for the Neutral tonemap + exposure "
                  "-0.15. Numbers: Captures/vr_s1/cyan_arch_v2/NOTES.md." % (rep["geometry"]["shell_radius_m"], UNITY_INTENSITY_K))}
    with open(CAP + "/unity_patch.json", "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
    print("EXPORTED", CAP + "/unity_patch.json")


KIT, CTX, OWNER, REP = build()
print("CHECK context styled: %d preview materials, %d objects, %.0f s" % (ctx_style(CTX), len(CTX), time.time() - T0))
checks(KIT, CTX, OWNER, REP)
render(KIT, CTX, REP)
if EXPORT:
    export_and_patch(KIT, REP)
with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(REP, f, indent=1)
print("DONE cyan_arch_v2 %s in %.0f s" % (TAG, time.time() - T0))
