// unity:scenery-1to7 it252 (owner 12-03 12:00 fix 2 roller): scene-only alpha-tested double-sided FIBRE CARD shader for the opening
// roller. Texture = many thin tapered fibres (alpha coverage, greyscale value), vertex colour = band colour (sRGB from the mesh),
// uv1.y = along the fibre (0 root, 1 tip): darker roots, lighter tips, soft wrap light from a view-space key, cylinder-radial normals.
Shader "BWK/VRFibreCard"
{
    Properties
    {
        _MainTex ("Fibre RGBA", 2D) = "white" {}
        _Cutoff ("Alpha clip", Range(0, 1)) = 0.45
        _Gain ("Gain", Range(0, 4)) = 1
        _VCSRGB ("Vertex colour is sRGB", Range(0, 1)) = 1
        _RootDark ("Root darkening", Range(0, 1)) = 0.45
        _TipLight ("Tip lightening", Range(0, 1)) = 0.2
        _KeyDir ("Key direction (view space)", Vector) = (-0.5, 0.7, 0.5, 0)
        _Wrap ("Wrap", Range(0, 1)) = 0.6
        _Ambient ("Ambient", Range(0, 2)) = 0.6
        _Sat ("Saturation", Range(0, 2)) = 1
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" "RenderPipeline"="UniversalPipeline" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST;
            half4 _KeyDir;
            half _Cutoff, _Gain, _VCSRGB, _RootDark, _TipLight, _Wrap, _Ambient, _Sat;
        CBUFFER_END
        struct Attr { float4 pos : POSITION; float3 n : NORMAL; float4 c : COLOR; float2 uv : TEXCOORD0; float2 uv1 : TEXCOORD1; };
        struct Vary { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; float3 nv : TEXCOORD1; float2 uv1 : TEXCOORD2; float fog : TEXCOORD3; };
        Vary vert(Attr i)
        {
            Vary o;
            float3 w = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(w);
            o.uv = TRANSFORM_TEX(i.uv, _MainTex);
            o.uv1 = i.uv1;
            half3 c = i.c.rgb;
            c = lerp(c, pow(max(c, 0), 2.2), _VCSRGB);
            o.c = half4(c, 1);
            o.nv = mul((float3x3)UNITY_MATRIX_V, TransformObjectToWorldNormal(i.n));
            o.fog = ComputeFogFactor(o.pos.z);
            return o;
        }
        ENDHLSL
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            ZWrite On
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            half4 frag(Vary i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                clip(t.a - _Cutoff);
                float3 n = normalize(i.nv);
                half d = saturate((dot(n, normalize(_KeyDir.xyz)) + _Wrap) / (1.0 + _Wrap));
                half along = saturate(i.uv1.y);
                half shade = lerp(1.0 - _RootDark, 1.0, smoothstep(0.0, 0.75, along));
                half3 base = i.c.rgb;
                half lum = dot(base, half3(0.299, 0.587, 0.114));
                base = max(0, lerp(lum.xxx, base, _Sat));
                half3 col = base * t.rgb * (_Ambient + d) * shade * _Gain;
                col += base * _TipLight * smoothstep(0.55, 1.0, along);
                col = MixFog(col, i.fog);
                return half4(col, 1);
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
            #pragma vertex vert
            #pragma fragment fragD
            half4 fragD(Vary i) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                return 0;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
