// wave-3 look+FX specialist (lead 1717fb01, 12-06): NEW soap-bubble shader for the opening bubbles only (BWK/VRBubbleFilm stays untouched).
// His approved bubbles: CLEAR centres (the background shows through unchanged), a saturated thin-film ring of pink / violet / cyan / gold swirls
// that gets stronger toward the edge, a thin bright rim line and crisp white studio-window glints. The old shader added a milky white haze and a
// wide white rim over the whole face (= the pale milky look). Here: no haze; the film covers the background (premultiplied alpha) with SATURATED
// colour in proportion to its Fresnel reflectance, so it stays colourful over the white foam; glints are additive white.
Shader "BWK/VRBubbleFilm2"
{
    Properties
    {
        _Tint ("Rim line colour", Color) = (1.0, 0.92, 1.0, 1)
        _Alpha ("Centre opacity", Range(0,1)) = 0.02
        _FilmStrength ("Film colour brightness", Range(0,3)) = 1.25
        _FilmCover ("Film coverage of the background", Range(0,1.5)) = 0.75
        _FilmFloor ("Film reflectance at the centre", Range(0,1)) = 0.06
        _FilmPower ("Film ring falloff (higher = thinner ring)", Range(0.5,6)) = 1.6
        _Swirl ("Swirl domain warp", Range(0,3)) = 1.4
        _SwirlScale ("Swirl scale", Float) = 2.2
        _RimWidth ("Rim line sharpness", Float) = 9
        _RimStrength ("Rim line brightness", Range(0,3)) = 0.9
        _WindowStrength ("Glint brightness", Range(0,4)) = 2.2
        _Reflectivity ("Probe reflection", Range(0,2)) = 0.35
        _Saturate ("Film saturation boost", Range(0,2)) = 1.25
        _Gold ("Gold share in the palette", Range(0,1)) = 0.5
        _PalShift ("Palette phase shift (0 = pink first)", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint;
            half _Alpha, _FilmStrength, _FilmCover, _FilmFloor, _FilmPower, _Swirl, _SwirlScale, _RimWidth, _RimStrength;
            half _WindowStrength, _Reflectivity, _Saturate, _Gold, _PalShift;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; half3 normalWS : TEXCOORD1; half fog : TEXCOORD2; float3 positionOS : TEXCOORD3; UNITY_VERTEX_INPUT_INSTANCE_ID };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.fog = ComputeFogFactor(p.positionCS.z);
                o.positionOS = i.positionOS.xyz;
                return o;
            }

            half3 FilmPalette(half ph)
            {
                // his film colours: pink -> violet -> cyan -> gold -> magenta -> pink
                half3 pPink = half3(1.0, 0.36, 0.78), pViol = half3(0.58, 0.36, 1.0), pCyan = half3(0.2, 0.82, 1.0);
                half3 pGold = lerp(half3(0.75, 0.55, 1.0), half3(1.0, 0.78, 0.3), _Gold), pMag = half3(0.95, 0.25, 0.85);
                ph = frac(ph) * 5.0;
                return ph < 1.0 ? lerp(pPink, pViol, ph) : ph < 2.0 ? lerp(pViol, pCyan, ph - 1.0) : ph < 3.0 ? lerp(pCyan, pGold, ph - 2.0)
                     : ph < 4.0 ? lerp(pGold, pMag, ph - 3.0) : lerp(pMag, pPink, ph - 4.0);
            }

            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half ndv = saturate(dot(n, v));
                half edge = 1.0h - ndv;
                // swirling film thickness: domain-warped value noise drifting slowly
                float3 fp = i.positionOS * _SwirlScale + float3(0.0, _Time.y * 0.1, _Time.y * 0.04);
                float3 wq = float3(BWK_ValueNoise3(fp * 0.7 + 1.3), BWK_ValueNoise3(fp * 0.7 + 5.1), BWK_ValueNoise3(fp * 0.7 + 9.7));
                float thick = BWK_ValueNoise3(fp + wq * _Swirl) * 0.85 + BWK_ValueNoise3(fp * 2.3 + wq * _Swirl + 3.3) * 0.3;
                half3 pal = FilmPalette(thick * 1.3 + edge * 0.9 + _PalShift);
                half grey = dot(pal, half3(0.3h, 0.5h, 0.2h));
                pal = max(0.0h, lerp(grey.xxx, pal, _Saturate));
                // film reflectance: low in the centre, strong toward the edge (Fresnel-like), patchy where the film drains
                half filmR = lerp(_FilmFloor, 1.0h, pow(edge, _FilmPower));
                half patchy = 0.45h + 0.55h * smoothstep(0.2h, 0.75h, BWK_ValueNoise3(fp * 1.3 + 7.3));
                half cover = saturate(filmR * patchy * _FilmCover);
                // thin bright rim line
                half rim = pow(edge, _RimWidth);
                // crisp studio-window glints fixed relative to the camera
                half3 nv = mul((float3x3)UNITY_MATRIX_V, n);
                half win = smoothstep(0.15, 0.07, length((nv.xy - half2(-0.3, 0.45)) * half2(1.0, 1.4)));
                win += smoothstep(0.06, 0.02, length(nv.xy - half2(-0.5, 0.22))) * 0.9;
                win += smoothstep(0.11, 0.05, length((nv.xy - half2(0.48, -0.45)) * half2(1.6, 1.0))) * 0.5;
                win *= step(0.0h, nv.z);
                Light l = GetMainLight();
                half3 h = normalize(l.direction + v);
                half spec = pow(saturate(dot(n, h)), 220.0) * 2.0;
                half3 refl = GlossyEnvironmentReflection(reflect(-v, n), i.positionWS, 0.05h, 1.0h, GetNormalizedScreenSpaceUV(i.positionCS));
                // premultiplied: film colour covers the background by 'cover'; rim, reflection and glints add light
                half3 c = pal * _FilmStrength * cover
                        + _Tint.rgb * rim * _RimStrength
                        + refl * _Reflectivity * edge * edge
                        + (win * _WindowStrength + spec).xxx;
                half a = saturate(_Alpha + cover + rim * _RimStrength * 0.6h + win * _WindowStrength * 0.5h);
                c = MixFog(c, i.fog);
                return half4(c, a);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
