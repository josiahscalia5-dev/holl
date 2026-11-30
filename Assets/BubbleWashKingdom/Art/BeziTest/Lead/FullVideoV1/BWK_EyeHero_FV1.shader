// FullVideoV1 Hero Glossy Cartoon Eye shader (versioned under FullVideoV1 ONLY)
// Renders crisp pure-white sclera ring + deep velvety dark-plum iris from T_EyeHero_v6.png with wet clear-coat gloss!
Shader "BWK/FullVideoV1/EyeHero"
{
    Properties
    {
        [MainTexture] _BaseMap ("Eye Texture (sRGB)", 2D) = "white" {}
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _SelfLit ("Unlit Clarity (keeps sclera crisp white)", Range(0, 1)) = 0.58
        _SpecStrength ("Wet Cornea Specular", Range(0, 3)) = 1.15
        _SpecPower ("Specular Sharpness", Float) = 96
        _ReflectBoost ("Environment Gloss Reflection", Range(0, 1.5)) = 0.42
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _Tint;
            half _SelfLit, _SpecStrength, _SpecPower, _ReflectBoost;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                half fog : TEXCOORD3;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv * _BaseMap_ST.xy + _BaseMap_ST.zw;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 alb = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _Tint.rgb;
                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 light = BWK_WrapLight(i.positionWS, n, 0.7h);
                half lum = clamp(dot(light, half3(0.3h, 0.5h, 0.2h)), 0.65h, 1.35h);
                half3 litCol = alb * lerp(half3(lum, lum, lum), light, 0.35h);
                half3 col = lerp(litCol, alb * 1.05h, _SelfLit);
                // Wet clear-coat specular from upper-left camera studio key + reflection probe
                half3 nv = mul((float3x3)UNITY_MATRIX_V, n);
                half keySpec = pow(saturate(dot(nv, normalize(half3(-0.32h, 0.52h, 0.79h)))), _SpecPower);
                half3 env = GlossyEnvironmentReflection(reflect(-v, n), i.positionWS, 0.04h, 1.0h, GetNormalizedScreenSpaceUV(i.positionCS));
                half fr = BWK_Fresnel(n, v, 3.2h);
                col += env * (0.04h + fr * 0.45h) * _ReflectBoost + half3(1, 0.98, 1) * keySpec * _SpecStrength;
                col = MixFog(col, i.fog);
                return half4(col, 1);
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
            #include "Assets/BubbleWashKingdom/Art/Shaders/BWKShadow.hlsl"
            ENDHLSL
        }
    }
    FallBack Off
}
