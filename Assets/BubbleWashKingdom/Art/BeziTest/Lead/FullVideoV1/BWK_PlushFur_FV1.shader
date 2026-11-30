// FullVideoV1 Hero Plush Fur shader (versioned under FullVideoV1 ONLY; never modifies shared shaders)
// Combines BWK/Fur multi-shell plush tufts with T_RosePileDetail_1130.png combed lock contrast,
// WITHOUT RosePile's muddy green-boost roseBalance, and keeps sunlit coral-pink vibrancy inside violet tunnel light.
Shader "BWK/FullVideoV1/PlushFur"
{
    Properties
    {
        _RootColor ("Root Color", Color) = (0.78, 0.16, 0.30, 1)
        _BaseColor ("Mid Color", Color) = (1.00, 0.42, 0.56, 1)
        _TipColor ("Tip Color", Color) = (1.00, 0.76, 0.84, 1)
        _NoiseTex ("Strand Noise", 2D) = "white" {}
        _Density ("Strand Density", Float) = 210
        _FurLength ("Fur Length (m)", Float) = 0.060
        _PileDetail ("Combed Pile Detail (Linear R)", 2D) = "gray" {}
        _PileScale ("Detail Repeats", Float) = 9.5
        _PileStrength ("Pile Relief", Range(0,1)) = 0.48
        _Gravity ("Gravity Droop (m)", Float) = 0.012
        _Thinning ("Tip Thinning", Range(0, 2)) = 0.72
        _ClumpScale ("Clump Scale", Float) = 7
        _ClumpAmount ("Clump Amount", Range(0,1)) = 0.35
        _Wrap ("Wrap Lighting", Range(0,1)) = 0.65
        _RimColor ("Rim / Sheen Color", Color) = (1.0, 0.84, 0.88, 1)
        _RimPower ("Rim Power", Float) = 2.4
        _RimStrength ("Rim Strength", Range(0,2)) = 0.95
        _AO ("Root Occlusion", Range(0,1)) = 0.46
        _Glow ("Self Glow", Range(0,1)) = 0.32
        _UseVertexTint ("Use Vertex Colour Tint", Range(0,1)) = 1
        _StaticMode ("Ignore Shell UV (static meshes)", Range(0,1)) = 0
        _Curl ("Curl / Lean (x fur length)", Range(0,3)) = 1.25
        _Underfur ("Underfur Density", Range(0,1)) = 0.65
        _PawRootColor ("Paw Coat Root (vertex alpha 0)", Color) = (0.90, 0.89, 0.93, 1)
        _PawTipColor ("Paw Coat Tip (vertex alpha 0)", Color) = (1.00, 0.99, 1.00, 1)
        _EdgeSoft ("Strand Edge Softness", Range(0.01, 0.5)) = 0.26
        _SilhouetteFade ("Silhouette Halo Fade", Range(0, 1)) = 0.52
        _PawGlow ("Paw Coat Self Glow", Range(0, 1)) = 0.36
        _TuftScale ("Tuft Cells per UV unit", Float) = 26
        _TuftAmount ("Tuft Clumping (0 = off)", Range(0, 0.9)) = 0.30
        _PlushMode ("Irregular Voronoi Tufts", Range(0, 1)) = 1
        _StrandContrast ("Extra Strand / Tuft Contrast", Range(0, 1)) = 0.48
        _TuftDepth ("Tuft Depth Shading", Range(0, 1)) = 0.36
        _LenNoise ("Per-Tuft Pile Length Variation", Range(0, 1)) = 0.24
        _LenNoiseScale ("Length Variation Scale", Float) = 0.45
        _RimSelf ("Unlit Soft Rim", Range(0, 1)) = 0.55
        _SoftBreakup ("Gentle low-frequency tone breakup", Range(0, 0.5)) = 0.08
        _SeatLight ("Lower body toward the seat colour", Range(0, 1)) = 0.45
        _SeatColor ("Seat / lower belly colour", Color) = (1.00, 0.78, 0.84, 1)
        _SeatRange ("Seat gradient: body v from (x) to (y)", Vector) = (0.42, 0.30, 0, 0)
        _BrimShade ("Contact shade under the beanie brim", Range(0, 1)) = 0.55
        _BrimRange ("Brim line v (x) - cos(phi) * (z), shade band width (y)", Vector) = (0.614, 0.07, 0.0333, 0)
        _LightWarmth ("Warmth neutralization vs cool tunnel ambient", Range(0, 1)) = 0.42
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "RenderPipeline"="UniversalPipeline" "Queue"="AlphaTest" }
        HLSLINCLUDE
        #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"
        TEXTURE2D(_NoiseTex); SAMPLER(sampler_NoiseTex);
        TEXTURE2D(_PileDetail); SAMPLER(sampler_PileDetail);
        CBUFFER_START(UnityPerMaterial)
            half4 _RootColor, _BaseColor, _TipColor, _RimColor, _PawRootColor, _PawTipColor;
            float4 _NoiseTex_ST;
            float _Density, _FurLength, _Gravity, _Thinning, _ClumpScale, _RimPower;
            half _ClumpAmount, _Wrap, _RimStrength, _AO, _Glow, _UseVertexTint, _StaticMode, _Curl, _Underfur, _EdgeSoft, _SilhouetteFade, _PawGlow;
            float _TuftScale, _TuftAmount;
            half _PlushMode, _StrandContrast;
            half _TuftDepth, _LenNoise, _RimSelf;
            float _LenNoiseScale;
            half _SoftBreakup, _SeatLight, _BrimShade, _LightWarmth;
            float4 _SeatRange, _BrimRange;
            half4 _SeatColor;
            float _PileScale, _PileStrength;
        CBUFFER_END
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
                half4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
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
                if (_LenNoise > 0.001)
                {
                    float2 q = float2(i.uv.x * 2.0, i.uv.y) * (_TuftScale * _LenNoiseScale);
                    float nz = BWK_ValueNoise(q) * 0.7 + BWK_ValueNoise(q * 2.6 + 11.3) * 0.3;
                    mask *= lerp(1.0, 0.5 + 1.1 * nz, _LenNoise);
                    mask *= lerp(1.0, lerp(0.60, 1.0, i.color.a), _UseVertexTint);
                }
                float3 nWS = TransformObjectToWorldNormal(i.normalOS);
                float3 posWS = TransformObjectToWorld(i.positionOS.xyz);
                posWS += nWS * (h * _FurLength * mask);
                posWS.y -= h * h * _Gravity * mask;
                float3 pOS = i.positionOS.xyz * 9.0;
                float3 sw = float3(BWK_ValueNoise3(pOS), BWK_ValueNoise3(pOS + 7.1), BWK_ValueNoise3(pOS + 13.7)) - 0.5;
                float3 swWS = TransformObjectToWorldDir(sw, false);
                swWS -= nWS * dot(swWS, nWS);
                posWS += swWS * (h * h * _FurLength * _Curl * mask);
                o.positionWS = posWS;
                o.positionCS = TransformWorldToHClip(posWS);
                o.normalWS = nWS;
                o.uv = i.uv;
                o.shell = float2(h, mask);
                o.color = i.color;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float h = i.shell.x;
                float2 base = float2(i.uv.x * 2.0, i.uv.y);
                float2 tuv = base * _TuftScale;
                float2 tcell, tc, relSkin, rel;
                half tRnd, parting;
                half tuftShade = 0.5;
                float pull;
                if (_PlushMode > 0.5)
                {
                    tuv += (float2(BWK_ValueNoise(tuv * 0.45 + 3.1), BWK_ValueNoise(tuv * 0.45 + 17.9)) - 0.5) * (0.7 + 0.6 * _TuftDepth);
                    const float2 an = float2(1.0, 0.55);
                    float2 auv = tuv * an;
                    float2 ip = floor(auv);
                    float f1 = 8.0, f2 = 8.0;
                    tc = ip + 0.5; tcell = ip;
                    [unroll] for (int vy = -1; vy <= 1; vy++)
                    {
                        [unroll] for (int vx = -1; vx <= 1; vx++)
                        {
                            float2 cc = ip + float2(vx, vy);
                            float2 pp = cc + 0.05 + float2(BWK_Hash21(cc + 21.7), BWK_Hash21(cc + 4.3)) * 0.9;
                            float dd = length(auv - pp);
                            if (dd < f1) { f2 = f1; f1 = dd; tc = pp; tcell = cc; }
                            else if (dd < f2) { f2 = dd; }
                        }
                    }
                    tRnd = BWK_Hash21(tcell + 11.9);
                    tuftShade = saturate((f2 - f1) * 2.2);
                    pull = _TuftAmount * h * (0.6 + 0.8 * tRnd);
                    tc.y -= h * 0.3;
                    relSkin = (auv - tc) / an;
                    rel = relSkin / max(1.0 - pull, 0.2);
                    float over = f1 * pull / max(1.0 - pull, 0.2) - 0.5 * (f2 - f1);
                    parting = (_TuftAmount > 0.001 && h > 0.001) ? saturate(1.0 - over * 3.0) : 1.0;
                }
                else
                {
                    tuv += (float2(BWK_ValueNoise(tuv * 0.37 + 3.1), BWK_ValueNoise(tuv * 0.37 + 17.9)) - 0.5) * 1.3;
                    tcell = floor(tuv);
                    tc = tcell + 0.5 + (float2(BWK_Hash21(tcell + 21.7), BWK_Hash21(tcell + 4.3)) - 0.5) * 0.45;
                    tRnd = BWK_Hash21(tcell + 11.9);
                    pull = _TuftAmount * h * (0.7 + 0.6 * tRnd);
                    relSkin = tuv - tc;
                    rel = relSkin / max(1.0 - pull, 0.2);
                    float2 rootOff = abs(tc + rel - (tcell + 0.5));
                    parting = (_TuftAmount > 0.001 && h > 0.001) ? saturate(1.0 - (length(rootOff) - 0.55) * 2.5) : 1.0;
                }
                parting = lerp(1.0, parting, saturate(h * 1.6));
                float2 rootUV = base + (rel - relSkin) / _TuftScale;
                float2 suv = rootUV * _Density;
                float2 cell = floor(suv);
                float2 jit = float2(BWK_Hash21(cell), BWK_Hash21(cell + 17.3)) - 0.5;
                float2 lean = (float2(BWK_Hash21(cell + 5.7), BWK_Hash21(cell + 9.1)) - 0.5) * 0.8 * h;
                float d = length(frac(suv) - 0.5 - jit * 0.4 - lean);
                half rnd = BWK_Hash21(cell + 3.1);
                half clump = BWK_ValueNoise(float2(i.uv.x * 2.0, i.uv.y) * _ClumpScale);
                half lenVar = lerp(1.0, 0.55 + clump * 0.9, _ClumpAmount) * (0.72 + 0.28 * rnd);
                lenVar *= lerp(1.0, 0.62 + 0.62 * tRnd, saturate(_TuftAmount * 1.6));
                half guard = saturate(1.0 - d * 1.75) * lenVar;
                float2 suv2 = rootUV * _Density * 1.85 + 3.7;
                float2 cell2 = floor(suv2);
                float2 jit2 = float2(BWK_Hash21(cell2 + 1.3), BWK_Hash21(cell2 + 7.7)) - 0.5;
                float d2 = length(frac(suv2) - 0.5 - jit2 * 0.4 - lean * 0.6);
                half under = saturate(1.0 - d2 * 1.8) * 0.5 * _Underfur * (0.8 + 0.4 * clump);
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
                col *= 1.0 + (clump - 0.5) * 2.0 * _SoftBreakup;
                half bodyK = coat * step(base.y, 1.2);
                half seatK = (1.0 - smoothstep(_SeatRange.y, _SeatRange.x, base.y)) * _SeatLight * bodyK;
                col = lerp(col, _SeatColor.rgb * lerp(0.9, 1.04, h), seatK);
                float brimV = _BrimRange.x - _BrimRange.z * cos((base.x / 1.84 - 0.5) * 6.2831853);
                half brimK = smoothstep(brimV - _BrimRange.y, brimV, base.y) * _BrimShade * bodyK;
                half shade = 1.0 - brimK;
                col *= lerp(lerp(0.86, 0.74, _StrandContrast), lerp(1.06, 1.12, _StrandContrast), strand);
                col *= lerp(1.0, lerp(lerp(0.92, 0.86, _StrandContrast), lerp(1.04, 1.07, _StrandContrast), tRnd), saturate(_TuftAmount * 1.6));
                half ts = saturate(tuftShade + (strand - 0.5) * 0.6);
                col *= lerp(1.0, lerp(0.58, 1.08, ts), _TuftDepth * (1.0 - 0.6 * h));

                // Combed plush pile texture detail (linear single-channel R centered around 0.5)
                float2 pileUV = base * _PileScale + 0.06 * float2(clump, tRnd);
                half tuft = SAMPLE_TEXTURE2D(_PileDetail, sampler_PileDetail, pileUV).r - 0.5h;
                col *= 1.0h + tuft * _PileStrength * coat;

                // Neutralize excessive blue-violet ambient shift so sunlit coral-pink fur & white paws stay clean & vibrant!
                half3 rawLight = BWK_WrapLight(i.positionWS, n, _Wrap);
                half lumaL = max(dot(rawLight, half3(0.28h, 0.54h, 0.18h)), 0.12h);
                half3 warmBalanced = half3(lumaL * 1.06h, lumaL * 0.96h, lumaL * 0.94h);
                half3 light = lerp(rawLight, warmBalanced, _LightWarmth);

                half ao = lerp(1.0 - _AO, 1.0, h);
                half rim = BWK_Fresnel(n, v, _RimPower) * _RimStrength * (0.4 + 0.6 * h);
                half3 c = (col * light * ao + _RimColor.rgb * rim * light) * shade
                        + col * (_Glow + _PawGlow * max(1.0 - coat, seatK * 0.5)) * lerp(1.0, shade, 0.65);
                c += _RimColor.rgb * rim * _RimSelf * shade;
                c = MixFog(c, i.fog);
                return half4(c, alpha);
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
            #include "Assets/BubbleWashKingdom/Art/Shaders/BWKShadow.hlsl"
            ENDHLSL
        }
    }
    FallBack Off
}
