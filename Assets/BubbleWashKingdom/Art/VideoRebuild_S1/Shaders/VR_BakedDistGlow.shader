// Batch C1 (Unity helper of lead 98fff38f, 2026-12-02): copy of VR_Baked.shader + ONE camera-distance glow term, so the drum5 tunnel
// always ends in a concentrated white-violet core ahead of the CURRENT camera (replaces the far ramp baked in absolute track metres,
// which washed the walls out white-pink when the runner drove through s > 98). Scene-only (VR_S1 drum5 material copies).
// VR_S1 only (lead d131be32, 2026-12-02): static scenery with BAKED vertex lighting (light pools, colour spill, contact shadow baked per vertex,
// no realtime light cost on mobile). Vertex colour RGB = lit colour; _VCSRGB 1 = the colours were exported sRGB-encoded (Blender bakes), 0 =
// linear HDR (procedural meshes from vr2_assemble.cs). Adds a soft view-dependent gloss (two fixed studio lights, probe sheen, rim) + fog.
Shader "BWK/VRBakedDistGlow"
{
    Properties
    {
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Gain ("Gain", Range(0, 4)) = 1
        _VCSRGB ("Vertex colour is sRGB (Blender bake)", Range(0, 1)) = 1
        _Saturation ("Saturation", Range(0, 2)) = 1
        _SpecColor2 ("Gloss colour", Color) = (1, 0.95, 1, 1)
        _SpecStrength ("Gloss", Range(0, 3)) = 0.35
        _SpecPower ("Gloss sharpness", Range(2, 200)) = 40
        _KeyDir ("Gloss light 1 (view space)", Vector) = (-0.5, 0.7, 0.5, 0)
        _FillDir ("Gloss light 2 (view space)", Vector) = (0.6, 0.35, 0.7, 0)
        _Reflect ("Probe sheen", Range(0, 2)) = 0.1
        _RimColor ("Rim colour", Color) = (1, 0.8, 1, 1)
        _RimStrength ("Rim", Range(0, 2)) = 0.08
        _RimPower ("Rim power", Range(0.5, 8)) = 3
        _GlowColor ("Distance glow colour", Color) = (1, 0.78, 1, 1)
        _GlowMul ("Distance glow gain (x vertex colour)", Range(0, 30)) = 8
        _GlowAdd ("Distance glow add", Range(0, 10)) = 0
        _GlowD0 ("Glow start distance (m)", Float) = 45
        _GlowD1 ("Glow full distance (m)", Float) = 90
        _Pale ("Far pale lerp", Range(0, 1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint, _SpecColor2, _KeyDir, _FillDir, _RimColor, _GlowColor;
            half _Gain, _VCSRGB, _Saturation, _SpecStrength, _SpecPower, _Reflect, _RimStrength, _RimPower, _Cull, _GlowMul, _GlowAdd, _Pale;
            float _GlowD0, _GlowD1;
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
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; half3 normalWS : TEXCOORD1; half3 color : TEXCOORD2; half fog : TEXCOORD3; };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                float3 c = i.color.rgb;
                o.color = lerp(c, pow(max(c, 0.0), 2.2), _VCSRGB);
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half4 frag(Varyings i, half facing : VFACE) : SV_Target
            {
                half3 n = normalize(i.normalWS) * (facing > 0 ? 1.0h : -1.0h);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 col = i.color * _Tint.rgb * _Gain;
                half lum = dot(col, half3(0.2126, 0.7152, 0.0722));
                col = max(lerp(half3(lum, lum, lum), col, _Saturation), 0.0);
                half3 nv = mul((float3x3)UNITY_MATRIX_V, n);
                half3 h1 = normalize(normalize(_KeyDir.xyz) + half3(0, 0, 1));
                half3 h2 = normalize(normalize(_FillDir.xyz) + half3(0, 0, 1));
                half sp = pow(saturate(dot(nv, h1)), _SpecPower) + 0.5h * pow(saturate(dot(nv, h2)), _SpecPower * 0.6h);
                col += _SpecColor2.rgb * (sp * _SpecStrength * saturate(0.25h + 1.5h * lum));
                half fr = BWK_Fresnel(n, v, _RimPower);
                col += GlossyEnvironmentReflection(reflect(-v, n), 0.35, 1.0) * (_Reflect * (0.2h + fr));
                col += _RimColor.rgb * (fr * _RimStrength * saturate(0.3h + lum));
                float dcam = length(i.positionWS - _WorldSpaceCameraPos);
                half kd = (half)smoothstep(_GlowD0, _GlowD1, dcam); kd *= kd;
                col = lerp(col, _GlowColor.rgb, _Pale * kd);
                col = col * (1.0h + _GlowColor.rgb * (_GlowMul * kd)) + _GlowColor.rgb * (_GlowAdd * kd);
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
