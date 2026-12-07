// C2b (Unity helper roller-water-rails of lead d5723901, 2026-12-03): V3 = copy of VR_WaterJewelV2.shader (unchanged) + _TimeOverride (-1 = live time; >= 0 = frozen time for deterministic per-term audits) + the C2b web fix knobs (each defaults to the V2 look).
// Batch C1 (Unity helper of lead 98fff38f, 2026-12-02): V2 of VR_WaterJewel.shader - streaks broken along their length, crest
// phase warped sideways (no parallel bars / rectangular grid at the gameplay camera's 2-7 m). Scene-only material switch.
// water3 patch (lead b938 water pattern designer, 2026-12-02): new _W3* block, every new float defaults to a no-op.
// VR_S1 only (lead d131be32, 2026-12-02, owner order 13:14 priority 2: deep jewel turquoise, fine natural shimmering highlights, no harsh white
// line pattern): waterway of BWK_VideoRebuild_S1 (BWK/Water stays untouched for the main game). UV0.x = 0..1 from the left to the right water
// edge, UV1 = (lateral metres, track distance). Layers: deep / body blue cells, violet-periwinkle banks (rail reflection) in flow streaks, a
// curved caustic network (two animated iterated sine fields of different size, so the light ribbons vary in width and cross at bright nodes),
// soft cyan halos, sparse glints, rippled probe reflection. Analytic, no textures; the caustics fade with distance so far water stays calm.
Shader "BWK/VRWaterJewelV3"
{
    Properties
    {
        _DeepColor ("Deep", Color) = (0.0, 0.36, 0.82, 1)
        _BodyColor ("Body", Color) = (0.0, 0.58, 0.95, 1)
        _LightColor ("Lit body / halo", Color) = (0.1, 0.8, 1.0, 1)
        _LineColor ("Caustic line", Color) = (0.86, 0.98, 1.0, 1)
        _EdgeColor ("Bank tint (rail reflection)", Color) = (0.42, 0.42, 0.95, 1)
        _EdgeColor2 ("Outermost bank tint", Color) = (0.66, 0.42, 0.97, 1)
        _FarColor ("Far body", Color) = (0.0, 0.62, 1.0, 1)
        _Gain ("Colour gain", Range(0, 3)) = 1
        _CausticScale ("Caustic tiles per metre", Float) = 0.8
        _CausticAlong ("Caustic stretch along the flow", Float) = 0.7
        _CausticPower ("Caustic sharpness", Range(1, 16)) = 7
        _CausticAmount ("Caustic lines", Range(0, 4)) = 1
        _HaloAmount ("Caustic halos", Range(0, 2)) = 0.6
        _Contrast ("Deep cells", Range(0, 1)) = 0.6
        _FlowSpeed ("Flow speed (m/s)", Float) = 1.6
        _Morph ("Caustic morph speed", Float) = 0.55
        _Warp ("Domain warp (m)", Float) = 0.25
        _EdgeWidth ("Bank tint width (fraction)", Range(0.01, 0.5)) = 0.14
        _EdgeAmount ("Bank tint", Range(0, 1)) = 0.8
        _StreakAmount ("Bank flow streaks", Range(0, 3)) = 0.8
        _StreakAll ("Flow streaks over the middle", Range(0, 1)) = 0.12
        _GlintAmount ("Glints", Range(0, 8)) = 2
        _Reflect ("Probe reflection", Range(0, 2)) = 0.2
        _Ripple ("Ripple normal", Range(0, 2)) = 0.6
        _Wave ("Wave height (m)", Float) = 0.01
        _FadeStart ("Caustic fade start (m)", Float) = 7
        _FadeEnd ("Caustic fade end (m)", Float) = 18
        _LineCell ("it122 line width (cell fraction)", Range(0.002, 0.2)) = 0.035
        _LineMinPx ("it122 min line width (px)", Range(0.3, 4)) = 1.1
        _LineBase ("it122 line brightness away from nodes", Range(0, 1)) = 0.4
        _NodeAmount ("it122 node brightness", Range(0, 4)) = 1.2
        _NodeSharp ("it122 node sharpness", Float) = 9
        _BreakFreq ("it122 break noise per cell", Float) = 0.9
        _BreakLo ("it122 break low", Range(0, 1)) = 0.42
        _BreakHi ("it122 break high", Range(0, 1)) = 0.6
        _Layer2 ("it122 fine second network", Range(0, 2)) = 0.35
        _SparkleFreq ("it122 sparkle cells per metre", Float) = 9
        _SparkleDensity ("it122 sparkle density", Range(0, 1)) = 0.18
        _SparkleAmount ("it122 sparkle brightness", Range(0, 8)) = 2.5
        _SparkleSize ("it122 sparkle size (px)", Range(0.3, 6)) = 1.4
        _SparkleFar ("it122 sparkle density falloff (m)", Float) = 14
        _Mottle ("it122 soft mottle", Range(0, 1)) = 0.25
        _Squiggle ("it125 small-scale line curl (m)", Float) = 0
        _Across ("it126 caustic frequency across the flow (<1 = sideways streaks)", Float) = 1
        _BigFreq ("it126 big break-up frequency", Float) = 0.9
        _BigLo ("it126 big break-up low", Float) = 0.48
        _BigHi ("it126 big break-up high", Float) = 0.62
        _BigAmount ("it126 big break-up amount", Range(0, 1)) = 0
        _CrestPow ("it126 crest sharpening power", Float) = 3
        _CrestMix ("it126 crest sharpening mix", Range(0, 1)) = 0
        _Trough ("it126 dark troughs between streaks", Range(0, 1)) = 0
        _SwAmount ("it130 sideways light streaks (0 = off)", Range(0, 2)) = 0
        _SwFreq ("it130 streaks per metre along the flow", Float) = 1.8
        _SwStretch ("it130 streak stretch sideways", Float) = 6
        _SwThresh ("it130 crest threshold", Range(0, 1)) = 0.8
        _SwSoft ("it130 crest softness", Range(0.01, 0.5)) = 0.12
        _SwGain ("it130 crest brightness", Range(0, 2)) = 0.9
        _SwHalo ("it130 cyan halo around crests", Range(0, 2)) = 0.25
        _SwTrough ("it130 deep blue troughs", Range(0, 1)) = 0
        _SwTroughColor ("it130 trough colour", Color) = (0.05, 0.3, 0.68, 1)
        _SwFar ("it130 streak strength far away", Range(0, 1)) = 0.4
        _SwWeb ("it130 caustic web kept in streak mode", Range(0, 1)) = 1
        _SwWobble ("it132 small crinkle of the streaks", Range(0, 3)) = 0
        _SwLatWarp ("Crest lateral phase warp (m)", Range(0, 1)) = 0.3
        _SwLatFreq ("Crest warp lateral frequency (1/m)", Range(0.5, 10)) = 3.3
        _StreakBreak ("Streak break-up along flow", Range(0, 1)) = 1
        _StreakBreakFreq ("Streak break frequency along flow (1/m)", Range(0.2, 6)) = 2
        _W3Amount ("water3 crinkly sideways light net (0 = off)", Range(0, 2)) = 0
        _W3Web ("water3 old caustic ribbons kept", Range(0, 1)) = 0
        _W3Crinkle ("water3 crinkle warp (m)", Float) = 0
        _W3CrinkleFreq ("water3 crinkle frequency (per m)", Float) = 22
        _W3ClFreq ("water3 brightness cluster frequency", Float) = 1.1
        _W3ClAniso ("water3 cluster sideways stretch (<1 wider)", Float) = 0.6
        _W3ClLo ("water3 cluster low", Range(0, 1)) = 0.5
        _W3ClHi ("water3 cluster high", Range(0, 1)) = 0.72
        _W3Faint ("water3 line brightness outside clusters", Range(0, 1)) = 0.15
        _W3LineW ("water3 line width (cell fraction)", Range(0.002, 0.2)) = 0.032
        _W3LineGain ("water3 line brightness", Range(0, 4)) = 1
        _W3Node ("water3 node glints", Range(0, 4)) = 2
        _W3Halo ("water3 cyan glow on bright lines", Range(0, 2)) = 0.35
        _W3InLo ("water3 trough start (border distance)", Range(0, 1)) = 0.08
        _W3InHi ("water3 trough full", Range(0, 1)) = 0.45
        _W3Trough ("water3 deep blue mottled troughs", Range(0, 1)) = 0
        _W3TroughColor ("water3 trough colour", Color) = (0.0, 0.42, 0.86, 1)
        _TimeOverride ("C2b frozen time for audits (-1 = live)", Float) = -1
        _FrothAmount ("p4 near white froth streaks along the flow (0 = off)", Range(0, 2)) = 0
        _FrothColor ("p4 froth colour", Color) = (1, 1, 1, 1)
        _FrothLat ("p4 froth lines across the flow (per m)", Float) = 3.2
        _FrothAlong ("p4 froth stretch along the flow (per m)", Float) = 0.35
        _FrothWidth ("p4 froth line width (noise units)", Range(0.005, 0.3)) = 0.06
        _FrothBreakFreq ("p4 froth break-up along the flow (per m)", Float) = 0.9
        _FrothNear0 ("p4 froth full until (m)", Float) = 6
        _FrothNear1 ("p4 froth gone at (m)", Float) = 15
        _WaveletAmount ("p4 near broken wavelet highlights (0 = off)", Range(0, 2)) = 0
        _WaveletLat ("p4 wavelet frequency across (per m)", Float) = 1.6
        _WaveletAlong ("p4 wavelet frequency along (per m)", Float) = 2.8
        _WaveletWidth ("p4 wavelet crest width", Range(0.005, 0.4)) = 0.09
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "../../Shaders/BWKCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _DeepColor, _BodyColor, _LightColor, _LineColor, _EdgeColor, _EdgeColor2, _FarColor;
            half _Gain, _CausticPower, _CausticAmount, _HaloAmount, _Contrast, _EdgeWidth, _EdgeAmount, _StreakAmount, _StreakAll, _GlintAmount, _Reflect, _Ripple;
            float _CausticScale, _CausticAlong, _FlowSpeed, _Morph, _Warp, _Wave, _FadeStart, _FadeEnd;
            half _LineCell, _LineMinPx, _LineBase, _NodeAmount, _Layer2, _SparkleDensity, _SparkleAmount, _SparkleSize, _Mottle, _BreakLo, _BreakHi;
            float _NodeSharp, _BreakFreq, _SparkleFreq, _SparkleFar, _Squiggle, _Across, _BigFreq, _BigLo, _BigHi, _BigAmount, _CrestPow, _CrestMix, _Trough;
            half4 _SwTroughColor;
            float _SwAmount, _SwFreq, _SwStretch, _SwThresh, _SwSoft, _SwGain, _SwHalo, _SwTrough, _SwFar, _SwWeb, _SwWobble;
            half4 _W3TroughColor;
            float _TimeOverride;
            float _W3Amount, _W3Web, _W3Crinkle, _W3CrinkleFreq, _W3ClFreq, _W3ClAniso, _W3ClLo, _W3ClHi, _W3Faint, _W3LineW, _W3LineGain, _W3Node, _W3Halo, _W3InLo, _W3InHi, _W3Trough;
                    float _SwLatWarp, _SwLatFreq, _StreakBreak, _StreakBreakFreq;
            half4 _FrothColor;
            float _FrothAmount, _FrothLat, _FrothAlong, _FrothWidth, _FrothBreakFreq, _FrothNear0, _FrothNear1, _WaveletAmount, _WaveletLat, _WaveletAlong, _WaveletWidth;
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
                float3 pos = i.positionOS.xyz;
                float t = _TimeOverride >= 0.0 ? _TimeOverride : _Time.y;
                pos.y += _Wave * (sin(i.uv1.y * 2.3 + t * 2.1 + i.uv1.x * 1.7) + 0.6 * sin(i.uv1.y * 4.1 - t * 2.9 - i.uv1.x * 3.1)) * smoothstep(0.0, 0.12, min(i.uv.x, 1.0 - i.uv.x));
                VertexPositionInputs p = GetVertexPositionInputs(pos);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.uv = i.uv; o.uv1 = i.uv1; o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }
            // animated cell network (worley F1 / F2 / F3): thin curved light lines on the cell borders, bright nodes where three cells meet
            float3 Cells(float2 x, float t)
            {
                float2 n = floor(x), f = frac(x); float3 m = float3(9, 9, 9);
                [unroll] for (int a = -1; a <= 1; a++) [unroll] for (int b = -1; b <= 1; b++)
                {
                    float2 g = float2(a, b); float h = BWK_Hash21(n + g + 0.5); float h2 = frac(h * 57.31 + 0.17);
                    float2 r = g + 0.5 + 0.4 * float2(sin(t + 6.2832 * h), cos(t * 0.83 + 6.2832 * h2)) - f;
                    float dd = length(r);
                    if (dd < m.x) m = float3(dd, m.x, m.y); else if (dd < m.y) m = float3(m.x, dd, m.y); else if (dd < m.z) m.z = dd;
                }
                return m;
            }
            half4 frag(Varyings i) : SV_Target
            {
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                float dist = distance(_WorldSpaceCameraPos, i.positionWS);
                float far = saturate((dist - _FadeStart) / max(_FadeEnd - _FadeStart, 0.01));
                float t = _TimeOverride >= 0.0 ? _TimeOverride : _Time.y;
                float lat = i.uv1.x, d = i.uv1.y - t * _FlowSpeed;
                float2 m = float2(lat, d);
                float w1 = BWK_ValueNoise(m * float2(1.3, 0.9)) - 0.5;
                float w2 = BWK_ValueNoise(m * float2(1.1, 1.0) + 17.0) - 0.5;
                float2 q = m + float2(w1, w2) * _Warp;
                q += float2(sin(q.y * 4.3 + w2 * 5.0 + t * 0.5), sin(q.x * 5.1 + w1 * 5.0 - t * 0.4)) * 0.045;
                // it122 (lead 7794, owner P2 "fine varied caustics, not white web lines"): ~3x finer warped cells, thin anti-aliased border
                // lines (cell fraction, never below _LineMinPx px), broken by a low-frequency mask so about half of the segments fade,
                // bright mainly at the triple nodes; a weaker finer second network; soft mottle instead of dark cell interiors
                q += float2(sin(q.y * 31.0 + q.x * 7.0 + t * 0.9), sin(q.x * 27.0 - q.y * 9.0 - t * 0.8)) * _Squiggle;   // it125: curl the cell borders
                // water3 (lead b938, owner fix 1): value-noise crinkle of the cell borders (0 m = off, it132 unchanged)
                q += (float2(BWK_ValueNoise(q * _W3CrinkleFreq + 101.0), BWK_ValueNoise(q * _W3CrinkleFreq + 211.0)) - 0.5) * _W3Crinkle;
                float2 cq1 = float2(q.x * _Across, q.y * _CausticAlong) * _CausticScale;
                float2 cq2 = float2((q.x + 0.37) * _Across, q.y * _CausticAlong * 0.8 + 0.21) * _CausticScale * 1.6;
                float3 c1 = Cells(cq1, t * _Morph);
                float3 c2 = Cells(cq2, t * _Morph * 1.2 + 11.0);
                float g1 = c1.y - c1.x, g2 = c2.y - c2.x;
                float px1 = max(fwidth(g1), 1e-4), px2 = max(fwidth(g2), 1e-4);
                float lw1 = max(_LineCell, _LineMinPx * px1), lw2 = max(_LineCell * 0.8, _LineMinPx * px2);
                float l1 = 1.0 - smoothstep(lw1 * 0.25, lw1, g1);
                float l2 = 1.0 - smoothstep(lw2 * 0.25, lw2, g2);
                float aa1 = 1.0 - smoothstep(0.05, 0.22, px1), aa2 = 1.0 - smoothstep(0.05, 0.22, px2);   // cells too small on screen -> fade
                float brk1 = smoothstep(_BreakLo, _BreakHi, BWK_ValueNoise(cq1 * _BreakFreq + float2(3.1, t * 0.35)));
                float brk2 = smoothstep(_BreakLo, _BreakHi, BWK_ValueNoise(cq2 * _BreakFreq + float2(7.7, -t * 0.3)));
                float node = exp(-(c1.z - c1.x) * _NodeSharp);
                float vary = BWK_ValueNoise(q * float2(2.1, 1.6) + 31.0);
                float ribbon = l1 * aa1 * (0.1 + 0.9 * brk1) * (_LineBase + (1.0 - _LineBase) * node) * (0.7 + 0.6 * vary)
                             + l1 * aa1 * node * node * _NodeAmount
                             + l2 * aa2 * brk2 * _Layer2 * (0.5 + 0.5 * vary);
                float halo = (1.0 - smoothstep(0.0, lw1 * 4.0, g1)) * aa1 * (0.3 + 0.7 * brk1) * 0.6 + node * 0.3;
                // it126: large soft break-up (sideways blobs) + crest sharpening -> broken wavy streaks with dark troughs
                float big = BWK_ValueNoise(q * float2(_BigFreq * 0.45, _BigFreq * 1.6) + float2(21.0, 4.0 - t * 0.1));
                float bigM = lerp(1.0, smoothstep(_BigLo, _BigHi, big), _BigAmount);
                float rS = pow(saturate(ribbon * 0.6), _CrestPow) * 2.5;
                ribbon = lerp(ribbon, rS, _CrestMix) * bigM;
                halo *= lerp(1.0, 0.3 + 0.7 * bigM, _BigAmount);
                float e1 = saturate(1.0 - g1 * 1.5), e2 = saturate(1.0 - g2 * 1.7);
                float vis = lerp(1.0, 0.25, far);
                float patchy = BWK_ValueNoise(q * float2(0.9, 0.55) + 5.0);
                float mott = BWK_ValueNoise(q * float2(3.3, 2.4) + 13.0) * 0.6 + BWK_ValueNoise(q * float2(7.1, 5.3) + 2.0) * 0.4;
                half3 body = lerp(_DeepColor.rgb, _BodyColor.rgb, saturate(0.35 + 0.65 * patchy));
                body = lerp(body, body * (0.85 + 0.3 * mott), _Mottle);
                body *= 1.0 - _Trough * (1.0 - saturate(halo * 2.0 + bigM * 0.35)) * vis;
                body = lerp(body, body * (0.88 + 0.24 * e1), _Contrast * vis);
                body = lerp(body, _FarColor.rgb, far * 0.6);
                half3 col = body + _LightColor.rgb * (halo * _HaloAmount * vis);
                // banks: violet / periwinkle reflection of the rails, stretched into streaks
                float u = i.uv.x;
                float wob = (BWK_ValueNoise(float2(lat * 3.0, d * 0.5)) - 0.5) * 0.06;
                float e = max(1.0 - saturate((u + wob) / _EdgeWidth), 1.0 - saturate((1.0 - u + wob) / _EdgeWidth));
                e = e * e * (3.0 - 2.0 * e);
                float st = BWK_ValueNoise(float2(lat * 13.0, d * 0.42)) * 0.6 + BWK_ValueNoise(float2(lat * 29.0 + 4.0, d * 0.8 + 9.0)) * 0.4;
                half3 bank = lerp(_EdgeColor.rgb, _EdgeColor2.rgb, smoothstep(0.55, 1.0, e)) * (0.8 + 0.45 * st);
                col = lerp(col, bank, e * _EdgeAmount * (0.65 + 0.35 * st));
                float sharp = pow(saturate(st * 1.25), 9.0);
                sharp *= lerp(1.0, smoothstep(0.42, 0.78, BWK_ValueNoise(float2(lat * 6.5 + 3.0, d * _StreakBreakFreq + 11.0))), _StreakBreak);   // C1: break along the flow
                col += _LineColor.rgb * (sharp * _StreakAmount * lerp(_StreakAll, 1.0, saturate(e * 2.0)) * (1.0 - far * 0.5));
                half3 lineCol = lerp(lerp(_LightColor.rgb, _LineColor.rgb, 0.7), _LineColor.rgb, saturate(node * 2.0));
                ribbon *= lerp(1.0, _SwWeb, step(0.001, _SwAmount));
                ribbon *= lerp(1.0, _W3Web, step(0.001, _W3Amount));
                col += lineCol * (ribbon * _CausticAmount * lerp(1.0, 0.45, far) * (1.0 - e * 0.45));
                // water3 (owner fix 1): fine crinkly light net stretched sideways on the same cell borders; line brightness in
                // sideways clusters (few bright, many faint), white glints at the bright nodes, deep blue mottled troughs inside the cells
                float w3band = -1.0;
                if (_W3Amount > 0.001)
                {
                    float clN = BWK_ValueNoise(float2(q.x * _W3ClFreq * _W3ClAniso + 51.0, q.y * _W3ClFreq + 7.0 - t * 0.12));
                    float clN2 = BWK_ValueNoise(float2(q.x * _W3ClFreq * _W3ClAniso * 2.3 + 13.0, q.y * _W3ClFreq * 2.3 + 91.0 + t * 0.1));
                    float cl = smoothstep(_W3ClLo, _W3ClHi, clN * 0.7 + clN2 * 0.3);
                    float lw = max(_W3LineW, _LineMinPx * px1);
                    float ln = (1.0 - smoothstep(lw * 0.3, lw, g1)) * aa1;
                    float segV = BWK_ValueNoise(float2(cq1.x * 1.7 + 3.3, cq1.y * 1.7 + t * 0.4));
                    float lb = ln * (_W3Faint + (1.0 - _W3Faint) * cl) * (0.55 + 0.9 * segV);
                    float nd = node * node * ln * cl * _W3Node;
                    float inner = smoothstep(_W3InLo, _W3InHi, g1);
                    float mt = BWK_ValueNoise(float2(q.x * 1.2 + 63.0, q.y * 2.2 + 63.0)) * 0.6 + BWK_ValueNoise(float2(q.x * 3.1 + 27.0, q.y * 5.0 + 27.0)) * 0.4;
                    float tr = saturate(inner * (0.35 + 0.9 * mt) * _W3Trough) * (1.0 - e) * vis;
                    col = lerp(col, _W3TroughColor.rgb, tr);
                    float hl = (1.0 - smoothstep(0.0, lw * 5.0, g1)) * aa1 * cl;
                    col += _LightColor.rgb * (hl * _W3Halo * vis);
                    col += _LineColor.rgb * ((lb + nd) * _W3LineGain * _W3Amount * vis * (1.0 - e * 0.5));
                    w3band = saturate(cl * (0.25 + 1.5 * hl));
                }
                // it130 (owner fix 1): wavy light streaks stretched SIDEWAYS across the slide (bands along the flow coordinate, warped
                // by low-frequency noise, broken into long sideways segments), white only at the crests, deep blue troughs between
                if (_SwAmount > 0.001)
                {
                    float wA = BWK_ValueNoise(float2(lat * 0.55, d * 0.35) + 41.0) * 2.0 - 1.0;
                    float wB = BWK_ValueNoise(float2(lat * 1.6, d * 0.9) + float2(73.0, t * 0.15)) * 2.0 - 1.0;
                    float k = 6.2832 * _SwFreq;
                    float wL = (BWK_ValueNoise(float2(lat * _SwLatFreq + 61.0, d * 0.6 + 5.0)) * 2.0 - 1.0) * _SwLatWarp * k;   // C1: lateral phase warp (rad)
                    float wC = (BWK_ValueNoise(float2(lat * 5.0, d * 2.5) + float2(29.0, t * 0.3)) * 2.0 - 1.0) * _SwWobble;
                    float s1 = 0.5 + 0.5 * sin(d * k + wL + wA * 2.4 + wB * 0.9 + wC + sin(lat * 1.1 + t * 0.6) * 0.8);
                    float s2 = 0.5 + 0.5 * sin(d * k * 1.73 - wL * 1.3 + wB * 2.0 - wA * 1.1 - wC + sin(lat * 1.9 - t * 0.5) * 0.7 + 1.7);
                    float brA = smoothstep(0.3, 0.7, BWK_ValueNoise(float2(lat * k / _SwStretch, d * _SwFreq * 1.2) + 5.3));
                    float brB = smoothstep(0.35, 0.75, BWK_ValueNoise(float2(lat * k * 1.6 / _SwStretch, d * _SwFreq * 2.0) + 19.1));
                    float sv = max(s1 * brA, s2 * brB * 0.92);
                    float aaS = max(fwidth(sv), 1e-4);
                    float crest = smoothstep(_SwThresh - _SwSoft - aaS, _SwThresh + aaS, sv);
                    float trough = 1.0 - smoothstep(0.15, 0.6, max(s1 * (0.4 + 0.6 * brA), s2 * (0.4 + 0.6 * brB)));
                    float swn = lerp(1.0, _SwFar, far) * (1.0 - e);
                    col = lerp(col, _SwTroughColor.rgb, saturate(trough * _SwTrough * swn));
                    col += _LightColor.rgb * (smoothstep(_SwThresh - 0.35, _SwThresh, sv) * _SwHalo * swn);
                    col += _LineColor.rgb * (_SwGain * crest * _SwAmount * swn);   // additive light (it131), not an opaque slab
                }
                // it122 sun-glitter: tiny round / short-dash glints that twinkle, fixed pixel size, density falling with distance
                float2 gq = float2(q.x, q.y * 0.8) * _SparkleFreq; float2 gc = floor(gq); float2 gf = frac(gq);
                float gh = BWK_Hash21(gc + 3.7), gh2 = BWK_Hash21(gc + 9.1), gh3 = BWK_Hash21(gc + 17.3);
                float2 gpx = max(fwidth(gq), 1e-4);
                float2 gd = (gf - (0.2 + 0.6 * float2(gh2, gh3))) / gpx;
                float dash = lerp(1.0, 0.45, step(0.6, gh2));
                float gr = length(gd * float2(dash, 1.0));
                float band = saturate(0.15 + 0.5 * vary + 0.3 * patchy + 1.6 * halo);   // glitter clusters on the light lines
                band = w3band >= 0.0 ? w3band : band;   // water3: glints cluster on the bright lines
                float dens = _SparkleDensity * lerp(1.0, 0.2, saturate(dist / _SparkleFar)) * band;
                float tw = saturate(0.35 + 0.65 * sin(t * (2.5 + gh2 * 6.0) + gh3 * 40.0));
                float spk = (1.0 - smoothstep(_SparkleSize * 0.4, _SparkleSize, gr)) * step(gh, dens) * tw * (1.0 - e * 0.6);
                col += _LineColor.rgb * (spk * _SparkleAmount);
                // p4 (I6, owner pass 4 b): near-only white froth streaks stretched along the flow + broken wavelet highlights (0 = off = old look)
                if (_FrothAmount > 0.001 || _WaveletAmount > 0.001)
                {
                    float nearK = 1.0 - smoothstep(_FrothNear0, _FrothNear1, dist);
                    float2 fq = float2(q.x * _FrothLat + w2 * 0.6, q.y * _FrothAlong + 31.0);
                    float fn = BWK_ValueNoise(fq) * 0.7 + BWK_ValueNoise(fq * float2(2.1, 1.7) + 9.0) * 0.3;
                    float fr0 = abs(fn - 0.5);
                    float fw = _FrothWidth + fwidth(fr0) * 0.8;
                    float fl = 1.0 - smoothstep(fw * 0.35, fw, fr0);
                    float fb = smoothstep(0.38, 0.66, BWK_ValueNoise(float2(q.x * 1.7 + 5.0, q.y * _FrothBreakFreq + 61.0)));
                    col = lerp(col, _FrothColor.rgb, saturate(fl * fb * nearK * _FrothAmount * (1.0 - e * 0.5)));
                    float2 wq = float2(q.x * _WaveletLat + 13.0, q.y * _WaveletAlong + w1 * 1.4);
                    float wn = BWK_ValueNoise(wq) * 0.65 + BWK_ValueNoise(wq * 2.3 + 4.0) * 0.35;
                    float wr = abs(wn - 0.55);
                    float ww = _WaveletWidth + fwidth(wr) * 0.8;
                    float wl = (1.0 - smoothstep(ww * 0.3, ww, wr)) * smoothstep(0.3, 0.7, BWK_ValueNoise(wq * 0.5 + 77.0));
                    col += lerp(_LightColor.rgb, _LineColor.rgb, 0.5) * (wl * nearK * _WaveletAmount * (1.0 - e * 0.6));
                }
                float f1 = e1, f2 = e2;
                // rippled reflection of the hall
                half3 n = normalize(i.normalWS + float3(w1, 0, w2) * (_Ripple * 0.35) + float3(f1 - 0.5, 0, f2 - 0.5) * (_Ripple * 0.08));
                half fr = BWK_Fresnel(n, v, 4.0);
                col += GlossyEnvironmentReflection(reflect(-v, n), 0.2, 1.0) * (_Reflect * (0.15 + fr));
                col *= _Gain;
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
