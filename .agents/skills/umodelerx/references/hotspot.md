# Hotspot layouts: umx_hotspot

Over the CLI this is `umx_hotspot_apply --script "..."`.

```text
umx_hotspot — Create/edit UModelerX hotspot layouts in one call. `script` is a line-based DSL.
Syntax:
  asset "Assets/Path/X.asset" [create]   select the target hotspot asset for the following lines;
                                          'create' makes the asset when it does not exist. Without any
                                          'asset' line the active hotspot of the open Hotspot Editor is used.
  new "Name" rect=minU,minV,maxU,maxV    create a layout (rect required, name optional)
  2-space indented 'rule' lines apply to the layout above (new or @):
    rule axis type=top|bottom|side|topbottom|topside|bottomside [angle=15]
    rule length [min=u,v] [max=u,v]
    rule uvdirect allow=x+,x-,y+,y-,z+,z-
    an 'off' token disables the rule (e.g. rule axis off)
  @"Name" [name="NewName"] [rect=...]    edit an existing layout by name; @#12 targets LayoutIndex 12.
                                          Can take indented rule lines too.
  del "Name" | del #12    delete a layout
  clear                   delete all layouts
  grid cols=N rows=M [pad=P] [prefix="Cell"]   split the 0..1 UV square into N x M layouts named
                                               {prefix}_{row}_{col}; pad is the UV gap between cells (default 0)
  export "D:/out/guide.png" [res=2048]   save a color guide PNG (res: 512/1024/2048/4096; file writes are
                                         not rolled back by Undo)
  list                    include a layout snapshot (index, name, rect, rules) in the result data
Created/updated layouts come back as "Name#index"; #index works wherever "Name" does (@#index, del #index).
Example:
  asset "Assets/Hotspots/Walls.asset" create
  new "TrimTop" rect=0,0.75,1,1
    rule axis type=topside angle=15
    rule length min=0.1,0.1 max=0.5,0.5
    rule uvdirect allow=x+,x-,y+
  grid cols=2 rows=2 pad=0.01 prefix="Cell"
  @"Cell_0_0" name="Floor"
  export "D:/out/walls_guide.png" res=2048
  list
```
