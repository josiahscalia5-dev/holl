# VR_S1 opening screen (video 0.00 s) - CONSOLE v2 (owner item A11, tracker OWNER_0730_REAL_3D_ASSET_TRACKER.csv):
# a ROUNDED, CHUNKY, glossy hot-pink cabinet with a rounded gold-framed INSET dark display + round-tube cyan T-shirt neon,
# two RAISED domed buttons with bevelled rims, a rounded latch slot at the right end, a lighter bullnose top lip and a lower
# moulding. Replaces the study's flat tilted slab (VRS_Raspberry_enameled_housing + lip + display + buttons) of VRS_Console.
# Run:  bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/console_v2.py console_v2
#       env C2_TAG=<name> (render prefix), C2_RENDER=0 (skip previews), C2_EXPORT=0 (skip FBX)
#
# Placement convention = the towel kit's: works in the STUDY frame (owner's study .blend opened READ-ONLY, never saved),
# exports only the new objects with the study_export FBX settings, so the FBX takes the VRS_Console assembler transform
# (Unity pos [2.2306, 0.0342, 7.8895], rot [0, 154.8085, 0], scale 0.37).
#
# Fit (measured on Captures/vr_s1/scenery_ref/scenery_aligned_1536.png at the locked compare camera = the study reference
# camera at (0,0,2.7) looking +Y, 25 mm, shift_y -0.073125): the approved display frame / outline / buttons are a consistent
# rectangle only on a front plane yawed ~40 deg further than the study slab (display L/R edge ratio 1.03, buttons round),
# anchored at the yellow button on the study plane. Every landmark below is a pixel of the approved frame, cast onto that
# plane; the cabinet is a skewed prism extruded along the study's depth direction (so it stays under the towel stacks),
# its top tilted about the front-top edge (angle fitted to the towel bottoms).
import json
import math
import os
import re
import time

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = "C:/Users/josia/thanksgiving"
SRC = ROOT + "/Tools/Blender/work/opening_study_v2_src/BWK_Opening_v2.blend"
CAP = ROOT + "/Captures/vr_s1/console_v2"
FBX_WORK = ROOT + "/Tools/Blender/work/console_v2_VR_ConsoleV2.fbx"
TOWEL_FBX = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Console/VR_TowelStacks_v1.fbx"
TAG = os.environ.get("C2_TAG", "dev")
DO_RENDER = os.environ.get("C2_RENDER", "1") == "1"
DO_EXPORT = os.environ.get("C2_EXPORT", "1") == "1"
U2M = 0.37
W, H = 1536, 864

# ------------------------------------------------------------------ reference camera (study frame)
CO = Vector((0.0, 0.0, 2.7))
FMM, SW, SH = 25.0, 36.0, 20.25
SHY = -0.073125 * SW


def proj(p):
    y = p[1] - CO[1]
    return (0.5 + FMM * (p[0] - CO[0]) / (SW * y), 0.5 - (FMM * (p[2] - CO[2]) / y - SHY) / SH)


def ray(u, v):
    return Vector(((u - 0.5) * SW, FMM, (0.5 - v) * SH + SHY)).normalized()


# ------------------------------------------------------------------ front plane
N0 = Vector((0.18032333, -0.98176861, 0.0601157))          # study slab front normal (survey2 ray fit)
C0 = Vector((-6.17345978, 10.84938152, 4.87096957))
YAW = 40.0                                                    # extra yaw of the face (deg), fitted on the approved display
NF = (Matrix.Rotation(math.radians(YAW), 3, 'Z') @ N0).normalized()
E1 = (-NF.cross(Vector((0, 0, 1)))).normalized()            # in-plane right
E2 = NF.cross(E1).normalized()                                # in-plane up
_d = ray(0.191, 0.221)
A = CO + _d * ((C0 - CO).dot(N0) / _d.dot(N0))                # anchor = yellow button on the study plane
BDIR = Vector((-N0.x, -N0.y, 0.0)).normalized()               # study depth direction (horizontal, into the scene)


def P3(s, t, h=0.0):
    return A + E1 * s + E2 * t + NF * h


def st(upx, vpx):
    """approved pixel (1536x864) -> plane coords (s, t)"""
    d = ray(upx / W, vpx / H)
    p = CO + d * ((A - CO).dot(NF) / d.dot(NF))
    q = p - A
    return (q.dot(E1), q.dot(E2))


