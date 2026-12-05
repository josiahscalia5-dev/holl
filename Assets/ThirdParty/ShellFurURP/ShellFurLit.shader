// BWK port (2026-12-05, dev:shellfur) of "Universal Render Pipeline/Fur/Shell/Lit" from github.com/jiaozi158/ShellFurURP (branch main,
// last push 2024-08-28), MIT licence: see LICENSE in this folder. Geometry-shader shell fur for URP 17.3 (Unity 6000.3), Forward path.
// Every change against the source is listed in README_BWK.md (API drift fixes, unused features removed, two small bug fixes).
// Removed here: the Physical Hair material type (its files use the Unity Companion License and were not taken), rim lighting, the
// deferred / GBuffer and Meta passes, lightmap / decal / LOD-crossfade / debug-display variants and the duplicate pass set "for shader
// model < 4.1" (URP draws only the first pass of each LightMode, so that set was never used).
Shader "BWK/ThirdParty/ShellFurLit"
{

Properties
{
    [Header(Basic)][Space]
    [MainTexture] _BaseMap("Mesh Albedo", 2D) = "white" {}

    [Space][NoScaleOffset]_FurMap("Fur Noise", 2D) = "white" {}
    _FurScale("Noise Scale", Range(0.0, 10.0)) = 1.0
    _AlphaCutout("Fur Cutout", Range(0.05, 0.5)) = 0.2
    [Space(10)][NoScaleOffset][Normal] _NormalMap("Fur Normal", 2D) = "bump" {}
    _NormalScale("Normal Scale", Range(0.0, 2.0)) = 1.0

    [Space(10)][Toggle(_GEOM_INSTANCING)] _GeomInstancing("(Slow) More Shell Amount", Float) = 0.0
    [Space(10)][IntRange] _ShellAmount("Shell Amount (max 13, max 39 with More Shell Amount)", Range(1, 39)) = 13
    _TotalShellStep("Total Shell Step (fur length, world units)", Range(0.0, 0.5)) = 0.026

    [Space][Header(Advanced)][Space]
    [NoScaleOffset]_AOMap("Mesh AO Map", 2D) = "white" {}
    _Occlusion("Occlusion", Range(0.0, 1.0)) = 0.25
    [Space(10)][NoScaleOffset] _FurLengthMap("Fur Length Map", 2D) = "white" {}
    _FurLengthIntensity("Length Intensity", Range(0.01, 5.0)) = 1.0
    [Space(10)][NoScaleOffset] _FurDirMap("Fur Direction Map", 2D) = "bump" {}
    _GroomingIntensity("Direction Intensity", Range(0.0, 1.0)) = 1.0
    [Space(10)][Enum(Linear, 0, Quadratic, 1)]_BentType("Fur Bent Type", Float) = 1
    [Toggle(_ALPHATEST_ON)] _AlphaToCoverageOn("MSAA Alpha-To-Coverage", Float) = 1

    [Space][Header(Lit Material Settings)][Space]
    [MainColor] _BaseColor("Color", Color) = (1.0, 1.0, 1.0, 1.0)
    [Gamma] _Metallic("Metallic", Range(0.0, 1.0)) = 0.0
    _Smoothness("Smoothness", Range(0.0, 1.0)) = 0.0
    [ToggleOff] _SpecularHighlights("Specular Highlights On", Float) = 0.0
    [ToggleOff] _EnvironmentReflections("Environment Reflections On", Float) = 1.0

    [Space(10)][Toggle(_FUR_SPECULAR)] _FurSpecular("Marschner Specular", Float) = 1
    [Toggle] _ConsiderShadow("Consider Shadow", Float) = 0.0
    _FurSmoothness("Fur Smoothness", Range(0.0, 1.0)) = 0.45
    _Backlit("Backlit", Range(0.0, 1.0)) = 0.25
    _Area("Lit Area", Range(0.01, 1.0)) = 0.1
    _MedulaScatter("Fur Scatter", Range(0.01, 1.0)) = 0.75
    _MedulaAbsorb("Fur Absorb", Range(0.01, 0.99)) = 0.9
    _Kappa("Kappa", Range(0.01, 2.0)) = 1.0

    [Space][Header(Shadows)][Space]
    _ShadowExtraBias("Shadow Extra Bias", Range(-1.0, 1.0)) = 0.0
    [Toggle(_NO_FUR_SHADOW)] _NoFurShadow("(Fast) Mesh Shadow Only", Float) = 1.0

    [Space][Header(Others)][Space]
    _BaseMove("Base Move", Vector) = (0.0, 0.0, 0.0, 3.0)
    _WindFreq("Wind Freq", Vector) = (0.5, 0.7, 0.9, 1.0)
    _WindMove("Wind Move", Vector) = (0.0, 0.0, 0.0, 1.0)
}

SubShader
{
    Tags
    {
        "RenderPipeline" = "UniversalPipeline"
        "RenderType" = "Opaque"
        "IgnoreProjector" = "True"
        "Queue" = "AlphaTest"
        "UniversalMaterialType" = "Lit"
    }

    LOD 100

    ZWrite On
    ZTest LEqual
    Cull Back

    Pass
    {
        Name "ForwardLitOnly"
        Tags { "LightMode" = "UniversalForwardOnly" }

        ZWrite On
        AlphaToMask [_AlphaToCoverageOn]

        HLSLPROGRAM
        // URP 17.3 keywords (same spelling as URP's own Lit.shader)
        #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
        #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
        #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
        #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
        #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
        #pragma multi_compile _ _LIGHT_LAYERS
        #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
        #pragma multi_compile_fog

        // material keywords
        #pragma shader_feature_local_fragment _ALPHATEST_ON
        #pragma shader_feature_local_fragment _SPECULARHIGHLIGHTS_OFF
        #pragma shader_feature_local_fragment _ENVIRONMENTREFLECTIONS_OFF
        #pragma shader_feature_local_fragment _FUR_SPECULAR
        #pragma multi_compile _ _GEOM_INSTANCING

        #pragma exclude_renderers gles
        // "_GEOM_INSTANCING" needs geometry shader instancing ([instance(n)]) = "target 4.6" in Unity.
        #pragma target 4.6 _GEOM_INSTANCING
        #pragma vertex vert
        #pragma require geometry
        #pragma geometry geom
        #pragma fragment frag
        #include "./Lit.hlsl"
        ENDHLSL
    }

    Pass
    {
        Name "DepthOnly"
        Tags { "LightMode" = "DepthOnly" }

        ZWrite On
        ColorMask R

        HLSLPROGRAM
        #pragma multi_compile _ _GEOM_INSTANCING
        #pragma shader_feature_local_fragment _ALPHATEST_ON

        #pragma exclude_renderers gles
        #pragma target 4.6 _GEOM_INSTANCING
        #pragma vertex vert
        #pragma require geometry
        #pragma geometry geom
        #pragma fragment frag
        #include "./Depth.hlsl"
        ENDHLSL
    }

    Pass
    {
        Name "DepthNormalsOnly"
        Tags { "LightMode" = "DepthNormalsOnly" }

        ZWrite On

        HLSLPROGRAM
        #pragma multi_compile _ _GEOM_INSTANCING
        #pragma shader_feature_local_fragment _ALPHATEST_ON

        #pragma exclude_renderers gles
        #pragma target 4.6 _GEOM_INSTANCING
        #pragma vertex vert
        #pragma require geometry
        #pragma geometry geom
        #pragma fragment frag
        #include "./DepthNormals.hlsl"
        ENDHLSL
    }

    Pass
    {
        Name "ShadowCaster"
        Tags { "LightMode" = "ShadowCaster" }

        ZWrite On
        ZTest LEqual
        ColorMask 0

        HLSLPROGRAM
        #pragma multi_compile _ _GEOM_INSTANCING
        #pragma multi_compile _ _NO_FUR_SHADOW
        #pragma shader_feature_local_fragment _ALPHATEST_ON

        #pragma exclude_renderers gles
        #pragma target 4.6 _GEOM_INSTANCING
        #pragma vertex vert
        #pragma require geometry
        #pragma geometry geom
        #pragma fragment frag
        #include "./Shadow.hlsl"
        ENDHLSL
    }
}
    FallBack "Hidden/Universal Render Pipeline/FallbackError"
}
