// Lead c96bcb4a 2026-11-29 (owner 08:20 S2 water experiment, protected test scene ONLY): the pale slide bed under the translucent
// BWK/WaterS2T surface (mesh W01_WaterBed = the channel surface offset 2-14 cm down). Unlit-ish: a pale aqua floor, a little
// brighter along the centre lane, faint slow variation, a touch of main-light shading; the water above tints / absorbs it.
Shader "BWK/WaterBedS2"
{
    Properties
    {
        _BedColor ("Bed Color", Color) = (0.78, 0.95, 1.0, 1)
        _EdgeColor ("Bed Color at the walls", Color) = (0.86, 0.93, 1.0, 1)
        _CentreBoost ("Centre lane boost", Range(0, 1)) = 0.15
        _Variation ("Slow variation", Range(0, 1)) = 0.12
        _Width ("Channel Width (m)", Float) = 3.6
        _VTile ("Meters per V", Float) = 4
        _LightAmount ("Main light shading", Range(0, 1)) = 0.2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BedColor, _EdgeColor;
                half _CentreBoost, _Variation, _LightAmount;
                float _Width, _VTile;
            CBUFFER_END
            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct V { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; half3 n : TEXCOORD1; half fog : TEXCOORD2; };
            V vert(A i)
            {
                V o;
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.uv = i.uv;
                o.n = TransformObjectToWorldNormal(i.normalOS);
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                float across = abs(i.uv.x - 0.5) * 2.0;
                half centre = 1.0 - smoothstep(0.05, 0.8, across);
                float2 m = float2(i.uv.x * _Width, i.uv.y * _VTile);
                half var = BWK_ValueNoise(float2(m.x * 0.9, m.y * 0.15)) * 0.6 + BWK_ValueNoise(float2(m.x * 2.7 + 4.0, m.y * 0.4)) * 0.4;
                half3 c = lerp(_EdgeColor.rgb, _BedColor.rgb, centre) * (1.0 + _CentreBoost * centre) * (1.0 + (var - 0.5) * _Variation);
                half ndl = saturate(dot(normalize(i.n), GetMainLight().direction));
                c *= lerp(1.0, 0.8 + 0.4 * ndl, _LightAmount);
                return half4(MixFog(c, i.fog), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On
            ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A { float4 positionOS : POSITION; };
            struct V { float4 positionCS : SV_POSITION; };
            V vert(A i) { V o; o.positionCS = TransformObjectToHClip(i.positionOS.xyz); return o; }
            half frag(V i) : SV_Target { return 0; }
            ENDHLSL
        }
    }
    FallBack Off
}
