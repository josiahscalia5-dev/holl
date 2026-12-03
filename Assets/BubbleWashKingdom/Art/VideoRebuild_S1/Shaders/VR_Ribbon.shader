// VR_S1 only (lead d131be32, 2026-12-02, owner order 13:14 priority 2 + 11:31 P2): glossy satin RIBBON for both slide rails of
// BWK_VideoRebuild_S1. UV0.x = 0..1 across the sweep profile (water edge -> outer lip), UV1.y = track distance (m). Eight colour stops sampled
// from the approved scenery frame run ACROSS the ribbon; long flow streaks (anisotropic noise along the track) bend that gradient and carry
// white and warm gold highlights, so the rail reads as one layered glossy ribbon instead of hard plastic stripes. Unlit base (five value-noise
// taps, mobile cheap) + small form shade + probe sheen + fog. Other scenes never use it.
Shader "BWK/VRRibbon"
{
    Properties
    {
        _C0 ("Stop 0 (water edge)", Color) = (0.47, 0.43, 0.96, 1)
        _C1 ("Stop 1", Color) = (0.72, 0.51, 0.98, 1)
        _C2 ("Stop 2", Color) = (0.99, 0.65, 0.99, 1)
        _C3 ("Stop 3", Color) = (0.99, 0.43, 0.92, 1)
        _C4 ("Stop 4", Color) = (0.99, 0.63, 0.97, 1)
        _C5 ("Stop 5", Color) = (0.99, 0.71, 0.75, 1)
        _C6 ("Stop 6", Color) = (0.98, 0.55, 0.75, 1)
        _C7 ("Stop 7 (outer lip)", Color) = (0.99, 0.86, 0.98, 1)
        _PosA ("Stop positions 0-3", Vector) = (0, 0.1, 0.2, 0.32)
        _PosB ("Stop positions 4-7", Vector) = (0.44, 0.56, 0.72, 1)
        _Gain ("Colour gain", Range(0, 3)) = 1
        _Sat ("Saturation", Range(0, 2)) = 1
        _Warp ("Streak bend of the gradient", Range(0, 0.4)) = 0.06
        _StreakU ("Streaks across", Float) = 22
        _StreakV ("Streaks per metre along", Float) = 0.35
        _StreakAmount ("Tone streaks", Range(0, 2)) = 0.35
        _HiAmount ("White highlight streaks", Range(0, 4)) = 1
        _HiColor ("Highlight colour", Color) = (1, 0.97, 1, 1)
        _HiSharp ("Highlight sharpness", Range(1, 40)) = 10
        _WarmAmount ("Warm gold reflection streaks", Range(0, 2)) = 0.4
        _WarmColor ("Warm colour", Color) = (1, 0.82, 0.5, 1)
        _WarmPos ("Warm streak position across", Range(0, 1)) = 0.56
        _WarmWidth ("Warm streak width", Range(0.01, 0.5)) = 0.1
        _FlowSpeed ("Flow speed (m/s)", Float) = 1.5
        _Shade ("Form shade", Range(0, 1)) = 0.25
        _Reflect ("Probe sheen", Range(0, 2)) = 0.15
        _RimColor ("Rim colour", Color) = (1, 0.9, 1, 1)
        _RimStrength ("Rim", Range(0, 2)) = 0.1
        _StripePos ("it126 crisp white stripe position across", Range(0, 1)) = 0.5
        _StripeWidth ("it126 crisp white stripe width", Range(0.002, 0.2)) = 0.025
        _StripeAmount ("it126 crisp white stripe amount", Range(0, 2)) = 0
        _StripeRep ("it127 stripe repeats across", Float) = 1
        _WarmS0 ("it177 warm streak starts at track distance (m)", Float) = -100000
        _WarmS1 ("it177 warm streak full from track distance (m)", Float) = -99999
        _HueMix ("it177 hot-pink / violet sheen streaks", Range(0, 2)) = 0
        _HueColor ("it177 sheen colour", Color) = (0.72, 0.45, 1.0, 1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _C0, _C1, _C2, _C3, _C4, _C5, _C6, _C7, _HiColor, _WarmColor, _RimColor;
            float4 _PosA, _PosB;
            half _StripePos, _StripeWidth, _StripeAmount, _StripeRep;
            half _Gain, _Sat, _Warp, _StreakAmount, _HiAmount, _HiSharp, _WarmAmount, _WarmPos, _WarmWidth, _Shade, _Reflect, _RimStrength;
            float _StreakU, _StreakV, _FlowSpeed;
            float _WarmS0, _WarmS1, _HueMix;
            half4 _HueColor;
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
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; float2 uv1 : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; half3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; float2 uv1 : TEXCOORD3; half fog : TEXCOORD4; };
            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv; o.uv1 = i.uv1; o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half3 Grad(float u)
            {
                half3 c = _C0.rgb;
                c = lerp(c, _C1.rgb, smoothstep(_PosA.x, _PosA.y, u));
                c = lerp(c, _C2.rgb, smoothstep(_PosA.y, _PosA.z, u));
                c = lerp(c, _C3.rgb, smoothstep(_PosA.z, _PosA.w, u));
                c = lerp(c, _C4.rgb, smoothstep(_PosA.w, _PosB.x, u));
                c = lerp(c, _C5.rgb, smoothstep(_PosB.x, _PosB.y, u));
                c = lerp(c, _C6.rgb, smoothstep(_PosB.y, _PosB.z, u));
                c = lerp(c, _C7.rgb, smoothstep(_PosB.z, _PosB.w, u));
                return c;
            }
            half4 frag(Varyings i, half facing : VFACE) : SV_Target
            {
                half3 n = normalize(i.normalWS) * (facing > 0 ? 1.0h : -1.0h);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                float u = i.uv.x, d = i.uv1.y - _Time.y * _FlowSpeed;
                // long streaks: high frequency across, very low along the flow; a slow wave bends them so they are never straight lines
                float wob = BWK_ValueNoise(float2(u * 2.0 + 3.1, d * 0.35)) - 0.5;
                float uu = u + wob * _Warp;
                float s1 = BWK_ValueNoise(float2(uu * _StreakU, d * _StreakV));
                float s2 = BWK_ValueNoise(float2(uu * _StreakU * 2.7 + 11.3, d * _StreakV * 1.7 + 5.2));
                float s3 = BWK_ValueNoise(float2(uu * _StreakU * 0.55 + 7.7, d * _StreakV * 0.6 + 1.9));
                float st = s1 * 0.6 + s2 * 0.4;
                half3 col = Grad(saturate(uu + (s3 - 0.5) * _Warp));
                col *= 1.0 + (st - 0.5) * _StreakAmount;
                // highlights: thin white streaks where two streak layers peak together, stretched along the flow
                float fade = saturate(1.0 - fwidth(uu * _StreakU) * 0.8);
                float hi = pow(saturate(s1 * s3 * 1.55), _HiSharp) + 0.6 * pow(saturate(s2 * s3 * 1.5), _HiSharp);
                col += _HiColor.rgb * (hi * _HiAmount * lerp(0.35, 1.0, fade));
                float sp = (frac((uu - _StripePos) * _StripeRep + 0.5) - 0.5) / max(_StripeWidth * _StripeRep, 1e-3);
                col = lerp(col, _HiColor.rgb * 1.15, saturate(exp(-sp * sp) * (0.55 + 0.45 * smoothstep(0.25, 0.7, s1)) * _StripeAmount));
                // it177 (Batch B, owner 18:09: no continuous yellow strip): violet / pink sheen streaks along the flow, and the warm gold
                // reflection only near the door (track distance window _WarmS0 -> _WarmS1; defaults = everywhere, older passes unchanged)
                col = lerp(col, _HueColor.rgb, saturate(pow(saturate(s2 * s3 * 1.6), 3.0) * _HueMix));
                float w = (uu - _WarmPos) / _WarmWidth;
                float wS = smoothstep(_WarmS0, _WarmS1, i.uv1.y);
                col = lerp(col, _WarmColor.rgb * (1.0 + 0.35 * st), saturate(exp(-w * w) * (0.35 + 0.9 * s3) * _WarmAmount * wS));
                // form: faces turned away from the sky get a deeper, more saturated tone
                half up = saturate(n.y * 0.5 + 0.5);
                half form = lerp(1.0h - _Shade, 1.0h, up * up);
                col *= lerp(half3(form, form * form, form), half3(1, 1, 1), 0.35);
                half lumR = dot(col, half3(0.2126, 0.7152, 0.0722));
                col = max(lerp(half3(lumR, lumR, lumR), col, _Sat), 0.0) * _Gain;
                half3 r = reflect(-v, n);
                half fr = BWK_Fresnel(n, v, 4.0);
                col += GlossyEnvironmentReflection(r, 0.25, 1.0) * (_Reflect * (0.25 + fr));
                col += _RimColor.rgb * (BWK_Fresnel(n, v, 3.0) * _RimStrength);
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
