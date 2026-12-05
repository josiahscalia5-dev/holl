// BWK/VRPlush (it471, dev:mg1p-shaders, 2026-12-05). SCENE-ONLY opaque soft plush material for the MG1P mascot body (O3_Body = body +
// arms + both feet + tail in one mesh). Replaces URP Lit + the baked groom normal map of MG1, which rendered every hard groom dash as a
// bright / dark fleck ("sand") under the scene's point lights. Clean albedo (_BaseMap x _BaseColor) + the shared soft plush lighting of
// VR_PlushCommon.hlsl (wrap diffuse per light, softened main-light shadow, SH ambient, soft self fill, underside darkening, velvet sheen
// scaled by the received light). The normal map is OPTIONAL (keyword _NORMALMAP, off by default) and never feeds the DepthNormals pass,
// so a plush grain map can never put noise into screen-space AO. Passes: UniversalForward, ShadowCaster, DepthOnly, DepthNormals.
Shader "BWK/VRPlush"
{
    Properties
    {
        [MainTexture] _BaseMap ("Albedo (sRGB)", 2D) = "white" {}
        [MainColor] _BaseColor ("Base Color", Color) = (1, 1, 1, 1)
        [Normal] _BumpMap ("Normal Map (only with keyword _NORMALMAP)", 2D) = "bump" {}
        _BumpScale ("Normal Scale", Float) = 1
        _Wrap ("Wrap Diffuse", Range(0, 1)) = 0.5
        _Fill ("Soft Self Light (albedo x fill)", Range(0, 1)) = 0.1
        _AmbientGain ("Ambient Gain", Range(0, 2)) = 1
        _LightGain ("Direct Light Gain", Range(0, 2)) = 1
        _ShadowStrength ("Main Light Shadow Strength", Range(0, 1)) = 0.5
        _UnderDark ("Underside Darkening", Range(0, 1)) = 0.15
        _SheenColor ("Velvet Sheen Color", Color) = (1, 0.86, 0.95, 1)
        _SheenStrength ("Velvet Sheen Strength", Range(0, 2)) = 0.35
        _SheenPower ("Velvet Sheen Power", Range(1, 8)) = 3
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        HLSLINCLUDE
        #include "VR_PlushCommon.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor;
            half4 _SheenColor;
            half _BumpScale;
            half _Wrap;
            half _Fill;
            half _AmbientGain;
            half _LightGain;
            half _ShadowStrength;
            half _UnderDark;
            half _SheenStrength;
            half _SheenPower;
        CBUFFER_END
        VRPlushLight VRPlush_Params()
        {
            VRPlushLight p;
            p.wrap = _Wrap;
            p.fill = _Fill;
            p.ambientGain = _AmbientGain;
            p.lightGain = _LightGain;
            p.shadowStrength = _ShadowStrength;
            p.underDark = _UnderDark;
            p.sheenColor = _SheenColor.rgb;
            p.sheenStrength = _SheenStrength;
            p.sheenPower = _SheenPower;
            return p;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Cull Back
            ZWrite On
            ZTest LEqual
            Blend One Zero
            HLSLPROGRAM
            #pragma vertex PlushVert
            #pragma fragment PlushFrag
            #pragma shader_feature_local _NORMALMAP
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                half3 normalWS : TEXCOORD2;
            #if defined(_NORMALMAP)
                half4 tangentWS : TEXCOORD3;   // xyz tangent, w bitangent sign
            #endif
                half fogFactor : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings PlushVert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                VertexPositionInputs vpi = GetVertexPositionInputs(i.positionOS.xyz);
                VertexNormalInputs vni = GetVertexNormalInputs(i.normalOS, i.tangentOS);
                o.positionCS = vpi.positionCS;
                o.positionWS = vpi.positionWS;
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap);
                o.normalWS = half3(vni.normalWS);
            #if defined(_NORMALMAP)
                real tangentSign = real(i.tangentOS.w) * GetOddNegativeScale();
                o.tangentWS = half4(half3(vni.tangentWS), half(tangentSign));
            #endif
                o.fogFactor = half(ComputeFogFactor(vpi.positionCS.z));
                return o;
            }

            half4 PlushFrag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _BaseColor.rgb;
            #if defined(_NORMALMAP)
                half3 normalTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _BumpScale);
                half3 bitangentWS = i.tangentWS.w * cross(i.normalWS, i.tangentWS.xyz);
                half3 n = NormalizeNormalPerPixel(TransformTangentToWorld(normalTS, half3x3(i.tangentWS.xyz, bitangentWS, i.normalWS)));
            #else
                half3 n = NormalizeNormalPerPixel(i.normalWS);
            #endif
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 c = VRPlush_Shade(i.positionWS, n, v, albedo, VRPlush_Params());
                c = MixFog(c, i.fogFactor);
                return half4(c, 1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            Cull Back
            ZWrite On
            ZTest LEqual
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex PlushShadowVert
            #pragma fragment PlushShadowFrag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW

            // set by URP's ShadowUtils for the normal bias (not declared by the URP ShaderLibrary; same as ShadowCasterPass.hlsl)
            float3 _LightDirection;
            float3 _LightPosition;

            struct ShadowAttributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct ShadowVaryings
            {
                float4 positionCS : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            ShadowVaryings PlushShadowVert(ShadowAttributes i)
            {
                ShadowVaryings o = (ShadowVaryings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                float3 positionWS = TransformObjectToWorld(i.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(i.normalOS);
            #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                float3 lightDirectionWS = normalize(_LightPosition - positionWS);
            #else
                float3 lightDirectionWS = _LightDirection;
            #endif
                o.positionCS = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDirectionWS)));
                return o;
            }

            half4 PlushShadowFrag(ShadowVaryings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Back
            ZWrite On
            ColorMask R
            HLSLPROGRAM
            #pragma vertex PlushDepthVert
            #pragma fragment PlushDepthFrag
            #pragma multi_compile_instancing

            struct DepthAttributes
            {
                float4 positionOS : POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct DepthVaryings
            {
                float4 positionCS : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            DepthVaryings PlushDepthVert(DepthAttributes i)
            {
                DepthVaryings o = (DepthVaryings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                return o;
            }

            half PlushDepthFrag(DepthVaryings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                return i.positionCS.z;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma vertex PlushDepthNormalsVert
            #pragma fragment PlushDepthNormalsFrag
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"

            struct DepthNormalsAttributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct DepthNormalsVaryings
            {
                float4 positionCS : SV_POSITION;
                half3 normalWS : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            DepthNormalsVaryings PlushDepthNormalsVert(DepthNormalsAttributes i)
            {
                DepthNormalsVaryings o = (DepthNormalsVaryings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                o.normalWS = half3(TransformObjectToWorldNormal(i.normalOS));
                return o;
            }

            // smooth vertex normals only (never the optional plush normal map), so screen-space AO stays smooth on the body
            void PlushDepthNormalsFrag(DepthNormalsVaryings i
                , out half4 outNormalWS : SV_Target0
            #ifdef _WRITE_RENDERING_LAYERS
                , out uint outRenderingLayers : SV_Target1
            #endif
            )
            {
                UNITY_SETUP_INSTANCE_ID(i);
                outNormalWS = half4(NormalizeNormalPerPixel(i.normalWS), 0.0);
            #ifdef _WRITE_RENDERING_LAYERS
                outRenderingLayers = EncodeMeshRenderingLayer();
            #endif
            }
            ENDHLSL
        }
    }
    FallBack Off
}
