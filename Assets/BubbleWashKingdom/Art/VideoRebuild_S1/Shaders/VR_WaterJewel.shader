// VR_S1 only (lead d131be32, 2026-12-02, owner order 13:14 priority 2: deep jewel turquoise, fine natural shimmering highlights, no harsh white
// line pattern): waterway of BWK_VideoRebuild_S1 (BWK/Water stays untouched for the main game). UV0.x = 0..1 from the left to the right water
// edge, UV1 = (lateral metres, track distance). Layers: deep / body blue cells, violet-periwinkle banks (rail reflection) in flow streaks, a
// curved caustic network (two animated iterated sine fields of different size, so the light ribbons vary in width and cross at bright nodes),
// soft cyan halos, sparse glints, rippled probe reflection. Analytic, no textures; the caustics fade with distance so far water stays calm.
Shader "BWK/VRWaterJewel"
{
    Properties
    {
        _DeepColor ("Deep", Color) = (0.0, 0.36, 0.82, 1)
        _BodyColor ("Body", Color) = (0.0, 0.58, 0.95, 1)
        _LightColor ("Lit body / halo", Color) = (0.1, 0.8, 1.0, 1)
        _LineColor ("Caustic line", Color) = (0.86, 0.98, 1.0, 1)
        _EdgeColor ("Bank tint (rail reflection)", Color) = (0.42, 0.42, 0.95, 1)
        _EdgeColor2 ("Outermost bank tint", Color) = (0.66, 0.42, 0.97, 1)
        _FarColor ("Far body", Color) = (0.0, 0.62, 1.0, 1)
        _Gain ("Colour gain", Range(0, 3)) = 1
        _CausticScale ("Caustic tiles per metre", Float) = 0.8
        _CausticAlong ("Caustic stretch along the flow", Float) = 0.7
        _CausticPower ("Caustic sharpness", Range(1, 16)) = 7
        _CausticAmount ("Caustic lines", Range(0, 4)) = 1
        _HaloAmount ("Caustic halos", Range(0, 2)) = 0.6
        _Contrast ("Deep cells", Range(0, 1)) = 0.6
        _FlowSpeed ("Flow speed (m/s)", Float) = 1.6
        _Morph ("Caustic morph speed", Float) = 0.55
        _Warp ("Domain warp (m)", Float) = 0.25
        _EdgeWidth ("Bank tint width (fraction)", Range(0.01, 0.5)) = 0.14
        _EdgeAmount ("Bank tint", Range(0, 1)) = 0.8
        _StreakAmount ("Bank flow streaks", Range(0, 3)) = 0.8
        _StreakAll ("Flow streaks over the middle", Range(0, 1)) = 0.12
        _GlintAmount ("Glints", Range(0, 8)) = 2
        _Reflect ("Probe reflection", Range(0, 2)) = 0.2
        _Ripple ("Ripple normal", Range(0, 2)) = 0.6
        _Wave ("Wave height (m)", Float) = 0.01
        _FadeStart ("Caustic fade start (m)", Float) = 7
        _FadeEnd ("Caustic fade end (m)", Float) = 18
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _DeepColor, _BodyColor, _LightColor, _LineColor, _EdgeColor, _EdgeColor2, _FarColor;
            half _Gain, _CausticPower, _CausticAmount, _HaloAmount, _Contrast, _EdgeWidth, _EdgeAmount, _StreakAmount, _StreakAll, _GlintAmount, _Reflect, _Ripple;
            float _CausticScale, _CausticAlong, _FlowSpeed, _Morph, _Warp, _Wave, _FadeStart, _FadeEnd;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; float2 uv1 : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; half3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; float2 uv1 : TEXCOORD3; half fog : TEXCOORD4; };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                float3 pos = i.positionOS.xyz;
                float t = _Time.y;
                pos.y += _Wave * (sin(i.uv1.y * 2.3 + t * 2.1 + i.uv1.x * 1.7) + 0.6 * sin(i.uv1.y * 4.1 - t * 2.9 - i.uv1.x * 3.1)) * smoothstep(0.0, 0.12, min(i.uv.x, 1.0 - i.uv.x));
                VertexPositionInputs p = GetVertexPositionInputs(pos);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv; o.uv1 = i.uv1; o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            // animated cell network (worley F1 / F2 / F3): thin curved light lines on the cell borders, bright nodes where three cells meet
            float3 Cells(float2 x, float t)
            {
                float2 n = floor(x), f = frac(x); float3 m = float3(9, 9, 9);
                [unroll] for (int a = -1; a <= 1; a++) [unroll] for (int b = -1; b <= 1; b++)
                {
                    float2 g = float2(a, b); float h = BWK_Hash21(n + g + 0.5); float h2 = frac(h * 57.31 + 0.17);
                    float2 r = g + 0.5 + 0.4 * float2(sin(t + 6.2832 * h), cos(t * 0.83 + 6.2832 * h2)) - f;
                    float dd = length(r);
                    if (dd < m.x) m = float3(dd, m.x, m.y); else if (dd < m.y) m = float3(m.x, dd, m.y); else if (dd < m.z) m.z = dd;
                }
                return m;
            }
            half4 frag(Varyings i) : SV_Target
            {
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                float dist = distance(_WorldSpaceCameraPos, i.positionWS);
                float far = saturate((dist - _FadeStart) / max(_FadeEnd - _FadeStart, 0.01));
                float t = _Time.y;
                float lat = i.uv1.x, d = i.uv1.y - t * _FlowSpeed;
                float2 m = float2(lat, d);
                float w1 = BWK_ValueNoise(m * float2(1.3, 0.9)) - 0.5;
                float w2 = BWK_ValueNoise(m * float2(1.1, 1.0) + 17.0) - 0.5;
                float2 q = m + float2(w1, w2) * _Warp;
                q += float2(sin(q.y * 4.3 + w2 * 5.0 + t * 0.5), sin(q.x * 5.1 + w1 * 5.0 - t * 0.4)) * 0.045;
                float3 c1 = Cells(float2(q.x, q.y * _CausticAlong) * _CausticScale, t * _Morph);
                float3 c2 = Cells(float2(q.x + 0.37, q.y * _CausticAlong * 0.8 + 0.21) * _CausticScale * 1.75, t * _Morph * 1.2 + 11.0);
                float vary = BWK_ValueNoise(q * float2(2.1, 1.6) + 31.0); vary = 0.06 + 2.6 * vary * vary * vary;
                float e1 = saturate(1.0 - (c1.y - c1.x) * 1.5), e2 = saturate(1.0 - (c2.y - c2.x) * 1.7);
                float node = exp(-(c1.z - c1.x) * 7.0);
                float f1 = e1, f2 = e2;
                float ribbon = pow(e1, _CausticPower * (1.2 - 0.35 * saturate(vary))) * (0.12 + 1.1 * vary) + pow(e2, _CausticPower * 1.2) * 0.3 * vary + node * node * 1.6;
                float halo = pow(e1, 3.0) * (0.5 + 0.5 * vary) + node * 0.5;
                float vis = lerp(1.0, 0.25, far);
                // body: deep cells between the light ribbons, larger soft patches of lighter water
                float patchy = BWK_ValueNoise(q * float2(0.9, 0.55) + 5.0);
                half3 body = lerp(_DeepColor.rgb, _BodyColor.rgb, saturate(0.35 + 0.65 * patchy));
                body = lerp(body, body * (0.62 + 0.75 * e1 * e1), _Contrast * vis);
                body = lerp(body, _FarColor.rgb, far * 0.6);
                half3 col = body + _LightColor.rgb * (halo * halo * _HaloAmount * vis);
                // banks: violet / periwinkle reflection of the rails, stretched into streaks
                float u = i.uv.x;
                float wob = (BWK_ValueNoise(float2(lat * 3.0, d * 0.5)) - 0.5) * 0.06;
                float e = max(1.0 - saturate((u + wob) / _EdgeWidth), 1.0 - saturate((1.0 - u + wob) / _EdgeWidth));
                e = e * e * (3.0 - 2.0 * e);
                float st = BWK_ValueNoise(float2(lat * 13.0, d * 0.42)) * 0.6 + BWK_ValueNoise(float2(lat * 29.0 + 4.0, d * 0.8 + 9.0)) * 0.4;
                half3 bank = lerp(_EdgeColor.rgb, _EdgeColor2.rgb, smoothstep(0.55, 1.0, e)) * (0.8 + 0.45 * st);
                col = lerp(col, bank, e * _EdgeAmount * (0.65 + 0.35 * st));
                float sharp = pow(saturate(st * 1.25), 9.0);
                col += _LineColor.rgb * (sharp * _StreakAmount * lerp(_StreakAll, 1.0, saturate(e * 2.0)) * (1.0 - far * 0.5));
                col += _LineColor.rgb * (ribbon * _CausticAmount * lerp(1.0, 0.45, far) * (1.0 - e * 0.45));
                // sparse glints sitting on the light ribbons
                float2 gq = q * 5.5; float2 gc = floor(gq); float2 gf = frac(gq) - 0.5;
                float gh = BWK_Hash21(gc + 3.7);
                float gl = smoothstep(0.16, 0.0, length(gf * float2(1.0, 0.55))) * step(0.86, gh) * (0.4 + 0.6 * sin(t * (2.0 + gh * 5.0) + gh * 40.0));
                col += _LineColor.rgb * (saturate(gl) * _GlintAmount * saturate(halo * 1.5) * vis);
                // rippled reflection of the hall
                half3 n = normalize(i.normalWS + float3(w1, 0, w2) * (_Ripple * 0.35) + float3(f1 - 0.5, 0, f2 - 0.5) * (_Ripple * 0.08));
                half fr = BWK_Fresnel(n, v, 4.0);
                col += GlossyEnvironmentReflection(reflect(-v, n), 0.2, 1.0) * (_Reflect * (0.15 + fr));
                col *= _Gain;
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
