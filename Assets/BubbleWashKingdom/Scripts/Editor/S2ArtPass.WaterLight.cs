using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Unity.Cinemachine;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BubbleWash.EditorTools
{
    /// <summary>
    /// bp_C WATER + LIGHT + NEON (owner 2026-11-28 06:00 annotated blueprint): P1.4 curved water route, P3.6 glossy water and
    /// rails, P5.4 reflective water and rails, P4.5 water silhouette, P3.5 organic splash crowns (look only, the lead's art05
    /// crowns stay the base), P2.5 / P5.3 / P6.4 neon stars, P4.4 coloured light. Runs AFTER the lead's base steps and edits only
    /// in-memory CLONES (Swap) + per-renderer variants (registered in cloneOf with key = value, so -bwkSave persists them and no
    /// Swap maps them back); .mat assets and the main scene are never written.
    /// Measured before (art06_base, ORIGINAL vs art05): water too pale / grey and the same turquoise-azure everywhere (ORIGINAL:
    /// saturated turquoise at the hall 0.50 s, saturated blue-cyan with bright highlights at the door 3.00 s, a DEEPER saturated
    /// blue with long white highlights after the door 5-14 s: later water body #4889b3-#5186bc S .6-.7 V50 .70 vs ours #67a4ca
    /// S .51 V .79); a broad lavender band on the rail bank beside the water (the bank's clear-coat probe reflection of the
    /// lavender drum, ORIGINAL = hot pink with white streaks); splash crowns lavender-white (hue 292 / S 10 % vs ORIGINAL blue-white
    /// 204 / 18 %); cyan stars white-hot (V 99 / S 38 vs 88 / 55), yellow stars lemon (hue 57 vs 46).
    /// </summary>
    public static partial class S2ArtPass
    {
        static string WLSrc(Material m) => m == null ? "" : (srcOf.TryGetValue(m, out var s) ? s : m).name;

        /// <summary>A per-renderer variant of an (already edited) clone; registered as its own key in cloneOf so SaveIsolated
        /// persists it and a later Swap on the source never replaces it.</summary>
        static Material WLVariant(Material from, string name)
        {
            var v = new Material(from) { name = name };
            cloneOf[v] = v;
            return v;
        }

        // R2 pixels around the rail banks / water / chevron (which surface is the lavender band beside the water?)
        static readonly (string tag, int u, int v)[] WLPickPixels =
        {
            ("bankR lavender", 960, 660), ("bankR upper", 1040, 590), ("bankR low", 1000, 712), ("waterR", 830, 620),
            ("bankL", 120, 640), ("bankL low", 60, 705), ("laneC", 700, 700), ("chevron L", 400, 650), ("splash R", 900, 560),
        };

        static void WLPick(Ctx c)
        {
            S2v1TestScene.PoseR2(c.runner, c.cam);
            var cam = c.cam;
            float aspect = cam.aspect;
            cam.aspect = 1280f / 720f;
            var cands = Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(r => r.enabled && r.gameObject.activeInHierarchy && r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null).ToList();
            foreach (var (tag, u, v) in WLPickPixels)
            {
                var ray = cam.ViewportPointToRay(new Vector3(u / 1280f, 1f - v / 720f, 0f));
                float best = float.MaxValue; string hit = "-";
                foreach (var r in cands)
                {
                    if (!r.bounds.IntersectRay(ray, out float bd) || bd > best) continue;
                    var mesh = r.GetComponent<MeshFilter>().sharedMesh;
                    var l2w = r.transform.localToWorldMatrix;
                    using (var ro = Mesh.AcquireReadOnlyMeshData(mesh))
                    {
                        var md = ro[0];
                        var va = new NativeArray<Vector3>(md.vertexCount, Allocator.Temp);
                        md.GetVertices(va);
                        bool hasUv = md.HasVertexAttribute(VertexAttribute.TexCoord0);
                        var ua = new NativeArray<Vector2>(hasUv ? md.vertexCount : 0, Allocator.Temp);
                        if (hasUv) md.GetUVs(0, ua);
                        for (int s = 0; s < md.subMeshCount; s++)
                        {
                            var desc = md.GetSubMesh(s);
                            if (desc.topology != MeshTopology.Triangles) continue;
                            var ia = new NativeArray<int>(desc.indexCount, Allocator.Temp);
                            md.GetIndices(ia, s, true);
                            for (int t = 0; t + 2 < ia.Length; t += 3)
                            {
                                Vector3 a = l2w.MultiplyPoint3x4(va[ia[t]]), b = l2w.MultiplyPoint3x4(va[ia[t + 1]]), cc = l2w.MultiplyPoint3x4(va[ia[t + 2]]);
                                if (RayTri(ray, a, b, cc, out float d) && d < best)
                                {
                                    best = d;
                                    var mats = r.sharedMaterials;
                                    string uvs = hasUv ? string.Format(IC, " uv0 ({0:0.00},{1:0.0})", ua[ia[t]].x, ua[ia[t]].y) : "";
                                    hit = string.Format(IC, "{0} | sub {1} | {2} | {3:0.0} m{4}", TPath(r.transform), s, s < mats.Length && mats[s] ? mats[s].name : "-", d, uvs);
                                }
                            }
                            ia.Dispose();
                        }
                        ua.Dispose();
                        va.Dispose();
                    }
                }
                c.log.AppendLine($"  wl pick {tag,-15} ({u},{v}): {hit}");
            }
            cam.aspect = aspect;
        }

        // ------------------------------------------------------------------------------------------------ P1.4 P3.6 P5.4 P4.5 water
        /// <summary>One water look per section on the EXISTING slide chunks (Slide_NN = 30 m each from 0 m): V1 (Slide_00 / 01)
        /// keeps the S2 door zone (29-52 m) and the hall look outside it; V2 (Slide_02+) continues V1's outside look at 60 m and
        /// fades (8 m, BWK_Water zone fade) into the deep saturated blue of the ORIGINAL 5-14 s. Zone-independent values are
        /// identical in V1 and V2, so the two chunks meet without a seam.</summary>
        [ArtStep("wl_water")]
        static void WLWater(Ctx c)
        {
            WLPick(c);
            Swap("wl water", m => Named(m, "M_Water"), m =>
            {
                // zone-independent: less grazing probe reflection (the lavender drum turned the lane grey-lilac), a little more self
                // glow + red absorption (saturated blue / cyan body), more trough / crest contrast and light through the crests
                // (ORIGINAL: dark saturated body + bright highlights: V10 .53-.68 / V90 .97-.99 vs ours .72-.77 / .82-.94), a wider
                // cyan light pool around the chevrons (ORIGINAL 3.00 s: the water glows cyan around the arrow)
                F(m, "_FresnelBoost", 0.18f); F(m, "_ReflectBoost", 0.30f); F(m, "_Glow", 0.22f); F(m, "_Absorb", 0.85f);
                F(m, "_DepthContrast", 0.85f); F(m, "_Translucency", 0.40f); F(m, "_ChevronGlow", 0.55f);
                C(m, "_ShallowColor", "#16A4E2"); C(m, "_TurquoiseColor", "#2CBCEA"); F(m, "_PatchAmount", 0.46f);
                // S2 door zone (R2 / rig): richer blue-cyan, saturated reflection tint (ORIGINAL lane #4ac2e5 S .68 vs ours #64a6d4 S .54);
                // bp_C_1 -> 2: still milky (soft foam streaks .9 = wide whitish bands over the whole lane) -> half the foam bands,
                // deeper saturated troughs, a slightly more cyan lock (ORIGINAL lane hue 197-204)
                C(m, "_DeepColor", "#0558D8"); C(m, "_CrestColor", "#20B4F4"); C(m, "_ReflectTint", "#5CB4FF");
                F(m, "_FoamStreaks", 0.55f); F(m, "_HueTarget", 208f);
                // hall 0-26 m (P1 ORIGINAL turquoise 195 / 56 / 86 vs art05 196 / 44 / 86): more saturated turquoise, less milky
                // (bp_C_1: turquoise 44 % sat unchanged -> stronger)
                C(m, "_OutDeepColor", "#067ED0"); C(m, "_OutCrestColor", "#14C8F0"); C(m, "_OutReflectTint", "#4CD4FF");
                F(m, "_OutNearBrighten", 0.04f); F(m, "_OutFlowLines", 0.34f); F(m, "_OutHueTarget", 200f);
            }, c.log);
            Material v1 = null;
            var slots = new List<(Renderer r, int slot, int k)>();
            foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null || WLSrc(mats[i]) != "M_Water") continue;
                    v1 = mats[i];
                    int k = -1;
                    var n = r.gameObject.name;
                    if (n.StartsWith("Slide_") && !int.TryParse(n.Substring(6), NumberStyles.Integer, IC, out k)) k = -1;
                    slots.Add((r, i, k));
                }
            }
            if (v1 == null) { c.log.AppendLine("  wl water: no M_Water slot - skipped"); return; }
            var v2 = WLVariant(v1, "M_Water_deep_wl");
            void CopyC(string to, string from) { if (v1.HasProperty(from) && v2.HasProperty(to)) v2.SetColor(to, v1.GetColor(from)); }
            void CopyF(string to, string from) { if (v1.HasProperty(from) && v2.HasProperty(to)) v2.SetFloat(to, v1.GetFloat(from)); }
            // inside V2's zone (< 60 m, fading out by 68 m) = V1's outside look, so the chunk border at 60 m is seamless
            CopyC("_DeepColor", "_OutDeepColor"); CopyC("_CrestColor", "_OutCrestColor"); CopyC("_CausticColor", "_OutCausticColor");
            CopyC("_ReflectTint", "_OutReflectTint"); CopyF("_NearBrighten", "_OutNearBrighten"); CopyF("_FlowLines", "_OutFlowLines");
            CopyF("_FoamStreaks", "_OutFoamStreaks"); CopyF("_HueTarget", "_OutHueTarget"); CopyF("_HueLockLow", "_OutHueLockLow");
            CopyF("_HueLowStart", "_OutHueLowStart"); CopyF("_GlossLines", "_OutGlossLines"); CopyF("_StreakAmount", "_OutStreakAmount");
            F(v2, "_S2ZoneStart", -10000f); F(v2, "_S2ZoneEnd", 60f); F(v2, "_S2ZoneFade", 8f);
            // after the door (ORIGINAL 5.00 / 7.50 / 10.00 / 14.00 s water #448cbe / #5186bc / #4889b3, hue 205-216, S .6-.7,
            // V50 .67-.75, bright highlights 25-40 %): deeper saturated blue troughs, azure crests, blue (not cyan) reflections,
            // the lit lane hue-locked to the original's blue on both sides (linear hue 222 ~ sRGB 212), long glossy crest
            // highlights + a few soft foam streaks along the flow (P5.4 "long highlights ... deep blue water")
            // bp_C_1 measured: C2 deep-blue class 5.8 -> 9.9 % (ORIGINAL 25.4, hue 232 vs 228 = right hue, V 70 vs 55 = still light),
            // gameplay 04 / 07 = blue with many white lines -> a little deeper body, fewer gloss lines, some turquoise kept (low lock .7)
            C(v2, "_OutDeepColor", "#093FA6"); C(v2, "_OutCrestColor", "#2E88DA"); C(v2, "_OutReflectTint", "#5C9CFF");
            C(v2, "_OutCausticColor", "#6AAEFF"); F(v2, "_OutHueTarget", 222f); F(v2, "_OutHueLockLow", 0.7f); F(v2, "_OutHueLowStart", 172f);
            F(v2, "_OutNearBrighten", 0f); F(v2, "_OutGlossLines", 0.55f); F(v2, "_OutStreakAmount", 0.25f); F(v2, "_OutFoamStreaks", 0.25f);
            int n1 = 0, n2 = 0;
            var info = new List<string>();
            foreach (var (r, slot, k) in slots)
            {
                var mats = r.sharedMaterials;
                if (k >= 2) { mats[slot] = v2; r.sharedMaterials = mats; n2++; }
                else n1++;
                string range = "";
                var mf = r.GetComponent<MeshFilter>();
                if (mf != null && mf.sharedMesh != null)
                {
                    try
                    {
                        var uv = mf.sharedMesh.uv;
                        if (uv != null && uv.Length > 0) range = string.Format(IC, " d {0:0}-{1:0} m", uv.Min(q => q.y) * 4f, uv.Max(q => q.y) * 4f);
                    }
                    catch (System.Exception) { range = " (mesh not readable)"; }
                }
                info.Add($"{r.gameObject.name}{range}{(k >= 2 ? " deep" : "")}");
            }
            c.log.AppendLine($"  wl water: V1 {v1.name} on {n1} slots, V2 {v2.name} on {n2} slots: {string.Join("; ", info)}");
        }

        // ------------------------------------------------------------------------------------------------ P3.6 P5.4 rails
        [ArtStep("wl_rails")]
        static void WLRails(Ctx c)
        {
            // the bank beside the water (M_RailBand_r8 UV.x 0 = hot pink ColorA) rendered as a broad pale LAVENDER band: its
            // clear-coat probe reflection (x1.6 at grazing angles) mirrors the lavender drum. ORIGINAL 3.00 / 7.50 / 10.00 s =
            // saturated hot-pink candy rails with long white highlight streaks -> half the clear coat, more pink self light,
            // stronger long racing highlights (the golden-orange stripe = the original's "pink / gold rails" stays)
            // bp_C_1 / 2 (streaks 2.3 / 2.1, clear coat .85 / 1.05): the PICK showed the lavender band is the WATER's outer third, and
            // the stronger streaks drew crisp thin white lines over the rails (ORIGINAL = SOFT broad highlights) -> mild version
            Swap("wl rail bank", m => Named(m, "M_RailBand_r8"), m =>
            {
                C(m, "_ColorA", "#FF3E98"); F(m, "_ReflectBoost", 1.1f); F(m, "_Glow", 0.32f); F(m, "_StreakAmount", 1.9f);
            }, c.log);
            Swap("wl rail tube", m => Named(m, "M_RailTube_r8"), m => { F(m, "_ReflectBoost", 1.3f); F(m, "_StreakAmount", 1.7f); }, c.log);
            Swap("wl rails hall", m => Named(m, "M_RailPink", "M_RailRainbow"), m => { Mul(m, "_ReflectBoost", 0.6f); Mul(m, "_StreakAmount", 1.3f); }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P3.6 cyan chevrons
        [ArtStep("wl_chevrons")]
        static void WLChevrons(Ctx c)
        {
            // ORIGINAL 3.00 s: ONE glowing saturated cyan chevron (median #a0e1ec S .70 V .93, 55 % of its pixels > .9) whose light
            // spills into the water; ours = a crisp cyan edge around a pale mint fill -> saturated aqua fill (bp_C_1 #74EAF2 x glow .5
            // clipped to a pale white-cyan slab in the front views: C2 chevron S .53 -> .32 vs ORIGINAL .51) -> deeper aqua, base glow
            Swap("wl chevrons", m => Named(m, "M_Arrow"), m =>
            {
                C(m, "_ColorA", "#50DCEC"); F(m, "_Glow", 0.42f); F(m, "_ArrowFillAlpha", 1f);
            }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P3.5 P4.5 splash look
        [ArtStep("wl_splash")]
        static void WLSplash(Ctx c)
        {
            // the lead's art05 milk crowns (shape kept, beside the feet): ORIGINAL splash = BLUE-white (hue 204 / S 18 %), ours
            // lavender-white (292 / 10 %: violet hall light + lavender probe reflection) -> bluer shade / thin film / water bounce,
            // a faintly blue core, less lavender reflection, slightly more see-through thin edges; bright wet glints kept
            // bp_C_1 (#EAF5FF core) measured crowns R2 R #e7ddec hue 274 S .07 / L #e3ecf4 217 / .07 vs ORIGINAL #c8e4ed 202 / .17 and
            // #c8d5e6 222 / .15 = still chalk / lavender white -> a clearly light-blue milk body
            // (bp_C_2 #D6EAFA: crowns still S .07-.08, hue 264-283 - the albedo barely shows through the violet / pink light -> the
            // milk's own light-blue self glow carries the tint, thin edges a little more see-through to the blue water)
            var m = MilkArt();
            C(m, "_ColorA", "#CDE4FA"); C(m, "_ShadowColor", "#7AA4E0"); C(m, "_ColorB", "#50B0F0"); C(m, "_MilkThin", "#84C0F2");
            F(m, "_ReflectBoost", 0.2f); F(m, "_MilkEdgeAlpha", 0.55f); F(m, "_Glow", 0.16f);
            c.log.AppendLine($"  wl splash: {m.name} blue-white (core #CDE4FA, shade #7AA4E0, film #84C0F2, edge alpha .55, reflect .2, glow .16)");
        }

        // ------------------------------------------------------------------------------------------------ P2.5 P5.3 P6.4 P4.4 neon
        [ArtStep("wl_neon")]
        static void WLNeon(Ctx c)
        {
            // cyan tubes white-hot (ORIGINAL V 88 / S 55 vs ours 99 / 38): smaller, cyan-tinted core, fully saturated edge, a little
            // less HDR (the glow step's x2.1 tonemapped them to white)
            // (bp_C_1 x.72: door cyan tube S .33 -> .44 but still V 1.00 vs ORIGINAL S .54 / V .84 -> x.62, smaller core)
            Swap("wl neon cyan", m => Named(m, "M_Neon_Cyan"), m =>
            {
                F(m, "_CoreWhite", 0.12f); C(m, "_CoreColor", "#40EAFF"); F(m, "_EdgeSaturate", 1f); Mul(m, "_Intensity", 0.55f);
            }, c.log);
            // yellow lemon (calibration hue 57 vs ORIGINAL warm golden 46; bp_C_1 tube pixels hue 53 / V 1.00 vs ORIGINAL 24-29 / .88:
            // the glow step's x2.1 tonemaps the orange tube to lemon-white) -> less HDR, orange source, amber core, warmer halo
            Swap("wl neon yellow", m => Named(m, "M_Neon_Yellow"), m =>
            {
                C(m, "_Color", "#FF7A00"); C(m, "_CoreColor", "#FFB850"); F(m, "_CoreWhite", 0.4f); Mul(m, "_Intensity", 0.62f);
            }, c.log);
            Swap("wl star glow door yellow", m => Named(m, "M_StarGlowDoor_Yellow"), m => { C(m, "_Color", "#FF9418"); }, c.log);
            // (bp_C_1 / 2 also raised the tunnel pink star glow x1.3 for P4.4; OWNER 08:12 red mark on the bp_C_1 R2 ceiling = pale
            // lavender + flat, lead: no extra pink haze / glow on the ceiling or upper tunnel -> that boost is DROPPED)
        }

        static void WLMid(Ctx c, string tag)
        {
            string vd = $"{c.outDir}/wl_mid_{tag}";
            Directory.CreateDirectory(vd);
            S2v1TestScene.PoseR2(c.runner, c.cam);
            CaptureTools.Render(c.cam, 1280, 720, $"{vd}/R2_16x9.png");
            S2v1TestScene.PoseRig(c.runner, c.cam, 38.5f, 720f / 1280f);
            CaptureTools.Render(c.cam, 720, 1280, $"{vd}/rig_d38.5_9x16.png");
            c.log.AppendLine($"  wl mid render {vd}");
        }

        // ------------------------------------------------------------------------------------------------ bloom (whole frame)
        [ArtStep("wl_bloom")]
        static void WLBloom(Ctx c)
        {
            // bp_A: the glow step's wide bloom (2.2 / scatter .88) lifts the darkest wall pixels and desaturates the walls; OWNER
            // 08:12 red mark = the upper tunnel reads pale lavender + flat. Back to the OWNER-APPROVED video-grade bloom (05:28:
            // intensity 1.93 / scatter .82), threshold 1.0 kept: halos stay soft, the veil over the upper walls gets thinner.
            WLMid(c, "prebloom");
            foreach (var vol in Object.FindObjectsByType<Volume>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (vol.sharedProfile == null || !vol.sharedProfile.TryGet<Bloom>(out var b)) continue;
                c.log.AppendLine(string.Format(IC, "  wl bloom {0}: threshold {1}, intensity {2} -> 1.93, scatter {3} -> 0.82",
                    vol.name, b.threshold.value, b.intensity.value, b.scatter.value));
                b.intensity.Override(1.93f); b.scatter.Override(0.82f);
            }
        }

        // ------------------------------------------------------------------------------------------------ P6.3 portal radiance
        [ArtStep("wl_portal")]
        static void WLPortal(Ctx c)
        {
            // ORIGINAL 14.00 s: radiant golden rays reaching the bulb ring + many small twinkling gold stars; ours (09_portal /
            // 10_finale) = shorter orange rays over a dark violet field -> longer / brighter golden rays and sparkles, more gold
            // stars (the cream centre is NOT raised: the owner rejected a white sun before; the gold ring itself belongs to bp_A)
            Swap("wl portal rays", m => Named(m, "M_DestRays"), m => { Mul(m, "_Strength", 1.25f); }, c.log);
            Swap("wl portal sparkles", m => Named(m, "M_DestSparkle", "M_DestStarGold"), m => { Mul(m, "_Strength", 1.25f); }, c.log);
        }
    }
}
