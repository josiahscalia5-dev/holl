# ShellFurURP - BWK port (test only)

What this is: the geometry-shader "Shell" fur shader from https://github.com/jiaozi158/ShellFurURP (branch main, last push 2024-08-28),
ported to Unity 6000.3.29f1 / URP 17.3 for ONE controlled test on a scene copy of the pink mascot body (owner request 2026-12-05 10:50).
Licence: MIT (jiaozi158), with MIT parts by hecomi (UnityFurURP), maajor (fur specular) and ChiliMilk (noise texture) - see LICENSE (unchanged copy).
Not taken: the Physical Hair files (Unity Companion License), the Multi-Pass flavour and its C# renderer features, the demo scenes / models.
Ported by dev:shellfur (Claude). Source quarantine copy: Captures/meshy_1205/mg1p/shellfur/src/ (not imported, never compiled).

Shader name: `BWK/ThirdParty/ShellFurLit` (file ShellFurLit.shader).

## Files
| here | source | change |
|---|---|---|
| ShellFurLit.shader | Assets/Shaders/Shell/Lit.shader | see "Shader file" below |
| Lit.hlsl | Shell/Lit.hlsl | see "Lit pass" below |
| Param.hlsl | Shell/Param.hlsl | CBUFFER always on (Unity 6 only); Physical Hair + rim constants removed |
| Common.hlsl | Shell/Common.hlsl | rim-light functions + URP 12-15 compatibility defines removed |
| Depth.hlsl, DepthNormals.hlsl | Shell/Depth.hlsl, DepthNormals.hlsl | SharpenAlphaStrict, mip-0 noise, instanced shell range, no LOD crossfade |
| Shadow.hlsl | Shell/Shadow.hlsl | mip-0 noise, same UV transform as the other passes, instanced shell range, mesh-only shadow emitted once |
| FurSpecular.hlsl | Shell/FurSpecular.hlsl | local array `Alpha` renamed `shiftAlpha` (URP declares a function `Alpha()`) |
| ShaderTextures/Noise2.png, NoiseNormal2.png | Shell/ShaderTextures/ | unchanged pixels; .meta written: linear, no mips, Repeat, uncompressed (normal map type for NoiseNormal2) |

## Shader file (ShellFurLit.shader)
- Renamed to `BWK/ThirdParty/ShellFurLit`.
- Kept passes: ForwardLitOnly (UniversalForwardOnly), DepthOnly, DepthNormalsOnly, ShadowCaster. Our renderers are Forward (m_RenderingMode 0).
- Removed: Meta pass, the commented GBuffer passes, and the second, duplicate pass set "for shader model < 4.1" (URP draws only the first pass of each
  LightMode, so that set never ran); Physical Hair material type + properties (Companion-License files not taken); rim lighting (a bright rim is a
  rejected look for this mascot); deferred toggles.
- Keywords updated to URP 17.3 spelling: `_FORWARD_PLUS` -> `_CLUSTER_LIGHT_LOOP` (deprecated in 6.1, it only warned), soft shadows
  `_SHADOWS_SOFT _SHADOWS_SOFT_LOW/MEDIUM/HIGH`, fragment-only additional-light shadows. Dropped variants that the mascot never uses: lightmaps
  (LIGHTMAP_ON, DIRLIGHTMAP_COMBINED, DYNAMICLIGHTMAP_ON), `_MIXED_LIGHTING_SUBTRACTIVE` (gone in URP 17), decals (`_DBUFFER_MRT*`), reflection-probe
  blending / box projection, light cookies, `_WRITE_RENDERING_LAYERS`, LOD crossfade, DEBUG_DISPLAY, GPU / DOTS instancing (a skinned mascot cannot
  instance).
- Added `[ToggleOff] _EnvironmentReflections` -> `_ENVIRONMENTREFLECTIONS_OFF` (matte plush, the project's mascot convention).
- `_ShellAmount` range 1-52 -> 1-39: `[instance(3)]` runs 3 geometry-shader instances (IDs 0-2) x 13 shells = 39 (the source comment said 3+1).
- Unity version checks removed (this port is Unity 6 only).

## Lit pass (Lit.hlsl)
- API drift: `SharpenAlpha` -> `SharpenAlphaStrict` (URP 17); the local `bool IsAlphaToMaskAvailable` (same name as the URP function) -> `a2cAvailable`.
- Bug fix: MSAA alpha-to-coverage never worked - the pass exported alpha 1. It now exports the coverage alpha for shell layers (base layer stays 1),
  so 4x / 2x MSAA softens every strand edge.
- Bug fix: the Forward (non-Forward+) fur-specular light loop called `GetPerObjectLightIndex(i)` and then `GetAdditionalLight(index, ...)`, which maps
  the index again in URP 12-17. Both paths now use URP 17's own pattern (directional pre-loop with `URP_FP_DIRECTIONAL_LIGHTS_COUNT` +
  `CLUSTER_LIGHT_LOOP_SUBTRACTIVE_LIGHT_CHECK` for the cluster path, then `LIGHT_LOOP_BEGIN / LIGHT_LOOP_END`).
- `_ConsiderShadow = ...` wrote to a material constant inside the fragment shader; now a local `ignoreShadow`.
- Fur noise + fur normal sampled at mip 0 (`SAMPLE_TEXTURE2D_LOD(..., 0)`): the MG1 body has 850 UV islands; pixel quads that straddle a seam get huge
  UV derivatives, pick a blurred mip (flat 0.5 noise) and would draw a solid line of fur along every seam. At the opening camera a noise texel is
  larger than a pixel, so mips never help here.
- Geometry-shader instancing: each instance now emits only its own 13 shells (`[13 * id, 13 * id + 13)`); the source looped to `_ShellAmount` in every
  instance and relied on the GPU dropping vertices past `maxvertexcount`.
- `unity_StereoEyeIndex` is only written when stereo instancing is compiled (with plain GPU instancing that variable does not exist).
- Lightmap / dynamic-lightmap interpolators removed (no lightmap variants); `inputData.positionCS` set (URP 17 field); ambient = per-pixel SH.
- Lighting model unchanged: URP `UniversalFragmentPBR` + the optional Yan fur specular. (Its look is the URP Lit look, not BWK/VRPlush's wrap / sheen.)

## Checks done without Unity
- Offline FXC compile (D3DCompiler_47.dll from the Unity 6000.3.29f1 editor folder, URP 17.3 sources from Library/PackageCache, backwards-compatibility
  flag like Unity): 48 stage compiles (vertex, geometry, fragment) of all four passes over the used keyword combinations, instanced and not
  instanced: all OK, 0 warnings in these files; URP's own Lit pass compiles with the same harness (sanity check).
  Script: Captures/meshy_1205/mg1p/shellfur/scripts/sf_fxc_check.py
- Not checked offline: ShaderLab parsing and Unity's own preprocessor (first real check = the Unity quick pass).

## Platform note
Geometry shaders: fine on D3D11 / Vulkan desktop; NOT available on Metal (iOS / macOS) and slow on most Android tile GPUs (the author's own note).
A phone build would need the multi-pass flavour (N draws of the mesh), which needs a Unity 6 RenderGraph rewrite of its renderer features.
