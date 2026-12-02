// VR_S1 only (agent blender:splash-v3, lead 41b066b3, 2026-12-02): natural CLEAR water-splash shading for the SplashV3 meshes
// (SM_FX_SplashV3_SheetL / SheetR / Ring / TailJet) of BWK_VideoRebuild_S1. The shared BWK/Soft / BWK/Glass stay untouched.
// Target = the owner's approved opening frame: see-through white-blue curved water sheets with bright white edges / finger tips,
// soft specular highlights, a foamy white waterline. Mobile-safe: one transparent pass, no GrabPass / opaque texture, no textures.
//   alpha  = lerp(_BodyAlpha, _EdgeAlpha, white) * vertexColour.a      (vertex A = soft base fade into the water + side fades)
//   white  = vertexColour.r * _VertexWhite + fresnel * _FresnelStrength + flow streaks   (vertex R = rim / finger tip / foam)
//   colour = lerp(_WaterColor, _FoamColor, white) lit by a view-space studio key + scene-light tint, + soft spec + self glow
// UV0: x = across the sheet, y = along the flow (base 0 -> tip 1); the flow streaks scroll along UV.y.
Shader "BWK/VRSplashSheetV3"
{
    Properties
    {
        _WaterColor ("Clear water tint", Color) = (0.62, 0.86, 1.0, 1)
        _FoamColor ("White edge / foam colour (HDR allowed)", Color) = (1.08, 1.1, 1.14, 1)
        _ShadeColor ("Shaded side tint", Color) = (0.55, 0.66, 0.95, 1)
        _BodyAlpha ("See-through body alpha", Range(0, 1)) = 0.2
        _EdgeAlpha ("White edge alpha", Range(0, 1)) = 0.95
        _FresnelPower ("Fresnel power", Range(0.5, 8)) = 2.4
        _FresnelStrength ("Fresnel -> white", Range(0, 3)) = 1.0
        _VertexWhite ("Vertex colour R -> white", Range(0, 2)) = 1.0
        _KeyDir ("Key direction (view space)", Vector) = (-0.5, 0.62, 0.6, 0)
        _KeyWeight ("Key form weight", Range(0, 1)) = 0.35
        _SpecStrength ("Soft specular strength", Range(0, 3)) = 0.9
        _SpecPow ("Specular tightness", Float) = 40
        _StreakScale ("Flow streaks across (per UV)", Float) = 18
        _StreakStretch ("Flow streak length (per UV)", Float) = 2.5
        _StreakSpeed ("Flow streak speed", Float) = 1.2
        _StreakStrength ("Flow streak strength", Range(0, 1)) = 0.35
        _SceneLight ("Scene light tint amount", Range(0, 1)) = 0.25
        _Glow ("Self glow on white parts", Range(0, 2)) = 0.25
        _Wobble ("Tip wobble (m)", Range(0, 0.05)) = 0.006
        _WobbleFreq ("Tip wobble speed", Float) = 7
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "IgnoreProjector"="True" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _WaterColor, _FoamColor, _ShadeColor, _KeyDir;
            half _BodyAlpha, _EdgeAlpha, _FresnelPower, _FresnelStrength, _VertexWhite, _KeyWeight, _SpecStrength;
            half _StreakStrength, _SceneLight, _Glow;
            float _SpecPow, _StreakScale, _StreakStretch, _StreakSpeed, _Wobble, _WobbleFreq;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                half4 color : TEXCOORD3;
                half fog : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                // gentle living wobble that grows toward the finger tips (uv.y), along the normal
                float3 pos = i.positionOS.xyz;
                float w = sin(_Time.y * _WobbleFreq + pos.y * 23.0 + i.uv.x * 11.0) * _Wobble * saturate(i.uv.y);
                pos += i.normalOS * w;
                VertexPositionInputs p = GetVertexPositionInputs(pos);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv;
                o.color = i.color;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half4 frag(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = normalize(i.normalWS) * IS_FRONT_VFACE(face, 1.0h, -1.0h);   // two-sided thin sheet
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half ndv = saturate(abs(dot(n, v)));
                half fres = pow(1.0h - ndv, _FresnelPower);
                // slow flow streaks along the sheet (UV.y = flow direction)
                float2 sq = float2(i.uv.x * _StreakScale, i.uv.y * _StreakStretch - _Time.y * _StreakSpeed);
                half streak = smoothstep(0.55h, 0.9h, (half)BWK_ValueNoise(sq)) * _StreakStrength;
                half white = saturate(i.color.r * _VertexWhite + fres * _FresnelStrength + streak);
                // form: view-space studio key (as VR_FoamPuff) so the sheet reads in the violet scene, + scene-light tint
                half3 nv = normalize(mul((float3x3)UNITY_MATRIX_V, n));
                half3 kd = normalize(_KeyDir.xyz);
                half key = saturate(dot(nv, kd) * 0.5h + 0.5h);
                half3 col = lerp(_WaterColor.rgb, _FoamColor.rgb, white);
                col *= lerp(1.0h, lerp(_ShadeColor.rgb, half3(1, 1, 1), key), _KeyWeight);
                half3 lightW = BWK_WrapLight(i.positionWS, n, 0.6h);
                half lum = saturate(dot(lightW, half3(0.3h, 0.5h, 0.2h)));
                col *= lerp(1.0h, 0.75h + 0.4h * lum, _SceneLight);
                // soft specular toward the key (view space) - glints on the curved water
                half3 hv = normalize(kd + half3(0, 0, 1));
                half spec = pow(saturate(dot(nv, hv)), _SpecPow) * _SpecStrength;
                col += spec;
                col += _FoamColor.rgb * _Glow * white;
                half a = lerp(_BodyAlpha, _EdgeAlpha, white) + spec * 0.5h;
                a = saturate(a) * i.color.a;
                col = MixFog(col, i.fog);
                return half4(col, a);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
