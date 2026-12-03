// BWK/FurPlushO1 (unity:opening-mascot, owner 2026-12-03 10:00 "opening only": the fur must be soft, dense, irregular,
// naturally clumped plush - not combed parallel lines). SCENE-ONLY shader for the VideoRebuild_S1 opening mascot copies;
// the main-game BWK/Fur shader is untouched.
// Why a new shader: BWK/Fur draws ~5 mm UV-space strand cells that all lean the same way over ~11 cm (vertex swirl noise), on an
// anisotropic lat-long UV -> a uniform corduroy of 1-2 px parallel lines at the opening camera. The approved coat shows LOCKS
// (~3-5 cm long, 1.5-2 cm wide) with light tips, dark partings and varied directions. Here:
//  - the pattern lives on the REST POSITION (TEXCOORD3, written by vr2_assemble 'mascot_fur_o1'): isotropic, skinning-stable,
//    no pole / seam;
//  - 3D Voronoi LOCKS (cells _LockSize, stretched along the mesh-space down axis), each lock with its own comb direction in the
//    tangent plane (biased downward), its own length and tone;
//  - toward the tips the strands of a lock converge on its centre (pull) -> clumps with partings between them;
//  - fine fibres are elongated ALONG the lock's own comb direction (per-lock streaks, not a region-wide combed pattern);
//  - shading: dark partings / roots, lighter tips, a light-to-shadow gradient along each lock.
Shader "BWK/FurPlushO1"
{
    Properties
    {
        _RootColor ("Root Color", Color) = (0.86, 0.22, 0.52, 1)
        _BaseColor ("Mid Color", Color) = (1.0, 0.38, 0.66, 1)
        _TipColor ("Tip Color", Color) = (1.0, 0.66, 0.84, 1)
        _NoiseTex ("Strand Noise (unused)", 2D) = "white" {}
        _FurLength ("Fur Length (m)", Float) = 0.035
        _Gravity ("Gravity Droop (m)", Float) = 0.01
        _Thinning ("Tip Thinning", Range(0, 2)) = 0.9
        _Wrap ("Wrap Lighting", Range(0,1)) = 0.6
        _RimColor ("Rim / Sheen Color", Color) = (1.0, 0.85, 0.95, 1)
        _RimPower ("Rim Power", Float) = 2.6
        _RimStrength ("Rim Strength", Range(0,2)) = 0.5
        _AO ("Root Occlusion", Range(0,1)) = 0.5
        _Glow ("Self Glow", Range(0,1)) = 0.12
        _UseVertexTint ("Use Vertex Colour Tint", Range(0,1)) = 1
        _StaticMode ("Ignore Shell UV (static meshes)", Range(0,1)) = 0
        _Underfur ("Underfur Density", Range(0,1)) = 0.6
        _PawRootColor ("Paw Coat Root (vertex alpha 0)", Color) = (0.86, 0.80, 0.84, 1)
        _PawTipColor ("Paw Coat Tip (vertex alpha 0)", Color) = (1, 0.98, 0.98, 1)
        _EdgeSoft ("Strand Edge Softness", Range(0.01, 0.5)) = 0.2
        _SilhouetteFade ("Silhouette Halo Fade", Range(0, 1)) = 0.6
        _PawGlow ("Paw Coat Self Glow", Range(0, 1)) = 0
        _RimSelf ("Unlit Soft Rim (0 = off)", Range(0, 1)) = 0
        _LenNoise ("Per-lock pile length variation", Range(0, 1)) = 0.5
        // O1 lock controls (rest-position space = mesh units; vr2_assemble converts metres -> mesh units)
        _LockSize ("Lock cell size (mesh units)", Float) = 0.022
        _LockStretch ("Lock squash across the down axis (1 = round)", Range(0.2, 1)) = 0.55
        _LockWarp ("Lock border warp", Range(0, 1.5)) = 0.6
        _LockPull ("Strand pull toward the lock centre at the tips", Range(0, 0.95)) = 0.7
        _CombLen ("Comb lean along the lock direction (lock units at the tip)", Range(0, 2)) = 0.55
        _CombDown ("Downward bias of the comb direction", Range(0, 3)) = 1.2
        _StrandSize ("Fine fibre spacing (mesh units)", Float) = 0.0035
        _StrandAniso ("Fibre elongation along the comb (lower = longer)", Range(0.1, 1)) = 0.3
        _LockTone ("Per-lock tone variation", Range(0, 0.4)) = 0.1
        _LockShade ("Light-to-shadow gradient along each lock", Range(0, 1)) = 0.45
        _PartingDark ("Partings / roots darken", Range(0, 1)) = 0.45
        _TipLight ("Lighter tips", Range(0, 1)) = 0.35
        _StrandContrast ("Fibre contrast", Range(0, 1)) = 0.5
        _DownOS ("Mesh-space down axis", Vector) = (0, -1, 0, 0)
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "RenderPipeline"="UniversalPipeline" "Queue"="AlphaTest" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        TEXTURE2D(_NoiseTex); SAMPLER(sampler_NoiseTex);
        CBUFFER_START(UnityPerMaterial)
            half4 _RootColor, _BaseColor, _TipColor, _RimColor, _PawRootColor, _PawTipColor;
            float4 _NoiseTex_ST;
            float _FurLength, _Gravity, _Thinning, _RimPower;
            half _Wrap, _RimStrength, _AO, _Glow, _UseVertexTint, _StaticMode, _Underfur, _EdgeSoft, _SilhouetteFade, _PawGlow, _RimSelf, _LenNoise;
            float _LockSize, _LockStretch, _LockWarp, _LockPull, _CombLen, _CombDown, _StrandSize, _StrandAniso;
            half _LockTone, _LockShade, _PartingDark, _TipLight, _StrandContrast;
            float4 _DownOS;
        CBUFFER_END
        float3 O1Hash3(float3 p) { return float3(BWK_Hash31(p + 21.7), BWK_Hash31(p + 4.3), BWK_Hash31(p + 9.1)); }
        // lock lookup in lock units: returns the lock centre (tc), its cell id, f1 / f2
        void O1Lock(float3 restOS, out float3 Pa, out float3 tc, out float3 tcell, out float f1, out float f2)
        {
            float3 dn = normalize(_DownOS.xyz + float3(0, 1e-5, 0));
            float3 P = restOS / max(_LockSize, 1e-4);
            // squash the across-down directions -> locks longer along the down axis
            float along = dot(P, dn);
            Pa = (P - dn * along) + dn * along * _LockStretch;
            Pa += (float3(BWK_ValueNoise3(Pa * 0.5 + 3.1), BWK_ValueNoise3(Pa * 0.5 + 17.9), BWK_ValueNoise3(Pa * 0.5 + 29.3)) - 0.5) * _LockWarp;
            float3 ip = floor(Pa);
            f1 = 8.0; f2 = 8.0; tc = ip + 0.5; tcell = ip;
            [unroll] for (int z = -1; z <= 1; z++)
            [unroll] for (int y = -1; y <= 1; y++)
            [unroll] for (int x = -1; x <= 1; x++)
            {
                float3 cc = ip + float3(x, y, z);
                float3 pp = cc + 0.1 + O1Hash3(cc) * 0.8;
                float dd = length(Pa - pp);
                if (dd < f1) { f2 = f1; f1 = dd; tc = pp; tcell = cc; }
                else if (dd < f2) { f2 = dd; }
            }
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Cull Back
            AlphaToMask On
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                float2 shell : TEXCOORD1;
                float3 rest : TEXCOORD3;
                half4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float3 rest : TEXCOORD2;
                float2 shell : TEXCOORD3;
                half4 color : TEXCOORD4;
                half fog : TEXCOORD5;
                float3 normalOS : TEXCOORD6;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                float h = i.shell.x * (1.0 - _StaticMode);
                float mask = (i.shell.y > 0.001 && _StaticMode < 0.5) ? i.shell.y : 1.0;
                // no rest position written (older mesh) -> fall back to the object position
                float3 rest = dot(i.rest, i.rest) > 1e-10 ? i.rest : i.positionOS.xyz;
                // gentle per-patch pile length (rest space, ~2 locks) so the silhouette is irregular, not an even velvet outline
                if (_LenNoise > 0.001)
                {
                    float nz = BWK_ValueNoise3(rest / max(_LockSize, 1e-4) * 0.6 + 5.3);
                    mask *= lerp(1.0, 0.6 + 0.8 * nz, _LenNoise);
                    mask *= lerp(1.0, lerp(0.62, 1.0, i.color.a), _UseVertexTint);
                }
                float3 nWS = TransformObjectToWorldNormal(i.normalOS);
                float3 posWS = TransformObjectToWorld(i.positionOS.xyz);
                posWS += nWS * (h * _FurLength * mask);
                posWS.y -= h * h * _Gravity * mask;
                o.positionWS = posWS;
                o.positionCS = TransformWorldToHClip(posWS);
                o.normalWS = nWS;
                o.normalOS = i.normalOS;
                o.rest = rest;
                o.shell = float2(h, mask);
                o.color = i.color;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float h = i.shell.x;
                float3 Pa, tc, tcell; float f1, f2;
                O1Lock(i.rest, Pa, tc, tcell, f1, f2);
                half lockRnd = BWK_Hash31(tcell + 11.9);
                float3 nO = normalize(i.normalOS + 1e-5);
                float3 dn = normalize(_DownOS.xyz + float3(0, 1e-5, 0));
                // per-lock comb direction in the tangent plane, biased downward
                float3 comb = dn * _CombDown + (O1Hash3(tcell + 5.5) - 0.5) * 2.0;
                comb -= nO * dot(comb, nO);
                comb = normalize(comb + 1e-5);
                float3 side = normalize(cross(nO, comb) + 1e-5);
                // strands of this lock converge on its centre toward the tips (centre droops along the comb)
                float pull = _LockPull * h * (0.7 + 0.6 * lockRnd);
                float3 c = tc + comb * h * 0.3;
                float3 relSkin = Pa - c;
                float3 rel = relSkin / max(1.0 - pull, 0.15);
                float over = f1 * pull / max(1.0 - pull, 0.15) - 0.5 * (f2 - f1);
                half parting = h > 0.001 ? saturate(1.0 - over * 3.0) : 1.0;
                parting = lerp(1.0, parting, saturate(h * 1.6));
                // root of the strand seen here (lock units): expanded away from the centre, shifted back along the comb
                float3 rootP = c + rel - comb * (h * _CombLen * (0.6 + 0.8 * lockRnd));
                // fine fibres elongated along THIS lock's comb (2D in the lock's comb / side frame)
                float fs = _LockSize / max(_StrandSize, 1e-5);
                float2 suv = float2(dot(rootP, comb) * _StrandAniso, dot(rootP, side)) * fs;
                float2 cell = floor(suv);
                float2 jit = float2(BWK_Hash21(cell + tcell.xy * 3.1), BWK_Hash21(cell + 17.3 + tcell.z)) - 0.5;
                float d = length(frac(suv) - 0.5 - jit * 0.45);
                half rnd = BWK_Hash21(cell + 3.1);
                half lenVar = (0.74 + 0.26 * rnd) * (0.7 + 0.5 * lockRnd);
                half guard = saturate(1.0 - d * 1.7) * lenVar;
                float2 suv2 = suv * 1.8 + 3.7;
                float2 cell2 = floor(suv2);
                float2 jit2 = float2(BWK_Hash21(cell2 + 1.3), BWK_Hash21(cell2 + 7.7)) - 0.5;
                float d2 = length(frac(suv2) - 0.5 - jit2 * 0.45);
                half under = saturate(1.0 - d2 * 1.8) * 0.55 * _Underfur;
                half strand = max(guard, under);
                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half alpha = 1.0;
                if (h > 0.001)
                {
                    half edge = strand - h * _Thinning * 0.85;
                    alpha = saturate(edge / _EdgeSoft + 0.5) * parting;
                    half ndv = saturate(dot(n, v));
                    alpha *= lerp(1.0, saturate(ndv * 2.5 + 0.15), _SilhouetteFade * h);
                    clip(alpha - 0.02);
                }
                half3 pinkC = h < 0.5 ? lerp(_RootColor.rgb, _BaseColor.rgb, saturate(h * 2.0 + 0.55)) : lerp(_BaseColor.rgb, _TipColor.rgb, h * 2.0 - 1.0);
                half3 pawC = lerp(_PawRootColor.rgb, _PawTipColor.rgb, saturate(h * 1.4 + 0.2));
                half coat = lerp(1.0, i.color.a, _UseVertexTint);
                half3 col = lerp(pawC, pinkC, coat) * lerp(half3(1, 1, 1), i.color.rgb, _UseVertexTint);
                // lock structure shading
                col *= lerp(1.0 - _LockTone, 1.0 + _LockTone, lockRnd);
                half along = saturate(0.5 + dot(relSkin, comb) * 1.1);                  // 0 = lock root end, 1 = tip end
                col *= lerp(1.0, lerp(0.8, 1.12, along), _LockShade);
                half border = saturate((f2 - f1) * 2.4);                                   // 0 at the partings
                col *= lerp(1.0 - _PartingDark, 1.0, saturate(border * 0.8 + h * 0.9));
                col = lerp(col, col * 1.12 + 0.035, h * h * _TipLight);
                col *= lerp(1.0 - 0.14 * _StrandContrast, 1.0 + 0.08 * _StrandContrast, strand);
                half3 light = BWK_WrapLight(i.positionWS, n, _Wrap);
                half ao = lerp(1.0 - _AO, 1.0, h);
                half rim = BWK_Fresnel(n, v, _RimPower) * _RimStrength * (0.4 + 0.6 * h);
                half3 outc = col * light * ao + _RimColor.rgb * rim * light + col * (_Glow + _PawGlow * (1.0 - coat));
                outc += _RimColor.rgb * rim * _RimSelf;
                outc = MixFog(outc, i.fog);
                return half4(outc, alpha);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #define BWK_SHADOW_SKIP_SHELLS
            #include "../../Shaders/BWKShadow.hlsl"
            ENDHLSL
        }
    }
    FallBack Off
}
