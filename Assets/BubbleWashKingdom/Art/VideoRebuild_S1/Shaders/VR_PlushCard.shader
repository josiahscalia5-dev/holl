// BWK/VRPlushCard (it471, dev:mg1p-shaders, 2026-12-05). SCENE-ONLY soft hair-card material for the MG1P mascot: the 12,000 O3_BodyFur
// fringe cards (soft fuzzy halo on the body outline) and O3_Pom (core + radial tufts, _UseVC 1).
// Why: MG1's BWK/VRFibreCard alpha-CLIPPED the cards. A body card is only 5-7.5 px wide at the opening camera (atlas mip ~5.7), so after
// the clip only the root third survived = short dark stubs and no fuzzy edge. Here the colour pass is SOFT ALPHA-BLENDED (no clip):
//  pass 1 (LightMode SRPDefaultUnlit, drawn first by URP): depth pre-pass, ZWrite On, ColorMask 0, clip(alpha - _DepthCut) -> the dense
//         part of the fur occludes its own far side and whatever is behind it;
//  pass 2 (LightMode UniversalForward): ZWrite Off, ZTest LEqual, Blend SrcAlpha OneMinusSrcAlpha, lit EXACTLY like BWK/VRPlush (shared
//         VR_PlushCommon.hlsl). The vertex normal is the body / pom surface normal at the card root (FBX custom normals), so a card
//         lying on the body gets the body's light and both card faces light the same (Cull Off, no back-face flip).
//  DepthOnly pass with the same clip; no ShadowCaster (cards cast no shadows).
// Colour: _UseVC 0 -> lerp(_BaseColor, _TipColor, smoothstep(0.2, 1, uv1.y)); _UseVC 1 -> vertex colour (sRGB -> linear if _VCSRGB)
//         x _VCGain, lifted toward a white-violet (sRGB 0.86, 0.76, 1.0) by _VCTipLift x uv1.y; then x atlas rgb.
// Alpha:  saturate(atlas.a x _Opacity) x lerp(1, 1 - uv1.y, _TipFade) x lerp(1, smoothstep(0.15, 0.75, 1 - |N.V|), _InteriorFade)
//         (the interior fade thins cards whose root normal faces the camera, so the body shows through inside and the fur reads at the
//         silhouette). uv0 = atlas, uv1.y = 0 root .. 1 tip, vertex colour = sRGB root colour.
// Note: _UnderDark is not in the it471 card interface list but is declared with the body's default (0.15), so body and cards light
// identically unless a material changes it.
Shader "BWK/VRPlushCard"
{
    Properties
    {
        [MainTexture] _MainTex ("Card Atlas (RGBA, alpha = coverage)", 2D) = "white" {}
        [MainColor] _BaseColor ("Root Color", Color) = (0.843, 0.384, 0.608, 1)
        _TipColor ("Tip Color", Color) = (0.969, 0.533, 0.725, 1)
        _UseVC ("Colour From Vertex Colour (1)", Range(0, 1)) = 0
        _VCSRGB ("Vertex Colour Is sRGB", Range(0, 1)) = 1
        _VCGain ("Vertex Colour Gain", Range(0, 4)) = 1
        _VCTipLift ("Vertex Colour Tip Lift (white-violet)", Range(0, 1)) = 0
        _Opacity ("Opacity", Range(0, 3)) = 1
        _DepthCut ("Depth Pre-pass Alpha Cut", Range(0, 1)) = 0.6
        _TipFade ("Tip Fade", Range(0, 1)) = 0.3
        _InteriorFade ("Interior Fade (cards facing the camera)", Range(0, 1)) = 0.35
        _Wrap ("Wrap Diffuse", Range(0, 1)) = 0.5
        _Fill ("Soft Self Light (albedo x fill)", Range(0, 1)) = 0.1
        _AmbientGain ("Ambient Gain", Range(0, 2)) = 1
        _LightGain ("Direct Light Gain", Range(0, 2)) = 1
        _ShadowStrength ("Main Light Shadow Strength", Range(0, 1)) = 0
        _UnderDark ("Underside Darkening", Range(0, 1)) = 0.15
        _SheenColor ("Velvet Sheen Color", Color) = (1, 0.86, 0.95, 1)
        _SheenStrength ("Velvet Sheen Strength", Range(0, 2)) = 0.35
        _SheenPower ("Velvet Sheen Power", Range(1, 8)) = 3
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        HLSLINCLUDE
        #include "VR_PlushCommon.hlsl"
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST;
            half4 _BaseColor;
            half4 _TipColor;
            half4 _SheenColor;
            half _UseVC;
            half _VCSRGB;
            half _VCGain;
            half _VCTipLift;
            half _Opacity;
            half _DepthCut;
            half _TipFade;
            half _InteriorFade;
            half _Wrap;
            half _Fill;
            half _AmbientGain;
            half _LightGain;
            half _ShadowStrength;
            half _UnderDark;
            half _SheenStrength;
            half _SheenPower;
        CBUFFER_END

        // white-violet target of _VCTipLift = sRGB (0.86, 0.76, 1.0) in linear
        #define VRCARD_TIP_LIFT half3(0.7106, 0.5382, 1.0)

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

        struct CardAttributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
            float2 uv0 : TEXCOORD0;
            float2 uv1 : TEXCOORD1;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        struct CardVaryings
        {
            float4 positionCS : SV_POSITION;
            float2 uv0 : TEXCOORD0;
            float3 positionWS : TEXCOORD1;
            half3 normalWS : TEXCOORD2;
            half4 color : TEXCOORD3;
            half along : TEXCOORD4;      // uv1.y: 0 root .. 1 tip
            half fogFactor : TEXCOORD5;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };

        CardVaryings CardVert(CardAttributes i)
        {
            CardVaryings o = (CardVaryings)0;
            UNITY_SETUP_INSTANCE_ID(i);
            UNITY_TRANSFER_INSTANCE_ID(i, o);
            VertexPositionInputs vpi = GetVertexPositionInputs(i.positionOS.xyz);
            o.positionCS = vpi.positionCS;
            o.positionWS = vpi.positionWS;
            o.uv0 = TRANSFORM_TEX(i.uv0, _MainTex);
            o.normalWS = half3(TransformObjectToWorldNormal(i.normalOS));
            o.color = i.color;
            o.along = half(saturate(i.uv1.y));
            o.fogFactor = half(ComputeFogFactor(vpi.positionCS.z));
            return o;
        }

        // coverage of one card fragment (shared by the depth pre-pass, the colour pass and DepthOnly)
        half CardAlpha(half atlasAlpha, half along, half3 n, half3 v)
        {
            half a = saturate(atlasAlpha * _Opacity) * lerp(half(1.0), half(1.0) - along, _TipFade);
            half facing = half(1.0) - abs(dot(n, v));
            a *= lerp(half(1.0), smoothstep(half(0.15), half(0.75), facing), _InteriorFade);
            return a;
        }

        // card colour before the atlas rgb (linear)
        half3 CardAlbedo(half3 vertexColor, half along)
        {
            half3 fixedColor = lerp(_BaseColor.rgb, _TipColor.rgb, smoothstep(half(0.2), half(1.0), along));
            half3 vc = max(vertexColor, half3(0.0, 0.0, 0.0));
            vc = lerp(vc, VRPlush_SRGBToLinear(vc), _VCSRGB) * _VCGain;
            vc = lerp(vc, VRCARD_TIP_LIFT, saturate(_VCTipLift * along));
            return lerp(fixedColor, vc, _UseVC);
        }
        ENDHLSL

        Pass
        {
            Name "CardDepthPrepass"
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off
            ZWrite On
            ZTest LEqual
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex CardVert
            #pragma fragment CardPrepassFrag
            #pragma multi_compile_instancing

            half4 CardPrepassFrag(CardVaryings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = NormalizeNormalPerPixel(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half a = CardAlpha(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv0).a, i.along, n, v);
                clip(a - _DepthCut);
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex CardVert
            #pragma fragment CardFrag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            half4 CardFrag(CardVaryings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 atlas = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv0);
                half3 n = NormalizeNormalPerPixel(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half a = CardAlpha(atlas.a, i.along, n, v);
                half3 albedo = CardAlbedo(i.color.rgb, i.along) * atlas.rgb;
                half3 c = VRPlush_Shade(i.positionWS, n, v, albedo, VRPlush_Params());
                c = MixFog(c, i.fogFactor);
                return half4(c, a);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Off
            ZWrite On
            ColorMask R
            HLSLPROGRAM
            #pragma vertex CardVert
            #pragma fragment CardDepthOnlyFrag
            #pragma multi_compile_instancing

            half CardDepthOnlyFrag(CardVaryings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = NormalizeNormalPerPixel(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half a = CardAlpha(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv0).a, i.along, n, v);
                clip(a - _DepthCut);
                return i.positionCS.z;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
