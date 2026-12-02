# VR_S1 DOOR V3 (lead 5400f9d8 brief 2026-12-02 ~07:00 / 07:50; owner 12-02 05:51 + 07:30 checklist A01 / A02): the big gold
# washing-machine doorway + the layered violet throat just inside it, as genuine editable 3D, toward the owner's approved frame
# (Captures/vr_s1/scenery_ref/scenery_aligned_1536.png; final authority Reference/approved_opening_screen_1536.png).
#  A. TWO-TIER GOLD RIM (replaces the single torus VRD2_DoorRim): a thick rounded front band (VRM_Gold, crowned face, big outer
#     bevel) carrying 12 warm bulbs in gold socket cups, and a set-back narrower inner band (VRM_DR3_GoldDeep, deeper orange) separated
#     by a groove. Profiles fitted with Captures/vr_s1/door_v3/work/design.py to the fitted silhouette (outer u 0.5808 / 0.9338 / top v
#     0.0606, inner u 0.6124 / 0.8960 / top v 0.1186, all within 2 px) and the measured tier widths (NOTES.md).
#  B. LAYERED VIOLET THROAT (replaces VRD2_DoorLip = pale lavender gasket + bore, and VRD3_Throat): saw-tooth wall from the inner tier
#     back to the drum v3 shell start ring (identical joint points): 3 rib rings whose camera-facing front faces are violet / violet /
#     blue-violet annuli with a glowing magenta lip at each crest, plus a cobalt end ramp into the shell; dark deep-violet valleys
#     between them carry raised dark oval slots. Every rib crest lies ON the current free-opening envelope (current bore r 1.408-1.413
#     -> current VRD3_Throat taper); valleys and slots lie OUTSIDE it, so the free opening never gets smaller ("grow outward").
#  C. Door frame / bulb phase = drum_v2 fit (centre (1.478, 1.1087, 15.6027), axis (-0.2006, 0, 0.9797)).
#  D. Preview context: VR_DrumV3_Shell.fbx (minus VRD3_Throat), VRD2_DoorCasing from VR_DrumV2_Door.fbx and VR_DrumV2_RightMachine.fbx
#     are IMPORTED read-only for the matched preview (never re-exported).
#  E. Orange star clearance (drum v3 VRD3_Stars): measured, transform options computed, optional fixed copy VR_DoorV3_StarFix.fbx.
# Coordinates: UNITY WORLD metres converted with B(); place the FBX at pos 0 / rot 0 / scale 1.
# Run (headless, heavy lock):  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/door_v3.py door_v3
#   env DOORV3_TAG=<name> preview names, DOORV3_EXPORT=0 preview only, DOORV3_VIEW2=0 no 3/4 view
import bpy, bmesh, math, json, os, sys, time
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = "C:/Users/josia/thanksgiving"
ART = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
FBX_DIR = ART + "/DoorV3"
CAP = ROOT + "/Captures/vr_s1/door_v3"
EXPORT = os.environ.get("DOORV3_EXPORT", "1") == "1"
# r3 (2026-12-02, Play Mode it111w: jumping mascot's hat touched the TOP of the throat at s 14.3): grow the top of the opening
# OUTWARD so nothing comes within the box |lateral| <= 0.75 m, 0.05 .. 2.80 m above the water, track s 13.5-16.5 (+3 cm margin).
# Outer gold silhouette (R_O) kept exactly; the two tiers are compressed toward R_O at the top (inner edge capped at R_CAP, the
# box is NOT reachable there without removing the gold); throat / ribs / lips / slots shifted outward per angle. DOORV3_R3=0 = r2.
# r4 (2026-12-02, owner A01 "grow rims OUTWARD"): DOORV3_R4=1 replaces the r3 logic: the TOP of the gold rim moves up AND outward
# (inner edge as the box needs, outer edge as much as a <= 16 px rise of the outer silhouette allows, front tier kept as wide as
# possible = full-size bulbs), blended back to r2 within ~50 deg of the need; box |lat| <= 0.25 m: free height 2.70, |lat| <= 0.45: 2.55
# (s 13.5-16.5); the throat follows the new inner edge but stays INSIDE the lavender VRD2_DoorCasing bore (no casing in the opening);
# GOAL B: the right bore (-70..+70 deg) flares outward so it hides less of drum v3 ring 1. Exports to _LeadTests/VR_DoorV3_r4test.fbx.
R4 = os.environ.get("DOORV3_R4", "0") == "1"
R3 = (not R4) and os.environ.get("DOORV3_R3", "1") == "1"
TAG = os.environ.get("DOORV3_TAG", "r4" if R4 else ("r3" if R3 else "v1"))
STARFIX = os.environ.get("DOORV3_STARFIX", "0" if (R3 or R4) else "1") == "1"   # r3 / r4 leave VR_DoorV3_StarFix.fbx untouched
VIEW2 = os.environ.get("DOORV3_VIEW2", "1") == "1"
sys.path.insert(0, CAP + "/work")
import model as MD          # pure-python mirror of the compare camera, door frame and track (work tool)
import design as DS         # two-tier rim profiles (work tool)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


def U_v(b):
    return Vector((-b[0], b[2], -b[1]))


V3 = lambda t: Vector((t[0], t[1], t[2]))
UPV = Vector((0.0, 1.0, 0.0))
CAM_C, CAM_L = V3(MD.CAM_C), V3(MD.CAM_L)
FWD = V3(MD.FWD)


def proj(P):
    return MD.proj(tuple(P))


# ================================================================== door frame (drum_v2 fit) + design parameters
PD, ND, E1, E2 = V3(MD.PD), V3(MD.ND), V3(MD.E1), UPV.copy()
P = {"R_O": 1.746, "Z_O": 0.0, "B_O": 0.13, "Z_F": -0.13, "R_FI": 1.54, "B_I": 0.035, "Z_G": 0.0, "CROWN": 0.012,
     "R_II": 1.413, "B_II": 0.035, "Z_IF": -0.065, "R_IO": 1.517, "Z_IB": 0.045}
WATER_Y = 0.034
BORE_Z1 = 0.75                      # current bore end (drum_v2) = start of the current throat taper
G = 0.18                            # valley depth OUTSIDE the envelope (deeper than z 0.17, behind the front tier)
G0 = 0.12                           # cavity right behind the inner tier (r 1.533 < front tier inner face 1.54 while z < 0.16)
NT = 160
S0 = 15.81                          # drum v3 shell start (fit_final.json)
R_D, HAX = 2.10, 1.0
TR = MD.Track()


def axis(s):
    p, t, r = TR.frame(s)
    return V3(p) + UPV * HAX, V3(t), V3(r)


A0, T0_, R0_ = axis(S0)
AXP = [V3(p) + UPV * HAX for p in TR.P]
KDA = KDTree(len(AXP))
for _i, _p in enumerate(AXP):
    KDA.insert(_p, _i)
KDA.balance()


def axis_coords(Pu):
    _, idx, _ = KDA.find(Pu)
    s = TR.S[idx]
    for _ in range(5):
        A, t, r = axis(s)
        s += (Pu - A).dot(t)
    A, t, r = axis(s)
    d = Pu - A
    d = d - t * d.dot(t)
    return s, d.length, math.degrees(math.atan2(d.dot(UPV), d.dot(r))) % 360.0


# ================================================================== r3: gameplay clearance box (track frame) + helpers
ENV = {"s0": 13.5, "s1": 16.5, "W": 0.75, "H": 2.80, "HMIN": 0.05, "M": 0.03}
PUSH_HMIN = 1.2                     # r3 changes only the TOP part: pushes only for points >= 1.2 m above the water


def track_coords(Pu):
    """(s, lateral (+ = right), height above the water surface) in the track frame; also the keep-out axis distance."""
    s, dax, _ = axis_coords(Pu)
    A, t, r = axis(s)
    return s, (Pu - A).dot(r), Pu.y - (A.y - HAX), dax


R4BOX = {"s0": 13.5, "s1": 16.5, "W1": 0.25, "H1": 2.70, "W2": 0.45, "H2": 2.55, "M": 0.01}


def env_inside(Pu, m=ENV["M"], hmin=PUSH_HMIN):
    s, l, h, _ = track_coords(Pu)
    if R4:
        m = R4BOX["M"]
        if not (R4BOX["s0"] <= s <= R4BOX["s1"]) or h < hmin:
            return False
        return (abs(l) <= R4BOX["W1"] + m and h < R4BOX["H1"] + m) or (abs(l) <= R4BOX["W2"] + m and h < R4BOX["H2"] + m)
    return ENV["s0"] <= s <= ENV["s1"] and abs(l) <= ENV["W"] + m and hmin <= h <= ENV["H"] + m