def px(p):
    u, v = proj(p)
    return (u * W, v * H)


def px_per_unit(s, t):
    a, b = px(P3(s - 0.05, t)), px(P3(s + 0.05, t))
    return math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1


# ------------------------------------------------------------------ approved landmarks (px at 1536x864, scenery-only frame)
L = dict(
    topL=(35, 55), topR=(439, 160),            # face top = lower boundary of the lighter top lip
    botL=(31, 235), botR=(435, 280),           # face bottom edge
    right=(450, 216),                          # right end of the rounded cabinet (rounded end cap ~455)
    dTL=(72, 89), dTR=(247, 131), dBR=(246, 240), dBL=(80, 215),   # gold display frame, outer corners
    gTL=(95, 103), gBR=(232, 225),             # dark glass opening corners
    shL=(120, 164), shR=(218, 173), shT=(170, 125), shB=(170, 205),  # T-shirt neon extents
    yel=(293, 191), blu=(358, 205),            # button centres
    latT=(414, 193), latB=(415, 272), latL=(399, 233), latR=(429, 233),  # latch slot outer
)
R_PX = dict(yel=23.5, blu=21.0)                # button radii (px)
LIP_UP = 0.20                                  # lip band height above the face top line (plane units)
DEPTH = float(os.environ.get("C2_DEPTH", "2.1"))


def line_t(a, b, s):
    (s0, t0), (s1, t1) = a, b
    return t0 + (t1 - t0) * (s - s0) / (s1 - s0)


# ------------------------------------------------------------------ 2D helpers
def rounded(poly, radii, k=8):
    out = []
    n = len(poly)
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        d = min(r, 0.45 * (p1 - p0).length, 0.45 * (p2 - p1).length)
        a = p1 + (p0 - p1).normalized() * d
        b = p1 + (p2 - p1).normalized() * d
        for j in range(k + 1):
            u = j / k
            q = a * (1 - u) ** 2 + p1 * 2 * (1 - u) * u + b * u * u
            out.append((q.x, q.y))
    return out


def rrect(cs, ct, w, h, r, rot=0.0, k=8):
    c, s_ = math.cos(rot), math.sin(rot)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = [(cs + x * c - y * s_, ct + x * s_ + y * c) for x, y in pts]
    return rounded(pts, r, k)


def new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    return ob


def prism(bm, pts, h0, back, mi=0, dz=None):
    """solid: polygon pts (s,t) at height h0 on the plane, extruded by the world vector back"""
    F = [bm.verts.new(P3(s, t, h0)) for s, t in pts]
    B = [bm.verts.new(P3(s, t, h0) + back + Vector((0, 0, dz(s) if dz else 0.0))) for s, t in pts]
    n = len(pts)
    fs = [bm.faces.new(F), bm.faces.new(list(reversed(B)))]
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((F[j], F[i], B[i], B[j])))
    for f in fs:
        f.material_index = mi
    return fs


def ring(bm, outer, inner, h0, h1, mi=0):
    n = len(outer)
    O0 = [bm.verts.new(P3(s, t, h0)) for s, t in outer]
    O1 = [bm.verts.new(P3(s, t, h1)) for s, t in outer]
    I0 = [bm.verts.new(P3(s, t, h0)) for s, t in inner]
    I1 = [bm.verts.new(P3(s, t, h1)) for s, t in inner]
    for i in range(n):
        j = (i + 1) % n
        for q in ((O1[i], O1[j], I1[j], I1[i]), (O0[j], O0[i], I0[i], I0[j]), (O0[i], O0[j], O1[j], O1[i]),
                  (I0[j], I0[i], I1[i], I1[j])):
            bm.faces.new(q).material_index = mi


def lathe(bm, cs, ct, prof, seg=40, mi=0):
    rings = []
    for rho, h in prof:
        if rho < 1e-6:
            rings.append([bm.verts.new(P3(cs, ct, h))])
        else:
            rings.append([bm.verts.new(P3(cs + rho * math.cos(2 * math.pi * i / seg), ct + rho * math.sin(2 * math.pi * i / seg), h))
                          for i in range(seg)])
    bm.faces.new(list(reversed(rings[0]))).material_index = mi
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(b) == 1:
                bm.faces.new((a[i], a[j], b[0])).material_index = mi
            else:
                bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mi


