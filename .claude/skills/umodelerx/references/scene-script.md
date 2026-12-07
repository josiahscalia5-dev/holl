# Scene script: umx_parametric_shape

Over the CLI this is `umx_scene_apply --script "..."`, and `umx_scene_validate --script "..."` checks a script without running it.

```text
umx_parametric_shape — Create/edit a UModelerX scene in one call. `script` is a line-based DSL.
Syntax:
  <kind> ["name"] [k=v ...]      create. kind: box sphere cylinder capsule cone torus pipe icosphere stair spiralstair room wedge arch dome regpoly superellipsoid nurbs gear quadstrip ngon bezierrevolve rock layout group
  2-space indent = child
  @x,y,z position · rot=x,y,z rotation · sc=k scale
  pivot=center | bottom | top-left | 50%,50%,50% | 0,20,0   where the mesh origin sits inside this shape's
        OWN bounds. Keywords/percents pick a point on the bounds; a plain x,y,z is added on top as an offset,
        so they combine. Default is each kind's native origin — usually the bottom face center, but not always
        (capsule sits r below it; torus is tube-centered). When the pivot matters — especially with rot= —
        state it: pivot=center centers it, pivot=bottom pins the bottom face. Does NOT move the Transform.
  meshrot=x,y,z   rotate the MESH itself, around the shape's source origin. Unlike rot= this does not touch the
        Transform, so children do not inherit it. Applied before pivot= is resolved. Not available on layout.
  pts=x,y,z;x,y,z;...   control points, in the object's own local space, separated by semicolons and no spaces.
        Only the kinds that are actually driven by control points take it: nurbs, quadstrip and ngon (and the FFD
        modifiers, see mod below). The number of points must match what the shape expects; anywhere else it is an
        error, never a silent no-op. wts=w;w;... is the matching NURBS weight list.
        On a shape a point may be x,z (y = 0, the local ground plane): pts=0,0;2,0;2,2.
  mod <type> [k=v ...]   add a modifier to the previous node and set its parameters. Most modifiers do nothing
                         at their defaults, so set them (e.g. mod twist angle=360 twistaxis=Y). An unknown
                         type or parameter is rejected with the list of valid ones.
                         types: Twist Bend Push Mirror Screw Subdivide Shell Decimate LinearArray RadialArray FFD2x2x2 FFD3x3x3 FFD4x4x4
                         the FFD modifiers also take pts= — the cage lattice, 8/27/64 points for 2x2x2/3x3x3/4x4x4.
                         The cage box itself is fitted to the mesh bounds automatically, so pts= are the final
                         absolute local positions of the lattice corners, ordered x first, then z, then y
                         (index = x + z*n + y*n*n). Omit pts= to get the undeformed cage.
                         on a mod line offset= is that modifier's own parameter, not the anchor offset
                         (mod radialarray batchcount=8 angle=360 rotateaxis=Y offset=.5 — offset moves the
                          rotation center off the axis, so the copies form a ring of radius .5;
                          mod lineararray batchcount=4 direction=1,0,0 length=2 — length is the spacing,
                          total by default, per-copy with lengthtype=Interval).
  prefab "Name" ["inst"] @x,y,z   place an instance of an existing prefab asset (no children/modifiers)
  save prefab "Name" ["path"]     save the target as a prefab asset (not rolled back by Undo)
  del "name"        delete. Idempotent: deleting something that does not exist is a no-op warning, so
                    "del X" followed by re-creating X is a valid script. If several objects share that
                    name nothing is deleted and the failure lists every candidate as
                    "hierarchy/path -> del #id" — re-run with one of those ids.
  @"name" [k=v ...] [@x,y,z] [rot=] [sc=] [pivot=] [anchor=] [meshrot=]   edit an existing object; can also take children and mod lines
  #<id> works wherever "name" does (del #-8123, @#-8123). created/updated come back as "Name#id";
        ids are unambiguous but only valid within this editor session.
Params are PER-SHAPE. A key belonging to another shape is accepted and stored on the component,
but the mesh ignores it and you get a warning — pick the key from this shape's row:
  aliases: w=width h=height d=depth r=radius r1=radius1 r2=radius2 th=thickness sh=stepHeight sw=stepWidth
           ang=angle seg=segments ord=order sweep=sweepAngle poly=polyhedronType e1/e2=roundness1/2
           cu/cv=controlsU/V ccw=counterClockwise mat=material hs=hotspot smooth=smoothing
           smoothang=smoothingAngle kinksplit=splitSmoothingAtKinks
  box: w d h widthsegs depthsegs heightsegs
  sphere: r seg rings          dome: r seg rings (height always equals the radius; no h, no sweep)
  cylinder: r h disksegments heightsegments   <- the circular division is disksegments, NOT sides/seg
  capsule: r h sides rings seg
  cone: r h sides              (r is the base radius; there is no separate top radius)
  torus: r1 r2 seg sides       <- major/tube radius are r1/r2, NOT r/th
  pipe: r1 r2 h sides heightsegment           <- outer/inner radius are r1/r2, NOT r/th
  icosphere: r ord
  sphere/cylinder/capsule/cone/torus/pipe/icosphere also take rotation = spin around the local Y axis in degrees (same direction as wedge/arch rotation)
  stair: w d h sh
  spiralstair: r = center radius, sw = stair (tread) width, h, ang = start angle,
               sweep = total sweep in degrees (1-360), ccw=1 to spiral counter-clockwise, sh
  room: w d h th               wedge: w d h rotation        arch: r1 r2 d ang rotation sides
  regpoly: r poly
  superellipsoid: w d h e1 e2 seg rings — e1/e2 = vertical/horizontal roundness exponents (0.01=cube-like, 1=ellipsoid, >2=concave star)
  nurbs: cu cv ord widthsegs depthsegs kinksplit pts wts — cu/cv = control point counts, ord = degree, widthsegs/depthsegs = tessellation.
         pts must hold exactly cu*cv points, row by row (u fastest, then v); wts is the matching rational weight list (0.01-1000)
         End a point with :k to make it a kink: the surface passes exactly through it and creases sharply along its row and column,
         whatever its weight (pts=...;1,2,1:k;...). Giving pts replaces the kinks, so points without :k are not kinks.
         kinksplit = 1 (default) splits the smoothing groups along the kink creases so they shade sharp; 0 keeps them smooth (only with smooth=1)
  gear: r1 = tip radius, r2 = root radius, r = bore radius, h = thickness, sides = teeth,
        th = tip tooth width (0-1), ang = pressure angle (0-45), heightsegment
  quadstrip (alias strip): Catmull-Rom curve ribbon. cu = control point count (2-32), depthsegs = curve segments per span, widthsegs = width segments, w = ribbon width, th = thickness (0 = flat single-sided strip), ang = total twist degrees, r1/r2 = start/end width scale, closed = 1 to close the loop.
         pts = the curve the ribbon follows; giving it sets cu to the number of points, so cu is only needed to resample a default straight line
  ngon: flat N-gon or extruded prism. r = circumradius, sides = vertex count (3-128), th = thickness (0 = flat single N-gon face), curved = 1 for a closed curve contour through control points, depthsegs = curve segments per span in curved mode.
         pts = the closed contour; giving it sets sides to the number of points and turns curved on, so a free-form outline is just pts=.
         curve = point types (also turns curved on): l = line (sharp corner, straight edges), c = catmull-rom (smooth, through
         the point; the default), b = b-spline (smooth, pulled inside the point). First item = every point, then index:type
         for single points (0-based): curve=b, curve=c,0:l,4:l. Inside pts a point can end with :l/:c/:b instead
         (pts=0,0:l;2,0;2,2:l;0,2 — the rest follow curve=).
         The face has to end up pointing +Y, so a contour given the other way round is reversed for you — write it in whichever order is natural
  bezierrevolve (alias revolve): lathe - a 2D profile spun around the local Y axis.
         profile = the outline as x,y points (x = radius >= 0, y = height), usually bottom to top, separated by
         semicolons and no spaces. A point may end with linear or bezier = how the segment FROM that point to the
         next one is drawn (default linear, or bezier when the point gives its handles). x,y,inX,inY,outX,outY sets the
         Bezier handles in absolute profile coordinates; a bezier segment without handles gets smooth ones from its
         neighbors (and continues an adjoining linear segment without a kink). Linear segments are exact straight lines.
         Start and end on the axis (x=0) for a closed solid; a profile that ends off the axis leaves that end open.
         ang (rotationangle) = sweep 1-360 (360 = closed), seg (rotationsegments) = segments around the axis (3-128),
         rings (profilesegments) = samples along the whole profile (1-128, spread by segment length).
         Without profile=, r/h rebuild the default onion dome with that widest radius and total height.
  layout: mesh-less AABB box for anchoring children. w/d/h = box size (drawn as a wire box in the Scene view)
  group: an empty GameObject (no mesh) that only holds the lines indented under it as its children. Use it as
         the parent of a multi-part object; each child's @x,y,z is relative to the group (no @ = the group's
         origin), so moving or rotating the group moves every part. A group takes only a name, @x,y,z, rot= and
         sc= — no size, mat, pivot, anchor, offset, ratio or mod lines (use a layout for a frame to anchor to).
         To add parts under an object that already exists, such as an empty parent made by hand, write
         @"Name" and indent the new lines under it.
  rock (alias boulder): deterministic Icosphere rock. w/d/h, ord=0..4, preset=river|boulder|flat|vertical|lowpoly, seed, rockasymmetry, rockasymmetrydirection=x,y,z, rockstretch, rockstretchdirection=x,y,z, rockcompression, rockcompressiondirection=x,y,z, rockflattentop, rockflattenbottom, rockgroundflatten, rockgroundembed, rockangularity, rockfacetcount, rockfacetstrength, rockridgenormal=x,y,z, rockridgestrength, rockridgesharpness, rockflatshading=1, rockmasks=1, preview=1, previewsubdivision=1. Use minified rocksettingsjson={...} for the three noise layers and explicit facet/lobe arrays; individual keys override it
  every shape also takes: mat hs collider pivot meshrot anchor offset ratio
  smooth=1|0 (smoothing): put the curved faces in smoothing groups so they shade smooth instead of faceted (default 0).
        Only the kinds with curved surfaces take it: sphere cylinder capsule cone torus pipe icosphere spiralstair arch
        dome superellipsoid nurbs gear quadstrip ngon bezierrevolve rock. box stair room wedge regpoly layout have no
        curved faces, so there it is stored but ignored, with a warning.
        rock also takes smoothang (smoothingangle) = 0-180 degrees, default 40: with smooth=1 the shading breaks where
        neighboring faces bend more than this, so ridges stay sharp (lower = more hard edges). No effect without smooth=1.
  anchor=bottom | top-right | 50%,0%,50%   pin this shape to a point on the PARENT's bounds (constrains local
        position). Requires a parametric shape or layout as the parent, otherwise it is ignored with a warning.
        Place it with offset=x,y,z from the anchor point, or just give @x,y,z and it is kept as-is (the offset is
        derived from it). Either way the shape follows the parent when the parent is resized. Giving both offset=
        and @ makes offset= win. anchor= only takes keywords/percents — use offset= for a plain vector.
  ratio=width,height,...   make those size fields ratios of the parent bounds (the field value is then the ratio,
        e.g. height=0.5 is half the parent height)
  pivot= vs anchor=: pivot= moves the mesh inside the object (Transform untouched); anchor= moves the object
        inside its parent (mesh untouched). They are independent and combine freely.
  responsive layout: use a layout (or any parametric shape) as a resizable frame. Children placed with anchor=
        (+ offset=, and ratio= for sizes) are re-pinned automatically whenever the parent's size or pivot changes —
        by a later edit such as '@"Room" w=12 d=8', or by the user resizing it in the Scene view / Inspector.
        To move or stretch the whole arrangement, edit only the parent; do not re-send the children's positions
        (to move one child inside the frame, change its offset=). Add pivot= on the child to keep its own edge on
        the anchor point: pivot=right-bottom anchor=right-bottom keeps it hugging that corner as the frame grows.
        Only the DIRECT parent counts — a plain group in between breaks the link, so nest layouts instead.
        In the example below, '@"Room" w=12' alone moves Shelf and resizes Half to the new bounds.
  collider=1|0: collider mode — the renderable is hidden and a collider represents the shape (Box/Sphere/Icosphere/Capsule/Layout use primitive colliders without building a mesh; other kinds build the mesh and use a MeshCollider). Dimensions sync with parameters; isTrigger/convex are preserved
  mat = material to apply, by asset path (Assets/.../X.mat) or asset name (e.g. mat="Assets/M/Wood.mat" or mat=Wood)
  hs = hotspot layout asset to fit UVs to, by asset path (Assets/.../X.asset) or asset name (e.g. hs=Walls). Every face is
       fitted to the hotspot rects instead of the default procedural unwrap; omit or leave empty to keep the default UVs
Example:
  group "Table" @0,0,0
    box "Top" w=2 h=.1 d=1 @0,1,0
      mod subdivide
    cylinder "Vase" r=.15 h=.4 smooth=1 @0,1.05,0
  layout "Room" w=8 d=6 h=3 @10,0,0
    box "Shelf" w=2 h=.1 d=.4 anchor=bottom-left offset=.5,1,.5
    box "Half" ratio=width,height,depth w=.5 h=.5 d=.5 pivot=right-bottom anchor=right-bottom
  quadstrip "Path" w=.6 th=.05 pts=0,0,0;2,0,1;4,.5,1;6,.5,-1
  ngon "Puddle" th=.02 pts=1,0;.4,.9;-.7,.7;-1,-.2;0,-1
  ngon "Shield" th=.1 sides=8 r=1 curve=c,0:l,4:l
  bezierrevolve "Onion" seg=32 rings=24 profile=0,0;.4,0;.4,.3,bezier;.8,.9,bezier;.15,1.6,bezier;0,2
  bezierrevolve "Vase" profile=0,0;.3,0;.25,.15,bezier;.45,.6,bezier;.2,1.1;.25,1.3
  rock "Boulder" w=3 d=2.5 h=1.8 subdivision=3 preset=boulder seed=7 rockangularity=.65 rockgroundflatten=.7
```