def r4_req_margin(s, l, h):
    """r4 rule: free height above the water minus the required one (negative = too low); None outside the bands."""
    if not (R4BOX["s0"] <= s <= R4BOX["s1"]) or h < 1.0:
        return None
    if abs(l) <= R4BOX["W1"]:
        return h - R4BOX["H1"]
    if abs(l) <= R4BOX["W2"]:
        return h - R4BOX["H2"]
    return None


# r4: the lavender casing of drum_v2 (VRD2_DoorCasing: rrect r 1.6857..2.05, z 0.02..0.95, arc -70..145 deg, rounded inner corners
# r 0.06) - throat points inside its z range must stay inside its bore, else the casing reads inside the opening (r3 look issue 1).
CAS_R0 = 1.5794 + 0.1663 - 0.06
CAS_GAP = float(os.environ.get("DOORV3_R4_CASGAP", "0.012"))
CAS_R_OVR = float(os.environ.get("DOORV3_R4_CASR", "0"))      # > 0: assume an enlarged casing bore (lead option), r4 rerun only


def cas_lim(Pu):
    d = Pu - PD
    z = d.dot(ND)
    if z < 0.02 or z > 0.95:
        return None
    ang = math.degrees(math.atan2(d.dot(E2), d.dot(E1)))
    if not (-72.0 <= ang <= 147.0):
        return None
    if CAS_R_OVR > 0:
        return CAS_R_OVR - CAS_GAP
    if z < 0.08:
        rc = CAS_R0 + 0.06 - math.sqrt(max(0.0, 0.06 ** 2 - (0.08 - z) ** 2))
    elif z > 0.89:
        rc = CAS_R0 + 0.06 - math.sqrt(max(0.0, 0.06 ** 2 - (z - 0.89) ** 2))
    else:
        rc = CAS_R0
    return rc - CAS_GAP


def door_rad(Pu):
    d = Pu - PD
    return (d - ND * d.dot(ND)).length


def env_need(Pu, o, dmax=1.2):
    """distance to move Pu along o until it is outside the box + margin."""
    if not env_inside(Pu):
        return 0.0
    if env_inside(Pu + o * dmax):
        return dmax
    lo, hi = 0.0, dmax
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        if env_inside(Pu + o * mid):
            lo = mid
        else:
            hi = mid
    return hi


def env_dist(s, l, h):
    """signed distance to the box (negative = inside, depth); None below the water band."""
    if h < ENV["HMIN"]:
        return None
    ds = max(0.0, ENV["s0"] - s, s - ENV["s1"])
    dl, dh = abs(l) - ENV["W"], h - ENV["H"]
    if ds == 0.0 and dl <= 0.0 and dh <= 0.0:
        return max(dl, dh)
    return math.sqrt(ds * ds + max(0.0, dl) ** 2 + max(0.0, dh) ** 2)


def dilate_smooth(vals, slope, win):
    """circular slope-limited dilation (m per rad) + moving average; never below the input."""
    n = len(vals)
    st = 2 * math.pi / n
    out = [max(vals[k] - slope * st * min(abs(j - k), n - abs(j - k)) for k in range(n)) for j in range(n)]
    sm = [sum(out[(j + i) % n] for i in range(-win, win + 1)) / (2 * win + 1) for j in range(n)]
    return [max(a, b) for a, b in zip(sm, vals)]


def interp_circ(arr, th):
    n = len(arr)
    x = (th % (2 * math.pi)) / (2 * math.pi) * n
    i = int(math.floor(x)) % n
    f = x - math.floor(x)
    return arr[i] * (1 - f) + arr[(i + 1) % n] * f


# ================================================================== materials (Blender preview look; Unity names)
PV = {  # name: (base sRGB, metallic, roughness, emission sRGB, strength) - drum_v3 preview values + the new door roles
    "VRM_Gold": ((1.0, 0.74, 0.27), 0.65, 0.3, (1.0, 0.62, 0.18), 0.85),
    "VRM_DR3_GoldDeep": ((0.95, 0.5, 0.16), 0.7, 0.28, (0.92, 0.36, 0.08), 0.75),
    "VRM_Bulb": ((1.0, 0.9, 0.7), 0.0, 0.3, (1.0, 0.86, 0.62), 9.0),
    "VRM_DR3_RibViolet": ((0.12, 0.04, 0.2), 0.2, 0.35, (0.58, 0.2, 0.9), 1.0),
    "VRM_DR3_RibBlueViolet": ((0.08, 0.05, 0.2), 0.2, 0.35, (0.42, 0.26, 0.92), 1.0),
    "VRM_DR3_RibCobalt": ((0.05, 0.06, 0.2), 0.2, 0.35, (0.24, 0.3, 0.9), 1.0),
    "VRM_DR3_ThroatWall": ((0.06, 0.02, 0.1), 0.2, 0.45, (0.36, 0.06, 0.5), 0.85),
    "VRM_DR3_RibGlow": ((1.0, 0.3, 0.82), 0.0, 0.3, (1.0, 0.3, 0.82), 3.0),
    "VRM_DV2_Slot": ((0.05, 0.02, 0.14), 0.0, 0.6, (0.18, 0.06, 0.47), 1.0),
    "VRM_DV2_Casing": ((0.72, 0.5, 0.84), 0.0, 0.35, (0.5, 0.3, 0.65), 0.35),
    "VRM_DV2_BulbAmber": ((1.0, 0.62, 0.22), 0.0, 0.3, (1.0, 0.6, 0.2), 7.0),
    "VRM_DV2_Gasket": ((0.72, 0.52, 0.92), 0.0, 0.25, (0.55, 0.35, 0.8), 0.5),
    "VRM_DV2_Step": ((0.32, 0.1, 0.58), 0.2, 0.35, (0.3, 0.08, 0.6), 0.9),
    "VRM_DV2_WallViolet": ((0.11, 0.05, 0.15), 0.2, 0.45, (0.561, 0.244, 0.749), 0.95),
    "VRM_DV2_WallPurple": ((0.06, 0.06, 0.15), 0.2, 0.45, (0.317, 0.298, 0.762), 0.95),
    "VRM_DV2_WallIndigo": ((0.05, 0.06, 0.16), 0.2, 0.45, (0.231, 0.317, 0.781), 0.95),
    "VRM_DV2_WallCobalt": ((0.03, 0.07, 0.16), 0.2, 0.45, (0.169, 0.351, 0.805), 0.95),
    "VRM_DV3_WallBlueViolet": ((0.08, 0.06, 0.16), 0.2, 0.45, (0.408, 0.314, 0.784), 0.95),
    "VRM_DV3_FieldPink": ((0.17, 0.05, 0.18), 0.2, 0.45, (0.85, 0.24, 0.88), 1.0),
    "VRM_DV3_FieldBlue": ((0.07, 0.09, 0.19), 0.2, 0.45, (0.35, 0.46, 0.94), 1.0),
    "VRM_DV2_Flange": ((0.25, 0.06, 0.45), 0.2, 0.35, (0.762, 0.317, 0.696), 0.8),
    "VRM_DV2_SeamNeon": ((1.0, 0.25, 0.75), 0.0, 0.3, (1.0, 0.25, 0.75), 2.5),
    "VRM_DV2_SlotGlowPink": ((1.0, 0.35, 0.85), 0.0, 0.4, (1.0, 0.35, 0.85), 2.2),
    "VRM_DV2_SlotGlowBlue": ((0.3, 0.55, 1.0), 0.0, 0.4, (0.3, 0.55, 1.0), 2.2),
    "VRM_NeonStarY": ((1.0, 0.8, 0.15), 0.0, 0.3, (1.0, 0.76, 0.08), 12.0),
    "VRM_NeonStarC": ((0.15, 0.75, 1.0), 0.0, 0.3, (0.05, 0.7, 1.0), 12.0),
    "VRM_DV2_StarOrange": ((1.0, 0.6, 0.1), 0.0, 0.3, (1.0, 0.55, 0.06), 12.0),
    "VRM_DV2_FarGlow": ((1.0, 0.9, 0.98), 0.0, 0.3, (1.0, 0.9, 0.98), 5.0),
    "VRM_DV2_FarHalo": ((0.95, 0.75, 1.0), 0.0, 0.3, (0.95, 0.72, 1.0), 2.0),
    "VRM_DV2_FarSpill": ((0.5, 0.55, 1.0), 0.0, 0.3, (0.45, 0.52, 1.0), 1.1),
    "VRM_DV2_EndCap": ((0.25, 0.2, 0.6), 0.0, 0.5, (0.36, 0.3, 0.85), 1.6),
}


