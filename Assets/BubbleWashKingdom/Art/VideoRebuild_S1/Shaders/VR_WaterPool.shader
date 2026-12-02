// Flowing slide water (reference f_003.00s: bright turquoise-cyan, glossy, translucent and dimensional).
// Layers, bottom to top:
//  - turquoise body: deep blue toward the walls, lighter turquoise centre lane, brighter where the camera looks down into it
//  - subsurface (parallax, _Depth below the surface): a slow caustic light web and soft streaks seen THROUGH the water
//  - cyan light pools around the decor chevrons (same period as SceneBuilder.BuildDecorChevrons, set by MaterialLibrary)
//  - pink / rainbow pickup from the candy banks, white foam lines along the walls
//  - fast thin white speed streaks on the surface, sparkle glints
//  - flowing ripple normals -> glossy URP PBR lighting + boosted probe reflections (tunnel, gold rings, bulbs)
// UV0.x runs across the channel (0..1), UV0.y = track distance / _VTile (written by SplineMeshDeformer).
// it84 (VR_S1 video rebuild, scene-only copy of BWK/Water - BWK_Water.shader itself is untouched): the subsurface caustic web
// (one Voronoi-edge field = thin uniform 'cracked glass' lines) is replaced by POOL CAUSTICS measured on the owner's scenery-only
// approved frame: two domain-warped Voronoi layers (F2-F1 over F2+F1, so the light lines widen at the junctions), line width and
// brightness varying along the network, soft halos, soft light patches where the two layers meet, white cores that skip the red
// absorption, a bank-fade switch, and sparse twinkling glints that prefer the light ribbons. Every BWK/Water property is kept.
Shader "BWK/VRWaterPool"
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
        _CausticAmount ("Subsurface Caustics", Range(0,6)) = 0.6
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
        // round 4 decor chevron geometry (SceneBuilder.WaterFX ChevronHalfLen / HalfWidth / Thick / Lateral); HalfLen 0 = legacy pools
        _ChevronHalfLen ("Chevron Half Length (m)", Float) = 0
        _ChevronHalfWidth ("Chevron Half Width (m)", Float) = 0.44
        _ChevronThick ("Chevron Arm Thickness (m)", Float) = 0.3
        _ChevronOffset ("Chevron Runway Offset (m, +u)", Float) = 0
        _ChevronEndX ("Chevron Arm End (m beside the axis, 0 = legacy)", Float) = 0
        _WeaveAmp ("Chevron Runway Weave (m)", Float) = 0
        _WeaveLen ("Chevron Runway Weave Length (m)", Float) = 22
        _WeaveZero ("Chevron Runway Weave Zero (m)", Float) = 0
        // S2 pass 2: water absorption hue lock (the lit water keeps its luminance, blue-violet hues turn toward _HueTarget)
        _HueLock ("Turquoise Hue Lock", Range(0,1)) = 0
        _HueTarget ("Turquoise Hue (deg)", Range(170,220)) = 198
        // S2 pass 10f (owner 15:55 "natural flowing water"; judge #2 "flat cyan sheet without flow"): long white downhill flow
        // lines, elongated wet crest highlights, deep-blue troughs / bright turquoise crests, light through the thin crests and
        // a grazing-angle (Fresnel) reflection of the real surroundings. All 0 = the pass-9 water.
        _FlowLines ("p10f Downhill Flow Lines", Range(0,2)) = 0
        _FlowLineDensity ("p10f Flow Lines per Metre", Float) = 2.4
        _GlossLines ("p10f Elongated Crest Highlights", Range(0,3)) = 0
        _DepthContrast ("p10f Deep Troughs / Bright Crests", Range(0,1)) = 0
        _Translucency ("p10f Light Through Thin Crests", Range(0,1)) = 0
        _FresnelBoost ("p10f Grazing Reflection Boost", Range(0,3)) = 0
        _CrestColor ("p10f Crest Color", Color) = (0.3, 0.82, 0.95, 1)
        _Absorb ("p10f Red Absorption in the Lane (deep saturated blue)", Range(0,1)) = 0
        // S2 pass 10h (owner 17:35 section 9A "no thin white scratches / harsh repetitive white lines"; ORIGINAL crop
        // water_splashes_03s: soft broken whitish-blue foam streaks carried down the slide, deep azure water): soft gaussian foam
        // streaks whose width breathes along the flow + a two-sided turquoise hue lock (too-cyan lit water pulled up to the
        // target hue, never the chevron light). All 0 = the pass-10f water.
        _FoamStreaks ("p10h Soft Foam Streaks", Range(0,2)) = 0
        _FoamStreakDensity ("p10h Foam Streaks per Metre", Float) = 0.9
        _FoamStreakColor ("p10h Foam Streak Color", Color) = (0.9, 0.96, 1.0, 1)
        _HueLockLow ("p10h Hue Lock for too-cyan hues", Range(0,1)) = 0
        _HueLowStart ("p10h Hue Lock Low Start (deg)", Range(150,200)) = 172
        // S2 pass 10i (lead 19:05: the S2-only water look of pass 10h - azure hue lock, soft foam streaks, no near-camera
        // brightening - also recoloured S1 / S3-S7, landmark_check lost "cyan glass / cyan neon" in 5 stills): the S2 values
        // above apply only inside a band of track metres around the washing-machine door (fade in from _S2ZoneStart -
        // _S2ZoneFade, out after _S2ZoneEnd + _S2ZoneFade); outside it the _Out* values (= the reviewed s2p10g water) hold.
        // _S2ZoneEnd <= _S2ZoneStart = no zone (the S2 values everywhere, as before).
        _S2ZoneStart ("p10i S2 Zone Start (track m)", Float) = 0
        _S2ZoneEnd ("p10i S2 Zone End (track m)", Float) = 0
        _S2ZoneFade ("p10i S2 Zone Fade (m)", Float) = 3
        _OutFlowLines ("p10i Outside: Flow Lines", Range(0,2)) = 0
        _OutFoamStreaks ("p10i Outside: Foam Streaks", Range(0,2)) = 0
        _OutNearBrighten ("p10i Outside: Near Brighten", Range(0,1)) = 0
        _OutHueTarget ("p10i Outside: Hue Target", Range(170,220)) = 198
        _OutHueLockLow ("p10i Outside: Hue Lock Low", Range(0,1)) = 0
        _OutHueLowStart ("p10i Outside: Hue Low Start", Range(150,200)) = 172
        _OutReflectTint ("p10i Outside: Reflect Tint", Color) = (0.5, 0.95, 1, 1)
        _OutCausticColor ("p10i Outside: Caustic Color", Color) = (0.5, 0.9, 1, 1)
        _OutDeepColor ("p10i Outside: Deep Color", Color) = (0.04, 0.4, 0.78, 1)
        _OutCrestColor ("p10i Outside: Crest Color", Color) = (0.22, 0.68, 0.92, 1)
        _OutGlossLines ("p10i Outside: Gloss Lines", Range(0,2)) = 0
        _OutStreakAmount ("p10i Outside: Streak Amount", Range(0,2)) = 0
        // it84 pool caustics (m = UV0.x * _Width across, UV0.y * _VTile along; parallax md as before)
        _CausticScale ("it84 Caustic Cells per m (across)", Float) = 0.5
        _CausticStretch ("it84 Caustic Along / Across Frequency", Float) = 0.5
        _CausticScale2 ("it84 Second Layer Scale (x main)", Float) = 1.75
        _Caustic2Amount ("it84 Second Layer Amount", Range(0,1)) = 0.42
        _CausticSpeed ("it84 Caustic Animation Speed", Float) = 1
        _CausticFlow ("it84 Caustic Drift (x Flow Speed)", Float) = 0.55
        _CausticWarp ("it84 Caustic Domain Warp", Range(0,1.5)) = 0.7
        _CausticWidth ("it84 Caustic Line Width", Range(0.005,0.3)) = 0.045
        _CausticVary ("it84 Caustic Width + Brightness Variation", Range(0,0.9)) = 0.5
        _CausticSoftness ("it84 Caustic Soft Falloff", Range(0,1)) = 0.2
        _CausticPatch ("it84 Caustic Soft Patches", Range(0,1)) = 0.18
        _CausticGlow ("it84 Caustic Core Emission (white cores)", Range(0,4)) = 0
        _CausticBanks ("it84 Caustics Toward the Banks (0 = centre-weighted)", Range(0,1)) = 0
        _GlintDensity ("it84 Glint Cells per m", Float) = 6
        _GlintThreshold ("it84 Glint Threshold (higher = fewer)", Range(0.5,1)) = 0.9
        _GlintSize ("it84 Glint Size (cell fraction)", Range(0.02,0.45)) = 0.15
        _GlintOnCaustic ("it84 Glints Prefer the Caustic Light", Range(0,1)) = 0.7
        _GlintIntensity ("it84 Glint Intensity", Range(0,12)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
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
            half _HueLock, _HueTarget;
            half _FlowLines, _GlossLines, _DepthContrast, _Translucency, _FresnelBoost;
            float _FlowLineDensity;
            half4 _CrestColor;
            half _Absorb;
            half _FoamStreaks;
            float _FoamStreakDensity;
            half4 _FoamStreakColor;
            half _HueLockLow, _HueLowStart;
            float _S2ZoneStart, _S2ZoneEnd, _S2ZoneFade;
            half _OutFlowLines, _OutFoamStreaks, _OutNearBrighten, _OutHueTarget, _OutHueLockLow, _OutHueLowStart;
            half4 _OutReflectTint, _OutCausticColor, _OutDeepColor, _OutCrestColor;
            half _OutGlossLines, _OutStreakAmount;
            float _CausticScale, _CausticStretch, _CausticScale2, _CausticSpeed, _CausticFlow;
            half _Caustic2Amount, _CausticWarp, _CausticWidth, _CausticVary, _CausticSoftness, _CausticPatch, _CausticGlow, _CausticBanks;
            float _GlintDensity;
            half _GlintThreshold, _GlintSize, _GlintOnCaustic, _GlintIntensity;
        CBUFFER_END

        // flowing height field: long swells stretched along the flow + a finer, faster chop
        float WaterHeight(float2 m, float t)
        {
            float2 p = float2(m.x * 1.7, (m.y - t * _FlowSpeed) * 0.55);
            float h = BWK_ValueNoise(p) * 0.55 + BWK_ValueNoise(p * float2(2.3, 2.9) + 7.1) * 0.3;
            h += BWK_ValueNoise(float2(m.x * 6.0, (m.y - t * _FlowSpeed * 1.2) * 2.2) + 3.7) * 0.15;
            return h;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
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

            // it84: nearest / second-nearest distances (F1, F2) of the same animated jittered-grid Voronoi field as BWK/Water
            float2 VoronoiF12(float2 p, float t)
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
                        d2 = d < d1 ? d1 : min(d2, d);
                        d1 = min(d1, d);
                    }
                }
                return float2(d1, d2);
            }

            // it84 pool caustics seen through the water (md = parallax / refracted water metres). Returns the whole light
            // (ribbons + halos + patches, 0..1.5); core = the sharp ribbons only (white emission, skips the red absorption).
            // Numpy twin for sizing: Captures/step1_1130/proposals/it84_water/sim_new.py (keep in sync).
            half PoolCaustic(float2 md, float t, out half core)
            {
                float spd = _CausticSpeed;
                float flowD = md.y - t * _FlowSpeed * _CausticFlow;
                float2 q = float2(md.x, flowD) * float2(_CausticScale, _CausticScale * _CausticStretch);
                // low-frequency value-noise warp (irregular cells) + sine warp (curved borders: no straight polygon edges)
                float2 w = float2(BWK_ValueNoise(q * 0.37 + float2(3.1, t * 0.21 * spd)),
                                  BWK_ValueNoise(q * 0.37 + float2(7.9, -t * 0.17 * spd))) - 0.5;
                float2 a = q + w * (_CausticWarp * 1.4);
                float2 a2 = a + (_CausticWarp * 0.22) * float2(sin(a.y * 2.3 + t * 0.8 * spd), sin(a.x * 2.0 - t * 0.7 * spd));
                float2 fa = VoronoiF12(a2, t * 1.3 * spd);
                float eA = (fa.y - fa.x) / (fa.y + fa.x + 1e-4);          // 0 on a border, wider where the cells are large
                half vary = BWK_ValueNoise(a * 0.55 + float2(11.3, 5.7));
                float wA = _CausticWidth * (1.0 - _CausticVary + 2.0 * _CausticVary * vary);   // uneven ribbon width
                float wAe = max(wA, max(fwidth(eA), 1e-4) * 1.5);           // >= ~1.5 px, energy kept (no far shimmer)
                half coreA = smoothstep(wAe, 0.0, eA) * (wA / wAe);
                coreA *= 1.0 - 0.6 * _CausticVary + 1.2 * _CausticVary * vary;  // the focused (wide) segments are brighter too
                float hA = wAe * (1.0 + 3.0 * _CausticSoftness);
                half haloA = exp(-(eA * eA) / (hA * hA));
                // second, finer layer: rotated 25 deg, its own drift, braids / splits the main ribbons
                float2 qb = float2(q.x, q.y + 13.7);
                float2 b = float2(0.906 * qb.x - 0.423 * qb.y, 0.423 * qb.x + 0.906 * qb.y) * _CausticScale2
                         + float2(-w.y, w.x) * (_CausticWarp * 1.5) - float2(0.0, t * 0.35 * spd);
                float2 b2 = b + (_CausticWarp * 0.22) * float2(sin(b.y * 2.3 + 1.7 + t * 0.9 * spd), sin(b.x * 2.0 + 4.1 - t * 0.8 * spd));
                float2 fb = VoronoiF12(b2, t * 1.7 * spd + 2.1);
                float eB = (fb.y - fb.x) / (fb.y + fb.x + 1e-4);
                float wB = wA * 0.75;
                float wBe = max(wB, max(fwidth(eB), 1e-4) * 1.5);
                half coreB = smoothstep(wBe, 0.0, eB) * (wB / wBe);
                float hB = wBe * (1.0 + 3.0 * _CausticSoftness);
                half haloB = exp(-(eB * eB) / (hB * hB));
                half ribbons = max(coreA * (0.7 + 0.3 * haloB), coreB * (0.3 + 0.7 * haloA) * _Caustic2Amount);
                half patches = min(haloA, haloB) * _CausticPatch;                    // soft bright patches where both layers meet
                half glowSoft = max(haloA, haloB * _Caustic2Amount) * _CausticSoftness * 0.4;
                core = max(coreA, coreB * _Caustic2Amount * haloA);
                return min(ribbons + patches + glowSoft, 1.5);
            }

            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float t = _Time.y;
                float2 m = i.meters;
                half3 viewDir = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half3 bitangent = cross(i.normalWS, i.tangentWS.xyz) * i.tangentWS.w;
                // ---- S2 pass 10i: S2-only water look inside the door zone (track metres), the s2p10g water elsewhere
                half zone = 1.0;
                if (_S2ZoneEnd > _S2ZoneStart)
                    zone = smoothstep(_S2ZoneStart - _S2ZoneFade, _S2ZoneStart, m.y) * (1.0 - smoothstep(_S2ZoneEnd, _S2ZoneEnd + _S2ZoneFade, m.y));
                half3 deepC = lerp(_OutDeepColor.rgb, _DeepColor.rgb, zone);
                half3 crestC = lerp(_OutCrestColor.rgb, _CrestColor.rgb, zone);
                half3 causticC = lerp(_OutCausticColor.rgb, _CausticColor.rgb, zone);
                half3 reflectT = lerp(_OutReflectTint.rgb, _ReflectTint.rgb, zone);
                half nearB = lerp(_OutNearBrighten, _NearBrighten, zone);
                half flowLinesK = lerp(_OutFlowLines, _FlowLines, zone);
                half foamStreaksK = lerp(_OutFoamStreaks, _FoamStreaks, zone);
                half hueTarget = lerp(_OutHueTarget, _HueTarget, zone);
                half hueLockLow = lerp(_OutHueLockLow, _HueLockLow, zone);
                half hueLowStart = lerp(_OutHueLowStart, _HueLowStart, zone);
                half glossK = lerp(_OutGlossLines, _GlossLines, zone);
                half streakK = lerp(_OutStreakAmount, _StreakAmount, zone);

                // ---- flowing ripple normal (finite differences of the height field)
                float e = 0.04;
                float h0 = WaterHeight(m, t);
                float hx = WaterHeight(m + float2(e, 0), t);
                float hy = WaterHeight(m + float2(0, e), t);
                float2 grad = float2(hx - h0, hy - h0) / e * _RippleStrength * 0.1;
                // round 3b: two finer ripple layers scrolling at different speeds / angles (flow-map look, no tiling grid)
                if (_DetailStrength > 0.001)
                {
                    float2 q1 = float2(m.x * 3.7 + m.y * 0.45, (m.y - t * _FlowSpeed * 1.08) * 1.45);
                    float2 q2 = float2(m.x * 5.9 - m.y * 0.35 + 9.3, (m.y - t * _FlowSpeed * 0.86) * 2.3 + 4.1);
                    float d0 = BWK_ValueNoise(q1) + 0.6 * BWK_ValueNoise(q2);
                    float dx = BWK_ValueNoise(q1 + float2(0.08, 0)) + 0.6 * BWK_ValueNoise(q2 + float2(0.08, 0));
                    float dy = BWK_ValueNoise(q1 + float2(0, 0.08)) + 0.6 * BWK_ValueNoise(q2 + float2(0, 0.08));
                    grad += float2(dx - d0, dy - d0) * _DetailStrength;
                }
                half3 n = normalize(i.normalWS - (i.tangentWS.xyz * grad.x + bitangent * grad.y));

                float flowY = m.y - t * _FlowSpeed;
                float across = abs(i.uv.x - 0.5) * 2.0;           // 0 centre, 1 at the water line
                half centre = 1.0 - smoothstep(0.05, 0.85, across);

                // ---- subsurface layer seen through the water (parallax _Depth below the surface)
                half3 vTS = half3(dot(viewDir, i.tangentWS.xyz), dot(viewDir, bitangent), dot(viewDir, i.normalWS));
                float2 md = m - vTS.xy / max(vTS.z, 0.22) * _Depth - grad * 0.35;   // parallax + ripple refraction
                float flowD = md.y - t * _FlowSpeed * 0.55;
                // it84: pool caustics (uneven warped ribbons, halos, patches) instead of the uniform Voronoi-edge web
                half causticCore;
                half caustic = PoolCaustic(md, t, causticCore);
                half causticLane = lerp(0.3 + 0.7 * centre, 1.0, _CausticBanks);    // BWK/Water fades the caustics toward the banks
                half causticLaneE = lerp(centre, 1.0, _CausticBanks);
                half deepStreak = smoothstep(0.82, 0.97, Ridge(BWK_ValueNoise(float2(md.x * 2.6 * _StreakDensity, flowD * 0.09))));

                // ---- body colour: deep blue at the walls -> turquoise centre, swell variation
                half3 body = lerp(deepC, _ShallowColor.rgb, saturate(centre * 0.8 + (h0 - 0.5) * 0.7 + 0.12));
                // slow flowing turquoise patches over the deep blue (reference: blue -> turquoise variation, no bands)
                half patch = smoothstep(0.42, 0.85, BWK_ValueNoise(float2(md.x * 0.85 + 3.1, (md.y - t * _FlowSpeed * 0.8) * 0.16))
                                                     * 0.7 + BWK_ValueNoise(float2(md.x * 2.1, flowD * 0.5 + 1.7)) * 0.3);
                body = lerp(body, _TurquoiseColor.rgb, patch * _PatchAmount * (0.35 + 0.65 * centre));
                body += causticC * (caustic * _CausticAmount * causticLane + deepStreak * 0.15 * (0.3 + 0.7 * centre)) * 0.55;   // r3b + it84 bank switch
                // brighter, more translucent where the camera looks down into the water (near the camera)
                half ndv = saturate(dot(n, viewDir));
                body = lerp(body, body * 1.18 + _ShallowColor.rgb * 0.22, smoothstep(0.2, 0.8, ndv) * nearB);
                // ---- S2 pass 10f depth colour (R2 lane measured ref p10 #3B8CD0 / p50 #4CBBE1 vs ours #4887B4 / #52AED2: the
                //      approved water has DEEPER saturated blue troughs AND brighter turquoise crests): the flowing swell field
                //      (h0) splits the body into deep-blue troughs and bright crests, plus a slow broad depth wave along the flow
                half swell = saturate((h0 - 0.5) * 1.9 + 0.5);
                half broad = BWK_ValueNoise(float2(md.x * 0.55 + 7.7, (md.y - t * _FlowSpeed * 0.7) * 0.12));
                half depthK = saturate(swell * 0.75 + broad * 0.45 - 0.1);
                if (_DepthContrast > 0.001)
                {
                    half3 trough = deepC * 0.78;
                    half3 crest = lerp(body, crestC, 0.55) * 1.1;
                    half bankFade = 1.0 - smoothstep(0.72, 0.98, across);
                    body = lerp(body, lerp(trough, crest, smoothstep(0.12, 0.88, depthK)), _DepthContrast * bankFade);
                }

                // ---- light pools around the glowing decor chevrons (SM_Chevron: apex toward travel, 45-degree arms;
                //      arm centre line from (0, +0.26) to (+-0.52, -0.26) chevron metres, x ChevronScale)
                half chevLight = 0;
                if (_ChevronSpacing > 0.01 && _ChevronHalfLen > 0.01)
                {
                    // round 4: fat generated chevrons (apex (0, HL), arm slope 2 HL / HW, arms T across, every arm edge ending
                    // at |x| = _ChevronEndX) on a runway offset to the right: a turquoise halo hugging the arrow (glow INTO
                    // the water), stronger on the camera side. Round 4 continuation: the halo of an arrow reaches past the
                    // half-way line to its neighbour, so the nearest THREE arrows are evaluated (one arrow per period cut the
                    // halo off along a straight horizontal line across the water = the "grid line" under the bottom arrow).
                    // The runway weaves: lateral(d) = _ChevronOffset + _WeaveAmp sin(2 pi (d - _WeaveZero) / _WeaveLen), each
                    // arrow yawed along that line (SceneBuilder.ChevronLateralAt / ChevronYawAt).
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
                        float sl = _WeaveAmp * wk * cos(th);                                   // runway slope -> arrow yaw
                        float yc = rsqrt(1.0 + sl * sl), ys = sl * yc;
                        float qx = m.x - _Width * 0.5 - off, qy = m.y - dj;
                        float lx = abs(qx * yc - qy * ys);
                        float ly = qx * ys + qy * yc;
                        float2 pp = float2(lx, ly - _ChevronHalfLen);
                        float tt = clamp(dot(pp, ad), 0.0, tEnd);
                        float2 dd = pp - ad * tt;
                        float dist = max(length(dd) - _ChevronThick * 0.5, 0.0);              // 0 under the arrow
                        half behind = dot(dd, float2(-ad.y, ad.x)) < 0.0 ? 1.1 : 0.8;         // behind = toward the camera
                        half halo = exp(-dist * dist / (0.008 * behind));
                        half wide = exp(-dist * dist / 0.06) * 0.12;
                        best = max(best, halo * 0.8 + wide);
                    }
                    chevLight = best * _ChevronGlow;
                }
                else if (_ChevronSpacing > 0.01)
                {
                    float s = _ChevronScale;
                    float ly = m.y - _ChevronStart - round((m.y - _ChevronStart) / _ChevronSpacing) * _ChevronSpacing;
                    float lx = abs(m.x - _Width * 0.5) / max(_ChevronWidth, 0.1);
                    float dv = (ly - (0.26 * s - min(lx, 0.6 * s))) * 0.7071;   // distance from the arm centre line
                    half pool = exp(-dv * dv / (0.035 * s * s)) * smoothstep(0.85 * s, 0.5 * s, lx);
                    half wide = exp(-(ly * ly) / (0.35 * s * s)) * smoothstep(1.3 * s, 0.2 * s, lx);
                    chevLight = (pool * 0.85 + wide * 0.25) * _ChevronGlow;
                }

                // ---- banks: pink / rainbow pickup, white foam lines along the walls
                half3 rainbow = BWK_Rainbow(across * 0.9 + BWK_ValueNoise(float2(m.x * 2.0, flowY * 0.2)) * 0.6 - flowY * 0.015);
                body = lerp(body, _EdgeTint.rgb, smoothstep(0.55, 1.0, across) * _EdgeTintAmount);
                body = lerp(body, rainbow, smoothstep(0.5, 0.97, across) * _RainbowAmount);
                float wob = BWK_ValueNoise(float2(m.x * 7.0, flowY * 0.35 + 3.0));
                half foam = smoothstep(0.84, 0.97, across + (wob - 0.5) * 0.12) * _EdgeFoam;

                // ---- fast thin surface speed streaks (long light lines racing down the slide)
                // S2 pass 7 (owner s12 + 26480 sheets: "too many straight white lines ... a glowing conveyor belt"): the
                // streaks MEANDER (lateral drift from a slow noise of the flow), are ~3x shorter and gated into broken
                // segments -> short wavy ripple-crest glints instead of long straight lines racing down the slide
                float wv = (BWK_ValueNoise(float2(m.x * 0.9 + 2.3, flowY * 0.35)) - 0.5) * 0.9
                         + (BWK_ValueNoise(float2(m.x * 2.2 + 7.1, flowY * 0.9)) - 0.5) * 0.25;
                float sx = (m.x + wv) * _StreakDensity;
                float sA = Ridge(BWK_ValueNoise(float2(sx * 3.1, flowY * 0.18)));
                float sB = Ridge(BWK_ValueNoise(float2(sx * 7.3 + 5.0, flowY * 0.36 + 2.0)));
                float gate = smoothstep(0.42, 0.8, BWK_ValueNoise(float2(sx * 1.3 + 11.0, flowY * 0.5)));
                half streak = saturate((smoothstep(0.9, 0.985, sA) * 0.85 + smoothstep(0.935, 0.992, sB) * 0.55) * gate) * streakK;

                // ---- S2 pass 10f downhill flow lines (approved frame: thin white flow lines running down the slide, denser
                //      toward the banks, broken into long segments, gently curving). One line per lateral cell at a random
                //      offset / width / brightness, two scales; anti-aliased and faded where a line is thinner than a pixel
                //      (no far-away shimmer), a soft halo so they read as wet light, not drawn lines.
                half flowLine = 0;
                if (flowLinesK > 0.001)
                {
                    float fwarp = (BWK_ValueNoise(float2(m.x * 0.6 + 1.3, flowY * 0.16)) - 0.5) * 0.85
                                + (BWK_ValueNoise(float2(m.x * 1.7 + 4.1, flowY * 0.45)) - 0.5) * 0.22;
                    [unroll] for (int fl = 0; fl < 2; fl++)
                    {
                        float dens = _FlowLineDensity * (fl == 0 ? 1.0 : 2.3);
                        float fxl = (m.x + fwarp * (fl == 0 ? 1.0 : 0.7)) * dens + fl * 0.37;
                        float cellL = floor(fxl);
                        float r1 = BWK_Hash21(float2(cellL, 3.7 + fl * 11.0));
                        float r2 = BWK_Hash21(float2(cellL, 9.1 + fl * 5.0));
                        float dl = abs(frac(fxl) - (0.2 + 0.6 * r1));
                        float wid = lerp(0.03, 0.09, r2) * (fl == 0 ? 1.0 : 0.75);
                        float aa = max(fwidth(fxl), 1e-4);
                        float lcore = saturate((wid - dl) / aa + 0.5) * saturate(wid * 2.5 / aa);
                        float lhalo = exp(-dl * dl / (wid * wid * 12.0)) * 0.28;
                        float seg = smoothstep(0.42, 0.8, BWK_ValueNoise(float2(cellL * 1.37 + fl * 7.0, flowY * (0.12 + 0.1 * r1))));
                        flowLine = max(flowLine, (half)((lcore + lhalo) * seg * (0.45 + 0.55 * r2) * (fl == 0 ? 1.0 : 0.65)));
                    }
                    flowLine *= flowLinesK * lerp(0.5, 1.0, smoothstep(0.15, 0.85, across)) * (1.0 - foam);
                }
                // ---- S2 pass 10f elongated wet crest highlights: contour ridges of a flow-stretched noise (meandering, varying
                //      width), brightest toward grazing angles (Fresnel) -> glossy white-cyan highlight streaks moving with the water
                half gloss = 0;
                if (glossK > 0.001)
                {
                    float gwp = (BWK_ValueNoise(float2(m.x * 1.1 + 6.3, flowY * 0.3)) - 0.5) * 0.6;
                    float gl1 = Ridge(BWK_ValueNoise(float2((m.x + gwp) * 3.4, flowY * 0.42 + 1.9)));
                    float gl2 = Ridge(BWK_ValueNoise(float2((m.x - gwp) * 6.1 + 3.0, flowY * 0.8 + 5.2)));
                    half gfr = saturate(BWK_Fresnel(n, viewDir, 2.0) * 1.4 + 0.2);
                    gloss = (half)(smoothstep(0.86, 0.985, gl1) * 0.8 + smoothstep(0.9, 0.99, gl2) * 0.45) * gfr * glossK * (1.0 - foam);
                }
                // ---- S2 pass 10h soft broken FOAM streaks: per lateral cell one streak at a random offset, a soft gaussian
                //      profile (no drawn edge) whose width breathes along the flow, long broken segments and a stretched bubbly
                //      texture inside; widened to >= 1 px with the energy kept far away (no shimmer). They run along the track
                //      distance (UV0.y), so they follow every curve of the slide.
                half foamStreak = 0;
                if (foamStreaksK > 0.001)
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
                        float tex = saturate(0.35 + bub);
                        foamStreak = max(foamStreak, (half)(prof * seg * tex * (0.55 + 0.45 * q2) * (fs == 0 ? 1.0 : 0.6)));
                    }
                    foamStreak = saturate(foamStreak * foamStreaksK * (1.0 - foam));
                }

                half3 albedo = lerp(body, _StreakColor.rgb, saturate(streak + foam + flowLine * 0.8));
                albedo = lerp(albedo, _FoamStreakColor.rgb, foamStreak);
                half smooth = lerp(_Smoothness, 0.55, saturate(foam + streak * 0.5));
                smooth = lerp(smooth, 0.4, foamStreak);

                // ---- emission: self glow of the body, centre lane, chevron light, streaks, sparkle glints
                half3 emission = body * _Glow + _ShallowColor.rgb * centre * _CenterGlow * 0.35;
                emission += _ChevronColor.rgb * chevLight;
                emission += _StreakColor.rgb * streak * 0.35 + causticC * (caustic * _CausticAmount * 0.12 + causticCore * _CausticGlow) * causticLaneE;
                float2 sp = float2(m.x * 8.0, flowY * 2.6);
                float2 spc = floor(sp);
                float2 spl = frac(sp) - 0.5 - (float2(BWK_Hash21(spc + 3.3), BWK_Hash21(spc + 7.7)) - 0.5) * 0.6;
                half spark = step(0.94, BWK_Hash21(spc)) * smoothstep(0.13, 0.0, length(spl * float2(1.0, 0.6)));
                emission += _StreakColor.rgb * spark * 2.6 * _SparkleAmount * (1.0 - foam);
                // ---- it84 glints: sparse twinkling pin-point sun glints moving with the surface, preferring the caustic light
                if (_GlintIntensity > 0.001)
                {
                    float2 gp = float2(m.x, flowY) * _GlintDensity;
                    float2 gc = floor(gp);
                    float gh = BWK_Hash21(gc + 41.7);
                    float2 go = frac(gp) - 0.5 - (float2(BWK_Hash21(gc + 3.3), BWK_Hash21(gc + 7.7)) - 0.5) * 0.7;
                    float gpx = max(max(fwidth(gp.x), fwidth(gp.y)), 1e-4);         // glint cells per pixel
                    float gsz = max(_GlintSize, gpx * 0.75);                       // >= ~1.5 px wide, energy kept (no far shimmer)
                    half gk = _GlintSize / gsz;
                    half tw = 0.5 + 0.5 * sin(t * 7.0 + gh * 63.0);                // twinkle
                    half glint = step(_GlintThreshold, gh) * smoothstep(gsz, 0.0, length(go)) * gk * gk;
                    glint *= tw * tw * lerp(1.0, saturate(caustic * 2.5), _GlintOnCaustic);
                    emission += _StreakColor.rgb * glint * 2.6 * _GlintIntensity * (1.0 - foam);
                }

                // ---- extra glossy probe reflection (tunnel, rings, bulbs) on top of the PBR reflection
                half fres = BWK_Fresnel(n, viewDir, 4.0);
                half3 refl = GlossyEnvironmentReflection(reflect(-viewDir, n), i.positionWS, 0.06h, 1.0h, GetNormalizedScreenSpaceUV(i.positionCS));
                emission += refl * reflectT * (0.12 + fres * 0.88) * _ReflectBoost * (1.0 - foam);
                // S2 pass 10f: untinted grazing reflection (the real pink rails / gold rings / tunnel light on the wet surface,
                // strongest far away and toward the banks), the flow lines + crest highlights, light through the thin crests
                emission += refl * (fres * fres) * _FresnelBoost * (1.0 - foam);
                emission += _StreakColor.rgb * flowLine * 0.32 + half3(0.86, 0.98, 1.0) * gloss;
                emission += crestC * smoothstep(0.55, 0.95, depthK) * _Translucency * (0.35 + 0.65 * centre) * 0.45;
                emission += _FoamStreakColor.rgb * foamStreak * 0.2;

                half4 lit = BWK_PBR_Lit(i.positionWS, i.positionCS, n, viewDir, albedo, 0.0, smooth, 1.0, emission, 1.0, i.fog);
                // S2 pass 10f (p1 lane p10 ours #4388B1 vs ref #3B8CD0: the lavender tunnel reflections grey the deep water):
                // water absorbs red light - the lane's lit colour loses red / gains blue with the absorption, never the banks,
                // foam or the white flow lines
                if (_Absorb > 0.001)
                {
                    half amask = (1.0 - smoothstep(0.62, 0.95, across)) * saturate(1.0 - foam - flowLine - gloss - foamStreak
                                                                               - causticCore * saturate(_CausticGlow));   // it84: white cores
                    lit.rgb *= lerp(half3(1, 1, 1), half3(0.8, 0.97, 1.08), _Absorb * amask);
                }
                // ---- S2 pass 2 (owner 20:15 "rich vivid turquoise flowing water"; measured lane under the mascot ours #7099D3
                //      hue 215 / gameplay rig hue 228 vs reference #7ABADE hue 202): the lavender drum, violet bulbs and the
                //      pink back light reach the water through the PBR reflection + GI and turn the whole lit lane periwinkle.
                //      Water absorbs red: its lit colour is hue-locked toward turquoise (Rodrigues rotation about the grey axis,
                //      mean value kept), only for blue-violet hues (target .. ~285 deg), never the pink / rainbow banks or foam.
                if (_HueLock > 0.001)
                {
                    half3 c = lit.rgb;
                    half mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b));
                    half chroma = mx - mn;
                    half hue = 0;
                    if (chroma > 1e-4)
                    {
                        if (mx == c.b) hue = 60.0 * ((c.r - c.g) / chroma + 4.0);
                        else if (mx == c.g) hue = 60.0 * ((c.b - c.r) / chroma + 2.0);
                        else hue = 60.0 * fmod((c.g - c.b) / chroma + 6.0, 6.0);
                    }
                    half band = smoothstep(hueTarget, hueTarget + 6.0, hue) * (1.0 - smoothstep(262.0, 292.0, hue));
                    half lockMask = (1.0 - smoothstep(0.6, 0.92, across)) * (1.0 - foam);
                    // S2 pass 10h: too-cyan lit water (hue below the target, measured ~188-194 vs the original's ~203) is pulled
                    // UP to the target too; the rotation is 0 at the target (continuous), never the chevron light pools
                    half bandLo = hueLockLow * smoothstep(hueLowStart, hueLowStart + 8.0, hue) * step(hue, hueTarget)
                                * (1.0 - saturate(chevLight * 1.5));
                    half ang = radians(-(hue - hueTarget) * (band * _HueLock + bandLo) * lockMask);
                    const half3 k = half3(0.57735, 0.57735, 0.57735);
                    half ca = cos(ang), sa = sin(ang);
                    c = c * ca + cross(k, c) * sa + k * dot(k, c) * (1.0 - ca);
                    lit.rgb = max(c, 0.0);
                }
                lit.rgb = MixFog(lit.rgb, i.fog);
                return lit;
            }
            ENDHLSL
        }
    }
    FallBack Off
}
