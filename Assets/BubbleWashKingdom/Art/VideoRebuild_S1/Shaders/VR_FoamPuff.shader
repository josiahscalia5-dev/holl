// VR_S1 only (lead Claudia, it47, 2026-12-01): sculpted FOAM BALL shading for the procedural foam_puffs clusters of
// BWK_VideoRebuild_S1 (the shared BWK/Soft stays untouched - it is fenced read-only). Measured target = the owner's approved opening
// frame, bottom-right foam: L* p5..p95 71..100, highlights ~(253,250,253), lavender shadows ~(188,178,214) on the lower / right halves
// of round piled balls. Form = half-lambert toward an upper-left studio key in VIEW space + sky hemisphere (world up), contrast by
// _FormGamma, lerp shadow -> lit colour; soft translucent rim, satin sheen, sparse micro-bubble glints; scene lights only tint (_SceneLight).
Shader "BWK/VRFoamPuff"
{
    Properties
    {
        _ColorA ("Lit colour (HDR allowed)", Color) = (1.1, 1.08, 1.14, 1)
        _ShadowColor ("Underside / crease colour", Color) = (0.56, 0.49, 0.88, 1)
        _RimColor ("Rim colour", Color) = (0.92, 0.9, 1.05, 1)
        _KeyDir ("Key direction (view space)", Vector) = (-0.5, 0.62, 0.6, 0)
        _KeyWeight ("Key weight", Range(0, 2)) = 0.8
        _SkyWeight ("Sky (world up) weight", Range(0, 2)) = 0.45
        _FormBias ("Form bias", Range(-1, 1)) = -0.12
        _FormGamma ("Form contrast gamma", Range(0.3, 4)) = 1.6
        _RimStrength ("Rim strength", Range(0, 2)) = 0.18
        _RimPower ("Rim power", Range(0.5, 8)) = 3
        _SpecStrength ("Satin sheen", Range(0, 3)) = 0.35
        _GlintAmount ("Micro-bubble glints", Range(0, 2)) = 0.25
        _BumpScale ("Micro bump scale (per m)", Float) = 5
        _BumpStrength ("Micro bump strength", Range(0, 2)) = 0.2
        _SceneLight ("Scene light tint amount", Range(0, 1)) = 0.15
        _Glow ("Self glow", Range(0, 1)) = 0
        _AOStrength ("Vertex AO strength (vertex colour R, lead it75)", Range(0, 1)) = 0
        _SpecPow ("it130 sheen tightness", Float) = 24
        _HotAmount ("it130 crisp round hot spot", Range(0, 3)) = 0
        _HotPow ("it130 hot spot tightness", Float) = 300
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _ColorA, _ShadowColor, _RimColor, _KeyDir;
            half _KeyWeight, _SkyWeight, _FormBias, _FormGamma, _RimStrength, _RimPower, _SpecStrength, _GlintAmount;
            half _BumpScale, _BumpStrength, _SceneLight, _Glow, _AOStrength, _HotAmount;
            float _SpecPow, _HotPow;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 tangentOS : TANGENT; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half4 tangentWS : TEXCOORD2;
                float3 positionOS : TEXCOORD3;
                half fog : TEXCOORD4;
                half4 color : TEXCOORD5;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                VertexNormalInputs n = GetVertexNormalInputs(i.normalOS, i.tangentOS);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = n.normalWS;
                o.tangentWS = half4(n.tangentWS, i.tangentOS.w * GetOddNegativeScale());
                o.positionOS = i.positionOS.xyz;
                o.fog = ComputeFogFactor(p.positionCS.z);
                o.color = i.color;
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 bt = cross(i.normalWS, i.tangentWS.xyz) * i.tangentWS.w;
                // micro-bubble bump (world-scale noise on the undeformed object position)
                float3 q = i.positionWS * _BumpScale;
                float b0 = BWK_ValueNoise3(q);
                float bx = BWK_ValueNoise3(q + float3(0.15, 0, 0));
                float by = BWK_ValueNoise3(q + float3(0, 0.15, 0));
                n = normalize(n - (i.tangentWS.xyz * (bx - b0) + bt * (by - b0)) * _BumpStrength * 4.0);
                // sculpted form: upper-left studio key (view space) + sky hemisphere (world up)
                half3 nv = mul((float3x3)UNITY_MATRIX_V, n);
                half key = saturate(dot(nv, normalize(_KeyDir.xyz)) * 0.5 + 0.5);
                half sky = saturate(n.y * 0.5 + 0.5);
                half form = saturate(key * _KeyWeight + sky * _SkyWeight + _FormBias);
                form = pow(form, max(_FormGamma, 0.05h));
                half aoV = i.color.a > 0.001h ? i.color.r : 1.0h;   // lead it75: crevice / contact AO baked per vertex
                form *= lerp(1.0h, aoV, _AOStrength);
                half3 col = lerp(_ShadowColor.rgb, _ColorA.rgb, form);
                // scene lights only tint (keeps the foam in the scene's colour without flattening the form)
                half3 lightW = BWK_WrapLight(i.positionWS, n, 0.5);
                half lum = saturate(dot(lightW, half3(0.3, 0.5, 0.2)));
                col *= lerp(1.0h, 0.75h + 0.35h * lum, _SceneLight);
                // translucent soap rim + satin sheen toward the key + sparse glints
                half fr = BWK_Fresnel(n, v, _RimPower);
                col += _RimColor.rgb * fr * _RimStrength * (0.5 + 0.5 * sky);
                half3 kv = normalize(normalize(_KeyDir.xyz) + half3(0, 0, 1));
                half3 nv0 = normalize(mul((float3x3)UNITY_MATRIX_V, normalize(i.normalWS)));   // it130: unbumped normal = round spot
                half sheen = pow(saturate(dot(nv, kv)), _SpecPow);
                col += sheen * _SpecStrength;
                half hot = pow(saturate(dot(nv0, kv)), _HotPow);
                col += smoothstep(0.35h, 0.6h, hot) * _HotAmount;
                float3 gq = i.positionOS * 28.0;
                float3 gc = floor(gq);
                float3 gf = frac(gq) - 0.5 - (float3(BWK_Hash31(gc + 1.7), BWK_Hash31(gc + 3.1), BWK_Hash31(gc + 5.3)) - 0.5) * 0.5;
                half glint = smoothstep(0.17, 0.02, length(gf)) * step(0.72, BWK_Hash31(gc));
                col += glint * _GlintAmount * (0.3 + pow(key, 4.0));
                col += _ColorA.rgb * _Glow;
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