def s2l(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def make_materials():
    for name, (base, met, rough, em, es) in PV.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
        bsdf.inputs["Base Color"].default_value = (*s2l(base), 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Emission Color"].default_value = (*s2l(em), 1.0)
        bsdf.inputs["Emission Strength"].default_value = es
        m.diffuse_color = (*base, 1.0)


make_materials()


# ================================================================== mesh builder (Unity-space input, per-face material + UV)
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


def revolve_convex(mb, c, e1, e2, n, prof, m, nseg=96, smooth=True, rmap=None):
    """revolve a CONVEX closed profile [(r, z)] (full circle) with exact outward edge normals; rmap(phi, r) -> r (r3 top compression)."""
    area = sum(prof[i][0] * prof[(i + 1) % len(prof)][1] - prof[(i + 1) % len(prof)][0] * prof[i][1] for i in range(len(prof)))
    sgn = 1.0 if area > 0 else -1.0
    phis = [2 * math.pi * k / nseg for k in range(nseg)]
    rm = rmap or (lambda ph, r: r)
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * rm(ph, r) + n * z) for ph in phis] for (r, z) in prof]
    npf = len(prof)
    for j in range(npf):
        j2 = (j + 1) % npf
        dr, dz = prof[j2][0] - prof[j][0], prof[j2][1] - prof[j][1]
        if abs(dr) + abs(dz) < 1e-7:
            continue
        nr_, nz_ = dz * sgn, -dr * sgn
        for k in range(nseg):
            k2 = (k + 1) % nseg
            ph = 0.5 * (phis[k] + (phis[k2] if k2 > k else 2 * math.pi))
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            uvs = [(k / nseg * 8, j / npf), ((k + 1) / nseg * 8, j / npf), ((k + 1) / nseg * 8, (j + 1) / npf), (k / nseg * 8, (j + 1) / npf)]
            mb.face((V[j][k], V[j][k2], V[j2][k2], V[j2][k]), m, uvs, er * nr_ + n * nz_, smooth)
    return V


def basis_from_normal(n):
    n = n.normalized()
    ref = UPV if abs(n.y) < 0.9 else Vector((1, 0, 0))
    e1 = ref.cross(n).normalized()
    return e1, n.cross(e1).normalized()


