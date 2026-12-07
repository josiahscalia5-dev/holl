# Reading the scene back: umx_scene_dump

Over the CLI the command name is the same: `umx_scene_dump [--target "Name"] [--scope scene or selection]`.

```text
umx_scene_dump — Read the parametric shapes already in the scene back as a umx_parametric_shape script.
Read-only: it changes nothing. Call it before editing so you edit what is actually there.
Parameters:
  target   optional. "name" or #id — dump only that object and its children. Omit for everything.
  scope    optional. 'scene' (default) or 'selection' (the objects selected in the editor).
Result data:
  dsl        the script. Same syntax umx_parametric_shape takes, so you can edit it and send it straight back.
  objects    [{ref:"Top#-8123", path:"Table/Top", kind:"box"}] — ref is what @#id / del #id take.
  warnings   anything the scene holds that the DSL cannot express.
Reading the output:
  Each line ends with a '// #id' comment carrying that object's session id. It is a comment — a script
  keeping it re-runs fine — and it is how you address one object unambiguously when names repeat:
  '@#-8123 w=3' edits it, 'del #-8123' deletes it. Ids only last for this editor session.
  Only values that differ from the shape kind's defaults are written, so a short line means a default shape,
  not a missing one. Plain GameObjects holding shapes come back as 'group'; everything else is left out.
Example result:
  group "Table" @0,0,0                      // #-8100
    box "Top" w=2 h=0.1 d=1 @0,1,0          // #-8123
      mod Twist angle=360
    cylinder "Vase" r=0.15 h=0.4 @0,1.05,0  // #-8140
```
