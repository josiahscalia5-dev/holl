// Water / rails / foam / chevron look specialist (2026-11-28, staged for the lead; move to
// Assets/BubbleWashKingdom/Art/BeziTest/Editor/ to use). Protected Bezi test scene ONLY
// (Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity).
//
// What it does: clones the slide water (BWK/Water), the slide rail band + tube, the foam banks and the cyan chevrons
// (BWK/Soft) into NEW assets under Art/BeziTest/SpecWater/<name>_spec.mat, sets measured look values and assigns the clones
// to those renderers only. No existing .mat / .shader / .cs asset is edited; no gameplay object, collider, track, camera,
// mascot, light, post profile, tunnel wall / ring / star is touched. "Spec Water Look - Revert" puts the original
// materials back on the same renderers.
//
// MEASURED (python, median of masked pixels; reference = Google Flow 3.00 s 9:16 crop + 0.00 s frame; Unity = bezi01
// portrait rig renders Captures/lead_1128b/base/rig_d33.5-48 + BEZI_play06):
//   water lane   REF #49A6D8 H202 S.66 V.85 (0.00 s #51B0E4 H202 S.65)   UNITY #00C9E7 H189 S1.00 V.91 (R channel clipped to 0)
//   chevron      REF #4AC9E6 H190 S.67 V.90, white-cyan top (S10 .30)   UNITY #00CAE7 H188 S1.00 = same colour as the water
//   rails        REF #DB7AAB / #E181B0 H334 S.43-.45 V.86-.88 (0.00 s #E775B2 H322 S.48)   UNITY #D540C9 H305 S.69-.90
//   foam banks   REF #DAAAD5 / #D8B5E3 H276-309 S.21-.24 V.87-.90 (0.00 s #DFD4EC H257 S.10)   UNITY #E6D5E1 S.04-.06 V.90-.96
// GRADE COMPENSATION: bezi01's PostFX_Art (contrast +18 LogC, saturation +14, Neutral tonemap, LUT_VideoLook_p4 at 0.65)
// was modelled in python (forward model reproduces the current chevron: model #00D0D6 vs measured #00CAE7). The LUT turns
// blue toward cyan and saturates it, so every colour below is the model's INVERSE of the reference target: the raw water
// is a lighter cornflower-azure (#68B3FF family, lit-linear ratio ~0.14 : 0.45 : 1 -> graded ~#55ABDC H202 S.61), the raw
// rails a light rose (#FF86B4 -> graded ~#D16CA3 H327 S.48), the raw foam lavender (#E4CFFA -> graded lilac-white S~.12-.2
// under the violet light) and the chevron fill a pale aqua (#8ADCF4 -> graded ~#85C7DD S.40, edges S~.7).
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.LeadLive
{
    public static class SpecWater
    {
        const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string Parent = "Assets/BubbleWashKingdom/Art/BeziTest";
        const string Folder = Parent + "/SpecWater";
        const string Suffix = "_spec";

        // originals (resolved from the bezi01 scene YAML 2026-11-28) for the revert item
        static readonly Dictionary<string, string> OriginalPath = new Dictionary<string, string>
        {
            { "M_Water_art", "Assets/BubbleWashKingdom/Art/S2v1Test/Art/Materials/M_Water_art.mat" },
            { "M_Water_deep_wl", "Assets/BubbleWashKingdom/Art/S2v1Test/Art/Materials/M_Water_deep_wl.mat" },
            { "M_RailBand_scen01", "Assets/BubbleWashKingdom/Art/S2v1Test/Art/Scen01/M_RailBand_scen01.mat" },
            { "M_RailTube_scen01", "Assets/BubbleWashKingdom/Art/S2v1Test/Art/Scen01/M_RailTube_scen01.mat" },
            { "M_Arrow_art", "Assets/BubbleWashKingdom/Art/S2v1Test/Art/Materials/M_Arrow_art.mat" },
            { "M_Foam_S2_Light", "Assets/BubbleWashKingdom/Art/BeziTest/M_Foam_S2_Light.mat" },
        };

        enum Kind { None, WaterZone, WaterDeep, RailBand, RailTube, Foam, Chevron }

        static List<string> log;
        static HashSet<string> missing;

        [MenuItem("Bubble Wash/Lead Live/Spec Water Look (bezi01)")]
        public static void Apply()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != BeziScene) { Debug.LogError("[SPECWATER] active scene is not bezi01: " + scene.path); return; }
            log = new List<string>();
            missing = new HashSet<string>();
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder(Parent, "SpecWater");

            var made = new Dictionary<Material, Material>();          // source material -> spec clone (shared by all its renderers)
            var counts = new Dictionary<string, int>();
            int renderers = 0;
            foreach (var r in SceneRenderers(scene))
            {
                var area = AreaOf(r.transform);
                if (area == null) continue;
                var mats = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var src = mats[i];
                    if (src == null) continue;
                    var kind = KindOf(area, src);
                    if (kind == Kind.None) continue;
                    if (!made.TryGetValue(src, out var spec))
                    {
                        spec = MakeSpec(src, kind);              // null = wrong _Mode, warned once and left unchanged
                        made[src] = spec;
                    }
                    if (spec == null) continue;
                    if (mats[i] != spec) { mats[i] = spec; changed = true; }
                    string key = spec.name + " (" + kind + ")";
                    counts[key] = (counts.TryGetValue(key, out var c) ? c : 0) + 1;
                }
                if (changed)
                {
                    Undo.RecordObject(r, "Spec Water Look");
                    r.sharedMaterials = mats;
                    if (PrefabUtility.IsPartOfPrefabInstance(r)) PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                    EditorUtility.SetDirty(r);
                    renderers++;
                }
            }
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            foreach (var kv in counts.OrderBy(k => k.Key)) log.Add($"  {kv.Key}: {kv.Value} slots");
            if (missing.Count > 0) log.Add("  properties not in the shader (skipped): " + string.Join(", ", missing.OrderBy(s => s)));
            Debug.Log($"[SPECWATER] applied to {renderers} renderers, {made.Values.Count(v => v != null)} spec materials -> {Folder}\n" + string.Join("\n", log));
        }

        [MenuItem("Bubble Wash/Lead Live/Spec Water Look - Revert (bezi01)")]
        public static void Revert()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != BeziScene) { Debug.LogError("[SPECWATER] active scene is not bezi01: " + scene.path); return; }
            int n = 0;
            var cache = new Dictionary<Material, Material>();
            foreach (var r in SceneRenderers(scene))
            {
                var mats = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i];
                    if (m == null) continue;
                    var p = AssetDatabase.GetAssetPath(m);
                    if (string.IsNullOrEmpty(p) || !p.StartsWith(Folder + "/")) continue;
                    if (!cache.TryGetValue(m, out var orig))
                    {
                        string baseName = BaseName(m.name);
                        orig = OriginalPath.TryGetValue(baseName, out var op) ? AssetDatabase.LoadAssetAtPath<Material>(op) : null;
                        cache[m] = orig;
                    }
                    if (orig == null) { Debug.LogWarning("[SPECWATER] no original for " + m.name + " on " + r.name); continue; }
                    mats[i] = orig; changed = true;
                }
                if (changed)
                {
                    Undo.RecordObject(r, "Spec Water Revert");
                    r.sharedMaterials = mats;
                    if (PrefabUtility.IsPartOfPrefabInstance(r)) PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                    EditorUtility.SetDirty(r);
                    n++;
                }
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log($"[SPECWATER] reverted {n} renderers to their original materials (the _spec assets stay in {Folder})");
        }

        // ------------------------------------------------------------------------------------------------ scene lookup
        static IEnumerable<Renderer> SceneRenderers(UnityEngine.SceneManagement.Scene scene) =>
            scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Renderer>(true));

        /// <summary>"slide" (Environment/Slide/Slide_NN), "foam" (Environment/Foam/...), "chevron" (Environment/DecorChevrons/...
        /// or TrackItems/SM_Chevron/...), else null.</summary>
        static string AreaOf(Transform t)
        {
            if (t.name.StartsWith("Slide_") && t.parent != null && t.parent.name == "Slide" && t.parent.parent != null && t.parent.parent.name == "Environment")
                return "slide";
            for (var a = t; a != null && a.parent != null; a = a.parent)
            {
                var p = a.parent;
                if (a.name == "Foam" && p.name == "Environment") return "foam";
                if (a.name == "DecorChevrons" && p.name == "Environment") return "chevron";
                if (a.name == "SM_Chevron" && p.name == "TrackItems") return "chevron";
            }
            return null;
        }

        static string BaseName(string n) => n.EndsWith(Suffix) ? n.Substring(0, n.Length - Suffix.Length) : n;

        static Kind KindOf(string area, Material m)
        {
            string n = BaseName(m.name);
            string sh = m.shader != null ? m.shader.name : "";
            if (area == "slide")
            {
                if (sh == "BWK/Water") return n.Contains("deep") ? Kind.WaterDeep : Kind.WaterZone;
                if (sh == "BWK/Soft" && n.Contains("RailBand")) return Kind.RailBand;
                if (sh == "BWK/Soft" && n.Contains("RailTube")) return Kind.RailTube;
                return Kind.None;                                  // M_SlideShell (outer hull) stays
            }
            if (area == "foam") return sh == "BWK/Soft" && n.StartsWith("M_Foam") && !n.Contains("Shade") ? Kind.Foam : Kind.None;
            if (area == "chevron") return sh == "BWK/Soft" && n.StartsWith("M_Arrow") ? Kind.Chevron : Kind.None;
            return Kind.None;
        }

        // ------------------------------------------------------------------------------------------------ spec materials
        static Material MakeSpec(Material src, Kind kind)
        {
            float mode = src.HasProperty("_Mode") ? src.GetFloat("_Mode") : -1f;
            if ((kind == Kind.RailBand || kind == Kind.RailTube) && Mathf.Abs(mode - 1f) > 0.1f) { Skip(src, kind, mode); return null; }
            if (kind == Kind.Foam && Mathf.Abs(mode - 5f) > 0.1f) { Skip(src, kind, mode); return null; }
            if (kind == Kind.Chevron && Mathf.Abs(mode - 7f) > 0.1f) { Skip(src, kind, mode); return null; }

            string name = BaseName(src.name) + Suffix;
            var m = new Material(src) { name = name };
            switch (kind)
            {
                case Kind.WaterZone: WaterCommon(m); WaterZoneLook(m); WaterOutsideLook(m, "_Out"); break;
                case Kind.WaterDeep: WaterCommon(m); WaterDeepInside(m); break;
                case Kind.RailBand: RailBand(m); break;
                case Kind.RailTube: RailTube(m); break;
                case Kind.Foam: Foam(m); break;
                case Kind.Chevron: Chevron(m); break;
            }
            string path = Folder + "/" + name + ".mat";
            var existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing == null)
            {
                AssetDatabase.CreateAsset(m, path);
                log.Add($"  created {path} from {AssetDatabase.GetAssetPath(src)}");
                return m;
            }
            if (existing != m)
            {
                EditorUtility.CopySerialized(m, existing);
                existing.name = name;
                EditorUtility.SetDirty(existing);
                Object.DestroyImmediate(m);
            }
            log.Add($"  updated {path} from {AssetDatabase.GetAssetPath(src)}");
            return existing;
        }

        static void Skip(Material src, Kind kind, float mode) =>
            Debug.LogWarning($"[SPECWATER] {src.name}: expected another BWK/Soft _Mode for {kind} (found {mode}) - left unchanged");

        // ---- water (BWK/Water). The lit lane is hue-locked in LINEAR space: linear hue 214 ~ sRGB 200 before the grade,
        //      ~202 after it (the LUT pulls azure toward cyan by ~4-8 deg). Saturation is carried by the body colours, the red
        //      absorption and the reflection tint, so all three are lightened (the grade adds +14 % saturation and +18 contrast).
        static void WaterCommon(Material m)
        {
            // red absorption .85 -> .25: it zeroed the red channel (Unity lane R = 0, REF R = 73/255 = the soft turquoise-blue)
            F(m, "_Absorb", 0.25f);
            // zone-independent body colours (used by both zones): lighter cornflower-azure, REF lane #49A6D8 inverted through
            // the grade = lit-linear 0.14 : 0.45 : 1 -> sRGB #68B3FF family (was #16A4E2 / #2CBCEA = cyan-green under the LUT)
            C(m, "_ShallowColor", "#6AB8F6");
            C(m, "_TurquoiseColor", "#62C0F0");          // slow turquoise variation kept (REF has blue -> turquoise patches)
            // less trough / crest contrast: REF lane V10 .79 / V90 .92 = an evenly light body; Unity troughs went deep cobalt
            F(m, "_DepthContrast", 0.55f);
            F(m, "_Translucency", 0.45f);
            F(m, "_Glow", 0.20f);
            // chevron light pool: .55 -> .30 and a bluer aqua (was #24E0DA H178 = the green-cyan sheet around every arrow;
            // the pool is excluded from the hue lock, so its colour must already be right: #66C4EE -> graded ~H190 S.6)
            F(m, "_ChevronGlow", 0.30f);
            C(m, "_ChevronColor", "#66C4EE");
            // white flowing streaks: REF lane has soft white flow streaks + translucent depth; Unity lane 0-3 % near-white.
            // Only the SOFT foam streaks (p10h, owner-approved type) + soft crest gloss are raised - no thin flow lines
            // (owner 17:35 9A: no harsh repetitive white scratches)
            C(m, "_FoamStreakColor", "#E6F2FF");
            C(m, "_StreakColor", "#EEF8FF");
            C(m, "_ReflectTint", "#8AC4FF");             // was #5CB4FF: a saturated blue reflection tint
            C(m, "_CausticColor", "#A8DAFF");
        }

        static void WaterZoneLook(Material m)
        {
            // S2 door zone (29-52 m = every portrait gameplay frame of S2)
            C(m, "_DeepColor", "#4A9AEC");               // was #0558D8 (deep cobalt, S .98)
            C(m, "_CrestColor", "#8ACCF8");              // was #20B4F4
            F(m, "_HueTarget", 214f);                    // was 208 (graded H189); linear 214 -> graded ~H202
            F(m, "_HueLockLow", 1f);
            F(m, "_HueLowStart", 162f);                  // was 168: also pull the green-cyan 162-170 parts up to azure
            F(m, "_FoamStreaks", 0.72f);                 // was .55 (lead bp_C: .9 = milky bands -> stay below)
            F(m, "_GlossLines", 0.32f);                  // was .10: soft elongated white crest highlights
            F(m, "_StreakAmount", 0.10f);                // was .05
            F(m, "_FlowLines", 0f);
            F(m, "_NearBrighten", 0f);
        }

        // Outside the S2 zone (hall + 55-60 m in V1) and the INSIDE of V2 (< 60 m fade 8 m) must be identical, so the chunk
        // border at 60 m stays seamless (same rule as S2ArtPass.WLWater). REF 0.00 s water path #51B0E4 H202 S.65 = the same
        // azure as 3.00 s, so the outside look moves to the same family with a touch more turquoise (hue 210).
        static void WaterOutsideLook(Material m, string pre)
        {
            C(m, pre + "DeepColor", "#4C9EEA");          // V1 out was #067ED0
            C(m, pre + "CrestColor", "#86D0F6");         // was #14C8F0
            C(m, pre + "ReflectTint", "#86CCFF");        // was #4CD4FF
            C(m, pre + "CausticColor", "#A6E0FF");       // was #7FE9FF
            F(m, pre + "HueTarget", 210f);               // was 200 (graded ~H186 cyan)
            F(m, pre + "HueLockLow", 0.8f);              // was 0 (V1 out): the too-cyan lit water is pulled up as well
            F(m, pre + "HueLowStart", 165f);
            F(m, pre + "NearBrighten", 0.04f);
            F(m, pre + "FlowLines", 0.2f);               // was .34 (thin white lines; owner 9A)
            F(m, pre + "FoamStreaks", 0.45f);            // was 0: soft foam streaks instead
            F(m, pre + "GlossLines", 0.4f);
            F(m, pre + "StreakAmount", 0.2f);
        }

        static void WaterDeepInside(Material m)
        {
            // V2 (Slide_02+): its INSIDE zone (< 60 m) = V1's outside look (prefix "" here, "_Out" on V1); its own _Out values
            // (after-door deep blue, 5-14 s) are kept - only the zone-independent WaterCommon values change there
            WaterOutsideLook(m, "_");
        }

        // ---- rails (BWK/Soft mode 1: UV.x 0 = ColorA at the water line .. ColorC at the tube). REF = broad glossy candy pink
        //      H322-335 S.41-.48 V.86-.95 with soft white highlights; Unity H305 S.69-.90 = violet-magenta: the lavender ColorB
        //      (#B07ADC) in the middle of every band + a strong clear-coat reflection of the violet drum (.75 / .85).
        static void RailBand(Material m)
        {
            C(m, "_ColorA", "#FF86B4");                  // was #F25AAE; graded ~#D16CA3 H327 S.48 (REF #DB7AAB)
            C(m, "_ColorB", "#FF9CC6");                  // was #B07ADC lavender -> lighter pink highlight band
            C(m, "_ColorC", "#F26AA8");                  // was #D8308E
            F(m, "_ReflectBoost", 0.35f);                // was .75: less violet drum mirrored into the pink
            F(m, "_Glow", 0.26f);                        // was .22
            F(m, "_StreakAmount", 0.8f);                 // was .6: more soft white racing highlights
            F(m, "_RimStrength", 0.45f);                 // was .55 (rim = albedo x rim: re-saturates the edge)
        }

        static void RailTube(Material m)
        {
            C(m, "_ColorA", "#FF8EBC");                  // was #F06CB4
            C(m, "_ColorB", "#FFA6CE");                  // was #C894EC lavender
            C(m, "_ColorC", "#EE6AAA");                  // was #C82C94
            F(m, "_ReflectBoost", 0.4f);                 // was .85
            F(m, "_Glow", 0.24f);                        // was .20
            F(m, "_StreakAmount", 0.7f);                 // was .5
            F(m, "_RimStrength", 0.45f);                 // was .6
        }

        // ---- foam banks (BWK/Soft mode 5, FormShade 1 kept). REF 3.00 s lilac-white soap clusters H276-309 S.21-.24 V.87-.90,
        //      V10 .82 (soft shading); Unity S.04-.06, V.90-.96, 50-85 % of pixels blown to white = flat white cotton.
        static void Foam(Material m)
        {
            C(m, "_ColorA", "#E4CFFA");                  // was #FAFAFF; graded lilac-white (model S .09-.12 under white light,
                                                         // ~.15-.2 under the scene's violet light)
            C(m, "_ShadowColor", "#B394DE");             // was #B8BFF0 (grey-blue) -> soft lilac shading (graded ~#C09AD1)
            C(m, "_ColorB", "#F5D0EE");                  // was #F2EBFF: a few faintly pink puffs (REF 3.00 s left bank #DAAAD5)
            F(m, "_Glow", 0.03f);                        // was .08: flat self light removed -> visible puff shading
            F(m, "_SpecStrength", 0.8f);                 // was 1.1: fewer blown highlights
            F(m, "_RimStrength", 0.32f);                 // was .45
            F(m, "_FormShade", 1f);
        }

        // ---- chevrons (BWK/Soft mode 7, two-tone edge path _ArrowEdge > 0). REF one glowing cyan arrow #4AC9E6 S.67 with a
        //      white-cyan top, visibly LIGHTER than the azure water; Unity #00CAE7 S1.00 = the same neon as the water.
        static void Chevron(Material m)
        {
            C(m, "_ColorA", "#8ADCF4");                  // fill, was #50DCEC: graded ~#85C7DD S.40 (pale aqua core)
            C(m, "_ColorB", "#62CCEE");                  // was #1ED2EE
            C(m, "_ColorC", "#4AA8D0");                  // edge band x1.45, was #10C6F0: graded ~H192 S.7 turquoise rim
            F(m, "_Glow", 0.42f);                        // unchanged HDR level (bloom threshold 1.2 keeps the soft glow)
            F(m, "_ArrowEdge", 1.45f);
            F(m, "_ArrowFillAlpha", 0.85f);              // was 1: the azure water shows faintly through the fill
        }

        // ------------------------------------------------------------------------------------------------ helpers
        static void C(Material m, string p, string hex)
        {
            if (!m.HasProperty(p)) { missing.Add(m.shader.name + "." + p); return; }
            if (ColorUtility.TryParseHtmlString(hex, out var c)) m.SetColor(p, c);
            else Debug.LogWarning("[SPECWATER] bad colour " + hex);
        }

        static void F(Material m, string p, float v)
        {
            if (!m.HasProperty(p)) { missing.Add(m.shader.name + "." + p); return; }
            m.SetFloat(p, v);
        }
    }
}
