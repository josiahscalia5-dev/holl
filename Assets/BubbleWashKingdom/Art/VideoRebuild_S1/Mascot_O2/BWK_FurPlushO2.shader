// BWK/FurPlushO2 (unity:mascot-8, owner 2026-12-03 12:00 fix 8 "round plush silhouette and soft fibres"). SCENE-ONLY shader for the
// VideoRebuild_S1 opening mascot copies (materials VRM_O2_*); BWK/Fur and BWK/FurPlushO1 stay untouched (it234 rebuilds identically).
// Why O2: O1 draws 3D Voronoi LOCKS, each with its own random comb -> the cell borders read as a feather / fish-scale pattern at the
// opening camera. The approved coat has NO cells: one smooth FLOW over the ball (from the hat line down / outward, slow swirl), soft
// low-contrast clumps elongated along that flow, sub-pixel fibres, lighter tips, strong soft FORM shading (darker underside / lower
// left, light upper right). Here:
//  - flow coordinates = spherical coordinates about the part centre (_CentreOS.xyz, radius _CentreOS.w) in the mesh frame
//    up / left / back (vr2_assemble 'mascot_fur_o1' with shader BWK/FurPlushO2): along = latitude (down the ball), across = longitude
//    (seam at the FRONT, never seen from the rear camera), both warped by a slow low-frequency swirl (smooth, no cells);
//  - fibres = jittered cells elongated ALONG the flow, the strand root shifted up-flow with the shell height (tips lean down the flow);
//  - clumps = 2-octave smooth value noise stretched along the flow: tone + tip density only, NO dark partings / borders;
//  - shells lean along the flow (vertex), wrap light + height AO + underside / form darkening + a soft sheen on the lit side;
//  - _Radial = 1 (pom-pom, tail puff): fibres stand out along the normal (no lean, round clumps).
// Rest position = TEXCOORD3 (written by vr2_assemble), skinning-stable.
Shader "BWK/FurPlushO2"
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
        _EdgeSoft ("Strand Edge Softness", Range(0.01, 0.5)) = 0.3
        _SilhouetteFade ("Silhouette Halo Fade", Range(0, 1)) = 0.5
        _PawGlow ("Paw Coat Self Glow", Range(0, 1)) = 0
        _RimSelf ("Unlit Soft Rim (0 = off)", Range(0, 1)) = 0
        _LenNoise ("Per-clump pile length variation", Range(0, 1)) = 0.35
        // O2 flow frame (mesh space, set per material by vr2_assemble)
        _CentreOS ("Part centre (xyz) + radius (w), mesh units", Vector) = (0, 0, 0, 0.5)
        _UpOS ("Mesh-space up", Vector) = (0, 1, 0, 0)
        _LeftOS ("Mesh-space left", Vector) = (1, 0, 0, 0)
        _BackOS ("Mesh-space back (toward the rear camera)", Vector) = (0, 0, -1, 0)
        _ShadeDirOS ("Mesh-space direction of the LIT side", Vector) = (0, 1, 0, 0)
        _DownOS ("Mesh-space down axis (unused, O1 compat)", Vector) = (0, -1, 0, 0)
        _Radial ("Radial fibres (pom / tail)", Range(0, 1)) = 0
        _Swirl ("Flow swirl amplitude (rad)", Range(0, 1)) = 0.25
        _SwirlFreq ("Flow swirl frequency (per radius)", Float) = 1.6
        _FlowLean ("Shell lean along the flow", Range(0, 2)) = 0.6
        _CombLen ("Strand tip lean along the flow (mesh units)", Float) = 0.02
        _StrandSize ("Fine fibre spacing (mesh units)", Float) = 0.003
        _StrandAniso ("Fibre elongation along the flow (lower = longer)", Range(0.05, 1)) = 0.25
        _ClumpW ("Clump width (mesh units)", Float) = 0.03
        _ClumpL ("Clump length along the flow (mesh units)", Float) = 0.08
        _ClumpTone ("Clump tone variation", Range(0, 0.4)) = 0.06
        _ClumpDensity ("Clump tip density variation", Range(0, 1)) = 0.3
        _TipLight ("Lighter tips", Range(0, 1)) = 0.45
        _StrandContrast ("Fibre contrast", Range(0, 1)) = 0.25
        _UnderDark ("Underside darkening", Range(0, 1)) = 0.3
        _FormDark ("Form shading (away from the lit side)", Range(0, 1)) = 0.3
        _Sheen ("Soft sheen on the lit side", Range(0, 1)) = 0.15
        _SheenPow ("Sheen tightness", Float) = 6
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
            float4 _CentreOS, _UpOS, _LeftOS, _BackOS, _ShadeDirOS, _DownOS;
            float _Radial, _Swirl, _SwirlFreq, _FlowLean, _CombLen, _StrandSize, _StrandAniso, _ClumpW, _ClumpL, _SheenPow;
            half _ClumpTone, _ClumpDensity, _TipLight, _StrandContrast, _UnderDark, _FormDark, _Sheen;
        CBUFFER_END
        // flow coordinates (mesh units): x = across (longitude arc), y = along (latitude arc, down the ball); z = height / radius
        float3 O2Flow(float3 rest)
        {
            float R = max(_CentreOS.w, 1e-3);
            float3 d = rest - _CentreOS.xyz;
            float len = max(length(d), 1e-5);
            float y = dot(d, _UpOS.xyz), xl = dot(d, _LeftOS.xyz), zb = dot(d, _BackOS.xyz);
            float phi = atan2(xl, zb);                       // 0 at the back (camera side), seam at the front
            float th = acos(clamp(y / len, -1.0, 1.0));      // 0 top .. PI bottom
            float3 q = d / R * _SwirlFreq;
            phi += (BWK_ValueNoise3(q + 3.7) - 0.5) * 2.0 * _Swirl;
            th += (BWK_ValueNoise3(q * 0.8 + 11.3) - 0.5) * _Swirl;
            return float3(phi * R, th * R, y / R);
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
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                float h = i.shell.x * (1.0 - _StaticMode);
                float mask = (i.shell.y > 0.001 && _StaticMode < 0.5) ? i.shell.y : 1.0;
                float3 rest = dot(i.rest, i.rest) > 1e-10 ? i.rest : i.positionOS.xyz;
                if (_LenNoise > 0.001)
                {
                    float3 fl = O2Flow(rest);
                    float nz = BWK_ValueNoise3(float3(fl.x / max(_ClumpW * 1.5, 1e-4), fl.y / max(_ClumpL * 1.5, 1e-4), 7.1));
                    mask *= lerp(1.0, 0.65 + 0.7 * nz, _LenNoise);
                    mask *= lerp(1.0, lerp(0.62, 1.0, i.color.a), _UseVertexTint);
                }
                float3 nOS = normalize(i.normalOS + 1e-6);
                // shells lean DOWN the flow (body) -> combed-down plush tips and a soft fuzzy lower silhouette; radial parts stand out
                float3 dn = -_UpOS.xyz; float3 flowOS = dn - nOS * dot(dn, nOS);
                float3 leanOS = flowOS * (h * h * _FlowLean * (1.0 - _Radial));
                float3 nWS = TransformObjectToWorldNormal(i.normalOS);
                float3 posWS = TransformObjectToWorld(i.positionOS.xyz);
                posWS += (nWS + TransformObjectToWorldDir(leanOS, false)) * (h * _FurLength * mask);
                posWS.y -= h * h * _Gravity * mask;
                o.positionWS = posWS;
                o.positionCS = TransformWorldToHClip(posWS);
                o.normalWS = nWS;
                o.rest = rest;
                o.shell = float2(h, mask);
                o.color = i.color;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half Fibre(float2 suv, float seed)
            {
                // it242: stagger every fibre column along the flow by its own random offset, so the elongated cells never line up
                // into rows across the flow (it241 showed those rows as fine 'fingerprint' streaks at 2x)
                float colx = floor(suv.x);
                suv.y += BWK_Hash21(float2(colx, seed + 41.7)) * 7.31;
                float2 cell = floor(suv);
                float2 jit = float2(BWK_Hash21(cell + seed), BWK_Hash21(cell + 17.3 + seed)) - 0.5;
                float d = length(frac(suv) - 0.5 - jit * 0.5);
                half rnd = BWK_Hash21(cell + 3.1 + seed);
                return saturate(1.0 - d * 1.7) * (0.72 + 0.28 * rnd);
            }

            half4 frag(Varyings i) : SV_Target
            {
                float h = i.shell.x;
                float3 fl = O2Flow(i.rest);
                // smooth anisotropic clumps (2 octaves), stretched along the flow; radial parts = round clumps
                float cw = max(_ClumpW, 1e-4), cl = max(lerp(_ClumpL, _ClumpW, _Radial), 1e-4);
                half clump = BWK_ValueNoise3(float3(fl.x / cw, fl.y / cl, 1.3)) * 0.65 + BWK_ValueNoise3(float3(fl.x / cw * 2.1, fl.y / cl * 2.1, 5.9)) * 0.35;
                // fibres: elongated along the flow, the root moves up-flow with the shell height (tips lean down the ball)
                float aniso = lerp(_StrandAniso, 1.0, _Radial);
                float along = fl.y - h * _CombLen * (1.0 - _Radial);
                float2 suv = float2(fl.x, along * aniso) / max(_StrandSize, 1e-5);
                half guard = Fibre(suv, 0.0);
                half under = Fibre(suv * 1.7 + 3.7, 9.1) * 0.55 * _Underfur;
                half strand = saturate(max(guard, under) + (clump - 0.5) * _ClumpDensity);
                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half alpha = 1.0;
                if (h > 0.001)
                {
                    half edge = strand - h * _Thinning * 0.85;
                    alpha = saturate(edge / _EdgeSoft + 0.5);
                    half ndv = saturate(dot(n, v));
                    alpha *= lerp(1.0, saturate(ndv * 2.5 + 0.15), _SilhouetteFade * h);
                    clip(alpha - 0.02);
                }
                half3 pinkC = h < 0.5 ? lerp(_RootColor.rgb, _BaseColor.rgb, saturate(h * 2.0 + 0.55)) : lerp(_BaseColor.rgb, _TipColor.rgb, h * 2.0 - 1.0);
                half3 pawC = lerp(_PawRootColor.rgb, _PawTipColor.rgb, saturate(h * 1.4 + 0.2));
                half coat = lerp(1.0, i.color.a, _UseVertexTint);
                half3 col = lerp(pawC, pinkC, coat) * lerp(half3(1, 1, 1), i.color.rgb, _UseVertexTint);
                col *= 1.0 + (clump - 0.5) * 2.0 * _ClumpTone;
                col = lerp(col, col * 1.12 + 0.035, h * h * _TipLight);
                col *= lerp(1.0 - 0.14 * _StrandContrast, 1.0 + 0.08 * _StrandContrast, strand);
                // form shading in the part frame: darker underside + away from the lit side (soft, plush self-shadowing)
                float3 dPart = normalize(i.rest - _CentreOS.xyz + 1e-6);
                col *= lerp(1.0 - _UnderDark, 1.0, smoothstep(-0.95, 0.25, fl.z));
                col *= lerp(1.0 - _FormDark, 1.0, saturate(dot(dPart, normalize(_ShadeDirOS.xyz + 1e-6)) * 0.5 + 0.5));
                half3 light = BWK_WrapLight(i.positionWS, n, _Wrap);
                half ao = lerp(1.0 - _AO, 1.0, h);
                half rim = BWK_Fresnel(n, v, _RimPower) * _RimStrength * (0.4 + 0.6 * h);
                Light ml = GetMainLight();
                half sheen = pow(saturate(dot(n, normalize(ml.direction + v))), _SheenPow) * _Sheen * (0.3 + 0.7 * h);
                half3 outc = col * light * ao + _RimColor.rgb * (rim + sheen) * light + col * (_Glow + _PawGlow * (1.0 - coat));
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