def lathe(mb, c, n, prof, m, nseg=24, smooth=True):
    """small revolve around axis n through c, open profile [(r, z)] from the axis to the axis (sockets / cups)."""
    e1, e2 = basis_from_normal(n)
    phis = [2 * math.pi * k / nseg for k in range(nseg)]
    pc = (sum(p[0] for p in prof) / len(prof), sum(p[1] for p in prof) / len(prof))
    V = [[mb.v(c + (e1 * math.cos(ph) + e2 * math.sin(ph)) * r + n * z) for ph in phis] for (r, z) in prof]
    for j in range(len(prof) - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            ph = phis[k] + math.pi / nseg
            er = e1 * math.cos(ph) + e2 * math.sin(ph)
            mid = ((prof[j][0] + prof[j + 1][0]) * 0.5, (prof[j][1] + prof[j + 1][1]) * 0.5)
            mb.face((V[j][k], V[j][k2], V[j + 1][k2], V[j + 1][k]), m, None, er * (mid[0] - pc[0] + 1e-4) + n * (mid[1] - pc[1]), smooth)


def sphere(mb, c, r, m, scale=(1, 1, 1), basis=None, nu=16, nv=10):
    e1, e2, n = basis
    rows = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rows.append([c + e1 * (r * scale[0] * math.sin(th) * math.cos(2 * math.pi * k / nu))
                     + e2 * (r * scale[1] * math.sin(th) * math.sin(2 * math.pi * k / nu))
                     + n * (r * scale[2] * math.cos(th)) for k in range(nu)])
    V = [[mb.v(p) for p in row] for row in rows]
    for i in range(len(V) - 1):
        for k in range(nu):
            k2 = (k + 1) % nu
            mb.face((V[i][k], V[i][k2], V[i + 1][k2], V[i + 1][k]), m, None, rows[i][k] - c, True)
    top, bot = mb.v(c + n * r * scale[2]), mb.v(c - n * r * scale[2])
    for k in range(nu):
        k2 = (k + 1) % nu
        mb.face((top, V[0][k], V[0][k2]), m, None, n, True)
        mb.face((bot, V[-1][k2], V[-1][k]), m, None, -n, True)


def tube_loop(mb, pts, radius, m, sides=8):
    n = len(pts)
    rings = []
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        a = (UPV.cross(t) if abs(t.y) < 0.9 else Vector((1, 0, 0)).cross(t)).normalized()
        # keep a consistent frame: a = component of (pts[i] - door axis) normal to t
        rad = pts[i] - (PD + ND * (pts[i] - PD).dot(ND))
        a = (rad - t * rad.dot(t)).normalized()
        b = t.cross(a).normalized()
        rings.append([pts[i] + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * radius for k in range(sides)])
    V = [[mb.v(p) for p in r] for r in rings]
    for i in range(n):
        i2 = (i + 1) % n
        for k in range(sides):
            k2 = (k + 1) % sides
            mb.face((V[i][k], V[i][k2], V[i2][k2], V[i2][k]), m, None, (rings[i][k] - pts[i]), True)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def er_(th):
    return E1 * math.cos(th) + E2 * math.sin(th)


# ================================================================== r3: inner-edge radius per angle (rim tiers compressed toward R_O)
R_CAP = P["R_O"] - 0.085             # keep >= 8.5 cm of gold (front tier + outer bevel) at the top; the 2.80 m box needs r 1.75-2.03 there
NG = 360
if R3:
    _req = []
    for j in range(NG):
        th = 2 * math.pi * j / NG
        e = er_(th)
        nd = max(env_need(PD + ND * z + e * P["R_II"], e) for z in (-0.21, -0.13, -0.065, 0.045, 0.16))
        _req.append(min(R_CAP, P["R_II"] + nd))
    RIN = [min(R_CAP, x) for x in dilate_smooth(_req, 0.45, 6)]
    RIN_RAW = _req
elif R4:
    CAPIN4 = float(os.environ.get("DOORV3_R4_CAPIN", "1.685"))     # = casing bore at the inner tier back (z 0.045) - 1.2 cm
    HW4 = math.radians(float(os.environ.get("DOORV3_R4_BLEND", "50")))
    _need = []
    for j in range(NG):
        th = 2 * math.pi * j / NG
        e = er_(th)
        _need.append(max(env_need(PD + ND * z + e * P["R_II"], e) for z in (-0.21, -0.13, -0.065, 0.045, 0.16)))
    _st = 2 * math.pi / NG
    _envl = []
    for j in range(NG):          # smooth bump envelope: max of cos^2 kernels (half width HW4) scaled by each angle's need
        b = 0.0
        for k in range(NG):
            if _need[k] > 0:
                d = min(abs(j - k), NG - abs(j - k)) * _st
                if d < HW4:
                    b = max(b, _need[k] * math.cos(0.5 * math.pi * d / HW4) ** 2)
        _envl.append(b)
    _sm = [sum(_envl[(j + i) % NG] for i in range(-3, 4)) / 7.0 for j in range(NG)]
    RIN = [P["R_II"] + min(CAPIN4 - P["R_II"], max(a, b)) for a, b in zip(_sm, _need)]
    RIN_RAW = [P["R_II"] + x for x in _need]
else:
    RIN = [P["R_II"]] * NG
    RIN_RAW = RIN


def rin_at(th):
    return interp_circ(RIN, th)


def rmap_rim(ph, r):
    ri = rin_at(ph)
    return ri + (r - P["R_II"]) * (P["R_O"] - ri) / (P["R_O"] - P["R_II"])


# r4: outer edge rises by K_OUT x the inner rise (K_OUT from a <= TOPPX px rise of the outer silhouette top); the band is split so
# the FRONT tier (bulbs) keeps its r2 width while possible, the inner tier + groove give way first (min WI_MIN).
WF0, WI0, WI_MIN = P["R_O"] - P["R_FI"], P["R_FI"] - P["R_II"], 0.05
K_OUT = 0.0


def band4(ph, k=None):
    k = K_OUT if k is None else k
    ri = rin_at(ph)
    ro = P["R_O"] + k * (ri - P["R_II"])
    wi = max(WI_MIN, (ro - ri) - WF0)
    return ri, ro, wi, (ro - ri) - wi


def rmap4(ph, r, k=None):
    ri, ro, wi, wf = band4(ph, k)
    if r <= P["R_FI"]:
        return ri + (r - P["R_II"]) * wi / WI0
    return ri + wi + (r - P["R_FI"]) * wf / WF0


FRONT_P, INNER_P = DS.front_tier(P), DS.inner_tier(P)


def outer_top_v(k):
    return min(proj(PD + er_(math.radians(thd)) * rmap4(math.radians(thd), r, k) + ND * z)[1]
               for thd in range(30, 151) for (r, z) in FRONT_P if r > P["R_FI"] + 0.05)


if R4:
    TOPPX = float(os.environ.get("DOORV3_R4_TOPPX", "15.5"))
    _v0 = outer_top_v(0.0)
    if (_v0 - outer_top_v(1.0)) * 864 <= TOPPX:
        K_OUT = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            if (_v0 - outer_top_v(mid)) * 864 <= TOPPX:
                lo = mid
            else:
                hi = mid
        K_OUT = lo
    rmap_rim = rmap4
    print("CHECK r4 rim: K_OUT %.3f, outer top rise %.1f px, inner max %.3f at %d deg, band at 75 / 90 deg %s" % (
        K_OUT, (_v0 - outer_top_v(K_OUT)) * 864, max(RIN), RIN.index(max(RIN)),
        [tuple(round(x, 3) for x in band4(math.radians(a))) for a in (75, 90)]))


print("CHECK r3 rim: R_CAP %.3f, inner edge max %.3f at %.0f deg, angles with r > R_II+1cm: %s" % (
    R_CAP, max(RIN), RIN.index(max(RIN)), [j for j in range(0, NG, 5) if RIN[j] > P["R_II"] + 0.01][:1] +
    [j for j in range(0, NG, 5) if RIN[j] > P["R_II"] + 0.01][-1:]))

# ================================================================== A. two-tier gold rim
new_objs = []
FRONT = DS.front_tier(P)
INNER = DS.inner_tier(P)
mb = MB("VRDR3_RimFront")
revolve_convex(mb, PD, E1, E2, ND, FRONT, "VRM_Gold", nseg=192, rmap=rmap_rim)
# bulbs: 12 on the crowned front face at the drum_v2 fitted phase (approved bulb blobs), in deep gold socket cups
N_BULB = 12
APP_BULBS = [0.6, 31.9, 63.5, 98.3, 132.0, 160.6, 184.3, 200.9]
RC_PX = (0.7573 * 1536, 0.3744 * 864)
R_B = 0.5 * (P["R_FI"] + P["R_O"]) - 0.005
Z_FACE = P["Z_F"] - P["CROWN"]


def img_ang(Pu):
    pu = proj(Pu)
    return math.degrees(math.atan2(RC_PX[1] - pu[1] * 864, pu[0] * 1536 - RC_PX[0])) % 360


def bulb_angles(ph0):
    return [img_ang(PD + (E1 * math.cos(math.radians(ph0 + 30.0 * k)) + E2 * math.sin(math.radians(ph0 + 30.0 * k))) * R_B
                    + ND * (Z_FACE - 0.05)) for k in range(N_BULB)]


def phase_cost(ph0):
    angs = bulb_angles(ph0)
    return sum(min(((a - b + 180) % 360 - 180) ** 2 for b in angs) for a in APP_BULBS)


BULB_PHASE = min((phase_cost(p * 0.5), p * 0.5) for p in range(60))[1]
bulb_pts = []
for k in range(N_BULB):
    ph = math.radians(BULB_PHASE + 360.0 * k / N_BULB)
    er = E1 * math.cos(ph) + E2 * math.sin(ph)
    kq = (P["R_O"] - rin_at(ph)) / (P["R_O"] - P["R_II"])
    sb = max(0.5, min(1.0, 1.5 * kq))          # r3: bulbs + cups shrink where the band is compressed (1.0 = r2)
    if R4:                                     # r4: cup (r 0.104) may overhang the front tier by <= 2 cm per side
        sb = max(0.7, min(1.0, (0.5 * band4(ph)[3] + 0.02) / 0.104))
    Q = PD + er * rmap_rim(ph, R_B) + ND * Z_FACE
    if Q.y < 0.15:
        continue
    # socket cup: flared gold collar standing 4 cm proud of the face, open toward the camera (profile from axis to axis)
    lathe(mb, Q, -ND, [(a * sb, b * sb) for (a, b) in
                       [(0.0, -0.005), (0.098, -0.005), (0.104, 0.012), (0.1, 0.036), (0.082, 0.046), (0.07, 0.03), (0.0, 0.03)]],
          "VRM_Gold", 24)
    bulb_pts.append((Q - ND * 0.072 * sb, sb))
new_objs.append(mb.finish())
mb = MB("VRDR3_Bulbs")
for c, sb in bulb_pts:
    sphere(mb, c, 0.078 * sb, "VRM_Bulb", scale=(1, 1, 0.82), basis=(E1, E2, ND), nu=16, nv=10)
print("CHECK r3 bulb scales", [round(sb, 2) for c, sb in bulb_pts])
new_objs.append(mb.finish())
mb = MB("VRDR3_RimInner")
revolve_convex(mb, PD, E1, E2, ND, INNER, "VRM_DR3_GoldDeep", nseg=192, rmap=rmap_rim)
# groove floor (seals the gap between the tiers): deep-orange annulus, 1.5 cm thick
GRV = [(P["R_IO"] - 0.006, -0.005), (P["R_FI"] + 0.006, -0.005), (P["R_FI"] + 0.006, 0.01), (P["R_IO"] - 0.006, 0.01)]
revolve_convex(mb, PD, E1, E2, ND, GRV, "VRM_DR3_GoldDeep", nseg=192, smooth=False, rmap=rmap_rim)
new_objs.append(mb.finish())
print("CHECK rim: bulb phase %.1f deg, bulbs %d, R_B %.3f, tris front %d inner %d" % (BULB_PHASE, len(bulb_pts), R_B,
      tris(new_objs[0]), tris(new_objs[2])))


# ================================================================== B. layered violet throat (envelope = current free opening)
def env_pts(th):
    ri = rin_at(th)                     # r3: the throat starts at the (compressed) inner tier back; r2 = R_II
    A = PD + ND * P["Z_IB"] + er_(th) * ri
    Mm = PD + ND * BORE_Z1 + er_(th) * ri
    if R4:                              # r4 GOAL B: right bore flares outward (cone), capped inside the casing bore
        rb = ri + flare4(th)
        lim = cas_lim(PD + ND * BORE_Z1 + er_(th) * rb)
        if lim is not None:
            rb = min(rb, lim)
        Mm = PD + ND * BORE_Z1 + er_(th) * rb
    Bb = A0 + (R0_ * math.cos(th) + UPV * math.sin(th)) * R_D          # = drum v3 shell start ring point (same index rule)
    return A, Mm, Bb


FLARE4 = float(os.environ.get("DOORV3_R4_FLARE", "0.15"))
FLARE4_HW = 70.0                   # upper side half width (deg)
FLARE4_HW_LO = float(os.environ.get("DOORV3_R4_FLARE_LO", "35"))   # lower side (build 1 = 70: the flared taper showed past the casing at the lower right)


def flare4(th):
    a = (math.degrees(th) + 180.0) % 360.0 - 180.0
    hw = FLARE4_HW if a >= 0 else FLARE4_HW_LO
    if abs(a) >= hw:
        return 0.0
    return FLARE4 * math.cos(0.5 * math.pi * a / hw) ** 2


def breakpoints(T, L1r=None):
    L1 = BORE_Z1 - P["Z_IB"] if L1r is None else L1r
    return [(0.0, 0.0, "W"), (0.035, G0, "W"), (0.125, G0, "W"), (0.16, G, "W"), (0.21, G, "W"), (0.30, 0.0, "R1"),
            (0.45, G, "W"), (L1 - 0.09, G, "W"),
            (L1, 0.0, "R2"), (L1 + 0.20 * T, G, "W"), (L1 + 0.36 * T, G, "W"), (L1 + 0.46 * T, 0.0, "R3"),
            (L1 + 0.68 * T, G, "W"), (L1 + 0.86 * T, G, "W"), (L1 + T, 0.0, "R4")]


ROLE_MAT = {"W": "VRM_DR3_ThroatWall", "R1": "VRM_DR3_RibViolet", "R2": "VRM_DR3_RibViolet", "R3": "VRM_DR3_RibBlueViolet",
            "R4": "VRM_DR3_RibCobalt"}
NSUB = {"W": 3, "R1": 4, "R2": 4, "R3": 4, "R4": 4}


SA_R = 0.125                        # r3: outward shift ramps in over the cavity behind the tiers (z 0.045 -> 0.17)


def shift_ramp(sa, L1, T):
    if sa <= SA_R:
        return smooth(max(0.0, sa / SA_R))
    if sa <= L1 + 0.6 * T:
        return 1.0
    return max(0.0, (L1 + T - sa) / T)       # straight taper from the shifted bore end to the drum v3 shell start ring (joint unchanged)


DSH = [0.0] * 180


def env_at(th, sa, g, shifted=True):
    """point on the throat at angle th, arclength sa along the envelope polyline, offset g OUTWARD from the envelope
    (+ the r3 per-angle outward shift)."""
    A, Mm, Bb = env_pts(th)
    L1 = (Mm - A).length
    if shifted and (R3 or R4):
        g = g + interp_circ(DSH, th) * shift_ramp(sa, L1, (Bb - Mm).length)
    if R4:
        p, o, tng = _env_at_raw(A, Mm, Bb, L1, sa, g)
        lim = cas_lim(p)
        # stay inside the lavender casing bore (bisection on g) - only where the envelope itself runs inside the bore; taper points whose
        # envelope is already beyond it lie inside the casing solid as in r2 (build 2: clamping them made a step that showed past the casing)
        if lim is not None and door_rad(p) > lim and door_rad(_env_at_raw(A, Mm, Bb, L1, sa, 0.0)[0]) <= lim + 0.02:
            lo, hi = g - 0.4, g
            for _ in range(18):
                mid = 0.5 * (lo + hi)
                if door_rad(_env_at_raw(A, Mm, Bb, L1, sa, mid)[0]) > lim:
                    hi = mid
                else:
                    lo = mid
            p, o, tng = _env_at_raw(A, Mm, Bb, L1, sa, lo)
        return p, o, tng
    return _env_at_raw(A, Mm, Bb, L1, sa, g)


def _env_at_raw(A, Mm, Bb, L1, sa, g):
    if sa <= L1:
        f = sa / L1
        base = A.lerp(Mm, f)
        tng = (Mm - A).normalized()
        ax = PD + ND * (base - PD).dot(ND)
    else:
        T = (Bb - Mm).length
        f = min(1.0, (sa - L1) / T)
        base = Mm.lerp(Bb, f)
        tng = (Bb - Mm).normalized()
        ax = (PD + ND * BORE_Z1).lerp(A0, f)
    o = base - ax
    o = (o - tng * o.dot(tng)).normalized()
    return base + o * g, o, tng


def smooth(t):
    return t * t * (3 - 2 * t)


# r3: per-angle outward shift of the throat so every envelope point behind the tiers (sa >= SA_R) clears the box
if R3 or R4:
    _draw = []
    for j in range(len(DSH)):
        th = 2 * math.pi * j / len(DSH)
        A, Mm, Bb = env_pts(th)
        L1, T = (Mm - A).length, (Bb - Mm).length
        best = 0.0
        for q in range(0, 25):
            sa = SA_R + (L1 + T - SA_R) * q / 24.0
            rp = shift_ramp(sa, L1, T)
            if rp < 0.05:
                continue
            p, o, tng = env_at(th, sa, 0.0, shifted=False)
            if R4 and cas_lim(p) is not None:
                continue                # r4: inside the casing z range the throat cannot move out (casing bore = limit)
            nd = env_need(p, o)
            if nd > 0:
                best = max(best, min(0.5, nd / rp))
        _draw.append(best)
    DSH = dilate_smooth(_draw, 0.8, 3)
    print("CHECK r3 throat shift: max %.3f m at %d deg, nonzero %d / %d angles" % (
        max(DSH), 2 * DSH.index(max(DSH)), sum(1 for x in DSH if x > 0.005), len(DSH)))


# rows: same breakpoint index for every angle -> a clean quad grid; each segment keeps its role / material
TH = [2 * math.pi * j / NT for j in range(NT)]
seg_rows = []                      # list of (sa_fn, g, role) rows
proto = breakpoints(1.0)
row_spec = []                      # (segment index, sub t)
for i in range(len(proto) - 1):
    n = NSUB[proto[i + 1][2]]
    for k in range(n):
        row_spec.append((i, k / n))
row_spec.append((len(proto) - 2, 1.0))


def throat_row(th):
    A, Mm, Bb = env_pts(th)
    T = (Bb - Mm).length
    bp = breakpoints(T, (Mm - A).length if R4 else None)
    out = []
    for (i, t) in row_spec:
        sa = bp[i][0] + (bp[i + 1][0] - bp[i][0]) * t
        g = bp[i][1] + (bp[i + 1][1] - bp[i][1]) * smooth(t)
        out.append(env_at(th, sa, g)[0])
    return out


ROWS = [throat_row(th) for th in TH]          # ROWS[j][row]
mb = MB("VRDR3_Throat")
VV = [[mb.v(p) for p in col] for col in ROWS]
nrow = len(row_spec)
for j in range(NT):
    j2 = (j + 1) % NT
    for r in range(nrow - 1):
        seg = row_spec[r][0]
        role = proto[seg + 1][2]
        c = ROWS[j][r]
        ax = PD + ND * (c - PD).dot(ND)
        uvs = [(j / NT * 16, r / nrow), ((j + 1) / NT * 16, r / nrow), ((j + 1) / NT * 16, (r + 1) / nrow), (j / NT * 16, (r + 1) / nrow)]
        mb.face((VV[j][r], VV[j2][r], VV[j2][r + 1], VV[j][r + 1]), ROLE_MAT[role], uvs, ax - c, True)
throat_obj = mb.finish()
new_objs.append(throat_obj)

# magenta glow lips on the three rib crests (tube surface stays >= 2 mm outside the envelope)
mb = MB("VRDR3_RibLips")
LIP_R = 0.014
for crest in (5, 8, 11):
    pts = []
    for th in TH:
        A, Mm, Bb = env_pts(th)
        bp = breakpoints((Bb - Mm).length, (Mm - A).length if R4 else None)
        sa = bp[crest][0] - 0.012
        p, o, tng = env_at(th, sa, LIP_R + 0.002)
        pts.append(p)
    tube_loop(mb, pts, LIP_R, "VRM_DR3_RibGlow", sides=8)
lips_obj = mb.finish()
new_objs.append(lips_obj)

# raised dark oval slots in the valleys (columns of vertical dashes on the left wall, dashes across the top / right)
mb = MB("VRDR3_Slots")
nslot = 0
SL_LEN, SL_W, SL_H = 0.12, 0.045, 0.012
for (va, vb) in ((6, 7), (9, 10), (12, 13)):
    for k in range(64):
        th = 2 * math.pi * (k + 0.5) / 64
        A, Mm, Bb = env_pts(th)
        bp = breakpoints((Bb - Mm).length, (Mm - A).length if R4 else None)
        L = bp[vb][0] - bp[va][0]
        if L < 0.09:
            continue
        nrows_s = 2 if L > 0.30 else 1
        for q in range(nrows_s):
            sa = bp[va][0] + L * (q + 1) / (nrows_s + 1)
            c, o, tng = env_at(th, sa, G)
            if c.y < WATER_Y + 0.35:
                continue
            tr = o.cross(tng).normalized()          # along the ring
            w = min(SL_W, 0.35 * L)
            ring0 = [c + tr * (SL_LEN * 0.5 * math.cos(2 * math.pi * i / 12)) + tng * (w * 0.5 * math.sin(2 * math.pi * i / 12)) - o * 0.002
                     for i in range(12)]
            ring1 = [c - o * SL_H + tr * (SL_LEN * 0.42 * math.cos(2 * math.pi * i / 12)) + tng * (w * 0.4 * math.sin(2 * math.pi * i / 12))
                     for i in range(12)]
            v0 = [mb.v(p) for p in ring0]
            v1 = [mb.v(p) for p in ring1]
            for i in range(12):
                i2 = (i + 1) % 12
                mb.face((v0[i], v0[i2], v1[i2], v1[i]), "VRM_DR3_RibViolet", None, (ring0[i] + ring1[i]) * 0.5 - c, True)
            mb.face(v1, "VRM_DV2_Slot", None, -o, False)
            nslot += 1
slots_obj = mb.finish()
new_objs.append(slots_obj)
print("CHECK throat rows %d tris %d, lips %d, slots %d (%d tris)" % (nrow, tris(throat_obj), tris(lips_obj), nslot, tris(slots_obj)))


# ================================================================== import the kept assets (read-only, preview + clearance reference)
def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.type == "MESH":
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
            for slot in o.material_slots:
                if slot.material:
                    base = slot.material.name.split(".")[0]
                    if base in PV:
                        slot.material = bpy.data.materials[base]
    return objs


imp = {}
for fn in ("DrumV3/VR_DrumV3_Shell.fbx", "DrumV2/VR_DrumV2_Door.fbx", "DrumV2/VR_DrumV2_RightMachine.fbx"):
    for o in import_fbx(ART + "/" + fn):
        imp[o.name.split(".")[0]] = o
print("CHECK imported", sorted(k for k, o in imp.items() if o.type == "MESH"))
rim_old = imp.get("VRD2_DoorRim")
if rim_old:
    vs = [U_v(v.co) for v in rim_old.data.vertices]
    cen = sum(vs, Vector()) / len(vs)
    print("CHECK import frame: old rim centroid (unity) %s vs door centre %s" % (tuple(round(x, 3) for x in cen), tuple(round(x, 3) for x in PD)))


# ================================================================== checks: free opening (door axis) + keep-out (track axis)
def free_stats(ob, ylo=WATER_Y, yhi=WATER_Y + 2.0, every=1):
    door_r, door_r_bore, keep = 1e9, 1e9, 1e9
    vs = ob.data.vertices
    for k in range(0, len(vs), every):
        Pu = U_v(ob.matrix_world @ vs[k].co)
        if not (ylo <= Pu.y <= yhi):
            continue
        z = (Pu - PD).dot(ND)
        rr = (Pu - PD - ND * z).length
        if -0.4 <= z <= BORE_Z1 + 0.02:
            door_r = min(door_r, rr)
        else:
            door_r_bore = min(door_r_bore, rr)
        if z <= 3.5:
            keep = min(keep, axis_coords(Pu)[1])
    f = lambda x: None if x > 1e8 else round(x, 4)
    return {"min_r_door_axis_z_le_0.77": f(door_r), "min_r_door_axis_taper": f(door_r_bore), "min_r_track_axis": f(keep)}


clear = {"new": {o.name: free_stats(o) for o in new_objs},
         "current": {n: free_stats(imp[n]) for n in ("VRD2_DoorRim", "VRD2_DoorLip", "VRD3_Throat") if n in imp}}
print("CHECK clearances", json.dumps(clear))


def box_stats(ob):
    """every vertex: signed distance to the r3 box (track frame, no margin), keep-out axis distance, free height near the centre."""
    dmin, keep, hc4, hc75, worst, dbeh = 1e9, 1e9, 1e9, 1e9, None, 1e9
    for v in ob.data.vertices:
        Pu = U_v(ob.matrix_world @ v.co)
        if Pu.z < 12.0 or Pu.z > 20.0:
            continue
        s, l, h, dax = track_coords(Pu)
        if h >= ENV["HMIN"]:
            keep = min(keep, dax)
        d = env_dist(s, l, h)
        if d is not None and d < dmin:
            dmin, worst = d, (round(s, 2), round(l, 3), round(h, 3))
        if d is not None and (Pu - PD).dot(ND) > 0.17:
            dbeh = min(dbeh, d)
        if ENV["s0"] <= s <= ENV["s1"] and h >= 1.0:
            if abs(l) <= 0.40:
                hc4 = min(hc4, h)
            if abs(l) <= 0.75:
                hc75 = min(hc75, h)
    f = lambda x: None if x > 1e8 else round(x, 4)
    return {"min_signed_dist_box": f(dmin), "worst_s_lat_h": worst, "min_signed_dist_box_behind_rim_z>0.17": f(dbeh), "min_r_keepout_axis": f(keep),
            "free_h_lat_0.40": f(hc4), "free_h_lat_0.75": f(hc75)}


BOX = {o.name: box_stats(o) for o in new_objs}
print("CHECK r3 box (|lat|<=%.2f, h %.2f..%.2f, s %.1f-%.1f; negative = inside)" % (ENV["W"], ENV["HMIN"], ENV["H"], ENV["s0"], ENV["s1"]),
      json.dumps(BOX))
# inner top edge in the compare image (inner tier front edge r R_II -> rin, z 0)
PXCH = []
for thd in range(30, 151):
    th = math.radians(thd)
    a, b = proj(PD + er_(th) * P["R_II"]), proj(PD + er_(th) * rin_at(th))
    PXCH.append((round(math.hypot((a[0] - b[0]) * 1536, (a[1] - b[1]) * 864), 1), thd))
_a, _b = proj(PD + er_(math.pi / 2) * P["R_II"]), proj(PD + er_(math.pi / 2) * rin_at(math.pi / 2))
PXREP = {"top_90deg_px": round(math.hypot((_a[0] - _b[0]) * 1536, (_a[1] - _b[1]) * 864), 1), "max_px_at_deg": max(PXCH),
         "inner_edge_r_at_90deg": round(rin_at(math.pi / 2), 4)}
print("CHECK r3 inner top edge px change", json.dumps(PXREP))

# ================================================================== r4 report: free heights (rule bands), silhouette px moves, goal B
R4REP = {}
if R4:
    r2objs = {}
    for o in import_fbx(FBX_DIR + "/VR_DoorV3.fbx"):            # the CURRENT Unity door (r2) for comparison, read-only, not rendered
        if o.type == "MESH":
            base = o.name.split(".")[0]
            o.name = "R2CMP_" + base
            o.hide_render = True
            r2objs[base] = o

    def box4(ob):
        f25, f45, worst, wm, keep = 1e9, 1e9, None, 1e9, 1e9
        for v in ob.data.vertices:
            Pu = U_v(ob.matrix_world @ v.co)
            if Pu.z < 12.0 or Pu.z > 20.0:
                continue
            s, l, h, dax = track_coords(Pu)
            if h >= 0.05:
                keep = min(keep, dax)
            if not (R4BOX["s0"] <= s <= R4BOX["s1"]) or h < 1.0:
                continue
            if abs(l) <= 0.25:
                f25 = min(f25, h)
            if abs(l) <= 0.45:
                f45 = min(f45, h)
            m = r4_req_margin(s, l, h)
            if m is not None and m < wm:
                wm, worst = m, (round(s, 2), round(l, 3), round(h, 3), round((Pu - PD).dot(ND), 3),
                                round(math.degrees(math.atan2((Pu - PD).dot(E2), (Pu - PD).dot(E1))), 1))
        f = lambda x: None if x > 1e8 else round(x, 4)
        return {"free_h_lat_0.25": f(f25), "free_h_lat_0.45": f(f45), "min_margin_vs_rule": f(wm),
                "worst_s_lat_h_zdoor_angdeg": worst, "min_r_keepout_axis_1.6": f(keep)}

    R4REP["rule"] = {"s": [13.5, 16.5], "lat_0.25_need_h": 2.70, "lat_0.45_need_h": 2.55, "h_counted_from": 1.0, "water_y": WATER_Y}
    R4REP["free_heights_r4"] = {o.name: box4(o) for o in new_objs}
    R4REP["free_heights_r2"] = {n: box4(o) for n, o in r2objs.items()}
    if "VRD2_DoorCasing" in imp:
        R4REP["free_heights_context_VRD2_DoorCasing"] = box4(imp["VRD2_DoorCasing"])
    # silhouette px moves (image polar about the fitted rim centre RC_PX, 1 deg bins): outer = max radius, inner = min radius
    def sil(mapf):
        lo, hi = {}, {}
        for k in range(720):
            ph = 2 * math.pi * k / 720
            for prof in (FRONT_P, INNER_P):
                for (r, z) in prof:
                    pu = proj(PD + er_(ph) * mapf(ph, r) + ND * z)
                    x, y = pu[0] * 1536, pu[1] * 864
                    b = int(round(math.degrees(math.atan2(RC_PX[1] - y, x - RC_PX[0])))) % 360
                    rr = math.hypot(x - RC_PX[0], y - RC_PX[1])
                    lo[b] = min(lo.get(b, 1e9), rr)
                    hi[b] = max(hi.get(b, -1e9), rr)
        return lo, hi
    lo2, hi2 = sil(lambda ph, r: r)
    lo4, hi4 = sil(rmap4)
    dout = {b: hi4[b] - hi2[b] for b in hi2 if b in hi4}
    din = {b: lo4[b] - lo2[b] for b in lo2 if b in lo4}
    bo, bi = max(dout, key=lambda b: dout[b]), max(din, key=lambda b: din[b])
    R4REP["px"] = {"outer_top_rise_px": round((_v0 - outer_top_v(K_OUT)) * 864, 1), "K_OUT": round(K_OUT, 4),
                   "outer_radial_px_at": {str(a): round(dout.get(a, 0), 1) for a in (0, 45, 60, 75, 90, 105, 120, 135, 180)},
                   "inner_radial_px_at": {str(a): round(din.get(a, 0), 1) for a in (0, 45, 60, 75, 90, 105, 120, 135, 180)},
                   "outer_max_px": [round(dout[bo], 1), bo], "inner_max_px": [round(din[bi], 1), bi],
                   "bins_outer_moved_gt_1px": [min([b for b in dout if dout[b] > 1] or [0]), max([b for b in dout if dout[b] > 1] or [0])],
                   "note": "image angle bins about RC_PX (0 = right, 90 = top); + = away from the opening centre"}
    R4REP["rim_profile"] = {"rin_deg": {str(a): round(rin_at(math.radians(a)), 3) for a in range(0, 181, 15)},
                            "band_ri_ro_wi_wf_at": {str(a): [round(x, 3) for x in band4(math.radians(a))] for a in (45, 60, 75, 90, 105, 120)},
                            "bulb_scales": [round(sb, 2) for c, sb in bulb_pts]}
    # goal B: inner boundary (min u) of the RIGHT throat (-70..70 deg) per image row band, r2 vs r4
    def right_minu(obs):
        out = {}
        for vc in (0.25, 0.30, 0.35, 0.40):
            best = 9.0
            for ob in obs:
                for v in ob.data.vertices:
                    Pu = U_v(ob.matrix_world @ v.co)
                    d = Pu - PD
                    if abs(math.degrees(math.atan2(d.dot(E2), d.dot(E1)))) > 70:
                        continue
                    pu = proj(Pu)
                    if abs(pu[1] - vc) <= 0.025 and pu[0] > 0.80:
                        best = min(best, pu[0])
            out["v%.2f" % vc] = round(best, 4)
        return out
    gb2 = right_minu([r2objs[n] for n in ("VRDR3_Throat", "VRDR3_RibLips") if n in r2objs])
    gb4 = right_minu([throat_obj, lips_obj])
    R4REP["goalB_right_throat_min_u"] = {"r2": gb2, "r4": gb4, "px_moved": {k: round((gb4[k] - gb2[k]) * 1536, 1) for k in gb2},
                                         "flare_m_at_0deg": FLARE4, "approved_band_u": [0.875, 0.895]}
    print("CHECK r4 report", json.dumps(R4REP))

# ================================================================== E. orange star clearance + transform options
star_rep = {}
stars = imp.get("VRD3_Stars")
if stars:
    vs = [U_v(v.co) for v in stars.data.vertices]
    sc = [axis_coords(p) for p in vs]
    oi = [i for i, c in enumerate(sc) if c[0] > 28.0]
    O = [vs[i] for i in oi]
    cen = sum(O, Vector()) / len(O)
    s_c, r_c, th_c = axis_coords(cen)
    Ac, tc, rc = axis(s_c)
    radial = cen - Ac
    radial = (radial - tc * radial.dot(tc)).normalized()

    def rexact(pts):
        return min(axis_coords(p)[1] for p in pts)

    def rmin(pts):          # fast: distance to the local drum axis line at the star (the star spans < 1.5 m of track)
        return min(((p - Ac) - tc * (p - Ac).dot(tc)).length for p in pts)

    def runner_d(pts):
        best = 1e9
        for p in pts:
            s_, _, _ = axis_coords(p)
            c0 = V3(TR.point(s_))
            h = max(0.0, min(1.0, (p - c0).dot(UPV)))
            best = min(best, (p - (c0 + UPV * h)).length)
        return best

    r0 = rexact(O)
    star_rep_fast_vs_exact = (round(rmin(O), 4), round(r0, 4))
    rmax = max(axis_coords(p)[1] for p in O)
    star_rep = {"s_range": [round(min(sc[i][0] for i in oi), 2), round(max(sc[i][0] for i in oi), 2)],
                "y_range": [round(min(p.y for p in O), 3), round(max(p.y for p in O), 3)],
                "centroid_unity": [round(x, 3) for x in cen], "centroid_angle_deg": round(th_c, 1),
                "min_r_track_axis": round(r0, 4), "max_r_track_axis": round(rmax, 4),
                "min_dist_runner_segment_water_to_plus1m": round(runner_d(O), 4),
                "fast_vs_exact_min_r": star_rep_fast_vs_exact}
    target = 1.65
    # (a) radial push along the drum radial through the star centroid
    d = 0.0
    while d < 0.4 and rmin([p + radial * d for p in O]) < target:
        d += 0.005
    Oa = [p + radial * d for p in O]
    pc0, pc1 = proj(cen), proj(cen + radial * d)
    star_rep["opt_a_radial_push"] = {"push_m": round(d, 3), "dir_unity": [round(x, 4) for x in radial], "min_r_after": round(rexact(Oa), 4),
                                     "max_r_after": round(max(axis_coords(p)[1] for p in Oa), 4),
                                     "img_shift_px": round(math.hypot((pc1[0] - pc0[0]) * 1536, (pc1[1] - pc0[1]) * 864), 1)}
    # (b) uniform scale about the outermost (wall contact) point
    pw = max(O, key=lambda p: axis_coords(p)[1])
    k = 1.0
    while k > 0.4 and rmin([pw + (p - pw) * k for p in O]) < target:
        k -= 0.01
    star_rep["opt_b_scale_about_wall_contact"] = {"scale": round(k, 2), "pivot_unity": [round(x, 3) for x in pw]}
    # (c) rotation (flatter against the wall) about a line through the wall-contact point: axial or around-the-drum direction
    circ = tc.cross(radial).normalized()
    best = None
    for name, axv in (("axial", tc), ("circumferential", circ)):
        for sgn in (1, -1):
            for a in range(1, 46):
                Rm = Matrix.Rotation(math.radians(a * sgn), 3, axv)
                Oc = [pw + Rm @ (p - pw) for p in O]
                if rmin(Oc) >= target:
                    if best is None or a < best[1]:
                        cq = sum(Oc, Vector()) / len(Oc)
                        p2 = proj(cq)
                        best = (name, a, sgn, round(math.hypot((p2[0] - pc0[0]) * 1536, (p2[1] - pc0[1]) * 864), 1),
                                round(max(axis_coords(p)[1] for p in Oc), 4), round(rexact(Oc), 4))
                    break
    if best:
        star_rep["opt_c_rotate_about_wall_contact"] = {"axis": best[0], "deg": best[1] * best[2], "img_shift_px": best[3],
                                                       "max_r_after": best[4], "min_r_after_exact": best[5], "pivot_unity": [round(x, 3) for x in pw]}
    print("CHECK orange star", json.dumps(star_rep))
    # optional fixed copy (radial push) for the lead: VR_DoorV3_StarFix.fbx (yellow + cyan unchanged, orange pushed)
    if EXPORT and STARFIX:
        fix_objs = []
        for nm, keep_orange in (("VRDR3_StarsYC", False), ("VRDR3_StarOrangeFix", True)):
            ob = stars.copy()
            ob.data = stars.data.copy()
            ob.name = nm
            bpy.context.scene.collection.objects.link(ob)
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.verts.ensure_lookup_table()
            oset = set(oi)
            kill = [v for v in bm.verts if (v.index in oset) != keep_orange]
            if keep_orange:
                oc = star_rep.get("opt_c_rotate_about_wall_contact")
                if oc:
                    axv = tc if oc["axis"] == "axial" else circ
                    Rm = Matrix.Rotation(math.radians(oc["deg"] + (1 if oc["deg"] > 0 else -1)), 3, axv)   # +1 deg margin
                    for v in bm.verts:
                        if v.index in oset:
                            v.co = B(pw + Rm @ (U_v(v.co) - pw))
                    star_rep["fix_applied"] = "rotate %+d deg (%s) about the wall contact point" % (oc["deg"] + (1 if oc["deg"] > 0 else -1), oc["axis"])
                else:
                    for v in bm.verts:
                        if v.index in oset:
                            v.co = B(U_v(v.co) + radial * d)
                    star_rep["fix_applied"] = "radial push %.3f m" % d
            bmesh.ops.delete(bm, geom=kill, context="VERTS")
            bm.to_mesh(ob.data)
            bm.free()
            ob.hide_render = True
            fix_objs.append(ob)
        star_rep["fix_fbx_objects"] = [o.name for o in fix_objs]

# ================================================================== preview scene: hide what the patch hides
HIDE = ["VRD2_DoorRim", "VRD2_DoorBulbs", "VRD2_DoorLip", "VRD3_Throat"]
for n in HIDE:
    if n in imp:
        imp[n].hide_render = True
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
world = bpy.data.worlds.new("DR3_World")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wnt = world.node_tree
bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None) or wnt.nodes.new("ShaderNodeBackground")
wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None) or wnt.nodes.new("ShaderNodeOutputWorld")
wnt.links.new(bg.outputs[0], wout.inputs[0])
bg.inputs[0].default_value = (0.05, 0.025, 0.1, 1.0)
bg.inputs[1].default_value = 1.0


