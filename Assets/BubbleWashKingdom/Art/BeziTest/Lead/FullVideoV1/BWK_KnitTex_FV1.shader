// KNIT HAT asset artist (1130, r2 07:58) - textured knit for the v5 beanie (M_HatCuff / M_HatStripe / M_HatKnit submeshes)
// and the tufted pom-pom SK_PomPom_v6 (same shader, untiled maps, _LayoutBlend 0).
// Drop-in next to the game's shaders: it uses the game's own lighting include (BWKCommon.hlsl: BWK_WrapLight = main light
// with soft shadows + SH ambient + additional lights, exactly what BWK/Fur uses, so hat and fur react to light the same way)
// and the shared shadow caster (BWKShadow.hlsl). Forward renderer (Mobile_Renderer / PC_Renderer m_RenderingMode 0).
// Maps (Captures/assets_1130/knit/final/, tile maps share ONE tiling = _BaseMap_ST; the layout map uses the RAW hat UV0):
//   _BaseMap    T_Knit_<Crown|Cuff>_BaseColor_final.png   (sRGB, repeat)
//   _BumpMap    T_Knit_<Crown|Cuff>_Normal_final.png      (Normal map, OpenGL +Y, repeat)
//   _MaskMap    T_Knit_<Crown|Cuff>_Mask_final.png        (sRGB OFF: R = AO, G = height, B = fuzz, repeat)
//   _LayoutMap  T_KnitHat_Layout_BaseColor_final.png      (sRGB, U repeat / V clamp; colour bands of the owner's screen_2 hat)
// r2 changes: _LayoutMap / _LayoutBlend / _TileMeanLum (band colours x the tile's own yarn shading, so ONE tile set gives the
// purple cuff, the lavender-pink bands and the darker crown), DepthNormals pass (SSAO / depth-normal prepass), DepthOnly +
// ShadowCaster unchanged. SRP Batcher compatible (every material property lives in UnityPerMaterial), 4 texture samples,
// half precision, no loops beyond URP's additional-light loop.
Shader "BWK/FullVideoV1/KnitTex"
{
    Properties
    {
        [MainTexture] _BaseMap ("Base Color (sRGB)", 2D) = "white" {}
        [MainColor] _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        [Normal][NoScaleOffset] _BumpMap ("Normal Map (OpenGL)", 2D) = "bump" {}
        _BumpScale ("Normal Strength", Range(0, 2)) = 1
        [NoScaleOffset] _MaskMap ("Mask (R AO, G Height, B Fuzz) - linear", 2D) = "white" {}
        [NoScaleOffset] _LayoutMap ("Colour Band Layout (raw hat UV0, sRGB)", 2D) = "white" {}
        _LayoutBlend ("Use Layout Colours (0 = tile colour)", Range(0, 1)) = 0
        _TileMeanLum ("Tile Mean Luminance (linear, from NOTES)", Float) = 0.12
        _AOStrength ("AO Strength", Range(0, 1)) = 0.85
        _Wrap ("Wrap Light (soft wool terminator)", Range(0, 1)) = 0.5
        _ShadowTint ("Shadow Tint (dark side of the yarn)", Color) = (0.86, 0.78, 1, 1)
        _Sheen ("Yarn Sheen (grazing, on yarn tops)", Range(0, 1)) = 0.25
        _FuzzColor ("Fuzz Halo Tint", Color) = (1, 0.92, 1, 1)
        _FuzzStrength ("Fuzz Halo", Range(0, 2)) = 0.6
        _RimColor ("Rim Tint", Color) = (1, 0.9, 1, 1)
        _RimPower ("Rim Power", Float) = 2.4
        _RimStrength ("Rim Strength", Range(0, 2)) = 0.45
        _Glow ("Self Glow", Range(0, 1)) = 0.05
        [ToggleUI] _VertexTint ("Multiply Vertex Colour", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor, _ShadowTint, _FuzzColor, _RimColor;
            half _BumpScale, _AOStrength, _Wrap, _Sheen, _FuzzStrength, _RimPower, _RimStrength, _Glow, _VertexTint, _Cull;
            half _LayoutBlend, _TileMeanLum;
        CBUFFER_END
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
        TEXTURE2D(_MaskMap); SAMPLER(sampler_MaskMap);
        TEXTURE2D(_LayoutMap); SAMPLER(sampler_LayoutMap);

        // tangent-space normal -> world (back faces flipped when _Cull = Off)
        half3 KnitNormalWS(float2 uv, half3 normalWS, half4 tangentWS, half faceSign)
        {
            half3 nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
            half3 ng = normalize(normalWS) * faceSign;
            half3 t = normalize(tangentWS.xyz);
            half3 b = cross(ng, t) * tangentWS.w;
            return normalize(t * nTS.x + b * nTS.y + ng * nTS.z);
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull]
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
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half4 tangentWS : TEXCOORD2;
                float4 uv : TEXCOORD3;          // xy = tiled knit UV, zw = raw hat UV0 (layout)
                half4 color : TEXCOORD4;
                half fog : TEXCOORD5;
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
                o.uv = float4(i.uv * _BaseMap_ST.xy + _BaseMap_ST.zw, i.uv);
                o.color = i.color;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            half4 frag(Varyings i, FRONT_FACE_TYPE facing : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 tileAlb = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv.xy).rgb;
                // layout: the band colour carries the hue, the tile its yarn shading (luminance relative to the tile mean)
                half3 lay = SAMPLE_TEXTURE2D(_LayoutMap, sampler_LayoutMap, i.uv.zw).rgb;
                half shadeK = clamp(dot(tileAlb, half3(0.2126h, 0.7152h, 0.0722h)) / max(_TileMeanLum, 0.001h), 0.0h, 2.0h);
                half3 albedo = lerp(tileAlb, lay * shadeK, _LayoutBlend) * _BaseColor.rgb;
                albedo *= lerp(half3(1, 1, 1), i.color.rgb, _VertexTint);
                half4 m = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, i.uv.xy);
                half ao = lerp(1.0h, m.r, _AOStrength);
                half height = m.g;
                half fuzz = m.b;
                half faceSign = IS_FRONT_VFACE(facing, 1.0h, -1.0h);
                half3 ng = normalize(i.normalWS) * faceSign;
                half3 n = KnitNormalWS(i.uv.xy, i.normalWS, i.tangentWS, faceSign);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);

                // soft wool diffuse: wrap light (main light + soft shadow + SH + additional lights), AO darkens the
                // grooves between the ribs and under the V-stitch legs; the dark side drifts toward a lavender shadow tint
                half3 light = BWK_WrapLight(i.positionWS, n, _Wrap);
                half lum = saturate(dot(light, half3(0.3h, 0.5h, 0.2h)));
                half3 shade = lerp(_ShadowTint.rgb, half3(1, 1, 1), smoothstep(0.1h, 0.85h, lum));
                half3 col = albedo * shade * light * ao;

                // yarn sheen: grazing highlight on the raised yarn (height) - matte wool, no hard specular
                half ndv = saturate(dot(n, v));
                half grazing = 1.0h - ndv;
                col += albedo * light * (grazing * grazing * grazing) * _Sheen * (0.35h + 0.65h * height);

                // fuzz halo: loose fibres catch light where the surface turns away from the camera (soft fluffy outline)
                half gv = 1.0h - saturate(dot(ng, v));
                half halo = gv * gv * (0.45h + 0.55h * fuzz);
                half amax = max(max(albedo.r, albedo.g), albedo.b);
                col += lerp(albedo, _FuzzColor.rgb * amax, 0.45h) * halo * _FuzzStrength * max(lum, 0.35h);

                // rim + self glow, as on BWK/Character
                col += albedo * _RimColor.rgb * BWK_Fresnel(n, v, _RimPower) * _RimStrength;
                col += albedo * _Glow;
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
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Assets/BubbleWashKingdom/Art/Shaders/BWKShadow.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma multi_compile_instancing
            struct DepthAttributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct DepthVaryings { float4 positionCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            DepthVaryings DepthVert(DepthAttributes i)
            {
                DepthVaryings o = (DepthVaryings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                return o;
            }
            half DepthFrag(DepthVaryings i) : SV_Target { return i.positionCS.z; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex DNVert
            #pragma fragment DNFrag
            #pragma multi_compile_instancing
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            struct DNAttributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct DNVaryings
            {
                float4 positionCS : SV_POSITION;
                half3 normalWS : TEXCOORD0;
                half4 tangentWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            DNVaryings DNVert(DNAttributes i)
            {
                DNVaryings o = (DNVaryings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                VertexNormalInputs n = GetVertexNormalInputs(i.normalOS, i.tangentOS);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                o.normalWS = n.normalWS;
                o.tangentWS = half4(n.tangentWS, i.tangentOS.w * GetOddNegativeScale());
                o.uv = i.uv * _BaseMap_ST.xy + _BaseMap_ST.zw;
                return o;
            }
            half4 DNFrag(DNVaryings i, FRONT_FACE_TYPE facing : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 normalWS = KnitNormalWS(i.uv, i.normalWS, i.tangentWS, IS_FRONT_VFACE(facing, 1.0h, -1.0h));
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 octNormalWS = PackNormalOctQuadEncode(normalize(normalWS));
                    half3 packedNormalWS = PackFloat2To888(saturate(octNormalWS * 0.5 + 0.5));
                    return half4(packedNormalWS, 0.0);
                #else
                    return half4(NormalizeNormalPerPixel(normalWS), 0.0);
                #endif
            }
            ENDHLSL
        }
    }
    FallBack Off
}
