# VR_S1 opening screen (video 0.00 s) - NEW 3D assets built from scratch for the guarded scene BWK_VideoRebuild_S1
# (lead Claudia 17a21286, 2026-11-30). Nothing is copied from bezi01 / Level01 environment / old installers.
# Run: Tools/blender_run.sh Tools/Blender/scripts/vr_s1/vr_entrance_v1.py vr_entrance_v1
# Coordinates are written in UNITY-local metres (x right, y up, z forward = into the tunnel) and converted with B();
# the FBX export (axis_forward -Z, axis_up Y, FBX_SCALE_ALL, same as bwk_common) brings them back to exactly these values.
# Material names (VRM_*) are mapped to new Unity materials by Captures/step1_1130/build/vr2_assemble.cs.
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix

ROOT = "C:/Users/josia/thanksgiving"
OUT = ROOT + "/Assets/BubbleWashKingdom/Art/VideoRebuild_S1"
rng = random.Random(1130)


def B(u):
    return Vector((-u[0], -u[2], u[1]))


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


class MB:
    """bmesh builder: one object, several materials (per-face index), optional per-face-corner colours."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.col = self.bm.loops.layers.color.new("Col")

    def mi(self, mname):
        if mname not in self.mats:
            self.mats.append(mname)
        return self.mats.index(mname)

    def tag(self, faces, mname, color=None):
        idx = self.mi(mname)
        for f in faces:
            f.material_index = idx
            for l in f.loops:
                l[self.col] = color if color is not None else (1.0, 1.0, 1.0, 1.0)
        return faces

    def new_geom(self, fn):
        before = set(self.bm.faces)
        fn(self.bm)
        return [f for f in self.bm.faces if f not in before]

    def finish(self, smooth=True, recalc=True):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for mn in self.mats:
            me.materials.append(mat(mn))
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ primitive helpers (Unity-local input)
def place_matrix(center_u, x_axis_u=None, y_axis_u=None, z_axis_u=None):
    """Blender matrix whose local Z points along Unity z_axis_u (default Unity +Z) at Unity point center_u."""
    z = B(z_axis_u if z_axis_u is not None else (0, 0, 1)).normalized()
    if y_axis_u is not None:
        y = B(y_axis_u).normalized()
        x = y.cross(z).normalized()
        y = z.cross(x).normalized()
    else:
        ref = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((1, 0, 0))
        x = ref.cross(z).normalized()
        y = z.cross(x).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = B(center_u)
    return M


def sphere(mb, c_u, r, mname, color=None, seg=14, rings=9, scale=(1, 1, 1)):
    M = Matrix.Translation(B(c_u)) @ Matrix.Diagonal((scale[0], scale[2], scale[1], 1.0))
    faces = mb.new_geom(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r, matrix=M, calc_uvs=False))
    return mb.tag(faces, mname, color)


def cyl(mb, p0_u, p1_u, r0, r1, mname, color=None, seg=16, caps=True):
    p0, p1 = Vector(p0_u), Vector(p1_u)
    d = p1 - p0
    L = d.length
    if L < 1e-5:
        return []
    M = place_matrix(tuple((p0 + p1) * 0.5), z_axis_u=tuple(d / L))
    faces = mb.new_geom(lambda bm: bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=L, matrix=M, calc_uvs=False))
    return mb.tag(faces, mname, color)


def rbox(mb, c_u, size_u, mname, color=None, bevel=0.06, segs=3, yaw_deg=0.0):
    """Rounded box: size (w, h, d) in Unity-local axes, rotated about Unity Y by yaw_deg."""
    w, h, d = size_u

    before_v = set(mb.bm.verts)
    before_f = set(mb.bm.faces)
    res = bmesh.ops.create_cube(mb.bm, size=1.0)
    vs = res["verts"]
    bmesh.ops.scale(mb.bm, vec=Vector((w, d, h)), verts=vs)
    if bevel > 0:
        edges = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(mb.bm, geom=edges, offset=min(bevel, 0.45 * min(w, h, d)), segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    newv = [v for v in mb.bm.verts if v not in before_v]
    R = Matrix.Rotation(math.radians(-yaw_deg), 4, 'Z')
    bmesh.ops.transform(mb.bm, matrix=Matrix.Translation(B(c_u)) @ R, verts=newv)
    faces = [f for f in mb.bm.faces if f not in before_f]
    return mb.tag(faces, mname, color)


def revolve(mb, profile_rz, segs, mname, color=None, center_u=(0, 0, 0), arc=(0.0, 360.0)):
    """Revolve a closed 2D profile [(r, z_unity), ...] around the Unity Z axis through center_u."""
    bm = mb.bm
    before_f = set(bm.faces)
    n = len(profile_rz)
    full = abs(arc[1] - arc[0]) >= 359.99
    count = segs if full else segs + 1
    rings = []
    for i in range(count):
        t = math.radians(arc[0] + (arc[1] - arc[0]) * i / segs)
        ring = []
        for r, z in profile_rz:
            u = (center_u[0] + r * math.cos(t), center_u[1] + r * math.sin(t), center_u[2] + z)
            ring.append(bm.verts.new(B(u)))
        rings.append(ring)
    for i in range(count if full else count - 1):
        a, b = rings[i], rings[(i + 1) % count]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    faces = [f for f in bm.faces if f not in before_f]
    return mb.tag(faces, mname, color)


def rounded_rect_profile(r0, r1, z0, z1, rad=0.08, n=4):
    """Closed profile (r, z) of a rounded rectangle r0..r1 x z0..z1."""
    pts = []
    corners = [(r1 - rad, z1 - rad, 0), (r0 + rad, z1 - rad, 90), (r0 + rad, z0 + rad, 180), (r1 - rad, z0 + rad, 270)]
    for cx, cz, a0 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))
    return pts


def extrude_poly(mb, poly_xy, depth, mname, color=None, frame=None, bevel=0.0):
    """Extrude a 2D polygon (local x, y) by depth along local -z..0; frame = (origin_u, x_axis_u, y_axis_u, z_axis_u)."""
    bm = mb.bm
    o, ax, ay, az = frame
    o, ax, ay, az = Vector(o), Vector(ax), Vector(ay), Vector(az)
    before_f = set(bm.faces)
    before_v = set(bm.verts)
    front = [bm.verts.new(B(tuple(o + ax * x + ay * y - az * depth * 0.5))) for x, y in poly_xy]
    back = [bm.verts.new(B(tuple(o + ax * x + ay * y + az * depth * 0.5))) for x, y in poly_xy]
    n = len(poly_xy)
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    newv = [v for v in bm.verts if v not in before_v]
    if bevel > 0:
        edges = list({e for v in newv for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    faces = [f for f in bm.faces if f not in before_f]
    return mb.tag(faces, mname, color)


def star_poly(R, r, k=5, rot=90.0):
    return [((R if i % 2 == 0 else r) * math.cos(math.radians(rot + 180.0 * i / k)),
             (R if i % 2 == 0 else r) * math.sin(math.radians(rot + 180.0 * i / k))) for i in range(2 * k)]


def export(objs, group, fname):
    d = OUT + "/" + group
    os.makedirs(d, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = d + "/" + fname
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode='AUTO', embed_textures=False, colors_type='SRGB')
    nv = sum(len(o.data.vertices) for o in objs)
    print("EXPORTED", path, "objects", len(objs), "verts", nv)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


clear()
GOLD, BULB = "VRM_Gold", "VRM_Bulb"
WHITE = (1, 1, 1, 1)

# ================================================================== 1. DOOR: thick gold ring + bulbs + inner lip, facade with hole,
#                                                                       right pillar with gold bands + paw medallions, upper pipe arc
R_IN, R_OUT, R_BULB, N_BULB = 4.85, 6.15, 5.5, 30
door = MB("VR_DoorRing")
revolve(door, rounded_rect_profile(R_IN, R_OUT, -0.42, 0.18, rad=0.16, n=4), 128, GOLD)
revolve(door, rounded_rect_profile(R_IN - 0.28, R_IN + 0.02, -0.25, 0.35, rad=0.1, n=3), 128, GOLD)          # inner lip
revolve(door, rounded_rect_profile(R_OUT - 0.05, R_OUT + 0.22, -0.30, 0.10, rad=0.08, n=3), 128, GOLD)       # outer bead
for i in range(N_BULB):
    a = 2 * math.pi * (i + 0.5) / N_BULB
    c = (R_BULB * math.cos(a), R_BULB * math.sin(a), -0.47)
    cyl(door, (c[0], c[1], -0.40), (c[0], c[1], -0.52), 0.24, 0.24, GOLD, seg=14)       # socket cup
    sphere(door, c, 0.205, BULB, seg=12, rings=8, scale=(1, 1, 0.8))
o_ring = door.finish()

fac = MB("VR_DoorFacade")
# facade = thick wall with a circular hole (r 4.9), built as a revolved annulus out to r 7.2 + outer panels (boxes) around it
revolve(fac, [(4.9, 0.05), (7.4, 0.05), (7.4, 0.85), (4.9, 0.85)], 96, "VRM_Facade")
for (cx, cy, w, h) in ((-11.0, 2.0, 7.6, 22.0), (11.0, 2.0, 7.6, 22.0), (0.0, 11.0, 14.6, 8.0), (0.0, -7.0, 14.6, 4.4)):
    rbox(fac, (cx, cy, 0.45), (w, h, 0.8), "VRM_Facade", bevel=0.12, segs=2)
# lavender trim band hugging the ring + small corner fillers between the annulus and the boxes
revolve(fac, rounded_rect_profile(6.3, 6.75, -0.16, 0.06, rad=0.07, n=3), 96, "VRM_FacadeTrim")
for sx in (-1, 1):
    for sy in (-1, 1):
        rbox(fac, (sx * 6.2, sy * 6.2, 0.45), (2.6, 2.6, 0.8), "VRM_Facade", bevel=0.1, segs=2)
o_fac = fac.finish()

pil = MB("VR_DoorPillar")
PX, PZ = 8.3, -1.3
cyl(pil, (PX, -6.0, PZ), (PX, 14.0, PZ), 1.45, 1.45, "VRM_PillarPink", seg=40)
for y in (-1.2, 3.4, 8.6):
    cyl(pil, (PX, y - 0.22, PZ), (PX, y + 0.22, PZ), 1.62, 1.62, GOLD, seg=40)
    cyl(pil, (PX, y - 0.32, PZ), (PX, y + 0.32, PZ), 1.55, 1.55, GOLD, seg=40)
# paw medallions facing the camera side (-Z, slightly toward -X)
for (my, ms) in ((5.9, 1.0), (1.0, 0.82)):
    cen = Vector((PX - 0.55, my, PZ - 1.32))
    nrm = Vector((-0.45, 0.0, -1.0)).normalized()
    cyl(pil, tuple(cen - nrm * 0.05), tuple(cen + nrm * 0.20), 1.05 * ms, 1.0 * ms, GOLD, seg=40)
    cyl(pil, tuple(cen + nrm * 0.18), tuple(cen + nrm * 0.27), 0.82 * ms, 0.80 * ms, "VRM_PawPlate", seg=40)
    xa = Vector((-nrm.z, 0.0, nrm.x)).normalized()
    ya = Vector((0, 1, 0))
    pad = cen + nrm * 0.28
    sphere(pil, tuple(pad - ya * 0.12 * ms), 0.3 * ms, GOLD, scale=(1.15, 0.9, 0.35), seg=18, rings=10)
    for tx, ty in ((-0.36, 0.22), (-0.13, 0.4), (0.13, 0.4), (0.36, 0.22)):
        sphere(pil, tuple(pad + xa * tx * ms + ya * ty * ms), 0.12 * ms, GOLD, scale=(1, 1.2, 0.4), seg=12, rings=8)
o_pil = pil.finish()

pipes = MB("VR_DoorPipes")
# gold pipe arc over the door, two vertical pipes left of the door, a small yellow star sign upper-left
pts = [(-6.9 * math.cos(t), 6.9 * math.sin(t) + 0.4, -0.65) for t in [math.radians(a) for a in range(18, 163, 6)]]
for a, b in zip(pts[:-1], pts[1:]):
    cyl(pipes, a, b, 0.2, 0.2, GOLD, seg=14)
for p in pts[::4]:
    sphere(pipes, p, 0.27, GOLD, seg=12, rings=8)
for x in (-7.6, -8.4):
    cyl(pipes, (x, -4.0, -0.6), (x, 12.0, -0.6), 0.18, 0.18, GOLD, seg=14)
o_pipes = pipes.finish()
export([o_ring, o_fac, o_pil, o_pipes], "Door", "VR_Door_v1.fbx")

# ================================================================== 2. TUNNEL KIT: inner gold bulb ring + neon star
tr = MB("VR_TunnelRing")
revolve(tr, rounded_rect_profile(4.25, 4.75, -0.22, 0.22, rad=0.12, n=3), 112, GOLD)
for i in range(26):
    a = 2 * math.pi * (i + 0.5) / 26
    sphere(tr, (4.5 * math.cos(a), 4.5 * math.sin(a), -0.27), 0.13, BULB, seg=10, rings=7, scale=(1, 1, 0.8))
export([tr.finish()], "Tunnel", "VR_TunnelRing_v1.fbx")

st = MB("VR_NeonStar")
extrude_poly(st, star_poly(0.62, 0.27), 0.14, "VRM_NeonStar", frame=((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), bevel=0.045)
export([st.finish()], "Tunnel", "VR_NeonStar_v1.fbx")

# ================================================================== 3. ROLLER: gold hub + flange + 5 fluffy bristle discs on an axle,
#                                                                       vertical gold arm. Local origin = hub centre, axis = +X.
rol = MB("VR_RollerBrush")
discs = [  # (x0, x1, radius, base colour, tip colour)
    (0.55, 1.05, 1.12, (1.0, 0.42, 0.68, 1), (1.0, 0.86, 0.93, 1)),
    (1.05, 1.50, 1.08, (0.98, 0.52, 0.78, 1), (1.0, 0.92, 0.97, 1)),
    (1.50, 1.92, 1.02, (0.38, 0.80, 0.98, 1), (0.85, 0.97, 1.0, 1)),
    (1.92, 2.30, 0.98, (0.93, 0.90, 1.0, 1), (1.0, 1.0, 1.0, 1)),
    (2.30, 2.72, 0.95, (1.0, 0.45, 0.70, 1), (1.0, 0.84, 0.92, 1)),
]
bm = rol.bm
idx = rol.mi("VRM_Bristle")
SEG = 5
for x0, x1, R, cb, ct in discs:
    n = int(1500 * (x1 - x0) / 0.45)
    for _ in range(n):
        th = rng.uniform(0, 2 * math.pi)
        x = rng.uniform(x0, x1)
        rin, rout = 0.2, R * rng.uniform(0.86, 1.04)
        tilt = rng.uniform(-0.18, 0.18)
        p0 = Vector((x, rin * math.cos(th), rin * math.sin(th)))
        p1 = Vector((x + tilt * (rout - rin) * 0.3, rout * math.cos(th + tilt * 0.15), rout * math.sin(th + tilt * 0.15)))
        d = (p1 - p0).normalized()
        a1 = Vector((1, 0, 0)).cross(d)
        if a1.length < 1e-4:
            a1 = Vector((0, 1, 0)).cross(d)
        a1.normalize()
        a2 = d.cross(a1)
        r0, r1 = rng.uniform(0.045, 0.065), rng.uniform(0.018, 0.03)
        base = [bm.verts.new(B(tuple(p0 + (a1 * math.cos(2 * math.pi * k / SEG) + a2 * math.sin(2 * math.pi * k / SEG)) * r0))) for k in range(SEG)]
        tip = [bm.verts.new(B(tuple(p1 + (a1 * math.cos(2 * math.pi * k / SEG) + a2 * math.sin(2 * math.pi * k / SEG)) * r1))) for k in range(SEG)]
        fs = [bm.faces.new((base[k], base[(k + 1) % SEG], tip[(k + 1) % SEG], tip[k])) for k in range(SEG)]
        fs.append(bm.faces.new(tip))
        fs.append(bm.faces.new(list(reversed(base))))
        t = rng.uniform(0.0, 0.25)
        cbase = tuple(cb[k] * (1 - t) + ct[k] * t for k in range(4))
        for f in fs:
            f.material_index = idx
            for l in f.loops:
                l[rol.col] = ct if l.vert in tip else cbase
cyl(rol, (0.3, 0, 0), (2.85, 0, 0), 0.24, 0.24, "VRM_Axle", seg=24)
cyl(rol, (0.38, 0, 0), (0.55, 0, 0), 0.82, 0.82, "VRM_Axle", seg=40)            # lavender flange
cyl(rol, (-0.05, 0, 0), (0.42, 0, 0), 0.47, 0.5, GOLD, seg=32)                  # gold hub drum
cyl(rol, (-0.16, 0, 0), (-0.04, 0, 0), 0.34, 0.47, GOLD, seg=32)                # bevel to the cap
sphere(rol, (-0.16, 0, 0), 0.3, GOLD, scale=(0.35, 1, 1), seg=24, rings=12)     # domed cap
cyl(rol, (2.72, 0, 0), (2.9, 0, 0), 0.5, 0.5, "VRM_Axle", seg=32)
# arm: collar on the hub, vertical gold pipe up to the ceiling with two joints
cyl(rol, (0.18, 0.4, 0), (0.18, 7.5, 0), 0.17, 0.17, GOLD, seg=18)
cyl(rol, (0.18, 0.35, 0), (0.18, 0.75, 0), 0.26, 0.26, GOLD, seg=18)
for y in (2.4, 4.6):
    sphere(rol, (0.18, y, 0), 0.27, GOLD, seg=14, rings=9)
o_rol = rol.finish()
export([o_rol], "Roller", "VR_Roller_v1.fbx")

# ================================================================== 4. CONSOLE: pink rounded body, navy screen in a gold frame with a
#                                                                       cyan neon T-shirt, yellow + blue buttons, towel stacks, suds,
#                                                                       gold pipe frame. Local origin = floor centre, front = -Z.
con = MB("VR_ConsoleBody")
rbox(con, (0, 1.55, 0), (2.7, 1.35, 1.25), "VRM_ConsolePink", bevel=0.2, segs=4)
rbox(con, (0, 2.3, 0.05), (2.85, 0.16, 1.32), "VRM_ConsolePinkLight", bevel=0.07, segs=3)        # top lip
rbox(con, (-0.45, 1.58, -0.6), (1.42, 0.98, 0.12), GOLD, bevel=0.06, segs=3)                      # screen frame
rbox(con, (-0.45, 1.58, -0.66), (1.24, 0.80, 0.06), "VRM_Screen", bevel=0.03, segs=2)
# neon T-shirt outline on the screen (tube segments)
sx, sy, sz = -0.45, 1.58, -0.70
shirt = [(-0.13, 0.25), (-0.30, 0.18), (-0.40, 0.03), (-0.28, -0.05), (-0.22, 0.02), (-0.22, -0.28), (0.22, -0.28), (0.22, 0.02),
         (0.28, -0.05), (0.40, 0.03), (0.30, 0.18), (0.13, 0.25), (0.0, 0.16), (-0.13, 0.25)]
for (x0, y0), (x1, y1) in zip(shirt[:-1], shirt[1:]):
    cyl(con, (sx + x0, sy + y0, sz), (sx + x1, sy + y1, sz), 0.022, 0.022, "VRM_NeonCyan", seg=8)
    sphere(con, (sx + x0, sy + y0, sz), 0.024, "VRM_NeonCyan", seg=8, rings=6)
sphere(con, (0.62, 1.6, -0.62), 0.19, "VRM_ButtonYellow", scale=(1, 1, 0.55), seg=24, rings=12)
sphere(con, (1.05, 1.6, -0.62), 0.16, "VRM_ButtonBlue", scale=(1, 1, 0.55), seg=24, rings=12)
cyl(con, (0.62, 1.6, -0.6), (0.62, 1.6, -0.66), 0.23, 0.23, GOLD, seg=24)
cyl(con, (1.05, 1.6, -0.6), (1.05, 1.6, -0.66), 0.2, 0.2, GOLD, seg=24)
# gold frame: front rail + legs
cyl(con, (-1.55, 0.75, -0.72), (1.55, 0.75, -0.72), 0.11, 0.11, GOLD, seg=14)
for x in (-1.25, 1.25):
    for z in (-0.55, 0.55):
        cyl(con, (x, 0.0, z), (x, 0.9, z), 0.12, 0.12, GOLD, seg=14)
o_con = con.finish()

tow = MB("VR_ConsoleTowels")
cols = [(1.0, 0.55, 0.78, 1), (0.55, 0.88, 1.0, 1), (1.0, 1.0, 1.0, 1), (1.0, 0.72, 0.88, 1), (0.6, 0.85, 1.0, 1)]
for sxo, n in ((-0.75, 4), (0.35, 3)):
    y = 2.45
    for k in range(n):
        c = cols[(k + (2 if sxo > 0 else 0)) % len(cols)]
        rbox(tow, (sxo + rng.uniform(-0.04, 0.04), y + 0.075, rng.uniform(-0.04, 0.04)), (0.92, 0.15, 0.62), "VRM_Towel", color=c, bevel=0.07, segs=3, yaw_deg=rng.uniform(-6, 6))
        # white stripe band on each towel
        rbox(tow, (sxo, y + 0.075, -0.18), (0.94, 0.152, 0.07), "VRM_Towel", color=(1, 1, 1, 1), bevel=0.03, segs=2)
        y += 0.155
o_tow = tow.finish()


def suds(mb, center_u, extent_u, n, rmin, rmax, seed):
    r = random.Random(seed)
    cx, cy, cz = center_u
    ex, ey, ez = extent_u
    puffs = []
    for i in range(n):
        u = (cx + r.uniform(-ex, ex), cy + abs(r.gauss(0, ey)) * 0.8, cz + r.uniform(-ez, ez))
        rr = r.uniform(rmin, rmax) * (1.0 - 0.35 * abs(u[0] - cx) / max(ex, 1e-3))
        puffs.append((u, rr))
    ys = [p[0][1] for p in puffs]
    y0, y1 = min(ys), max(ys) + 1e-3
    for (u, rr) in puffs:
        ao = 0.55 + 0.45 * (u[1] - y0) / (y1 - y0)
        g = r.uniform(0.2, 1.0)
        sphere(mb, u, rr, "VRM_Suds", color=(ao, g, 1.0, 1.0), seg=16, rings=10)


sd = MB("VR_ConsoleSuds")
suds(sd, (-0.2, 2.55, 0.1), (1.2, 0.18, 0.45), 26, 0.12, 0.28, 11)
o_sd = sd.finish()
export([o_con, o_tow, o_sd], "Console", "VR_Console_v1.fbx")

# ================================================================== 5. HALL: lavender left wall + floor + back wall, gold pipes,
#                                                                       cyan neon U-tube in a glass sleeve. World-aligned (straight track).
hall = MB("VR_HallWalls")
rbox(hall, (-9.6, 5.0, 16.0), (0.8, 14.0, 36.0), "VRM_Wall", bevel=0.15, segs=2)                 # left wall x=-9.6, z -2..34
rbox(hall, (0.0, -1.4, 13.25), (34.0, 0.6, 36.5), "VRM_Floor", bevel=0.1, segs=1)                 # floor under everything
rbox(hall, (-2.0, 13.0, 14.0), (30.0, 0.6, 40.0), "VRM_Wall", bevel=0.1, segs=1)                 # ceiling
for (z0, z1) in ((-2.0, 33.0),):
    cyl(hall, (-9.05, 2.6, z0), (-9.05, 2.6, z1), 0.2, 0.2, GOLD, seg=16)
    cyl(hall, (-9.05, 6.8, z0), (-9.05, 6.8, z1), 0.15, 0.15, GOLD, seg=16)
for z in range(0, 34, 5):
    cyl(hall, (-9.05, -1.0, z), (-9.05, 12.5, z), 0.13, 0.13, GOLD, seg=14)
    rbox(hall, (-9.15, 4.7, z + 2.5), (0.25, 3.4, 3.6), "VRM_WallPanel", bevel=0.18, segs=3)
o_hall = hall.finish()

tube = MB("VR_CyanTube")
# inverted-U neon tube on the left wall area, opening downward; local in world-aligned coords around (x=-6.5, z=19)
TC = (-6.2, 6.3, 21.0)
path = []
for i in range(25):
    t = math.pi * i / 24
    path.append((TC[0] - 1.25 * math.cos(t), TC[1] + 1.25 * math.sin(t), TC[2]))
path = [(TC[0] - 1.25, TC[1] - 3.0, TC[2])] + path + [(TC[0] + 1.25, TC[1] - 3.0, TC[2])]
for a, b in zip(path[:-1], path[1:]):
    cyl(tube, a, b, 0.13, 0.13, "VRM_NeonCyan", seg=12)
    cyl(tube, a, b, 0.27, 0.27, "VRM_GlassTube", seg=18)
o_tube = tube.finish()
export([o_hall, o_tube], "Hall", "VR_Hall_v1.fbx")

# ================================================================== 6. FOAM banks (3 variants) + single bubble + chevron
for vi, (ext, n, rmin, rmax) in enumerate(((2.6, 60, 0.35, 0.85), (1.6, 34, 0.3, 0.7), (4.0, 90, 0.4, 1.0))):
    fm = MB("VR_FoamBank%d" % vi)
    suds(fm, (0, 0.0, 0), (ext, 0.55, ext * 0.45), n, rmin, rmax, 100 + vi)
    export([fm.finish()], "Foam", "VR_FoamBank%d_v1.fbx" % vi)

bb = MB("VR_Bubble")
sphere(bb, (0, 0, 0), 0.5, "VRM_Bubble", seg=32, rings=20)
export([bb.finish()], "Bubbles", "VR_Bubble_v1.fbx")

ch = MB("VR_Chevron")
# V-shaped speed arrow lying on the water, pointing +Z; poly in (x, z); thickness along y
arm, wid, back, depth = 0.95, 0.34, 0.75, 0.06
poly = [(0.0, 0.0), (arm, -back), (arm, -back - wid), (0.0, -wid), (-arm, -back - wid), (-arm, -back)]
extrude_poly(ch, poly, depth, "VRM_Chevron", frame=((0, 0, 0.55), (1, 0, 0), (0, 0, 1), (0, -1, 0)), bevel=0.02)
export([ch.finish()], "Slide", "VR_Chevron_v1.fbx")
print("DONE vr_entrance_v1")
