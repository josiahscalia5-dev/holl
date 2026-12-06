// 2.5D hybrid TEST (owner brief 2026-12-05 ~15:48): HIS approved standalone mascot art drawn as a world-space quad in the 3D scene.
// UNLIT on purpose: the artwork already carries its own (baked) shading, so no scene light is added on top (no double lighting).
// Pass 1 (SRPDefaultUnlit, drawn first): depth only where the art is solid (alpha >= _DepthClip), so transparent scenery BEHIND the
// mascot (water surface, bubbles, foam drawn later) is hidden behind his body, while anything IN FRONT (splash, foam) still covers it.
// character specialist 2026-12-06: the ORDER is now colour FIRST (SRPDefaultUnlit), depth AFTER (UniversalForward) - the depth-before-colour
// order made the rig's rear layers fail the depth test under the soft edge of the layers in front (cracks at the pom, cuff, arm, tail).
// Pass 2 (UniversalForward): premultiplied-alpha colour with the soft fur fringe; ZWrite off. Fog like the rest of the scene.
// Optional soft water line (_WaterClip): fades the art below a world plane (point _WaterPoint, normal _WaterNormal) over _WaterFeather m.
// The same shader draws the soft contact shadow (_Exposure 0 -> black, alpha from its radial texture).
Shader "BWK/SpriteMascot"
{
    Properties
    {
        _MainTex ("Sprite (straight alpha, sRGB)", 2D) = "white" {}
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Exposure ("Exposure (linear gain)", Float) = 1
        _Saturation ("Saturation", Float) = 1
        _Fade ("Fade", Range(0, 1)) = 1
        _DepthClip ("Depth prepass alpha threshold", Range(0, 1)) = 0.35
        _WaterClip ("Soft water line (0 = off)", Float) = 0
        _WaterPoint ("Water plane point (world)", Vector) = (0, 0, 0, 0)
        _WaterNormal ("Water plane normal (world)", Vector) = (0, 1, 0, 0)
        _WaterFeather ("Water line feather (m)", Float) = 0.04
        [HideInInspector] _ZWritePrepass ("Depth prepass on", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-1" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST;
            half4 _Tint;
            half _Exposure, _Saturation, _Fade, _DepthClip, _WaterClip, _WaterFeather, _ZWritePrepass;
            float4 _WaterPoint, _WaterNormal;
        CBUFFER_END
        struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
        struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float3 positionWS : TEXCOORD1; half fog : TEXCOORD2; };
        Varyings Vert(Attributes v)
        {
            Varyings o;
            VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
            o.positionCS = p.positionCS; o.positionWS = p.positionWS;
            o.uv = TRANSFORM_TEX(v.uv, _MainTex);
            o.fog = ComputeFogFactor(p.positionCS.z);
            return o;
        }
        half WaterMask(float3 ws)
        {
            if (_WaterClip < 0.5) return 1;
            float h = dot(ws - _WaterPoint.xyz, normalize(_WaterNormal.xyz));
            return saturate(h / max(_WaterFeather, 1e-4) + 0.5);
        }
        ENDHLSL

        Pass
        {
            Name "SpriteColor"
            Tags { "LightMode"="SRPDefaultUnlit" }
            ZWrite Off
            ZTest LEqual
            Cull Off
            Blend One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment FragColor
            #pragma multi_compile_fog
            half4 FragColor(Varyings i) : SV_Target
            {
                half4 c = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                half3 rgb = c.rgb * _Tint.rgb * _Exposure;
                half lum = dot(rgb, half3(0.2126h, 0.7152h, 0.0722h));
                rgb = lerp(lum.xxx, rgb, _Saturation);
                rgb = MixFog(rgb, i.fog);
                half a = saturate(c.a * _Tint.a * _Fade * WaterMask(i.positionWS));
                return half4(rgb * a, a);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthPrepass"
            Tags { "LightMode"="UniversalForward" }
            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment FragDepth
            half4 FragDepth(Varyings i) : SV_Target
            {
                half a = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a * _Fade * WaterMask(i.positionWS);
                clip(a - max(_DepthClip, 0.001));
                clip(_ZWritePrepass - 0.5);
                return 0;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
