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
    /// bp_B MACHINERY + PROPS (owner 2026-11-28 06:00 annotated blueprint): P1.1 striped brush roller, P3.1 fluffy pink door
    /// roller, P3.2 foam banks, P3.3 paw coin, P4.1 / P5.2 / P6.1 laundry chamber windows, P4.2 / P5.1 / P6.2 glass liquid pipes.
    /// Runs AFTER the lead's base steps (roller / foam / bubbles) and edits only in-memory CLONES (Swap), per-renderer material
    /// variants and per-mesh COPIES with re-coloured vertex colours; .mat assets, meshes on disk and the main scene are never
    /// written. Measured before (art06_base): the lead's roller step turned BOTH roller materials solid hot pink, so the hall
    /// roller lost its pink / white / cyan stripes (game today: stripes, but pale grey-blue cyan); coin too bright / pale (V 92 vs
    /// 77 %, S 50 vs 61 %); foam lavender / pink-white (hue 296-335) vs the original's blue-white (190-220); chamber windows: the
    /// interior "sky" renders near white (cream -> pale aqua vertex gradient + glossy glass reflection) vs the original's sky-blue
    /// interior behind a saturated rainbow; the cyan liquid pipe reads as a pale opaque tube.
    /// </summary>
    public static partial class S2ArtPass
    {
        static string MachSrcName(Material m) => m == null ? "" : (srcOf.TryGetValue(m, out var s) ? s : m).name;

        static Color MachLin(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c.linear; }

        /// <summary>Copies every mesh drawn with material <paramref name="srcName"/> once and re-colours the vertex colours of that
        /// slot's submesh through <paramref name="map"/> (null = keep). The copy replaces the mesh on every MeshFilter that used it.</summary>
        static int MachRecolor(string srcName, System.Func<Color[], IEnumerable<int>, Dictionary<int, Color>> map, string tag, StringBuilder log)
        {
            var done = new Dictionary<Mesh, Mesh>();
            int filters = 0, verts = 0;
            foreach (var mf in Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var src = mf.sharedMesh;
                if (src == null) continue;
                var r = mf.GetComponent<MeshRenderer>();
                if (r == null) continue;
                var mats = r.sharedMaterials;
                int slot = -1;
                for (int i = 0; i < mats.Length; i++) if (MachSrcName(mats[i]) == srcName) { slot = i; break; }
                if (slot < 0 || slot >= src.subMeshCount) continue;
                if (!done.TryGetValue(src, out var m))
                {
                    done[src] = null;
                    Color[] cols;
                    try { m = Object.Instantiate(src); cols = m.colors; }
                    catch (System.Exception e) { log.AppendLine($"  {tag} {src.name}: mesh not readable ({e.Message}) - skipped"); continue; }
                    if (cols == null || cols.Length != m.vertexCount) { log.AppendLine($"  {tag} {src.name}: no vertex colours - skipped"); Object.DestroyImmediate(m); continue; }
                    var idx = m.GetIndices(slot).Distinct().ToList();
                    var res = map(cols, idx);
                    if (res.Count == 0) { log.AppendLine($"  {tag} {src.name}: 0 of {idx.Count} slot vertices matched - skipped"); Object.DestroyImmediate(m); continue; }
                    foreach (var kv in res) cols[kv.Key] = kv.Value;
                    m.colors = cols;
                    m.name = src.name + "_" + tag;
                    newMeshes.Add(m);
                    done[src] = m;
                    verts += res.Count;
                    log.AppendLine($"  {tag} {src.name}: {res.Count} of {idx.Count} slot vertices re-coloured");
                }
                if (done[src] == null) continue;
                mf.sharedMesh = done[src];
                filters++;
            }
            log.AppendLine($"  {tag}: {filters} mesh filters use the re-coloured copies ({verts} vertices)");
            return filters;
        }

        // ------------------------------------------------------------------------------------------------ P1.1 P3.1 rollers
        [ArtStep("mach_rollers")]
        static void MachRollers(Ctx c)
        {
            // P1.1 hall roller (SM_BrushRoller_r8, M_RollerFur_r8): the lead's roller step set _UseVertexTint 0 + a hot-pink ramp
            // on BOTH roller materials -> the striped roller became a solid pink fur blob. ORIGINAL 0.50 s: dense stacked bristle
            // discs in HOT PINK / WHITE / SKY-CYAN bands (lavender between). Back to the band vertex colours with the cream ramp
            // that cancels the blue hall light, colour-true self light, pale bristle tips and more strand contrast
            Swap("mach hall roller", m => Named(m, "M_RollerFur_r8"), m =>
            {
                F(m, "_UseVertexTint", 1f);
                C(m, "_RootColor", "#C8BC98"); C(m, "_BaseColor", "#FFFFC6"); C(m, "_TipColor", "#FFFFEC");
                F(m, "_Glow", 0.82f); F(m, "_StrandContrast", 0.8f); F(m, "_AO", 0.42f); F(m, "_Density", 34f);
                C(m, "_RimColor", "#FFF6FA"); F(m, "_RimStrength", 0.32f); F(m, "_RimPower", 2.4f);
            }, c.log);
            // band vertex colours (stored LINEAR, build_hall_assets.py R8_COLS pink #FF74BA / lav #7A4A9A / white #FFF3FA / cyan
            // #7CCFF2): the pale cyan rendered grey-blue -> saturated sky-cyan, hotter pink, clean white, deeper lavender groove
            Color pinkN = MachLin("#FF4A9C"), whiteN = MachLin("#FFF7FB"), cyanN = MachLin("#2EC0F4"), lavN = MachLin("#8A52C8");
            MachRecolor("M_RollerFur_r8", (cols, idx) =>
            {
                var res = new Dictionary<int, Color>();
                foreach (int vi in idx)
                {
                    var q = cols[vi];
                    Color n;
                    if (q.r > 0.75f && q.g > 0.75f && q.b > 0.75f) n = whiteN;                    // white band
                    else if (q.b > q.r && q.g > q.r * 1.6f) n = cyanN;                           // cyan band
                    else if (q.r > 0.7f && q.g < 0.6f * q.r) n = pinkN;                          // pink band
                    else if (q.r < 0.5f && q.b > q.g && q.g < 0.3f) n = lavN;                    // lavender groove
                    else continue;
                    n.a = q.a;
                    res[vi] = n;
                }
                return res;
            }, "bandsx", c.log);

            // P3.1 door roller (SM_RollerFur_s2): colour already close (312 / 58 / 64 vs ORIGINAL 312 / 51 / 62), missing = DISTINCT
            // BRISTLE TIPS: the ORIGINAL's lower edge is a ragged fringe of pointed hot-pink tufts with pale tips hanging over the
            // dark machinery; ours ends in a dark violet mottled underside -> longer drooping pile with per-tuft length variation
            // (ragged fringe), pointier, crisper strand tips, pale-pink tips, less root occlusion
            // (bp_B_1: thinning .8 made the fringe sparser -> back to the lead's .55; the rest kept)
            Swap("mach door roller", m => Named(m, "M_RollerFur_s2"), m =>
            {
                F(m, "_FurLength", 0.76f); F(m, "_Gravity", 0.34f); F(m, "_LenNoise", 0.65f); F(m, "_LenNoiseScale", 0.5f);
                F(m, "_EdgeSoft", 0.12f); F(m, "_AO", 0.34f);
                C(m, "_TipColor", "#FFDCEC"); F(m, "_Glow", 1.0f); F(m, "_RimSelf", 0.3f);
            }, c.log);
            // "above gold side machinery": the housing under the roller is DARK SLATE NAVY in the ORIGINAL (R2 0-200 x 150-230
            // median #494460, hue 251, V .38); ours #73506E (hue 309 mauve, V .45: the glossy paint mirrors the violet drum) ->
            // darker blue paint, matte, so the pink bristle tips and the gold pipe stand out against it
            Swap("mach door machine wall", m => Named(m, "M_DoorMachineBlue_s2"), m =>
            {
                C(m, "_BaseColor", "#1A2242"); F(m, "_Smoothness", 0.3f); F(m, "_Metallic", 0.2f); C(m, "_EmissionColor", "#0A1026");
            }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P3.3 coin
        [ArtStep("mach_coin")]
        static void MachCoin(Ctx c)
        {
            // ORIGINAL 3.00 s coin: deep orange-gold body (measured V 77 % / S 61 %), thick darker amber edge, warm highlight;
            // ours V 92 % / S 50 % = pale yellow with white glare -> deeper amber mid / low, warmer (not white) highlight, a little
            // less specular / glint glare, slightly lower brightness
            Swap("mach coin", m => Named(m, "M_Coin"), m =>
            {
                C(m, "_MidColor", "#E08A14"); C(m, "_LowColor", "#4A1C02"); C(m, "_HighColor", "#FFE09A"); C(m, "_BandColor", "#FFC45A");
                C(m, "_RimColor", "#8A4A0C");
                Mul(m, "_Brightness", 0.88f); Mul(m, "_SpecStrength", 0.75f); Mul(m, "_GlintStrength", 0.75f); F(m, "_Sparkle", 0.7f);
                F(m, "_Contrast", 2.1f);
            }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P3.2 foam banks
        [ArtStep("mach_foam")]
        static void MachFoam(Ctx c)
        {
            // ORIGINAL foam (every page): BLUE-white (hue 190-220 deg) overlapping round bubbles with glossy glints; ours
            // lavender / pink-white (296-335 deg) smooth cloud lumps -> blue-white body and shade, larger visible micro-bubble
            // relief (bump cells ~6 cm instead of ~4.5), more bubble glints (lead foam step: bump 22 / .12, glints .45)
            Swap("mach foam", m => Named(m, "M_Foam_v2", "M_Foam"), m =>
            {
                C(m, "_ColorA", "#F2F8FF"); C(m, "_ShadowColor", "#A4BAE4"); C(m, "_ColorB", "#DEEEFC");
                F(m, "_BumpScale", 16f); F(m, "_BumpStrength", 0.2f); F(m, "_GlintAmount", 0.7f); F(m, "_SpecStrength", 0.8f);
            }, c.log);
            Swap("mach foam shade", m => Named(m, "M_Foam_v2_Shade"), m =>
            {
                C(m, "_ColorA", "#CAD6F2"); C(m, "_ShadowColor", "#8698CC"); C(m, "_ColorB", "#D8E6F8");
                F(m, "_BumpScale", 16f); F(m, "_BumpStrength", 0.2f); F(m, "_GlintAmount", 0.6f);
            }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P4.1 P5.2 P6.1 chambers
        [ArtStep("mach_chambers")]
        static void MachChambers(Ctx c)
        {
            // ORIGINAL 7.5 / 10 / 14 s: the laundry windows show a SKY-BLUE interior behind a saturated rainbow lining, white foam
            // clouds and colourful socks; ours renders the chamber back near white (cream #FFF1E4 -> pale aqua #BDE8F6 vertex
            // gradient x glow .75 + bloom) -> the same gradient in sky blue (bottom saturated cyan-blue, top pale sky), only on
            // the chamber-back vertices of the M_DoorRainbow_r8 slot (rainbow bands / dark drum / water pool keep their colours)
            Color low = MachLin("#3AA8EA"), top = MachLin("#A2D8F6");
            MachRecolor("M_DoorRainbow_r8", (cols, idx) =>
            {
                var sky = idx.Where(vi => cols[vi].r > 0.45f && cols[vi].g > 0.7f && cols[vi].b > 0.7f).ToList();
                var res = new Dictionary<int, Color>();
                if (sky.Count == 0) return res;
                float r0 = sky.Min(vi => cols[vi].r), r1 = sky.Max(vi => cols[vi].r);
                foreach (int vi in sky)
                {
                    float t = r1 > r0 + 1e-3f ? (cols[vi].r - r0) / (r1 - r0) : 0.5f;   // pale aqua (low) -> cream (top)
                    var n = Color.Lerp(low, top, t);
                    n.a = cols[vi].a;
                    res[vi] = n;
                }
                return res;
            }, "skyx", c.log);
            // socks a little more saturated / colour-true (rear stills: the stripes read pastel through the glass)
            Swap("mach door socks", m => Named(m, "M_DoorSock_r8", "M_Sock_r8"), m => { F(m, "_Glow", 0.62f); C(m, "_ColorA", "#FFFFC0"); }, c.log);
        }

        // ------------------------------------------------------------------------------------------------ P4.2 P5.1 P6.2 glass
        [ArtStep("mach_glass")]
        static void MachGlass(Ctx c)
        {
            // P6.2 / P5.1: the ORIGINAL liquid tubes are clear glass with a rich BLUE liquid (bright flowing highlights, deep
            // blue body); ours = pale opaque light-blue tubes (M_PipeWaterCyan #1FC8FF / #9AF6FF x 1.8 tonemaps to pale cyan)
            // (bp_B_1: #0E6EE8 / #6EE2FF x 1.3 + a brighter glass rim read GREYER: 08 pipe #A9CAD5 S .21 -> #ADB7C9 S .14 ->
            // the pipe glass stays as it was, the liquid gets a stronger saturated blue)
            Swap("mach cyan liquid", m => Named(m, "M_PipeWaterCyan"), m =>
            {
                C(m, "_ColorA", "#1070F0"); C(m, "_ColorB", "#4CD2FF"); F(m, "_Intensity", 1.6f); F(m, "_Scale", 2.6f);
            }, c.log);
            // window glass discs (part of the WashDoor LOD meshes): the grazing rear view reflected the bright lavender probe as a
            // white veil over the chamber -> own variant with a weak, tighter reflection so the rainbow interior reads clearly
            Material win = null;
            int n = 0;
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                bool door = false;
                for (var t = r.transform; t != null; t = t.parent) if (t.name.StartsWith("WashDoor_")) { door = true; break; }
                if (!door) continue;
                var mats = r.sharedMaterials;
                bool ch = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (MachSrcName(mats[i]) != "M_Glass") continue;
                    if (win == null)
                    {
                        // bp_B_1 (.45 / alpha .03): interior #C8B1BE -> #B5A1C3 only = the glass still veils it -> nearly clear
                        win = new Material(mats[i]) { name = "M_Glass_window_mach" };
                        F(win, "_Reflectivity", 0.12f); F(win, "_FresnelPower", 5.0f); F(win, "_Alpha", 0.0f); F(win, "_Glow", 0.04f);
                        F(win, "_Iridescence", 0.05f);
                    }
                    mats[i] = win; ch = true; n++;
                }
                if (ch) r.sharedMaterials = mats;
            }
            c.log.AppendLine($"  mach window glass: {n} slots (weak reflection variant)");
        }
    }
}
