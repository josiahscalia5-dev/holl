// Lead c96bcb4a 2026-11-29 (owner 08:20 S2 water + splash experiment, protected test scene ONLY - the main game keeps BWK/Water):
// GENUINELY TRANSLUCENT slide water, built from the water-fluid-shaders skill (Tier 3: depth + opaque texture refraction, depth
// absorption, Fresnel, specular, caustics) on top of the BWK/Water parameter set (so a copied material keeps every value).
//  - The water surface is drawn after the opaque pass (queue Transparent-10, ZWrite on, no blending: the shader composites itself)
//    over a separate pale slide-bed mesh (W01_WaterBed, 2-14 cm below the surface, deeper in the middle). It samples the camera
//    opaque + depth textures: the bed, the submerged chevrons, the mascot's seat and the crown roots are seen THROUGH the water,
//    refracted by the flowing ripples and tinted by per-channel absorption along the real optical path (thin = pale turquoise,
//    deep = saturated azure).
//  - Flow streak field: long thin bands stretched along the flow (x ~4 / m, y ~0.12 / m) modulate the water thickness and tilt
//    the normal sideways -> the long light / dark azure streaks and elongated highlights of the approved 3.00 s water.
//  - Surface: URP PBR specular + reflection probe (albedo 0, Fresnel inside the BRDF), a short screen-space reflection (fixed
//    reflect distance, depth-checked) for the pink rails / splash / mascot, gloss streaks, sparkles, bank foam.
// Needs the URP asset Depth + Opaque Texture (on in PC_RPAsset; OFF in Mobile_RPAsset -> ~1 ms on phones if adopted).
Shader "BWK/WaterS2T"
{
    Properties
    {
        _DeepColor ("Deep Color", Color) = (0.12, 0.45, 0.85, 1)
        _ShallowColor ("Shallow Color", Color) = (0.25, 0.85, 0.92, 1)
        _StreakColor ("Streak Color", Color) = (0.92, 0.98, 1.0, 1)
        _EdgeTint ("Rail Tint", Color) = (1.0, 0.45, 0.85, 1)
        _CausticColor ("Caustic Color", Color) = (0.6, 1.0, 1.0, 1)
        _ChevronColor ("Chevron Light Color", Color) = (0.3, 0.95, 1.0, 1)
        _VTile ("Meters per V", Float) = 4
        _Width ("Channel Width (m)", Float) = 4.4
        _FlowSpeed ("Flow Speed (m/s)", Float) = 7
        _StreakDensity ("Streak Density", Float) = 1.6
        _StreakAmount ("Streak Amount", Range(0,1)) = 0.6
        _EdgeFoam ("Edge Foam", Range(0,1)) = 0.8
        _EdgeTintAmount ("Rail Tint Amount", Range(0,1)) = 0.45
        _Smoothness ("Smoothness", Range(0,1)) = 0.93
        _Glow ("Self Glow", Range(0,2)) = 0.35
        _RippleStrength ("Ripple Normal Strength", Range(0,2)) = 0.6
        _WaveHeight ("Wave Height (m)", Float) = 0.025
        _SparkleAmount ("Sparkle Glints", Range(0,3)) = 1
        _RainbowAmount ("Rainbow Sheen near the banks", Range(0,1)) = 0.35
        _CausticAmount ("Subsurface Caustics", Range(0,2)) = 0.6
        _Depth ("Parallax Depth (m)", Range(0,0.6)) = 0.2
        _NearBrighten ("Brighten Toward Camera", Range(0,1)) = 0.5
        _ReflectBoost ("Extra Probe Reflection", Range(0,3)) = 0.8
        _CenterGlow ("Centre Lane Glow", Range(0,1)) = 0.3
        _ChevronStart ("Chevron Start (m)", Float) = 6
        _ChevronSpacing ("Chevron Spacing (m, 0 = off)", Float) = 0
        _ChevronScale ("Chevron Scale", Float) = 1.5
        _ChevronWidth ("Chevron Width Factor", Float) = 1
        _ChevronGlow ("Chevron Light Pool", Range(0,3)) = 1
        _TurquoiseColor ("Turquoise Patch Color", Color) = (0.2, 0.75, 0.87, 1)
        _PatchAmount ("Turquoise Patches", Range(0,1)) = 0
        _DetailStrength ("Detail Ripple Normals", Range(0,2)) = 0
        _ReflectTint ("Probe Reflection Tint", Color) = (1, 1, 1, 1)
        _ChevronHalfLen ("Chevron Half Length (m)", Float) = 0
        _ChevronHalfWidth ("Chevron Half Width (m)", Float) = 0.44
        _ChevronThick ("Chevron Arm Thickness (m)", Float) = 0.3
        _ChevronOffset ("Chevron Runway Offset (m, +u)", Float) = 0
        _ChevronEndX ("Chevron Arm End (m beside the axis, 0 = legacy)", Float) = 0
        _WeaveAmp ("Chevron Runway Weave (m)", Float) = 0
        _WeaveLen ("Chevron Runway Weave Length (m)", Float) = 22
        _WeaveZero ("Chevron Runway Weave Zero (m)", Float) = 0
        _GlossLines ("Elongated Crest Highlights", Range(0,3)) = 0
        _FoamStreaks ("Soft Foam Streaks", Range(0,2)) = 0
        _FoamStreakDensity ("Foam Streaks per Metre", Float) = 0.9
        _FoamStreakColor ("Foam Streak Color", Color) = (0.9, 0.96, 1.0, 1)

        [Header(W01 translucent water)]
        _AbsorbRGB ("Absorption per metre (r g b)", Vector) = (9.0, 2.6, 0.75, 0)
        _AbsorbScale ("Absorption Scale", Range(0, 4)) = 1
        _ScatterColor ("In-scatter (deep water) Color", Color) = (0.10, 0.42, 0.86, 1)
        _ScatterBright ("In-scatter Brightness", Range(0, 3)) = 1
        _RefractStrength ("Refraction (screen uv)", Range(0, 0.15)) = 0.035
        _MinPath ("Minimum optical path (m)", Range(0, 0.3)) = 0.02
        _StreakBands ("Flow streak thickness bands", Range(0, 1.5)) = 0.55
        _StreakNormal ("Flow streak normal tilt", Range(0, 3)) = 1.0
        _StreakAcross ("Flow streaks per metre across", Float) = 4.2
        _StreakAlong ("Flow streak length (1/m along)", Float) = 0.12
        _SSRAmount ("Screen reflection", Range(0, 1.5)) = 0.5
        _SSRDist ("Screen reflection distance (m)", Range(0.05, 3)) = 0.7
        _SpecBoost ("Light specular boost", Range(0, 4)) = 1
        _FresnelPow ("Surface Fresnel power", Range(1, 8)) = 4
        _FresnelMin ("Surface reflectance at normal view", Range(0, 0.5)) = 0.04
        _BedLight ("Bed light boost", Range(0, 3)) = 1
        _ChevronSharp ("Chevron refraction calm (0..1)", Range(0, 1)) = 0.6
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-10" }
        HLSLINCLUDE
        #include "Assets/BubbleWashKingdom/Art/Shaders/BWKCommon.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _DeepColor, _ShallowColor, _StreakColor, _EdgeTint, _CausticColor, _ChevronColor;
            float _VTile, _Width, _FlowSpeed, _StreakDensity;
            half _StreakAmount, _EdgeFoam, _EdgeTintAmount, _Smoothness, _Glow, _RippleStrength, _SparkleAmount, _RainbowAmount;
            float _WaveHeight;
            half _CausticAmount, _Depth, _NearBrighten, _ReflectBoost, _CenterGlow;
            float _ChevronStart, _ChevronSpacing, _ChevronScale, _ChevronWidth;
            half _ChevronGlow;
            half4 _TurquoiseColor, _ReflectTint;
            half _PatchAmount, _DetailStrength;
            float _ChevronHalfLen, _ChevronHalfWidth, _ChevronThick, _ChevronOffset, _ChevronEndX;
            float _WeaveAmp, _WeaveLen, _WeaveZero;
            half _GlossLines, _FoamStreaks;
            float _FoamStreakDensity;
            half4 _FoamStreakColor;
            float4 _AbsorbRGB;
            half _AbsorbScale;
            half4 _ScatterColor;
            half _ScatterBright, _RefractStrength, _MinPath, _StreakBands, _StreakNormal;
            float _StreakAcross, _StreakAlong;
            half _SSRAmount, _SSRDist, _SpecBoost, _FresnelPow, _FresnelMin, _BedLight, _ChevronSharp;
        CBUFFER_END

        float WaterHeight(float2 m, float t)
        {
            float2 p = float2(m.x * 1.7, (m.y - t * _FlowSpeed) * 0.55);
            float h = BWK_ValueNoise(p) * 0.55 + BWK_ValueNoise(p * float2(2.3, 2.9) + 7.1) * 0.3;
            h += BWK_ValueNoise(float2(m.x * 6.0, (m.y - t * _FlowSpeed * 1.2) * 2.2) + 3.7) * 0.15;
            return h;
        }

        // long flowing streak bands (anisotropic: thin across, long along the flow), meandering slowly
        float StreakField(float2 m, float t)
        {
            float fy = m.y - t * _FlowSpeed;
            float warp = (BWK_ValueNoise(float2(m.x * 0.7 + 3.3, fy * 0.06)) - 0.5) * 0.9;
            float a = BWK_ValueNoise(float2((m.x + warp) * _StreakAcross, fy * _StreakAlong));
            float b = BWK_ValueNoise(float2((m.x - warp * 0.6) * _StreakAcross * 2.3 + 5.1, fy * _StreakAlong * 1.9 + 2.7));
            return a * 0.65 + b * 0.35;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            ZWrite On
            Blend Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 tangentOS : TANGENT; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half4 tangentWS : TEXCOORD2;
                float2 meters : TEXCOORD3;
                float2 uv : TEXCOORD4;
                half fog : TEXCOORD5;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                float2 m = float2(i.uv.x * _Width, i.uv.y * _VTile);
                float edge = smoothstep(0.0, 0.12, i.uv.x) * smoothstep(1.0, 0.88, i.uv.x);
                float3 pos = i.positionOS.xyz + i.normalOS * (WaterHeight(m, _Time.y) - 0.5) * _WaveHeight * edge;
                VertexPositionInputs p = GetVertexPositionInputs(pos);
                VertexNormalInputs n = GetVertexNormalInputs(i.normalOS, i.tangentOS);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = n.normalWS;
                o.tangentWS = half4(n.tangentWS, i.tangentOS.w * GetOddNegativeScale());
                o.meters = m;
                o.uv = i.uv;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            float Ridge(float n) { return 1.0 - abs(n * 2.0 - 1.0); }

            float VoronoiEdge(float2 p, float t)
            {
                float2 ip = floor(p);
                float2 fp = frac(p);
                float d1 = 8.0, d2 = 8.0;
                [unroll] for (int y = -1; y <= 1; y++)
                {
                    [unroll] for (int x = -1; x <= 1; x++)
                    {
                        float2 g = float2(x, y);
                        float2 h = float2(BWK_Hash21(ip + g), BWK_Hash21(ip + g + 17.31));
                        float2 o = 0.5 + 0.42 * sin(t + 6.2831 * h);
                        float d = length(g + o - fp);
                        if (d < d1) { d2 = d1; d1 = d; }
                        else if (d < d2) { d2 = d; }
                    }
                }
                return d2 - d1;
            }

            float EyeDepthOf(float3 positionWS) { return -TransformWorldToView(positionWS).z; }

            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float t = _Time.y;
                float2 m = i.meters;
                half3 viewDir = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 bitangent = cross(i.normalWS, i.tangentWS.xyz) * i.tangentWS.w;
                float flowY = m.y - t * _FlowSpeed;
                float across = abs(i.uv.x - 0.5) * 2.0;           // 0 centre, 1 at the water line
                half centre = 1.0 - smoothstep(0.05, 0.85, across);

                // ---- surface normal: swell + detail ripples (as BWK/Water) + the long flow streak field
                float e = 0.04;
                float h0 = WaterHeight(m, t);
                float hx = WaterHeight(m + float2(e, 0), t);
                float hy = WaterHeight(m + float2(0, e), t);
                float2 grad = float2(hx - h0, hy - h0) / e * _RippleStrength * 0.1;
                if (_DetailStrength > 0.001)
                {
                    float2 q1 = float2(m.x * 3.7 + m.y * 0.45, (m.y - t * _FlowSpeed * 1.08) * 1.45);
                    float2 q2 = float2(m.x * 5.9 - m.y * 0.35 + 9.3, (m.y - t * _FlowSpeed * 0.86) * 2.3 + 4.1);
                    float d0 = BWK_ValueNoise(q1) + 0.6 * BWK_ValueNoise(q2);
                    float dx = BWK_ValueNoise(q1 + float2(0.08, 0)) + 0.6 * BWK_ValueNoise(q2 + float2(0.08, 0));
                    float dy = BWK_ValueNoise(q1 + float2(0, 0.08)) + 0.6 * BWK_ValueNoise(q2 + float2(0, 0.08));
                    grad += float2(dx - d0, dy - d0) * _DetailStrength;
                }
                float es = 0.03;
                float s0 = StreakField(m, t);
                float sxv = StreakField(m + float2(es, 0), t);
                grad.x += (sxv - s0) / es * 0.02 * _StreakNormal;
                half3 n = normalize(i.normalWS - (i.tangentWS.xyz * grad.x + bitangent * grad.y));

                // ---- chevron light pools (glowing decor arrows under the water; same geometry rules as BWK/Water round 4)
                half chevLight = 0;
                if (_ChevronSpacing > 0.01 && _ChevronHalfLen > 0.01)
                {
                    float k0 = round((m.y - _ChevronStart) / _ChevronSpacing);
                    float alen = sqrt(_ChevronHalfWidth * _ChevronHalfWidth + 4.0 * _ChevronHalfLen * _ChevronHalfLen);
                    float2 ad = float2(_ChevronHalfWidth, -2.0 * _ChevronHalfLen) / alen;
                    float tEnd = _ChevronEndX > 0.01 ? _ChevronEndX / ad.x : alen;
                    float wk = 6.2831853 / max(_WeaveLen, 0.1);
                    half best = 0;
                    [unroll] for (int j = -1; j <= 1; j++)
                    {
                        float dj = _ChevronStart + (k0 + j) * _ChevronSpacing;
                        float th = (dj - _WeaveZero) * wk;
                        float off = _ChevronOffset + _WeaveAmp * sin(th);
                        float sl = _WeaveAmp * wk * cos(th);
                        float yc = rsqrt(1.0 + sl * sl), ys = sl * yc;
                        float qx = m.x - _Width * 0.5 - off, qy = m.y - dj;
                        float lx = abs(qx * yc - qy * ys);
                        float ly = qx * ys + qy * yc;
                        float2 pp = float2(lx, ly - _ChevronHalfLen);
                        float tt = clamp(dot(pp, ad), 0.0, tEnd);
                        float2 dd = pp - ad * tt;
                        float dist = max(length(dd) - _ChevronThick * 0.5, 0.0);
                        half behind = dot(dd, float2(-ad.y, ad.x)) < 0.0 ? 1.1 : 0.8;
                        half halo = exp(-dist * dist / (0.008 * behind));
                        half wide = exp(-dist * dist / 0.06) * 0.12;
                        best = max(best, halo * 0.8 + wide);
                    }
                    chevLight = best * _ChevronGlow;
                }

                // ---- refraction: screen offset from the view-space tilt of the perturbed normal; calmer over the chevrons
                //      (the approved arrows read crisp); never sample a foreground object (mascot above the water line)
                float2 uv = GetNormalizedScreenSpaceUV(i.positionCS);
                float surfEye = EyeDepthOf(i.positionWS);
                float2 tilt = TransformWorldToViewDir(n).xy - TransformWorldToViewDir(i.normalWS).xy;
                half calm = 1.0 - saturate(chevLight * 2.0) * _ChevronSharp;
                float2 uvR = uv + tilt * _RefractStrength * calm * saturate(2.5 / max(surfEye, 0.5));
                float sceneEyeR = LinearEyeDepth(SampleSceneDepth(uvR), _ZBufferParams);
                if (sceneEyeR < surfEye - 0.02) uvR = uv;                 // refracted ray hit something in front of the water
                float sceneEye = LinearEyeDepth(SampleSceneDepth(uvR), _ZBufferParams);
                half3 behind = SampleSceneColor(uvR);

                // ---- optical path through the water (eye-depth difference ~ the real path along the view ray), banded by the
                //      flowing streak field -> long light / dark azure streaks; absorption per channel (red first) + in-scatter
                float path = max(sceneEye - surfEye, 0.0);
                path = min(path, 1.5);
                path = max(path, _MinPath) * (1.0 + (s0 - 0.5) * 2.0 * _StreakBands);
                float3 T = exp(-_AbsorbRGB.xyz * _AbsorbScale * path);
                half3 scatter = _ScatterColor.rgb * _ScatterBright;
                // slow turquoise patches in the in-scatter (approved water: blue -> turquoise variation)
                float2 md = m - grad * 0.35;
                half patch = smoothstep(0.42, 0.85, BWK_ValueNoise(float2(md.x * 0.85 + 3.1, (md.y - t * _FlowSpeed * 0.8) * 0.16)) * 0.7
                                                     + BWK_ValueNoise(float2(md.x * 2.1, flowY * 0.5 + 1.7)) * 0.3);
                scatter = lerp(scatter, _TurquoiseColor.rgb * _ScatterBright, patch * _PatchAmount * (0.35 + 0.65 * centre));
                half3 under = behind * _BedLight * T + scatter * (1.0 - T);

                // caustic light web on the bed, seen through the water (fades with the absorption)
                float flowD = md.y - t * _FlowSpeed * 0.55;
                float web = VoronoiEdge(float2(md.x * 1.55, flowD * 0.62), t * 1.3);
                half caustic = smoothstep(0.16, 0.015, web);
                under += _CausticColor.rgb * caustic * _CausticAmount * (half3)T * (0.3 + 0.7 * centre);
                // light scattered from the glowing arrows into the water around them
                under += _ChevronColor.rgb * chevLight;
                under += _ShallowColor.rgb * centre * _CenterGlow * 0.35 + scatter * _Glow * 0.25;

                // ---- banks: pink / rainbow pickup of the rails, white foam lines along the walls
                half3 rainbow = BWK_Rainbow(across * 0.9 + BWK_ValueNoise(float2(m.x * 2.0, flowY * 0.2)) * 0.6 - flowY * 0.015);
                under = lerp(under, _EdgeTint.rgb, smoothstep(0.55, 1.0, across) * _EdgeTintAmount);
                under = lerp(under, rainbow, smoothstep(0.5, 0.97, across) * _RainbowAmount);
                float wob = BWK_ValueNoise(float2(m.x * 7.0, flowY * 0.35 + 3.0));
                half foam = smoothstep(0.84, 0.97, across + (wob - 0.5) * 0.12) * _EdgeFoam;

                // ---- elongated wet highlights riding the streak bands + soft foam streaks + sparkle glints
                half gloss = 0;
                if (_GlossLines > 0.001)
                {
                    float gwp = (BWK_ValueNoise(float2(m.x * 1.1 + 6.3, flowY * 0.3)) - 0.5) * 0.6;
                    float gl1 = Ridge(BWK_ValueNoise(float2((m.x + gwp) * 3.4, flowY * 0.42 + 1.9)));
                    float gl2 = Ridge(BWK_ValueNoise(float2((m.x - gwp) * 6.1 + 3.0, flowY * 0.8 + 5.2)));
                    half gfr = saturate(BWK_Fresnel(n, viewDir, 2.0) * 1.4 + 0.2);
                    gloss = (half)(smoothstep(0.86, 0.985, gl1) * 0.8 + smoothstep(0.9, 0.99, gl2) * 0.45) * gfr * _GlossLines * (1.0 - foam);
                }
                half foamStreak = 0;
                if (_FoamStreaks > 0.001)
                {
                    float swarp = (BWK_ValueNoise(float2(m.x * 0.45 + 2.1, flowY * 0.1)) - 0.5) * 1.2
                                + (BWK_ValueNoise(float2(m.x * 1.3 + 6.3, flowY * 0.3)) - 0.5) * 0.35;
                    [unroll] for (int fs = 0; fs < 2; fs++)
                    {
                        float dens = _FoamStreakDensity * (fs == 0 ? 1.0 : 2.1);
                        float fxs = (m.x + swarp * (fs == 0 ? 1.0 : 0.75)) * dens + fs * 0.53;
                        float cellS = floor(fxs);
                        float q1 = BWK_Hash21(float2(cellS, 21.7 + fs * 3.0));
                        float q2 = BWK_Hash21(float2(cellS, 13.3 + fs * 7.0));
                        float breathe = 0.45 + 1.1 * BWK_ValueNoise(float2(cellS * 2.1 + 5.0 + fs, flowY * 0.7 + q1 * 10.0));
                        float wid = lerp(0.025, 0.06, q2) * breathe * (fs == 0 ? 1.0 : 0.7);
                        float ds = frac(fxs) - (0.25 + 0.5 * q1);
                        float w2 = max(wid, max(fwidth(fxs), 1e-4) * 0.75);
                        float prof = exp(-ds * ds / (w2 * w2)) * (wid / w2);
                        float seg = smoothstep(0.35, 0.72, BWK_ValueNoise(float2(cellS * 1.71 + fs * 9.0, flowY * (0.08 + 0.07 * q1))));
                        float bub = BWK_ValueNoise(float2(fxs * 7.0, flowY * 2.2 + q2 * 7.0)) * 0.6 + BWK_ValueNoise(float2(fxs * 15.0, flowY * 4.5)) * 0.4;
                        foamStreak = max(foamStreak, (half)(prof * seg * saturate(0.35 + bub) * (0.55 + 0.45 * q2) * (fs == 0 ? 1.0 : 0.6)));
                    }
                    foamStreak = saturate(foamStreak * _FoamStreaks * (1.0 - foam));
                }
                float2 sp = float2(m.x * 8.0, flowY * 2.6);
                float2 spc = floor(sp);
                float2 spl = frac(sp) - 0.5 - (float2(BWK_Hash21(spc + 3.3), BWK_Hash21(spc + 7.7)) - 0.5) * 0.6;
                half spark = step(0.94, BWK_Hash21(spc)) * smoothstep(0.13, 0.0, length(spl * float2(1.0, 0.6)));

                // ---- surface reflection: Fresnel of the rippled surface; URP specular + probe reflection with a black albedo
                half fres = saturate(_FresnelMin + (1.0 - _FresnelMin) * pow(1.0 - saturate(dot(n, viewDir)), _FresnelPow));
                half4 spec = BWK_PBR_Lit(i.positionWS, i.positionCS, n, viewDir, half3(0, 0, 0), 0.0, _Smoothness, 1.0, half3(0, 0, 0), 1.0, i.fog);
                half3 refl = GlossyEnvironmentReflection(reflect(-viewDir, n), i.positionWS, 0.06h, 1.0h, uv);
                half3 surf = spec.rgb * _SpecBoost + refl * _ReflectTint.rgb * fres * _ReflectBoost;
                // short screen-space reflection: the pink rails, the crowns and the mascot mirrored in the wet surface
                if (_SSRAmount > 0.001)
                {
                    float3 rp = i.positionWS + reflect(-viewDir, n) * _SSRDist;
                    float4 rc = TransformWorldToHClip(rp);
                    float2 ruv = rc.xy / rc.w * 0.5 + 0.5;
                    #if UNITY_UV_STARTS_AT_TOP
                    ruv.y = 1.0 - ruv.y;
                    #endif
                    half inside = saturate(min(min(ruv.x, 1.0 - ruv.x), min(ruv.y, 1.0 - ruv.y)) * 12.0);
                    float rEye = LinearEyeDepth(SampleSceneDepth(ruv), _ZBufferParams);
                    half hit = rEye < EyeDepthOf(rp) + 0.6 ? 1.0 : 0.0;      // something really stands there (not the far tunnel)
                    surf += SampleSceneColor(ruv) * fres * inside * hit * _SSRAmount;
                }

                half3 col = under * (1.0 - fres) + surf;
                col += half3(0.86, 0.98, 1.0) * gloss + _StreakColor.rgb * spark * 2.6 * _SparkleAmount * (1.0 - foam);
                // foam is opaque on top (lit by the main light softly)
                half3 foamLit = _StreakColor.rgb * (0.75 + 0.25 * saturate(dot(n, GetMainLight().direction)));
                col = lerp(col, foamLit, saturate(foam));
                col = lerp(col, _FoamStreakColor.rgb * 0.95, foamStreak);
                col = MixFog(col, i.fog);
                return half4(col, 1.0);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
