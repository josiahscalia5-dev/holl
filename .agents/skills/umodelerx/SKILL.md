---
name: umodelerx
description: Build and edit UModeler X content inside the open Unity Editor through its umx_* tools, over MCP or the Unity Pipeline CLI (unity command umx_...). Covers parametric shapes and blockouts such as rooms, props, stairs and levels, resizable layouts with anchored children, modifiers, hotspot UV layouts and PicoBerry AI models. Use it whenever a task mentions UModeler, UModeler X, parametric shapes, umx_parametric_shape, umx_scene_apply, umx_scene_dump, umx_hotspot or PicoBerry.
---

# UModeler X

UModeler X is a modeling tool that runs inside the Unity Editor. You build and edit its objects by sending
a line-based scene script to the open Editor, which runs it in the open scene as a single Undo step.
The complete grammar (every shape kind and its parameters, modifiers, pivot/anchor/ratio, prefab, del and
edit lines) is in `references/scene-script.md`. Read it before writing a script; this page is the working guide.

## Two ways in: MCP and CLI

The same commands are reachable over MCP and over the Unity Pipeline CLI. Use whichever this session has.

| Task | MCP tool | CLI (`unity command <name>`) |
|---|---|---|
| Create or edit with a scene script | `umx_parametric_shape` | `umx_scene_apply --script "..."` |
| Check a script without running it | (none) | `umx_scene_validate --script "..."` |
| Read existing shapes back as a script | `umx_scene_dump` | `umx_scene_dump [--target "Name"] [--scope scene or selection]` |
| Hotspot UV layouts | `umx_hotspot` | `umx_hotspot_apply --script "..."` |
| PicoBerry AI models and images | `umx_picoberry_generate`, `umx_picoberry_status`, `umx_picoberry_wait`, `umx_picoberry_place`, `umx_picoberry_list`, `umx_picoberry_generate_image`, `umx_picoberry_import_image` | same names |

- `unity command` with no command name connects to the running Editor and lists every command with its
  parameters. Use the parameter names it prints.
- A multi-line script is a single argument. Write it to a file and pass the file's text:
  - bash: `unity command umx_scene_apply --script "$(cat scene.txt)"`
  - PowerShell: `unity command umx_scene_apply --script (Get-Content scene.txt -Raw)`
- If no umx_* tool is available on either side, UModeler X is not connected. Ask the user to open the Unity
  project with UModeler X and to check that an MCP bridge package (MCP for Unity, Unity-MCP or Unity AI
  Assistant) or the Unity Pipeline package is installed and connected. Do not edit scene or prefab files by
  hand instead.

## Workflow

- New content: write the script and run it. There is no need to dump first.
- Changing what is already there: run `umx_scene_dump` first. Every line it returns ends with `// #id`;
  address objects with `@#id` (for example `@#-8123 w=3`) so a repeated name never picks the wrong object.
  Ids are valid only for the current Editor session.
- Read the result. Created and updated objects come back as `Name#id`, and `warnings` lists everything that
  was ignored (a key that belongs to another shape kind, an anchor without a parametric parent, and so on).
  Fix the script and run it again instead of ignoring a warning.
- `del "Name"` is idempotent, so deleting and re-creating an object is a valid way to rebuild it.
- Over the CLI, check a long script with `umx_scene_validate` before running it.

## Responsive layouts

A `layout` is a mesh-less box. Use it (or any parametric shape) as a frame, pin the children to it, and
from then on resize only the frame: everything inside follows.

- `anchor=` pins a child to a point on its PARENT's bounds (`left-bottom`, `top`, `50%,0%,50%`, ...), and
  `offset=x,y,z` places it relative to that point.
