using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace BubbleWash.EditorTools
{
    // Lead 33f9a5ce 2026-11-28 (owner 07:40): ONE focused comparison on the EXISTING S2 tunnel walls - Unity's built-in URP Lit and
    // Complex Lit (clear coat) against the custom BWK/DrumWall look. Same meshes, the scene's existing reflection probes, same cameras.
    // URP Lit has no procedural slots, so one slot cell of the custom material is generated as a tileable detail albedo + normal.
    // Clones only (the .mat assets and the main scene are never written). lit_complex re-derives from the custom source.
    public static partial class S2ArtPass
    {
        static readonly Dictionary<Material, Material> litSource = new Dictionary<Material, Material>();
        static Texture2D litSlotAlbedo, litSlotNormal;

        [ArtStep("lit_urp")]
        static void LitUrp(Ctx c)
        {
            LitWalls(c, false);
            string vd = $"{c.outDir}/lit_urp_r2";
            RenderSet(c.runner, c.cam, vd, new[] { 33.5f, 38.5f, 44f }, c.mascot);
            c.log.AppendLine($"  rendered {vd}");
        }

        [ArtStep("lit_complex")]
        static void LitComplex(Ctx c) => LitWalls(c, true);

        static float LitGet(Material m, string p, float d) => m.HasProperty(p) ? m.GetFloat(p) : d;

        static void LitWalls(Ctx c, bool complex)
        {
            var sh = Shader.Find(complex ? "Universal Render Pipeline/Complex Lit" : "Universal Render Pipeline/Lit");
            if (sh == null) { c.log.AppendLine("  lit: URP shader not found"); return; }
            LitSlotTextures();
            var made = new Dictionary<Material, Material>();
            int n = 0;
            foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i]; if (m == null) continue;
                    var custom = litSource.TryGetValue(m, out var orig) ? orig : m;
                    if (custom.shader == null || custom.shader.name != "BWK/DrumWall") continue;
                    if (!made.TryGetValue(custom, out var lit)) { lit = MakeLit(custom, sh, complex); made[custom] = lit; litSource[lit] = custom; }
                    mats[i] = lit; changed = true; n++;
                }
                if (changed) r.sharedMaterials = mats;
            }
            c.log.AppendLine($"  lit {(complex ? "Complex Lit + clear coat" : "URP Lit")}: {n} slots, {made.Count} materials");
        }

        static Material MakeLit(Material src, Shader sh, bool complex)
        {
            var m = new Material(sh) { name = src.name + (complex ? "_complexlit" : "_urplit") };
            Color side = src.HasProperty("_BaseColor") ? src.GetColor("_BaseColor") : new Color(0.45f, 0.30f, 0.80f);
            Color ceil = src.HasProperty("_CeilingColor") ? src.GetColor("_CeilingColor") : side;
            Color baseC = Color.Lerp(side, ceil, 0.4f);
            m.SetColor("_BaseColor", baseC);
            m.SetFloat("_Metallic", Mathf.Max(0.85f, LitGet(src, "_Metallic", 0.75f)));
            m.SetFloat("_Smoothness", Mathf.Max(0.80f, LitGet(src, "_Smoothness", 0.72f)));
            m.SetFloat("_EnvironmentReflections", 1f);
            m.SetFloat("_SpecularHighlights", 1f);
            // one slot cell per tile, at the custom material's own spacing (u = around the drum, v = along it)
            float circ = LitGet(src, "_Circumference", 31.4f), vt = LitGet(src, "_VTile", 4f), pitch = LitGet(src, "_SlotPitch", 0.5f);
            float rows = Mathf.Max(1f, LitGet(src, "_Rows", 4f)), band = LitGet(src, "_BandLength", 2.8333f);
            var tiling = new Vector2(circ / Mathf.Max(0.05f, pitch), vt / Mathf.Max(0.05f, band / rows));
            m.SetTexture("_DetailAlbedoMap", litSlotAlbedo); m.SetTextureScale("_DetailAlbedoMap", tiling);
            m.SetTexture("_DetailNormalMap", litSlotNormal); m.SetFloat("_DetailNormalMapScale", 1f);
            m.SetFloat("_DetailAlbedoMapScale", 1f);
            m.EnableKeyword("_DETAIL_MULX2");
            // the custom shader's small self glow, so unlit bays do not go black
            m.SetColor("_EmissionColor", baseC * LitGet(src, "_Glow", 0.12f) * 0.6f);
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            if (complex)
            {
                m.SetFloat("_ClearCoat", 1f); m.EnableKeyword("_CLEARCOAT");
                m.SetFloat("_ClearCoatMask", 1f); m.SetFloat("_ClearCoatSmoothness", 0.95f);
            }
            return m;
        }

        /// <summary>One rounded slot (68 % of the cell around, 17 % along, bevelled lip) as linear detail albedo (0.5 = neutral)
        /// and a matching normal map.</summary>
        static void LitSlotTextures()
        {
            if (litSlotAlbedo != null) return;
            const int N = 128;
            var h = new float[N * N];
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    float u = (x + 0.5f) / N - 0.5f, v = (y + 0.5f) / N - 0.5f;
                    float hx = 0.34f, hy = 0.085f;                       // capsule half extents (cell units)
                    float qx = Mathf.Max(Mathf.Abs(u) - (hx - hy), 0f);
                    float d = Mathf.Sqrt(qx * qx + v * v) - hy;            // signed distance to the slot edge
                    h[y * N + x] = Mathf.Clamp01(0.5f + d / 0.05f);        // 0 inside the hole, 1 on the plate, soft lip
                }
            var alb = new Texture2D(N, N, TextureFormat.RGBA32, true, true);
            var nrm = new Texture2D(N, N, TextureFormat.RGBA32, true, true);
            var ca = new Color[N * N]; var cn = new Color[N * N];
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    float hv = h[y * N + x];
                    float a = Mathf.Lerp(0.06f, 0.5f, Mathf.SmoothStep(0f, 1f, hv));
                    ca[y * N + x] = new Color(a, a, a, 1f);
                    float dx = h[y * N + (x + 1) % N] - h[y * N + (x + N - 1) % N];
                    float dy = h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x];
                    var n = new Vector3(-dx * 2.5f, -dy * 2.5f, 1f).normalized;
                    cn[y * N + x] = new Color(n.x * 0.5f + 0.5f, n.y * 0.5f + 0.5f, n.z * 0.5f + 0.5f, 1f);
                }
            alb.SetPixels(ca); alb.Apply(true); nrm.SetPixels(cn); nrm.Apply(true);
            litSlotAlbedo = SaveTex(alb, "T_LitTest_SlotDetail", true, false);
            litSlotNormal = SaveTex(nrm, "T_LitTest_SlotNormal", true, true);
        }
    }
}