def bevel(ob, w, seg, ang=30.0):
    m = ob.modifiers.new("Bevel", 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(ang)
    m.profile = 0.5
    m.use_clamp_overlap = True
    try:
        m.harden_normals = True
    except Exception:
        pass
    for p in ob.data.polygons:
        p.use_smooth = True


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


# ------------------------------------------------------------------ materials (Blender preview only; Unity values in unity_patch.json)
def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def mat(name, hexs, rough=0.35, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = lin(hexs) + [1.0]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs and metal < 0.5:
        b.inputs["Specular IOR Level"].default_value = 0.25
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in b.inputs:
                b.inputs[k].default_value = lin(emit) + [1.0]
                break
        b.inputs["Emission Strength"].default_value = es
    return m


def vrs(n):
    return "VRS_" + re.sub(r"[^A-Za-z0-9]+", "_", n).strip("_")


# objects of VRS_Console that the new cabinet replaces (Unity names) + reason
HIDE = {
    "VRS_Raspberry_enameled_housing": "flat tilted slab body -> VRC2_Cabinet",
    "VRS_Upper_enamel_lip": "flat tilted top lip -> VRC2_TopLip",
    "VRS_Raised_lower_pink_moulding": "flat lower moulding in the old slab plane -> VRC2_Plinth",
    "VRS_Brass_display_case": "flat display frame -> VRC2_DisplayFrame",
    "VRS_Deep_blue_glass": "flat display glass -> VRC2_DisplayGlass",
    "VRS_Inset_gasket": "old display gasket (would float in front of / behind the new face)",
    "VRS_Subtle_engraved_screen_grid": "old screen grid (approved glass is plain)",
    "VRS_Shirt_outline_blue_tube": "old shirt outline -> VRC2_ShirtNeon",
    "VRS_Shirt_outline_cyan_luminous_core": "old shirt core -> VRC2_ShirtNeon",
    "VRS_Yellow_domed_pushbutton": "inset disc button -> VRC2_Buttons",
    "VRS_Yellow_pushbutton_foot": "inset disc button foot -> VRC2_Buttons",
    "VRS_Blue_domed_pushbutton": "inset disc button -> VRC2_Buttons",
    "VRS_Blue_pushbutton_foot": "inset disc button foot -> VRC2_Buttons",
    "VRS_Enamel_fastener_0": "fastener on the old slab plane (floats off the new face)",
    "VRS_Enamel_fastener_1": "fastener on the old slab plane (floats off the new face)",
    "VRS_Enamel_fastener_2": "fastener on the old slab plane (floats off the new face)",
    "VRS_Enamel_fastener_3": "fastener on the old slab plane (floats off the new face)",
    "VRS_Enamel_fastener_4": "fastener on the old slab plane (floats off the new face)",
}
HEAVY = ["02  Water flume and moulded rails", "06  Axle and striped wash brush",
         "07  Pink plush mascot and rib-knit bobble hat", "08  Paw medallions and cut gems",
         "09  Foam, spray and iridescent bubbles"]


def unity_world(p):
    """study point -> Unity world (VRS_Console transform)"""
    lx, ly, lz = -p.x * U2M, p.z * U2M, -p.y * U2M
    a = math.radians(154.8085)
    return (2.2306 + lx * math.cos(a) + lz * math.sin(a), 0.0342 + ly, 7.8895 - lx * math.sin(a) + lz * math.cos(a))


def main():
    global COL
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=SRC)                 # READ-ONLY: never saved
    sc = bpy.context.scene
    COL = bpy.data.collections.new("ConsoleV2")
    sc.collection.children.link(COL)
    print("CHECK plane: NF %s E1 %s E2 %s A %s BDIR %s" % (tuple(round(x, 4) for x in NF), tuple(round(x, 4) for x in E1),
                                                          tuple(round(x, 4) for x in E2), tuple(round(x, 3) for x in A),
                                                          tuple(round(x, 4) for x in BDIR)))
    S = {k: st(*v) for k, v in L.items()}
    print("CHECK landmarks (s,t):", {k: (round(a, 3), round(b, 3)) for k, (a, b) in S.items()})

    # ---- towels (context + top fit): import the installed kit (study frame round trip)
    before = set(bpy.data.objects.keys())
    try:
        bpy.ops.import_scene.fbx(filepath=TOWEL_FBX, axis_forward='-Z', axis_up='Y')
    except Exception as ex:
        print('CHECK import_scene.fbx failed', ex)
        bpy.ops.wm.fbx_import(filepath=TOWEL_FBX)
    towels = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before if bpy.data.objects[n].type == 'MESH']
    for o in towels:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if o.name.endswith("_1") or "Shelf" in o.name:
            print("CHECK towel import %s bbox min %s max %s" % (o.name, tuple(round(min(p[i] for p in bb), 3) for i in range(3)),
                                                              tuple(round(max(p[i] for p in bb), 3) for i in range(3))))
    tw_m = bpy.data.materials.get("VRM_TowelTerry")
    if tw_m:
        tw_m.use_nodes = True
        nt = tw_m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        ca = nt.nodes.new("ShaderNodeVertexColor")
        ca.layer_name = "Col"
        nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.9

    # ---- geometry frame values
    sL = st(-90, 30)[0]                                         # beyond the left image edge
    sR = S["right"][0]
    tt = lambda s: line_t(S["topL"], S["topR"], s)
    tb = lambda s: line_t(S["botL"], S["botR"], s)

    # top tilt: the lip top surface passes through the lip's front-top edge; choose its back tilt so the towel bottoms rest on it
    Etop = (P3(1.0, tt(1.0) + LIP_UP, 0.08) - P3(0.0, tt(0.0) + LIP_UP, 0.08)).normalized()
    p_top = P3(0.0, tt(0.0) + LIP_UP, 0.08)
    bot_pts = {"L": [], "R": []}
    for o in towels:
        m = re.match(r"VR_Towel_([LR])_1$", o.name)
        if m:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            zmin = min(v.z for v in vs)
            bot_pts[m.group(1)] = [v for v in vs if v.z < zmin + 0.06]

    def gaps(th):
        bd = (BDIR + Vector((0, 0, math.tan(math.radians(th))))).normalized()
        Nn = Etop.cross(bd).normalized()
        if Nn.z < 0:
            Nn = -Nn
        out = {}
        for k, pts in bot_pts.items():
            if pts:
                ds = sorted(((q - p_top).dot(Nn) / Nn.z for q in pts))
                out[k] = (ds[0], ds[len(ds) // 2])
        return out, bd

    best = None
    for i in range(-10, 61):
        th = i * 0.5
        g, bd = gaps(th)
        if not g:
            break
        worst = min(v[0] for v in g.values())
        score = abs(g['L'][0] - 0.005) if 'L' in g else max(abs(v[0]) for v in g.values())   # L rests; R gets the back twist
        if best is None or score < best[0]:
            best = (score, th, g, bd)
    if best is None:
        TH, BD = 0.0, BDIR
        print("CHECK towel fit: no towel bottoms found")
    else:
        TH, BD = best[1], best[3]
        print("CHECK towel fit: tilt %.1f deg, gaps (min, median) per stack (study units):" % TH,
              {k: (round(a, 3), round(b, 3)) for k, (a, b) in best[2].items()})
    back = BD * DEPTH
    # back twist: raise the back edge of the top along s so the right stack (which floats at the L-fitted tilt) rests too
    TW = dict(sL=0.0, sR=1.0, raise_=0.0)
    if best is not None and 'R' in best[2] and bot_pts['L'] and bot_pts['R']:
        cs = {k: sum((q - A).dot(E1) for q in v) / len(v) for k, v in bot_pts.items()}
        fr = sum((q - p_top).dot(BD) for q in bot_pts['R']) / len(bot_pts['R']) / DEPTH
        TW = dict(sL=cs['L'], sR=cs['R'], raise_=max(0.0, (best[2]['R'][0] - 0.005) / max(fr, 0.2)), fracR=fr)
    print("CHECK back twist:", {k: round(v, 3) for k, v in TW.items()})
    POST = {}
    if best is not None:
        bd0 = best[3]
        Nn = Etop.cross(bd0).normalized()
        Nn = Nn if Nn.z > 0 else -Nn
        for k, pts in bot_pts.items():
            if pts:
                def _dz(q):
                    x = min(1.0, max(0.0, ((q - A).dot(E1) - TW['sL']) / (TW['sR'] - TW['sL'] + 1e-9)))
                    return TW['raise_'] * x * x * (3 - 2 * x) * max(0.0, (q - p_top).dot(bd0)) / DEPTH
                ds = sorted(((q - p_top).dot(Nn) / Nn.z - _dz(q) for q in pts))
                POST[k] = [round(ds[0], 3), round(ds[len(ds) // 2], 3)]
    print('CHECK towel gaps after twist (min, median; study units):', POST)

    def dz(s):
        x = min(1.0, max(0.0, (s - TW['sL']) / (TW['sR'] - TW['sL'] + 1e-9)))
        return TW['raise_'] * x * x * (3 - 2 * x)

    # ---- materials
    m_cab = mat("VRM_C2_Cabinet", "#FF30D8", rough=0.42, emit="#FF2FC8", es=0.12)
    m_lip = mat("VRM_C2_Lip", "#FF9CFF", rough=0.40, emit="#FF9CFF", es=0.06)
    m_gl = mat("VRM_C2_Glass", "#0E2238", rough=0.55, emit="#1D4C7A", es=0.9)
    m_neon = mat("VRM_C2_ShirtNeon", "#00B0FF", rough=0.3, emit="#00A8FF", es=2.2)
    m_y = mat("VRM_C2_ButtonYellow", "#FFD000", rough=0.3, emit="#FFC800", es=0.8)
    m_b = mat("VRM_C2_ButtonBlue", "#0098FF", rough=0.3, emit="#0090FF", es=0.8)
    m_g = bpy.data.materials.get("VRM_Gold") or mat("VRM_Gold", "#F0A030", rough=0.3, metal=1.0)
    objs = []

    # ---- cabinet body (chunky rounded prism)
    bm = bmesh.new()
    cab = [(sL, tb(sL)), (sR, tb(sR)), (sR, tt(sR) + 0.06), (sL, tt(sL) + 0.06)]
    prism(bm, rounded(cab, [0.3, 0.5, 0.5, 0.3], 10), 0.0, back, dz=dz)
    ob = new_obj("VRC2_Cabinet", bm, [m_cab])
    bevel(ob, 0.22, 6)
    objs.append(ob)

    # ---- top lip (lighter bullnose slab; its top carries the towels)
    bm = bmesh.new()
    lip = [(sL, tt(sL) - 0.02), (sR - 0.02, tt(sR - 0.02) - 0.02), (sR - 0.02, tt(sR - 0.02) + LIP_UP), (sL, tt(sL) + LIP_UP)]
    prism(bm, rounded(lip, [0.08, 0.14, 0.14, 0.08], 6), 0.05, back + NF * -0.05, dz=dz)
    ob = new_obj("VRC2_TopLip", bm, [m_lip])
    bevel(ob, 0.10, 5)
    objs.append(ob)

    # ---- lower moulding (raised band along the bottom)
    bm = bmesh.new()
    pl = [(sL, tb(sL) + 0.02), (sR - 0.16, tb(sR - 0.16) + 0.02), (sR - 0.16, tb(sR - 0.16) + 0.30), (sL, tb(sL) + 0.30)]
    prism(bm, rounded(pl, 0.12, 6), 0.06, NF * -0.2)
    ob = new_obj("VRC2_Plinth", bm, [m_cab])
    bevel(ob, 0.045, 4)
    objs.append(ob)

    # ---- display (rotated rounded rectangle fitted to the four frame corners)
    tl, tr, br, bl = (Vector(S[k]) for k in ("dTL", "dTR", "dBR", "dBL"))
    dc = (tl + tr + br + bl) / 4.0
    rot = 0.5 * (math.atan2(*(tr - tl)[::-1]) + math.atan2(*(br - bl)[::-1]))
    dw = 0.5 * ((tr - tl).length + (br - bl).length)
    dh = 0.5 * ((tl - bl).length + (tr - br).length)
    cr, sr_ = math.cos(-rot), math.sin(-rot)

    def loc(p):                      # plane coords -> display-local (x right, y up)
        d = Vector(p) - dc
        return Vector((d.x * cr - d.y * sr_, d.x * sr_ + d.y * cr))
    g0, g1 = loc(S["gTL"]), loc(S["gBR"])
    mx = 0.5 * ((dw / 2 + g0.x) + (dw / 2 - g1.x))
    my = 0.5 * ((dh / 2 - g0.y) + (dh / 2 + g1.y))
    m_in = 0.5 * (mx + my)
    print("CHECK display: centre %s rot %.1f deg w %.3f h %.3f frame width x %.3f y %.3f" % (tuple(round(x, 3) for x in dc),
                                                                                           math.degrees(rot), dw, dh, mx, my))
    rad = 0.22 * dh
    dw, dh, m_in = dw * 1.035, dh * 1.045, m_in * 1.2       # b1 overlay: approved frame slightly larger + thicker
    outer = rrect(dc.x, dc.y, dw, dh, rad, rot, 8)
    inner = rrect(dc.x, dc.y, dw - 2 * m_in, dh - 2 * m_in, max(0.06, rad - m_in), rot, 8)
    bm = bmesh.new()
    ring(bm, outer, inner, -0.03, 0.17)
    ob = new_obj("VRC2_DisplayFrame", bm, [m_g])
    bevel(ob, 0.05, 4, 40.0)
    objs.append(ob)
    bm = bmesh.new()
    prism(bm, rrect(dc.x, dc.y, dw - 2 * m_in + 0.06, dh - 2 * m_in + 0.06, max(0.06, rad - m_in + 0.03), rot, 8), 0.035, NF * -0.05)
    ob = new_obj("VRC2_DisplayGlass", bm, [m_gl])
    objs.append(ob)

    # ---- T-shirt neon (round tube on the glass)
    xs0, xs1 = loc(S["shL"]).x, loc(S["shR"]).x
    ys0, ys1 = loc(S["shB"]).y, loc(S["shT"]).y
    shirt = [(0.37, 1.0), (0.5, 0.86), (0.63, 1.0), (0.80, 0.95), (1.0, 0.74), (0.90, 0.60), (0.78, 0.67), (0.77, 0.0),
             (0.23, 0.0), (0.22, 0.67), (0.10, 0.60), (0.0, 0.74), (0.20, 0.95)]
    sp = [(xs0 + (xs1 - xs0) * x, ys0 + (ys1 - ys0) * y) for x, y in shirt]
    sp = rounded(sp, [0.03, 0.12, 0.03, 0.04, 0.04, 0.03, 0.03, 0.04, 0.04, 0.03, 0.03, 0.04, 0.04], 3)
    cc, ss = math.cos(rot), math.sin(rot)
    cu = bpy.data.curves.new("VRC2_ShirtNeonCurve", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.028
    cu.bevel_resolution = 3
    spl = cu.splines.new('POLY')
    spl.points.add(len(sp) - 1)
    for i, (x, y) in enumerate(sp):
        s_, t_ = dc.x + x * cc - y * ss, dc.y + x * ss + y * cc
        spl.points[i].co = list(P3(s_, t_, 0.075)) + [1.0]
    spl.use_cyclic_u = True
    cob = bpy.data.objects.new("VRC2_ShirtNeonCurve", cu)
    COL.objects.link(cob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(cob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = "VRC2_ShirtNeon"
    bpy.data.objects.remove(cob)
    ob = bpy.data.objects.new("VRC2_ShirtNeon", me)
    COL.objects.link(ob)
    me.materials.clear()
    me.materials.append(m_neon)
    smooth(ob)
    objs.append(ob)

    # ---- buttons (raised domes on bevelled flanges)
    bm = bmesh.new()
    binfo = {}
    for mi, k in ((0, "yel"), (1, "blu")):
        cs, ct = S[k]
        r = R_PX[k] / px_per_unit(cs, ct)
        hd = 0.15 + 0.11 * r / 0.25
        for _ in range(3):                  # dome top (not the base) must land on the approved button centre
            q = px(P3(cs, ct, hd * 0.8))
            ppu = px_per_unit(cs, ct)
            cs -= (q[0] - L[k][0]) / ppu
            ct += (q[1] - L[k][1]) / ppu
        prof = [(1.10 * r, -0.02), (1.10 * r, 0.03), (1.06 * r, 0.06), (1.0 * r, 0.075), (0.99 * r, 0.12), (0.96 * r, 0.145)]
        for j in range(1, 8):
            ph = math.radians(90.0 * j / 8)
            prof.append((0.93 * r * math.cos(ph), 0.15 + 0.11 * r / 0.25 * math.sin(ph)))
        prof.append((0.0, 0.15 + 0.11 * r / 0.25))
        lathe(bm, cs, ct, prof, 40, mi)
        binfo[k] = dict(s=round(cs, 3), t=round(ct, 3), r=round(r, 3))
    ob = new_obj("VRC2_Buttons", bm, [m_y, m_b])
    smooth(ob)
    objs.append(ob)
    print("CHECK buttons:", binfo)

    # ---- latch (raised rounded slot ring + inner handle)
    lc = Vector(((S["latL"][0] + S["latR"][0]) / 2, (S["latT"][1] + S["latB"][1]) / 2))
    lw, lh = abs(S["latR"][0] - S["latL"][0]), abs(S["latT"][1] - S["latB"][1])
    bm = bmesh.new()
    ring(bm, rrect(lc.x, lc.y, lw, lh, lw / 2 - 0.01, 0.0, 8), rrect(lc.x, lc.y, lw - 0.11, lh - 0.11, lw / 2 - 0.065, 0.0, 8), -0.02, 0.07)
    prism(bm, rrect(lc.x, lc.y + lh * 0.12, lw * 0.32, lh * 0.42, lw * 0.15, 0.0, 6), 0.05, NF * -0.07)
    ob = new_obj("VRC2_Latch", bm, [m_lip])
    bevel(ob, 0.018, 3, 40.0)
    objs.append(ob)

    # ---- stats
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    stats = {}
    allp = []
    for o in objs:
        e = o.evaluated_get(dg)
        m2 = e.to_mesh()
        pts = [o.matrix_world @ v.co for v in m2.vertices]
        tris = sum(len(p.vertices) - 2 for p in m2.polygons)
        e.to_mesh_clear()
        pp = [px(p) for p in pts]
        uw = [unity_world(p) for p in pts]
        allp += pts
        stats[o.name] = dict(tris=tris, px_box=[round(min(a for a, b in pp)), round(min(b for a, b in pp)), round(max(a for a, b in pp)),
                                               round(max(b for a, b in pp))],
                             unity_min=[round(min(q[i] for q in uw), 3) for i in range(3)],
                             unity_max=[round(max(q[i] for q in uw), 3) for i in range(3)])
    for k in ("yel", "blu"):
        stats["btn_" + k + "_px"] = dict(centre=[round(x, 1) for x in px(P3(binfo[k]["s"], binfo[k]["t"], 0.15 + 0.11 * binfo[k]["r"] / 0.25 * 0.8))], r_px_built=round(binfo[k]["r"] * px_per_unit(binfo[k]["s"], binfo[k]["t"]), 1), approved=list(L[k]), r_px_approved=R_PX[k])
    print("CHECK stats:", json.dumps(stats))
    print("CHECK tris total:", sum(v["tris"] for k, v in stats.items() if "tris" in v))

    # ---- FBX
    if DO_EXPORT:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        kw = dict(filepath=FBX_WORK, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                  apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False,
                  use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False,
                  path_mode='AUTO', embed_textures=False)
        bpy.ops.export_scene.fbx(**kw)
        print("EXPORTED", FBX_WORK, len(objs), "objects")

    # ---- previews
    if DO_RENDER:
        nh = 0
        old_t = bpy.data.objects.get("04 Folded towels")
        hide_names = set(old_t.children_recursive) if old_t else set()
        for o in bpy.data.objects:
            if vrs(o.name) in HIDE or o in hide_names:
                o.hide_render = True
                nh += 1
        vl = bpy.context.view_layer
        for lc_ in vl.layer_collection.children:
            if lc_.name in HEAVY:
                lc_.exclude = True
        for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                sc.render.engine = eng
                break
            except TypeError:
                continue
        try:
            sc.eevee.taa_render_samples = 32
        except Exception:
            pass
        try:
            sc.render.use_compositing = False
        except Exception:
            pass
        sc.render.resolution_percentage = 100
        sc.render.film_transparent = False
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        print("CHECK hidden old objects:", nh, "engine", sc.render.engine)

        def render(cobj, path, w, h):
            sc.camera = cobj
            sc.render.resolution_x, sc.render.resolution_y = w, h
            sc.render.filepath = path
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            print("PREVIEW %s (%.1f s)" % (path, time.time() - t1))

        render(bpy.data.objects["Opening \u2022 reference camera"], CAP + "/%s_preview.png" % TAG, W, H)
        cen = sum(allp, Vector()) / len(allp)
        side = (Matrix.Rotation(math.radians(-60), 3, 'Z') @ Vector((NF.x, NF.y, 0)).normalized())
        cd = bpy.data.cameras.new("C2_34")
        cd.lens = 32.0
        cd.sensor_width = 36.0
        c3 = bpy.data.objects.new("C2_34", cd)
        sc.collection.objects.link(c3)
        c3.location = cen + side * 8.5 + Vector((0, 0, 2.6))
        c3.rotation_euler = (cen - c3.location).to_track_quat('-Z', 'Y').to_euler()
        render(c3, CAP + "/%s_view34.png" % TAG, 1280, 720)

    patch = dict(
        convention="towel kit / VRS_Console study frame: same pos / rot / scale as VRS_Console",
        assets=[dict(name="VR_ConsoleV2", fbx="Assets/BubbleWashKingdom/Art/VideoRebuild_S1/ConsoleV2/VR_ConsoleV2.fbx",
                     pos=[2.2306, 0.0342, 7.8895], rot=[0, 154.8085, 0], scale=0.37,
                     materials={m: m for m in ("VRM_C2_Cabinet", "VRM_C2_Lip", "VRM_C2_Glass", "VRM_C2_ShirtNeon",
                                               "VRM_C2_ButtonYellow", "VRM_C2_ButtonBlue", "VRM_Gold")})],
        materials={
            "VRM_C2_Cabinet": {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [1.0, 0.45, 0.70, 1],
                               "_EmissionColor": [0.07, 0.025, 0.045, 1]}, "floats": {"_Smoothness": 0.6, "_Metallic": 0.0},
                               "keywords": ["_EMISSION"]},
            "VRM_C2_Lip": {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [1.0, 0.70, 0.93, 1],
                           "_EmissionColor": [0.08, 0.05, 0.07, 1]}, "floats": {"_Smoothness": 0.6, "_Metallic": 0.0},
                           "keywords": ["_EMISSION"]},
            "VRM_C2_Glass": {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [0.03, 0.20, 0.34, 1],
                             "_EmissionColor": [0.004, 0.02, 0.035, 1]}, "floats": {"_Smoothness": 0.85, "_Metallic": 0.0},
                             "keywords": ["_EMISSION"]},
            "VRM_C2_ShirtNeon": {"shader": "BWK/Emissive", "colors": {"_Color": [0.05, 0.85, 1.0, 1], "_CoreColor": [0.85, 1.0, 1.0, 1]},
                                 "floats": {"_Intensity": 5.0, "_CoreWhite": 0.3, "_CorePower": 4.0, "_HaloBoost": 0.6,
                                            "_EdgeSaturate": 0.5, "_PulseAmount": 0.0}},
            "VRM_C2_ButtonYellow": {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [1.0, 0.62, 0.02, 1],
                                    "_EmissionColor": [0.30, 0.16, 0.0, 1]}, "floats": {"_Smoothness": 0.85, "_Metallic": 0.0},
                                    "keywords": ["_EMISSION"]},
            "VRM_C2_ButtonBlue": {"shader": "Universal Render Pipeline/Lit", "colors": {"_BaseColor": [0.06, 0.42, 1.0, 1],
                                  "_EmissionColor": [0.0, 0.10, 0.33, 1]}, "floats": {"_Smoothness": 0.85, "_Metallic": 0.0},
                                  "keywords": ["_EMISSION"]}},
        hide_exact=sorted(HIDE.keys()),
        hide_exact_reasons=HIDE,
        towel_fit=dict(top_tilt_deg=TH, back_twist=TW, gaps_after_twist_study_units=POST, gaps_study_units={k: [round(a, 3), round(b, 3)] for k, (a, b) in (best[2].items() if best else [])},
                       note="gap = vertical distance of the lowest bottom-towel vertices above the new lip top (study units; x0.37 = Unity m)"),
        stats=stats)
    json.dump(patch, open(CAP + "/unity_patch.json", "w"), indent=1)
    print("DONE console_v2 (%.1f s)" % (time.time() - t0))


COL = None
main()
