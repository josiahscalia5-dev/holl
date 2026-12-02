"""Bubble Wash Kingdom - VR_S1 opening splash v3 (agent blender:splash-v3, lead 41b066b3, 2026-12-02).
NEW files only (v1 / v2 untouched). Owner order 17:25 item 4: natural flowing water sprays wrapping around the mascot.

Target = Reference/approved_opening_screen_1536.png (approved opening WITH the mascot):
  * SheetL : big see-through white-blue curved water sheet rising from the waterline along his LEFT / left-rear side, flaring
             outward and tearing into wavy fingers with bright white rims + round beads; droplets arcing up-left.
  * SheetR : smaller curved crown at his RIGHT-rear with a droplet arc up-right.
  * Ring   : soft foamy waterline ring hugging his body, widening into a ragged low wake behind him (toward the camera).
  * TailJet: thin water jet rising from the water onto the tail puff (+ a tiny crown at its foot).
Everything hugs the REAL mascot: SK_Mascot_v5.fbx is imported, placed like the runner (model offset (0,-0.01,0), scale
(1.15,0.92,1.15)) and its surface is measured per height / direction; every sheet vertex keeps >= GAP (4.5 cm) of air.

Frames / export (same as splash_sheet_v2.py, whose numpy helpers are imported read-only): runner frame = x right, y up,
z travel; FBX vertices are written as (x, y, -z) so Unity's mesh-local == runner frame (bwk_common.export_fbx + the crown
.meta template with bakeAxisConversion). runner_fx entries: rot [0,0,0], height_m = native height -> scale 1.000.
Mesh data: UV0 x = across, y = along the flow (0 base -> 1 tip); vertex colour "Col": R = white (rim / tips / foam),
G = 1, B = 1, A = opacity (soft base fade into the water, side fades).

Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/splash_v3.py vr_splash_v3
Env: BWK_SPLASH_NOEXPORT=1 -> previews only;  BWK_SPLASH_NORENDER=1 -> export only.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import splash_sheet_v2 as V2          # read-only reuse: comparison camera, projections, meta writer, entry maths

import bpy
import bmesh
from mathutils import Vector

ROOT = "C:/Users/josia/thanksgiving"
OUT_DIR = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX/SplashV3"
FBX_REL = "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/FX/SplashV3/"
WORK_DIR = ROOT + "/Tools/Blender/work"
PV_DIR = ROOT + "/Captures/vr_s1/splash_v3"
MASCOT = ROOT + "/Assets/BubbleWashKingdom/Art/Models/Characters/SK_Mascot_v5.fbx"
MODEL_POS = np.array([0.0, -0.01, 0.0])
MODEL_SCL = np.array([1.15, 0.92, 1.15])
GAP = 0.045
NAMES = {"L": "SM_FX_SplashV3_SheetL", "R": "SM_FX_SplashV3_SheetR", "G": "SM_FX_SplashV3_Ring", "J": "SM_FX_SplashV3_TailJet"}
RNG = np.random.default_rng(1725)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def dirv(phi):
    return np.array([math.cos(phi), 0.0, math.sin(phi)])


# ================================================================ mascot import + surface profile (runner frame)
def b2r(P):
    """Blender (FBX-imported) coords -> Unity / runner coords (x = -bx, y = bz, z = -by), then the runner model offset."""
    P = np.asarray(P, float)
    R = np.stack([-P[:, 0], P[:, 2], -P[:, 1]], 1)
    return R * MODEL_SCL[None, :] + MODEL_POS[None, :]


def import_mascot():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=MASCOT)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.zeros(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        M = np.array(ev.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        pts.append(co)
        ev.to_mesh_clear()
    P = b2r(np.concatenate(pts, 0))
    print("CHECK mascot meshes %d verts %d runner bounds min %s max %s" % (len(meshes), len(P), np.round(P.min(0), 3), np.round(P.max(0), 3)))
    return new, meshes, P


class Profile:
    """radial extent of the mascot surface per height slice and direction (95th pct inside a +-30 deg wedge)."""

    def __init__(self, P):
        self.cx, self.cz = float(np.median(P[:, 0])), float(np.median(P[:, 2]))
        self.ys = np.arange(-0.05, 1.21, 0.05)
        self.ph = np.radians(np.arange(0, 360, 15))
        R = np.zeros((len(self.ys), len(self.ph)))
        dx, dz = P[:, 0] - self.cx, P[:, 2] - self.cz
        ang = np.arctan2(dz, dx)
        rad = np.hypot(dx, dz)
        for i, y in enumerate(self.ys):
            m = np.abs(P[:, 1] - y) < 0.05
            for j, ph in enumerate(self.ph):
                d = np.angle(np.exp(1j * (ang - ph)))
                mm = m & (np.abs(d) < math.radians(30))
                if mm.sum() > 5:
                    R[i, j] = np.percentile(rad[mm] * np.cos(d[mm]), 97)
        # fill empty slices (below the body / gaps) from the nearest filled one
        for i in range(len(self.ys)):
            if R[i].max() <= 0:
                k = np.argmin([abs(i - q) if R[q].max() > 0 else 99 for q in range(len(self.ys))])
                R[i] = R[k]
        # the FBX rest pose holds the arms straight out (r 0.9 m at y 0.6): cap every direction at the torso width measured at
        # y 0.25-0.35 (+6 %) so the sheets hug the body, not the rest-pose arms (the in-game arm is raised / posed)
        cap = R[np.argmin(np.abs(self.ys - 0.3))] * 1.05
        R = np.minimum(R, cap[None, :])
        self.R = np.maximum(R, 0.05)

    def r(self, y, phi):
        yi = np.clip((y - self.ys[0]) / 0.05, 0, len(self.ys) - 1.001)
        i0 = int(yi)
        fy = yi - i0
        pj = (phi % (2 * math.pi)) / math.radians(15)
        j0 = int(pj) % len(self.ph)
        j1 = (j0 + 1) % len(self.ph)
        fj = pj - int(pj)
        a = self.R[i0, j0] * (1 - fj) + self.R[i0, j1] * fj
        b = self.R[i0 + 1, j0] * (1 - fj) + self.R[i0 + 1, j1] * fj
        return a * (1 - fy) + b * fy

    def centre(self):
        return np.array([self.cx, 0.0, self.cz])


# ================================================================ mesh accumulator
class Mesh:
    def __init__(self):
        self.V, self.F, self.UV, self.C = [], [], [], []

    def grid(self, P, UV, C, wrap=False):
        """P (nu, nv, 3) -> quads; UV (nu, nv, 2); C (nu, nv, 4)."""
        nu, nv = P.shape[:2]
        o = len(self.V)
        self.V.extend(P.reshape(-1, 3))
        self.UV.extend(UV.reshape(-1, 2))
        self.C.extend(C.reshape(-1, 4))
        for i in range(nu - 1 + (1 if wrap else 0)):
            i1 = (i + 1) % nu
            for j in range(nv - 1):
                a, b, c, d = o + i * nv + j, o + i1 * nv + j, o + i1 * nv + j + 1, o + i * nv + j + 1
                self.F.append((a, b, c, d))

    def tube(self, C3, rad, white, alpha=1.0, sides=5, v0=0.0, v1=1.0):
        """tapered tube along the polyline C3 (n, 3) with radii rad (n,)."""
        n = len(C3)
        T = np.gradient(C3, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        P = np.zeros((n, sides, 3))
        for i in range(n):
            up = np.array([0.0, 1.0, 0.0]) if abs(T[i][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
            s = np.cross(T[i], up)
            s /= np.linalg.norm(s)
            u2 = np.cross(s, T[i])
            for k in range(sides):
                a = 2 * math.pi * k / sides
                P[i, k] = C3[i] + rad[i] * (math.cos(a) * s + math.sin(a) * u2)
        o = len(self.V)
        for i in range(n):
            for k in range(sides):
                self.V.append(P[i, k])
                self.UV.append((k / sides, v0 + (v1 - v0) * i / max(1, n - 1)))
                self.C.append((white[i] if np.ndim(white) else white, 1.0, 1.0, alpha))
        for i in range(n - 1):
            for k in range(sides):
                k1 = (k + 1) % sides
                self.F.append((o + i * sides + k, o + (i + 1) * sides + k, o + (i + 1) * sides + k1, o + i * sides + k1))
        # end caps (fans)
        for end, idx in ((0, 0), (1, n - 1)):
            c = len(self.V)
            self.V.append(C3[idx]); self.UV.append((0.5, v0 if end == 0 else v1))
            self.C.append((white[idx] if np.ndim(white) else white, 1.0, 1.0, alpha))
            for k in range(sides):
                k1 = (k + 1) % sides
                a, b = o + idx * sides + k, o + idx * sides + k1
                self.F.append((c, b, a) if end == 0 else (c, a, b))

    def bead(self, c, r, white=0.35, alpha=1.0, stretch=None, rings=4, segs=6):
        """low-poly smooth sphere (36 tris at 4 x 6); stretch = optional (3,) axis scale."""
        sc = np.ones(3) if stretch is None else np.asarray(stretch, float)
        o = len(self.V)
        self.V.append(c + np.array([0, r * sc[1], 0])); self.UV.append((0.5, 1.0)); self.C.append((white, 1, 1, alpha))
        for i in range(1, rings):
            th = math.pi * i / rings
            for j in range(segs):
                ph = 2 * math.pi * j / segs
                p = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)]) * r * sc
                self.V.append(c + p); self.UV.append((j / segs, 1 - i / rings)); self.C.append((white, 1, 1, alpha))
        self.V.append(c - np.array([0, r * sc[1], 0])); self.UV.append((0.5, 0.0)); self.C.append((white, 1, 1, alpha))
        top, bot = o, o + 1 + (rings - 1) * segs
        for j in range(segs):
            j1 = (j + 1) % segs
            self.F.append((top, o + 1 + j1, o + 1 + j))
            self.F.append((bot, o + 1 + (rings - 2) * segs + j, o + 1 + (rings - 2) * segs + j1))
        for i in range(rings - 2):
            for j in range(segs):
                j1 = (j + 1) % segs
                a, b = o + 1 + i * segs, o + 1 + (i + 1) * segs
                self.F.append((a + j, a + j1, b + j1, b + j))

    def arrays(self):
        return (np.array(self.V, float), self.F, np.array(self.UV, float), np.clip(np.array(self.C, float), 0, 1))

    def tris(self):
        return sum(len(f) - 2 for f in self.F)


# ================================================================ splash builders (runner frame)
def finger_profile(nu, nf, seed, lo=0.6):
    """per-column length factor in [lo, 1] with nf sharp finger peaks of random height; returns L, fingerness, peak idx."""
    r = np.random.default_rng(seed)
    u = np.linspace(0, 1, nu)
    centres = (np.arange(nf) + 0.5 + r.uniform(-0.3, 0.3, nf)) / nf
    hts = r.uniform(0.55, 1.0, nf)
    wid = r.uniform(0.25, 0.4, nf) / nf
    f = np.zeros(nu)
    for c, h, w in zip(centres, hts, wid):
        f = np.maximum(f, h * np.exp(-0.5 * ((u - c) / w) ** 2))
    L = lo + (1 - lo) * f
    peaks = [int(np.argmin(np.abs(u - c))) for c in centres]
    return L, f, peaks


def crown_sheet(prof, M, phi0, phi1, hmax, nu, nv, nf, seed, flare, sweep, twist, y0=-0.04, base_gap=0.05, drops=0,
                drop_dir=None, drop_reach=0.35, bead_r=0.022):
    """curved water sheet on an arc of directions [phi0, phi1] around the body: rises from below the waterline, hugs the body
    (>= GAP of air at every height), flares outward and tears into nf fingers with white rims, beads and droplets."""
    C0 = prof.centre()
    u = np.linspace(0, 1, nu)
    L, fing, peaks = finger_profile(nu, nf, seed)
    H = hmax(u) if callable(hmax) else np.full(nu, hmax)
    P = np.zeros((nu, nv, 3)); UV = np.zeros((nu, nv, 2)); C = np.zeros((nu, nv, 4))
    for i in range(nu):
        phi = phi0 + (phi1 - phi0) * u[i]
        for j in range(nv):
            t = L[i] * j / (nv - 1)
            y = y0 + H[i] * t * (1.18 - 0.18 * t)
            ph = phi + twist * t * t
            out = base_gap + H[i] * (0.10 * t + flare * t * t)
            r = max(prof.r(max(y, 0.0), ph), prof.r(max(y - 0.08, 0.0), ph)) + max(out, GAP)
            p = C0 + dirv(ph) * r + np.array([0.0, y, 0.0]) + np.array([0.0, 0.0, -sweep * H[i] * t * t])
            P[i, j] = p
            UV[i, j] = (u[i], t)
            vrel = j / (nv - 1)
            white = (0.85 * sstep(0.55, 1.0, vrel) * (0.45 + 0.55 * fing[i]) + 0.75 * (1 - sstep(0.0, 0.16, t))
                     + 0.5 * fing[i] ** 2 * sstep(0.2, 0.85, vrel))          # white streams running up into each finger
            alpha = sstep(0.0, 0.10, t) * sstep(0.0, 0.08, u[i]) * sstep(1.0, 0.92, u[i])
            alpha = max(alpha, 0.0)
            C[i, j] = (min(white, 1.0), 1.0, 1.0, alpha)
    M.grid(P, UV, C)
    # white rolled rim along the torn top edge (thicker on the fingers)
    top = P[:, -1, :]
    rim_r = 0.004 + 0.011 * fing
    edge_a = sstep(0.0, 0.08, u) * sstep(1.0, 0.92, u)
    M.tube(top, rim_r, 0.95, alpha=1.0, sides=5, v0=0.9, v1=0.9)
    tips = []
    for k in peaks:
        k = int(np.clip(k, 1, nu - 2))
        tan = P[k, -1] - P[k, -2]
        tan /= max(np.linalg.norm(tan), 1e-9)
        rb = bead_r * (0.6 + 0.6 * fing[k])
        c = P[k, -1] + tan * rb * 1.3
        M.bead(c, rb, white=0.55, alpha=edge_a[k] * 0.7 + 0.3, stretch=(1, 1.25, 1))
        tips.append((c, tan, rb))
    # droplets arcing away from the finger tips (ballistic-looking arcs, shrinking)
    r = np.random.default_rng(seed + 100)
    for d in range(drops):
        c, tan, rb = tips[r.integers(len(tips))]
        dd = tan if drop_dir is None else (0.5 * tan + 0.5 * np.asarray(drop_dir, float))
        dd = dd / np.linalg.norm(dd)
        s = r.uniform(0.06, drop_reach) * (0.4 + 0.6 * r.random())
        p = c + dd * s + np.array([0, -0.6 * s * s, 0]) + r.normal(0, 0.035, 3)
        rr = r.uniform(0.007, 0.02) * (1.15 - 0.6 * s / drop_reach)
        M.bead(p, rr, white=0.25, alpha=1.0)
    return P


def build_ring(prof, M, nphi=64, nr=5):
    """foamy waterline ring hugging the body, widening into a ragged low wake behind him (phi ~ 270 deg = toward the camera)."""
    C0 = prof.centre()
    r = np.random.default_rng(31)
    ph = np.linspace(0, 2 * math.pi, nphi, endpoint=False)
    rag = np.convolve(np.r_[r.random(nphi)[-3:], r.random(nphi), r.random(nphi)[:3]], np.ones(4) / 4, 'same')[3:-3]
    P = np.zeros((nphi, nr, 3)); UV = np.zeros((nphi, nr, 2)); C = np.zeros((nphi, nr, 4))
    for i, p in enumerate(ph):
        wake = math.exp(-0.5 * (np.angle(np.exp(1j * (p - math.radians(262)))) / 0.62) ** 2)    # behind, slightly left
        w = 0.08 + 0.26 * wake + 0.06 * rag[i]
        rin = prof.r(0.02, p) + 0.012
        for j in range(nr):
            s = j / (nr - 1)
            rr = rin + w * s
            y = -0.012 + (0.03 + 0.05 * wake) * math.sin(math.pi * min(1.0, s * 1.15)) * (0.7 + 0.6 * rag[i])
            if j == 0:
                y = -0.02
            if j == nr - 1:
                y = 0.004 + 0.07 * wake * max(0.0, rag[i] - 0.45)          # ragged wake fingers on the far edge
            P[i, j] = C0 + dirv(p) * rr + np.array([0, y, 0])
            UV[i, j] = (i / nphi, s)
            white = 1.0 - 0.55 * s
            alpha = (1 - sstep(0.55, 1.0, s) * (0.65 + 0.35 * rag[i])) * (0.85 if j else 0.4)
            C[i, j] = (white, 1.0, 1.0, alpha)
    M.grid(P, UV, C, wrap=True)
    # a few foam beads on the wake crest
    for k in range(8):
        p = math.radians(262) + r.normal(0, 0.55)
        rr = prof.r(0.02, p) + 0.06 + r.uniform(0.0, 0.2)
        M.bead(C0 + dirv(p) * rr + np.array([0, 0.02, 0]), r.uniform(0.012, 0.026), white=0.8, alpha=0.9, stretch=(1, 0.6, 1))


def build_tailjet(prof, M):
    """thin jet rising from the water behind him up onto the lower back / tail puff + a tiny crown at its foot."""
    phi = math.radians(284)
    C0 = prof.centre()
    rb = prof.r(0.15, phi)
    tail = C0 + dirv(phi) * (rb + 0.05) + np.array([0.02, 0.15, 0])
    foot = C0 + dirv(phi) * (rb + 0.17) + np.array([0.0, -0.03, 0])
    ctrl = (tail + foot) / 2 + dirv(phi) * 0.05 + np.array([0, 0.02, 0])
    t = np.linspace(0, 1, 11)[:, None]
    C3 = (1 - t) ** 2 * foot + 2 * (1 - t) * t * ctrl + t * t * (tail + np.array([0, -0.035, 0]) + dirv(phi) * 0.03)
    rad = 0.016 * (1 - t[:, 0]) + 0.007 * t[:, 0]
    rad *= 1 + 0.18 * np.sin(t[:, 0] * 13)
    M.tube(C3, rad, white=0.35 + 0.5 * t[:, 0], sides=6)
    M.bead(C3[-1] + (C3[-1] - C3[-2]) * 0.8, 0.017, white=0.6)
    # small crown at the jet foot
    nc, nvv = 14, 3
    P = np.zeros((nc, nvv, 3)); UV = np.zeros((nc, nvv, 2)); C = np.zeros((nc, nvv, 4))
    for i in range(nc):
        a = 2 * math.pi * i / nc
        h = 0.05 + 0.03 * (i % 2)
        for j in range(nvv):
            s = j / (nvv - 1)
            rr = 0.035 + 0.035 * s * s
            P[i, j] = foot + np.array([math.cos(a) * rr, -0.01 + h * s, math.sin(a) * rr])
            UV[i, j] = (i / nc, s)
            C[i, j] = (0.4 + 0.6 * s, 1, 1, sstep(0.0, 0.3, s))
    M.grid(P, UV, C, wrap=True)
    return tail


def build_all(prof):
    deg = math.radians
    parts = {}
    L = Mesh()
    # LEFT: arc from his left side (phi 188) round to his left-rear (phi 262); tallest columns at the left-rear quarter
    crown_sheet(prof, L, deg(190), deg(274), lambda u: 0.14 + 0.58 * np.exp(-0.5 * ((u - 0.4) / 0.26) ** 2),
                nu=40, nv=13, nf=10, seed=7, flare=0.18, sweep=0.26, twist=deg(-6), drops=22, drop_dir=(-0.6, 0.75, -0.2),
                drop_reach=0.30, bead_r=0.022)
    # second, inner / lower layer of the left splash (nested crown: richer water mass, different finger rhythm)
    crown_sheet(prof, L, deg(196), deg(250), lambda u: 0.14 + 0.30 * np.exp(-0.5 * ((u - 0.45) / 0.25) ** 2),
                nu=24, nv=9, nf=5, seed=41, flare=0.65, sweep=0.04, twist=deg(5), base_gap=0.12, drops=0, bead_r=0.018)
    parts["L"] = L
    R = Mesh()
    # RIGHT: smaller crown on his right-rear (phi 292 -> 352), flaring up-right
    crown_sheet(prof, R, deg(318), deg(364), lambda u: 0.10 + 0.30 * np.exp(-0.5 * ((u - 0.65) / 0.25) ** 2),
                nu=20, nv=9, nf=5, seed=19, flare=0.45, sweep=0.05, twist=deg(6), drops=16, drop_dir=(0.5, 0.85, -0.1),
                drop_reach=0.20, bead_r=0.018)
    parts["R"] = R
    G = Mesh()
    build_ring(prof, G)
    parts["G"] = G
    J = Mesh()
    tail = build_tailjet(prof, J)
    parts["J"] = J
    print("CHECK tail point used for the jet (runner) %s" % np.round(tail, 3))
    return parts


# ================================================================ Blender objects, export, preview
def make_object(name, M, origin, mat, export):
    V, faces, UVv, COL = M.arrays()
    Vr = V - origin[None, :]
    Vb = V2.to_export(Vr) if export else V2.to_preview(Vr)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in Vb], [], [list(f) for f in faces])
    me.validate(clean_customdata=False)
    me.update()
    li = np.zeros(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", li)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", UVv[li].astype(np.float32).ravel())
    ca = me.color_attributes.new(name="Col", type='BYTE_COLOR', domain='POINT')
    ca.data.foreach_set("color_srgb", COL.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export_one(ob, name):
    import bwk_common as BC
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = WORK_DIR + "/splash_v3_" + name + ".fbx"
    BC.export_fbx([ob], tmp)
    dst = OUT_DIR + "/" + name + ".fbx"
    if not os.path.exists(dst + ".meta"):
        V2.write_meta_new(dst + ".meta")
    os.replace(tmp, dst)
    print("CHECK exported", dst)


def pv_material(name, body_alpha, white_gain=1.0):
    """Eevee stand-in of BWK/VRSplashSheetV3: white = Col.R + facing fresnel; alpha = lerp(body, 0.95, white) * Col.A."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    Lk = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    Lk(at.outputs["Color"], sep.inputs["Color"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = 'POWER'; fr.inputs[1].default_value = 1.6
    Lk(lw.outputs["Facing"], fr.inputs[0])
    wv = nt.nodes.new("ShaderNodeMath"); wv.operation = 'MULTIPLY'; wv.inputs[1].default_value = white_gain
    Lk(sep.outputs[0], wv.inputs[0])
    wh = nt.nodes.new("ShaderNodeMath"); wh.operation = 'ADD'; wh.use_clamp = True
    Lk(wv.outputs[0], wh.inputs[0]); Lk(fr.outputs[0], wh.inputs[1])
    al = nt.nodes.new("ShaderNodeMath"); al.operation = 'MULTIPLY_ADD'; al.use_clamp = True
    al.inputs[1].default_value = 0.95 - body_alpha; al.inputs[2].default_value = body_alpha
    Lk(wh.outputs[0], al.inputs[0])
    al2 = nt.nodes.new("ShaderNodeMath"); al2.operation = 'MULTIPLY'
    Lk(al.outputs[0], al2.inputs[0]); Lk(at.outputs["Alpha"], al2.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (0.55, 0.84, 1.0, 1.0)
    mix.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
    Lk(wh.outputs[0], mix.inputs["Factor"])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.12
    Lk(mix.outputs["Result"], bs.inputs["Base Color"])
    if "Emission Color" in bs.inputs:
        Lk(mix.outputs["Result"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 0.45
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    Lk(al2.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(bs.outputs[0], ms.inputs[2])
    Lk(ms.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m.use_backface_culling = False
    return m


def flat(name, rgba, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = rgba
    bs.inputs["Roughness"].default_value = rough
    if emit and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = rgba
        bs.inputs["Emission Strength"].default_value = emit
    return m


def clearance(parts, MP):
    body = MP[MP[:, 1] < 1.0]
    sub = body[:: max(1, len(body) // 6000)]
    res = {}
    for k, M in parts.items():
        V = np.array(M.V)
        dmin = 9.0
        for s in range(0, len(V), 400):
            blk = V[s:s + 400]
            d = np.sqrt(((blk[:, None, :] - sub[None, :, :]) ** 2).sum(-1)).min(1)
            dmin = min(dmin, float(d.min()))
        res[NAMES[k]] = round(dmin, 3)
    return res


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    os.makedirs(PV_DIR, exist_ok=True)
    noexport = os.environ.get("BWK_SPLASH_NOEXPORT", "") == "1"
    norender = os.environ.get("BWK_SPLASH_NORENDER", "") == "1"
    new, mmeshes, MP = import_mascot()
    prof = Profile(MP)
    print("CHECK body centre (runner) x %.3f z %.3f; r(y=0.05/0.3/0.6) left %.3f/%.3f/%.3f right %.3f/%.3f/%.3f back %.3f/%.3f/%.3f" % (
        prof.cx, prof.cz, prof.r(0.05, math.pi), prof.r(0.3, math.pi), prof.r(0.6, math.pi), prof.r(0.05, 0), prof.r(0.3, 0),
        prof.r(0.6, 0), prof.r(0.05, 1.5 * math.pi), prof.r(0.3, 1.5 * math.pi), prof.r(0.6, 1.5 * math.pi)))
    parts = build_all(prof)
    cl = clearance(parts, MP)
    print("CHECK clearance to the nearest mascot body vertex (m):", cl)
    entries, info = [], {}
    matkey = {"L": "VRM_SplashV3", "R": "VRM_SplashV3", "G": "VRM_SplashV3Foam", "J": "VRM_SplashV3"}
    rname = {"L": "VR_SplashV3_SheetL", "R": "VR_SplashV3_SheetR", "G": "VR_SplashV3_Ring", "J": "VR_SplashV3_TailJet"}
    total = 0
    for k, M in parts.items():
        V = np.array(M.V)
        lo, hi = V.min(0), V.max(0)
        origin = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        xy, _ = V2.project(V)
        px = xy * np.array([1536, 864])
        info[NAMES[k]] = {"tris": M.tris(), "verts": len(V), "lo": np.round(lo, 3).tolist(), "hi": np.round(hi, 3).tolist(),
                          "compare_px_box_1536": [int(px[:, 0].min()), int(px[:, 1].min()), int(px[:, 0].max()), int(px[:, 1].max())],
                          "min_air_to_body_m": cl[NAMES[k]]}
        total += M.tris()
        entries.append(V2.runner_fx_entry(rname[k], FBX_REL + NAMES[k] + ".fbx", matkey[k], lo, hi))
        M.origin = origin
        print("CHECK %s tris %d verts %d lo %s hi %s px %s" % (NAMES[k], M.tris(), len(V), np.round(lo, 3), np.round(hi, 3),
                                                              info[NAMES[k]]["compare_px_box_1536"]))
    print("CHECK total tris", total)
    exp_mat = bpy.data.materials.new("SplashV3")
    if not noexport:
        for k, M in parts.items():
            ob = make_object(NAMES[k], M, M.origin, exp_mat, export=True)
            export_one(ob, NAMES[k])
            bpy.data.objects.remove(ob, do_unlink=True)
    with open(PV_DIR + "/placement.json", "w", encoding="utf-8") as fh:
        json.dump({"runner_fx": entries, "assets": info, "total_tris": total,
                   "body_centre_runner": [round(prof.cx, 3), 0.0, round(prof.cz, 3)]}, fh, indent=1)
    print("CHECK placement written")
    if norender:
        print("DONE splash v3 (no render)")
        return
    # ------------------------------------------------------------ preview (runner -> Blender preview space U(x,y,z) = (-x,-z,y))
    pv_sheet = pv_material("PV_SplashV3", 0.24)
    pv_foam = pv_material("PV_SplashV3Foam", 0.5)
    for k, M in parts.items():
        ob = make_object("PV_" + NAMES[k], M, M.origin, pv_foam if k == "G" else pv_sheet, export=False)
        ob.location = V2.U(*M.origin)
    # mascot: the imported FBX already sits in Blender with the inverse of the Unity mapping; apply the runner model offset
    pink = flat("PV_Pink", (0.86, 0.33, 0.55, 1.0), 0.75)
    purple = flat("PV_Purple", (0.36, 0.17, 0.72, 1.0), 0.8)
    from mathutils import Matrix
    S = Matrix.Translation((0.0, 0.0, MODEL_POS[1])) @ Matrix.Diagonal((MODEL_SCL[0], MODEL_SCL[2], MODEL_SCL[1], 1.0))
    for o in new:
        if o.parent is None:
            o.matrix_world = S @ o.matrix_world
    for o in mmeshes:
        o.data.materials.clear()
        o.data.materials.append(pink)
        o.data.materials.append(purple)
        bpy.context.view_layer.update()
        Mw = np.array(o.matrix_world)
        cen = np.zeros(len(o.data.polygons) * 3)
        o.data.polygons.foreach_get("center", cen)
        cz = (cen.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3])[:, 2]
        o.data.polygons.foreach_set("material_index", (cz > 0.80).astype(np.int32))
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, 0.0))
    water = bpy.context.active_object
    water.data.materials.append(flat("PV_Water", (0.02, 0.32, 0.85, 1.0), 0.25, emit=0.35))
    eng = V2.set_engine(scene)
    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new("PV_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.40, 0.28, 0.62, 1.0)
    bg.inputs[1].default_value = 0.9
    scene.world = world
    sun = bpy.data.lights.new("PV_Sun", 'SUN'); sun.energy = 3.0
    so = bpy.data.objects.new("PV_Sun", sun); scene.collection.objects.link(so)
    so.rotation_euler = V2.U(0.35, -1.0, 0.55).to_track_quat('-Z', 'Y').to_euler()
    shift_b = V2.LENS_SHIFT_Y * V2.SENSOR_H / V2.SENSOR_W
    cam = V2.cam_from_basis("PV_CompareCam", V2.CAM_POS, V2.CAM_FWD, V2.CAM_UP, lens=V2.FOCAL_MM, shift_y=shift_b)
    rear_pos = np.array([0.0, 1.75, -4.3])
    rear = V2.cam_from_basis("PV_Rear", rear_pos, np.array([0.0, 0.55, 0.0]) - rear_pos, [0, 1, 0], vfov=50.0)
    print("CHECK engine", eng)
    V2.render(scene, cam, PV_DIR + "/work/pv_compare.png", 1536, 864)
    V2.render(scene, rear, PV_DIR + "/work/pv_rear.png", 540, 960)
    print("DONE splash v3")


if __name__ == "__main__":
    run()