def add_light(name, pu, energy, color, radius=0.3):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    try:
        ld.use_shadow = False
    except Exception:
        pass
    lo = bpy.data.objects.new(name, ld)
    lo.location = B(pu)
    scene.collection.objects.link(lo)


RIGHTV = V3(MD.RIGHT)
fit3 = json.load(open(ROOT + "/Captures/vr_s1/drum_v3/fit_final.json", encoding="utf-8"))
cc = PD + E1 * 2.42 + ND * 0.3
cc.y = 0.0
add_light("L_key", CAM_C + FWD * 1.5 + UPV * 1.2 + RIGHTV * 0.6, 260.0, (1.0, 0.85, 0.75), 1.5)
add_light("L_door", PD - ND * 1.2 + UPV * 0.5, 160.0, (1.0, 0.8, 0.6), 1.0)
add_light("L_mach", cc - E1 * 0.2 - ND * 2.5 + UPV * 2.0, 160.0, (1.0, 0.9, 0.95), 1.0)
for sk in fit3["ring_s"]:
    A, t, r = axis(sk)
    add_light("L_ring_%.0f" % sk, A - t * 1.2, 90.0, (1.0, 0.7, 0.4), 0.5)
for sk in fit3["seams"]:
    A, t, r = axis(sk)
    add_light("L_seam_%.0f" % sk, A - t * 0.6, 35.0, (0.75, 0.4, 1.0), 0.5)

