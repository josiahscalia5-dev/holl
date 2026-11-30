// SPLASH v5 (water / splash VFX artist, 2026-11-29 21:15; owner 17:54 "translucent curved splash sheets, natural foam and droplets,
// no white stick-like splashes"). ONE liquid shader for the foot splash of Runner/FX/SplashV5_s1v4 in the protected scene
// S2v1_Test_bezi01.unity: curved water sheets, rolled milky rims, finger beads, droplets and the foam wake.
//   vertex colour R = milkiness (0 = clear water film tinted by the slide water, 1 = milky white liquid)
//   vertex colour G = foam-cell pattern amount (the wake on the water)
//   vertex colour A = opacity (soft edges, waterline fade)
// Double-sided (Cull Off), alpha blended. Material _ZWrite 1 for the milky rim / beads (drawn first), 0 for the clear film + wake.
// Unity / Android: plain URP forward pass, no grab pass / refraction, ~40 ALU; the see-through look is alpha + Fresnel only.
Shader "BWK/SplashSheet_s1v4"
{
    Properties
    {
        _WaterTint ("Thin water film tint", Color) = (0.42, 0.86, 1.0, 1)
        _MilkColor ("Milk colour", Color) = (1, 1, 1, 1)
        _MilkShadow ("Milk shadow (cool)", Color) = (0.62, 0.74, 0.95, 1)
        _Bounce ("Turquoise bounce from the water", Color) = (0.15, 0.75, 1.0, 1)
        _ClearAlpha ("Clear film opacity (face-on)", Range(0,1)) = 0.16
        _EdgeAlpha ("Film opacity at grazing angles", Range(0,1)) = 0.75
        _MilkAlpha ("Milk opacity", Range(0,1)) = 0.95
        _RimPower ("Fresnel power", Float) = 2.5
        _RimBright ("Fresnel rim brightness", Range(0,3)) = 1.0
        _Spec ("Specular glints", Range(0,4)) = 2.0
        _Reflect ("Probe reflection", Range(0,2)) = 0.8
        _Streaks ("Milky streaks in the film", Range(0,1)) = 0.35
        _StreakScale ("Streak scale (per m)", Float) = 9
        _FlowSpeed ("Streak / foam flow speed", Float) = 0.8
        _FoamScale ("Foam cell scale (per m)", Float) = 14
        _FoamCut ("Foam coverage threshold", Range(0,1)) = 0.5
        _Wrap ("Wrap light", Range(0,1)) = 0.6
        _Glow ("Self glow", Range(0,1)) = 0.05
        [HideInInspector] _ZWrite ("ZWrite", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+10" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite [_ZWrite]
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fog
            #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"

            CBUFFER_START(UnityPerMaterial)
            half4 _WaterTint, _MilkColor, _MilkShadow, _Bounce;
            half _ClearAlpha, _EdgeAlpha, _MilkAlpha, _RimPower, _RimBright, _Spec, _Reflect;
            half _Streaks, _StreakScale, _FlowSpeed, _FoamScale, _FoamCut, _Wrap, _Glow, _ZWrite;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; half4 color : COLOR; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float3 positionOS : TEXCOORD3;
                half4 color : TEXCOORD4;
                half fog : TEXCOORD5;
            };

            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv;
                o.positionOS = i.positionOS.xyz;
                o.color = i.color;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            half4 frag(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                half3 n = normalize(i.normalWS);
                n = IS_FRONT_VFACE(face, n, -n);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half nv = saturate(dot(n, v));
                half fr = pow(1.0h - nv, _RimPower);
                half milk = i.color.r;
                // streaky milky film: object-space noise stretched along the rise, flowing up / out over time
                float3 q = i.positionOS * _StreakScale;
                half s1 = BWK_ValueNoise3(q * float3(1.0, 0.35, 1.0) - float3(0.0, _Time.y * _FlowSpeed * 2.0, 0.0));
                half s2 = BWK_ValueNoise3(q * 2.7 + 5.3);
                half streak = saturate((s1 * 0.7 + s2 * 0.3 - 0.45) * 2.5) * _Streaks;
                half m = saturate(milk + streak * (1.0h - milk));

#if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
                Light L = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
#else
                Light L = GetMainLight();
#endif
                half3 light = BWK_WrapLight(i.positionWS, n, _Wrap);
                half lum = saturate(dot(light, half3(0.3, 0.5, 0.2)));
                half3 milkC = lerp(_MilkShadow.rgb, _MilkColor.rgb, smoothstep(0.0, 0.8, lum + 0.25));
                half3 film = _WaterTint.rgb * (0.65 + 0.5 * lum);
                half3 col = lerp(film, milkC, m);
                col += _Bounce.rgb * saturate(-n.y * 0.8 + 0.15) * 0.35 * (1.0h - m * 0.5h);
                half3 env = GlossyEnvironmentReflection(reflect(-v, n), i.positionWS, 0.05h, 1.0h, GetNormalizedScreenSpaceUV(i.positionCS));
                col += env * (0.06 + 0.6 * fr) * _Reflect;
                col += _MilkColor.rgb * fr * _RimBright * (1.0h - m * 0.6h);       // bright Fresnel rim on the thin film
                half3 h = normalize(L.direction + v);
                half nh = saturate(dot(n, h));
                half3 nvv = mul((float3x3)UNITY_MATRIX_V, n);
                half key = saturate(dot(nvv, half3(-0.4, 0.6, 0.69)));
                half glint = pow(nh, 160.0) * 1.6 * L.shadowAttenuation + pow(key, 60.0) * 1.2 + pow(key, 8.0) * 0.08;
                col += glint * _Spec;
                col += _MilkColor.rgb * _Glow;

                half aFilm = lerp(_ClearAlpha, _EdgeAlpha, fr);
                half a = lerp(aFilm, _MilkAlpha, m);
                a = saturate(a + saturate(glint) * 0.5);
                if (i.color.g > 0.001)
                {
                    // foam wake: soft round cells drifting back along uv.y (metres), breaking the strip into foam patches
                    float2 fq = float2(i.uv.x * _FoamScale * 0.3, i.uv.y * _FoamScale - _Time.y * _FlowSpeed * 3.0);
                    half f1 = BWK_ValueNoise(fq);
                    half f2 = BWK_ValueNoise(fq * 2.3 + 11.7);
                    half foam = smoothstep(_FoamCut - 0.12, _FoamCut + 0.12, f1 * 0.62 + f2 * 0.38);
                    a *= lerp(1.0h, foam, i.color.g);
                }
                a *= i.color.a;
                col = MixFog(col, i.fog);
                return half4(col, a);
            }
            ENDHLSL
        }
    }
}