- `ratio=width,height,...` turns those size fields into fractions of the parent (`w=.5` is half the
  parent's width). It follows the parent only together with `anchor=`: a child with `ratio=` but no
  `anchor=` keeps its old size when the parent is resized, so always pair them.
- `pivot=` sets where the child's own mesh origin sits. Give it the same keywords as `anchor=` to keep that
  edge on the anchor point: `pivot=left-bottom anchor=left-bottom` keeps the child against the parent's
  left side however wide the parent gets.
- Resize the parent (`@"Room" w=12 d=8` in a script, or the user dragging its size handles or editing it
  in the Inspector) and every anchored child is re-pinned and its ratio sizes recomputed. Do not re-send
  the children's positions. To move one child inside the frame, change its `offset=`.
- Anchoring looks at the DIRECT parent only. A plain `group` in between breaks the link, so nest layouts
  instead.

```umx
layout "Room" w=8 d=6 h=3 @0,0,0
  box "Floor" ratio=width,depth w=1 d=1 h=.1 pivot=bottom anchor=bottom
  box "BackWall" ratio=width,height w=1 h=1 d=.2 pivot=bottom-back anchor=bottom-back
  box "Shelf" w=2 h=.1 d=.4 pivot=left-bottom anchor=left-bottom offset=0,1,0
  cylinder "Lamp" r=.15 h=.5 pivot=top anchor=top
```

After that, `@"Room" w=12 d=8` alone stretches the floor and the back wall to the new size, keeps the shelf
on the left wall and keeps the lamp hanging from the middle of the ceiling.

## Repeated objects

When the same object appears more than once (street lamps, chairs around a table, crates), build it once and
reuse it instead of writing the same lines again for every copy.

- Copies on a regular line or ring inside one object (fence posts, a ring of columns): put `mod lineararray`
  or `mod radialarray` on that one shape. No asset is created and the copies stay one editable object.
- Separate copies placed freely: save the first one as a prefab and place instances of it. This takes two
  runs, because a `prefab` line only accepts a prefab asset that already exists when the script starts.

First run: build the object and save it (to `Assets/Lamp.prefab` when no path is given).

```umx
group "Lamp" @0,0,0
  cylinder "Pole" r=.05 h=3
  sphere "Light" r=.2 @0,3,0
save prefab "Lamp"
```

Second run: place the copies. Give each instance its own name, or address it by `#id` later.

```umx
prefab "Lamp" "Lamp2" @4,0,0
prefab "Lamp" "Lamp3" @8,0,0 rot=0,90,0
```

- Saving writes an asset file that Undo does not remove, and the saved object itself becomes an instance of
  the new prefab. Save only when copies are actually wanted, and reuse an existing prefab of that name
  first (`prefab "Name"` finds it by file name or by asset path).
- A `prefab` line takes only a transform: no children, no `mod` lines and no shape parameters. Instances
  cannot be edited by a script afterwards (see below), so finish the object before saving it.

## Common mistakes

- Parameters are per shape kind. A cylinder divides its circle with `disksegments` (not `sides` or `seg`),
  torus and pipe take `r1`/`r2` (not `r`/`th`), and a cone has a single base radius `r`. A key that belongs
  to another kind is stored but ignored, with a warning.
- `pivot=` moves the mesh inside the object (the Transform stays); `anchor=` moves the object inside its
  parent (the mesh stays). `rot=` turns around the pivot, so state the pivot whenever it matters.
- Most modifiers do nothing at their defaults. Always set their parameters, for example
  `mod twist angle=360 twistaxis=Y`.
- Units are meters and angles are degrees. Y is up. `@x,y,z` is a local position: relative to the parent
  line when creating, and local to the object's parent when editing with `@"Name"`. Only objects at the
  scene root are placed in world coordinates.
- Prefab instances cannot be edited in place; the result says so. Ask the user to open the prefab or
  unpack the instance.

## References

- `references/scene-script.md`: full scene script grammar (`umx_parametric_shape` / `umx_scene_apply`).
- `references/scene-dump.md`: reading the scene back (`umx_scene_dump`).
- `references/hotspot.md`: hotspot UV layout script (`umx_hotspot` / `umx_hotspot_apply`).
- `references/picoberry.md`: PicoBerry AI models and images: generation, placement and import (`umx_picoberry_*`).