camd = bpy.data.cameras.new("DR3_Cam")
camd.sensor_fit = "HORIZONTAL"
camd.sensor_width, camd.sensor_height, camd.lens = 36.0, 20.25, 25.0
camd.shift_y = -0.13 * 20.25 / 36.0
camd.clip_start, camd.clip_end = 0.05, 300.0
cam = bpy.data.objects.new("DR3_Cam", camd)
scene.collection.objects.link(cam)
cam.location = B(CAM_C)
cam.rotation_euler = (B(CAM_L) - B(CAM_C)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 864, 100
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
wc = world_to_camera_view(scene, cam, B(PD))
pu = proj(PD)
print("VERIFY camera door centre (blender u, v | formula u, v):", round(wc.x, 4), round(1 - wc.y, 4), round(pu[0], 4), round(pu[1], 4))
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = CAP + "/preview_%s.png" % TAG
bpy.ops.render.render(write_still=True)
print("PREVIEW", scene.render.filepath, "%.0f s" % (time.time() - T0))
if VIEW2:
    cam2d = bpy.data.cameras.new("DR3_Cam2")
    cam2d.lens = 20.0
    cam2d.clip_start, cam2d.clip_end = 0.05, 300.0
    cam2 = bpy.data.objects.new("DR3_Cam2", cam2d)
    scene.collection.objects.link(cam2)
    eye = PD - ND * 2.3 - E1 * 2.3 + UPV * 0.35
    look = PD + ND * 0.7 + E1 * 0.35 + UPV * 0.05
    cam2.location = B(eye)
    cam2.rotation_euler = (B(look) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam2
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.filepath = CAP + "/view34_%s.png" % TAG
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", scene.render.filepath)
    scene.camera = cam


# ================================================================== export + unity_patch.json
def export(objs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False, colors_type="SRGB")
    print("EXPORTED", path, "objects", len(objs), "tris", sum(tris(o) for o in objs))


report = {"tag": TAG, "design": P, "valley_G": G, "bulb_phase_deg": BULB_PHASE, "bulbs": len(bulb_pts), "bulb_r": R_B,
          "slots": nslot, "throat_rows": nrow, "clearances": clear, "orange_star": star_rep,
          "r3": {"on": R3, "env": ENV, "R_CAP": R_CAP, "box": BOX, "inner_top_px": PXREP, "throat_shift_max": max(DSH),
                 "rin_deg": [round(RIN[j], 4) for j in range(0, NG, 5)], "rin_raw_deg": [round(RIN_RAW[j], 4) for j in range(0, NG, 5)]},
          "tris": {o.name: tris(o) for o in new_objs}, "r4": R4REP}
report["tris_total"] = sum(report["tris"].values())


def lit_mat(em_srgb):
    e = list(s2l(em_srgb))
    return {"shader": "Universal Render Pipeline/Lit",
            "colors": {"_BaseColor": [round(x * 0.5, 4) for x in e] + [1], "_EmissionColor": [round(x, 4) for x in e] + [1]},
            "floats": {"_Smoothness": 0.3, "_Metallic": 0.2, "_EnvironmentReflections": 0.0, "_SpecularHighlights": 0.0},
            "keywords": ["_EMISSION", "_ENVIRONMENTREFLECTIONS_OFF", "_SPECULARHIGHLIGHTS_OFF"]}


if EXPORT:
    fbx = (ART + "/_LeadTests/VR_DoorV3_r4test.fbx") if R4 else (FBX_DIR + "/VR_DoorV3.fbx")   # r4 never overwrites the saved r2 FBX
    export(new_objs, fbx)
    if star_rep.get("fix_fbx_objects"):
        export([bpy.data.objects[n] for n in star_rep["fix_fbx_objects"]], FBX_DIR + "/VR_DoorV3_StarFix.fbx")
    used = sorted({m.name for ob in new_objs for m in ob.data.materials})
    patch = {
        "assets": [{"name": "VR_DoorV3", "fbx": "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/DoorV3/VR_DoorV3.fbx",
                    "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1, "materials": {m: m for m in used}}],
        "materials": {
            "VRM_DR3_GoldDeep": {"shader": "BWK/Gold",
                                 "colors": {"_HighColor": [1.0, 0.66, 0.3, 1], "_MidColor": [0.82, 0.3, 0.03, 1], "_LowColor": [0.3, 0.07, 0.01, 1]},
                                 "floats": {"_Brightness": 0.56, "_Emission": 0.05, "_SpecStrength": 1.8, "_Contrast": 1.8,
                                            "_GlintStrength": 1.4, "_Sparkle": 0.4}},
            "VRM_DR3_RibViolet": lit_mat(PV["VRM_DR3_RibViolet"][3]),
            "VRM_DR3_RibBlueViolet": lit_mat(PV["VRM_DR3_RibBlueViolet"][3]),
            "VRM_DR3_RibCobalt": lit_mat(PV["VRM_DR3_RibCobalt"][3]),
            "VRM_DR3_ThroatWall": lit_mat(PV["VRM_DR3_ThroatWall"][3]),
            "VRM_DR3_RibGlow": {"shader": "BWK/Emissive", "colors": {"_Color": [1.0, 0.3, 0.82, 1]},
                                "floats": {"_Intensity": 2.6, "_CoreWhite": 0.0, "_PulseAmount": 0.0, "_HaloBoost": 1.0}}},
        "materials_kept_from_unity": [m for m in used if not m.startswith("VRM_DR3_")],
        "hide_prefixes": list(HIDE),
        "hide_exact": list(HIDE),
        "drop_assets": [],
        "keep_assets": ["VR_DrumV2_Door", "VR_DrumV2_RightMachine", "VR_DrumV3_Shell"],
        "notes": ("r4 test: Assets/BubbleWashKingdom/Art/VideoRebuild_S1/_LeadTests/VR_DoorV3_r4test.fbx (same 6 objects / names / material slots; swap it in for DoorV3/VR_DoorV3.fbx after testing)" if R4 else ""),
    }
    with open(CAP + "/unity_patch_%s.json" % TAG, "w", encoding="utf-8") as f:
        json.dump(patch, f, indent=1)
with open(CAP + "/fit_%s.json" % TAG, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=1)

# r3 sheet: approved scenery-only | r2 preview (preview_final.png) | this preview, door crop u .55-1.0 v 0-.56
if R3 or R4:
    import numpy as np

    def load_px(path):
        im = bpy.data.images.load(path)
        w, h = im.size
        a = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)[::-1]            # top-down
        if (w, h) != (1536, 864):
            yi = (np.arange(864) * h / 864).astype(int)
            xi = (np.arange(1536) * w / 1536).astype(int)
            a = a[yi][:, xi]
        return a[: int(0.56 * 864), int(0.55 * 1536):]

    tiles = [load_px(ROOT + "/Captures/vr_s1/scenery_ref/scenery_aligned_1536.png"), load_px(CAP + "/preview_final.png"),
             load_px(CAP + "/preview_%s.png" % TAG)]
    gap = np.ones((tiles[0].shape[0], 6, 4), dtype=np.float32)
    sheet = np.concatenate([tiles[0], gap, tiles[1], gap, tiles[2]], axis=1)
    sheet[..., 3] = 1.0
    hh, ww = sheet.shape[:2]
    out = bpy.data.images.new("SHEET_r3", ww, hh)
    out.pixels.foreach_set(sheet[::-1].ravel())
    out.filepath_raw = CAP + "/SHEET_%s.png" % TAG
    out.file_format = "PNG"
    out.save()
    print("PREVIEW sheet", out.filepath_raw, ww, hh)
print("DONE door_v3 %s in %.0f s" % (TAG, time.time() - T0))
