using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace BubbleWash.EditorTools
{
    /// <summary>
    /// OWNER 2026-11-28 ~09:45 STRICT ORDER (lead 20325f06) - ONE targeted refinement of the drum01 washer drum, five problems:
    /// (1) oversized elongated slots -> the ORIGINAL's rounded recessed ovals (0.48 x 0.26 m, columns 0.62 m apart, 0.78 m pitch, lit
    ///     countersink edge) on a darker grey-violet inset panel; the panel ring is rebuilt further in (front edge at 48 % of the hatch
    ///     lining) so the wide glossy flange of the original's layered rim returns;
    /// (2) the regularly spaced glint beads on the purple rim are removed;
    /// (3) the rim lip: saturated violet body, darker curved underside, pink-magenta edge reflection, concentrated highlights;
    /// (4) cobalt + deep drum: the lathe-rib streaks (_DoorRibTilt) and the mirrored ring bands (_MirrorRim / _MirrorGold) are off ->
    ///     one broad smooth cobalt metal surface, deep navy shadow ramp, one broad natural cyan sheen;
    /// (5) layered depth: transparent navy contact shadows on the cobalt drum right behind the lip and on the panel in front of it,
    ///     plus a dark groove where the flange meets the perforated panel (URP Unlit transparent strips, fade texture).
    /// Use: DrumRefineRun / DrumRefineBatch on the saved drum01 copy (READ only) -> Scenes/Private/S2v1_Test_drum02.unity
    /// (assets Art/S2v1Test/Art/Drum02); rollbacks drum01, Pass 1, art07 and the main scene stay untouched.
    /// </summary>
    public static partial class S2ArtPass
    {
        public const string Drum2ScenePath = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_drum02.unity";
        static Texture2D drumFade;

        static Mesh DrumPanelMesh(Transform band, Transform drumT, MeshFilter hmf, float flangeFrac, string name, StringBuilder log)
        {
            var o = band.position; var ax = band.forward;
            var up0 = Vector3.ProjectOnPlane(Vector3.up, ax).normalized; var rt0 = Vector3.Cross(up0, ax);
            Vector3 Dir(float deg) { float r = deg * Mathf.Deg2Rad; return up0 * Mathf.Cos(r) + rt0 * Mathf.Sin(r); }
            float AngOf(Vector3 d) => Mathf.Atan2(Vector3.Dot(d, rt0), Vector3.Dot(d, up0)) * Mathf.Rad2Deg;
            float AD(float a, float b) { float d = Mathf.Abs(a - b) % 360f; return d > 180f ? 360f - d : d; }
            var lin = new List<(float a, float al, float r)>();
            { var v = hmf.sharedMesh.vertices; foreach (var i in hmf.sharedMesh.GetIndices(0).Distinct()) { var d = hmf.transform.TransformPoint(v[i]) - o; float al = Vector3.Dot(d, ax); var rd = d - ax * al; lin.Add((AngOf(rd), al, rd.magnitude)); } }
            var dmf = drumT.GetComponent<MeshFilter>();
            var drm = new List<(float a, float al, float r)>();
            { var v = dmf.sharedMesh.vertices; for (int i = 0; i < v.Length; i++) { var d = dmf.transform.TransformPoint(v[i]) - o; float al = Vector3.Dot(d, ax); if (al < -1.5f || al > 0.5f) continue; var rd = d - ax * al; drm.Add((AngOf(rd), al, rd.magnitude)); } }
            int N = Mathf.RoundToInt(2 * DrumPanelArc / DrumStep) + 1;
            var fAl = new float[N]; var fR = new float[N]; var bR = new float[N]; var ok = new bool[N];
            for (int i = 0; i < N; i++)
            {
                float a = -DrumPanelArc + i * DrumStep;
                var db = drm.Where(s => AD(s.a, a) < 6f).ToList(); bR[i] = db.Count > 0 ? db.Average(s => s.r) : 4.2f;
                var bin = lin.Where(s => AD(s.a, a) < 6f).ToList(); if (bin.Count < 6) continue;
                float alMin = bin.Min(s => s.al), alMax = bin.Max(s => s.al); float alF = alMin + flangeFrac * (alMax - alMin);
                var near = bin.Where(s => Mathf.Abs(s.al - alF) < 0.25f).ToList(); if (near.Count == 0) continue;
                fAl[i] = alF; fR[i] = near.Min(s => s.r) - 0.03f; ok[i] = true;
            }
            if (!ok.Any(x => x)) return null;
            for (int i = 0; i < N; i++) if (!ok[i]) { int j = Enumerable.Range(0, N).Where(k => ok[k]).OrderBy(k => Mathf.Abs(k - i)).First(); fAl[i] = fAl[j]; fR[i] = fR[j]; }
            float[] Smooth(float[] x) { var y = new float[N]; for (int i = 0; i < N; i++) { float s = 0, w = 0; for (int k = -3; k <= 3; k++) { int j = Mathf.Clamp(i + k, 0, N - 1); float ww = 4 - Mathf.Abs(k); s += x[j] * ww; w += ww; } y[i] = s / w; } return y; }
            fAl = Smooth(fAl); fR = Smooth(fR); bR = Smooth(bR);
            const int K = 12; const float MY0 = 43.3f, VT = 4f;
            var verts = new List<Vector3>(); var uvs = new List<Vector2>(); var tris = new List<int>();
            for (int k = 0; k <= K; k++)
            {
                float t = k / (float)K;
                for (int i = 0; i < N; i++)
                {
                    float a = -DrumPanelArc + i * DrumStep; float al = Mathf.Lerp(fAl[i], DrumPanelBack, t);
                    float r = Mathf.Lerp(fR[i], bR[i] - 0.03f, Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t * 1.6f)));
                    verts.Add(o + ax * al + Dir(a) * r); uvs.Add(new Vector2(0.47f - a / 360f * (r / 4.2f), (MY0 + al) / VT));
                }
            }
            for (int k = 0; k < K; k++) for (int i = 0; i < N - 1; i++) { int a0 = k * N + i, b0 = a0 + N; tris.AddRange(new[] { a0, b0, a0 + 1, a0 + 1, b0, b0 + 1 }); }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetTriangles(tris, 0); mesh.RecalculateNormals();
            int mid = N * (K / 2) + N / 2; var pm = verts[mid]; var inward = (o + ax * Vector3.Dot(pm - o, ax)) - pm;
            if (Vector3.Dot(mesh.normals[mid], inward) < 0f) { for (int q = 0; q < tris.Count; q += 3) { int s = tris[q]; tris[q] = tris[q + 1]; tris[q + 1] = s; } mesh.SetTriangles(tris, 0); mesh.RecalculateNormals(); }
            mesh.RecalculateTangents(); mesh.RecalculateBounds();
            log.AppendLine(string.Format(IC, "  drum panel mesh {0}: flange {1:0.00} of the lining, front along {2:0.00}..{3:0.00}", name, flangeFrac, fAl.Min(), fAl.Max()));
            return mesh;
        }

        /// <summary>Transparent navy contact-shadow material (URP Unlit, alpha = fade texture x _BaseColor.a).</summary>
        static Material DrumShadowMat(string name, string hex, float alpha)
        {
            if (drumFade == null)
            {
                var tex = new Texture2D(4, 64, TextureFormat.RGBA32, false) { name = "T_DrumShadowFade" };
                for (int y = 0; y < 64; y++) { float a = Mathf.Pow(1f - Mathf.SmoothStep(0f, 1f, y / 63f), 1.6f); for (int x = 0; x < 4; x++) tex.SetPixel(x, y, new Color(1, 1, 1, a)); }
                tex.Apply();
                drumFade = SaveTex(tex, "T_DrumShadowFade");
                if (AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(drumFade)) is TextureImporter ti) { ti.wrapMode = TextureWrapMode.Clamp; ti.SaveAndReimport(); }
                drumFade = AssetDatabase.LoadAssetAtPath<Texture2D>(AssetDatabase.GetAssetPath(drumFade));
            }
            var m = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { name = name };
            ColorUtility.TryParseHtmlString(hex, out var c); c.a = alpha;
            m.SetColor("_BaseColor", c); m.SetTexture("_BaseMap", drumFade);
            m.SetFloat("_Surface", 1f); m.SetFloat("_Blend", 0f); m.SetFloat("_AlphaClip", 0f);
            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha); m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One); m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0f); m.SetFloat("_Cull", 0f);
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.SetOverrideTag("RenderType", "Transparent");
            m.renderQueue = (int)RenderQueue.Transparent;
            drumMats.Add(m); tunMats.Add(m);
            return m;
        }

        static Mesh DrumStripMesh(string name, Vector3 o, Vector3 ax, System.Func<float, Vector3> dir, float rad, float a0, float a1, float arcDeg)
        {
            int N = Mathf.RoundToInt(2 * arcDeg / DrumStep) + 1; const int K = 8;
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            for (int k = 0; k <= K; k++) { float f = k / (float)K; float al = Mathf.Lerp(a0, a1, f); for (int i = 0; i < N; i++) { float a = -arcDeg + i * DrumStep; v.Add(o + ax * al + dir(a) * rad); uv.Add(new Vector2(i / (float)(N - 1), f)); } }
            for (int k = 0; k < K; k++) for (int i = 0; i < N - 1; i++) { int p = k * N + i, q = p + N; t.AddRange(new[] { p, q, p + 1, p + 1, q, q + 1 }); }
            var m = new Mesh { name = name }; m.SetVertices(v); m.SetUVs(0, uv); m.SetTriangles(t, 0); m.RecalculateNormals(); m.RecalculateBounds();
            return m;
        }

        [ArtStep("drum_refine")]
        static void DrumRefine(Ctx c)
        {
            var log = c.log;
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var band = all.FirstOrDefault(t => t.name.StartsWith("MouthLedRim_s2"));
            var drumT = all.FirstOrDefault(t => t.name == "MouthDrum_r7_00");
            var panelT = all.FirstOrDefault(t => t.name == "DoorPanelRing_drum01");
            var lipT = all.FirstOrDefault(t => t.name == "DoorLipTube_drum01");
            var glT = all.FirstOrDefault(t => t.name == "DoorLipGlints_drum01");
            var hatch = all.FirstOrDefault(t => t.name == "SM_DoorHatch_s2" && t.parent != null && t.parent.name == "HallExtras_r7");
            var hmf = hatch ? hatch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.name == "DoorHatch_LOD0") : null;
            if (band == null || drumT == null || panelT == null || lipT == null || hmf == null) { log.AppendLine("  drum refine: drum_struct pieces missing (run drum_struct first) - skipped"); return; }
            var o = band.position; var ax = band.forward;
            var up0 = Vector3.ProjectOnPlane(Vector3.up, ax).normalized; var rt0 = Vector3.Cross(up0, ax);
            Vector3 Dir(float deg) { float r = deg * Mathf.Deg2Rad; return up0 * Mathf.Cos(r) + rt0 * Mathf.Sin(r); }
            var drumR = drumT.GetComponent<MeshRenderer>(); var panelR = panelT.GetComponent<MeshRenderer>(); var lipR = lipT.GetComponent<MeshRenderer>();
            var parent = drumT.parent;

            // (1) + (4 layered rim): panel ring rebuilt further in (wide glossy flange), rounded recessed ovals on a darker inset panel
            var pmesh = DrumPanelMesh(band, drumT, hmf, 0.48f, "DoorPanelRing_drum02", log);
            if (pmesh != null) { panelT.GetComponent<MeshFilter>().sharedMesh = pmesh; drumMeshes.Add(pmesh); newMeshes.Add(pmesh); }
            var dm = drumR.sharedMaterials;
            var panel2 = DrumMat(panelR.sharedMaterial, "M_DrumWall_drumPanel2", m =>
            {
                C(m, "_DoorRampDark", "#100830"); C(m, "_DoorRampMid", "#4E3AA6"); C(m, "_DoorRampCeil", "#4636B8"); C(m, "_DoorRampHigh", "#9C88E0"); F(m, "_DoorRampCap", 0.62f);
                F(m, "_SideSlotLength", 0.48f); F(m, "_SideSlotWidth", 0.26f); F(m, "_SideSlotPitch", 0.78f); F(m, "_SideRowPitch", 0.62f);
                F(m, "_SlotVariation", 0.15f); F(m, "_SlotVarPerSlot", 0f);
                F(m, "_LipWidth", 0.05f); F(m, "_HoleAO", 0.25f); F(m, "_HoleAOWidth", 0.05f); F(m, "_HoleDepth", 0.18f); F(m, "_InnerWall", 0.5f); F(m, "_HoleDarken", 0.1f);
                F(m, "_DoorRibTilt", 0f); F(m, "_DoorPanelCurve", 0.35f); F(m, "_SeamHighlight", 0.3f); C(m, "_SeamColor", "#2A1A60");
                F(m, "_PinkSpillStrength", 0.08f); C(m, "_MirrorRim", "#1A0E40"); C(m, "_MirrorGold", "#3A1E08");
            });
            panelR.sharedMaterial = panel2; dm[0] = panel2;
            // (4) broad smooth cobalt metal: no rib streaks, no mirrored ring bands, deep navy shadows, one broad natural cyan sheen
            dm[1] = DrumMat(dm[1], "M_DrumWall_tunCobalt2", m =>
            {
                C(m, "_DoorRampDark", "#01052A"); C(m, "_DoorRampMid", "#0D34BC"); C(m, "_DoorRampCeil", "#0B3ED6"); C(m, "_DoorRampHigh", "#2C9EFF"); F(m, "_DoorRampCap", 0.48f);
                F(m, "_DoorRibTilt", 0f); C(m, "_MirrorRim", "#000000"); C(m, "_MirrorGold", "#2A1404"); C(m, "_MirrorWall", "#061A66"); C(m, "_MirrorCore", "#0A2A90"); F(m, "_MirrorF0", 0.3f);
                C(m, "_DoorSheenColor", "#1E7AE0"); F(m, "_DoorSheenPower", 16f); C(m, "_BaySheenColor", "#30D0FF"); F(m, "_BaySheen", 0.10f);
            });
            dm[2] = DrumMat(dm[2], "M_DrumWall_tunDeep2", m => { F(m, "_DoorRibTilt", 0f); C(m, "_MirrorRim", "#000000"); C(m, "_MirrorGold", "#2A1404"); C(m, "_DoorRampDark", "#02052E"); });
            drumR.sharedMaterials = dm;
            // (2) + (3): no bead dots; saturated violet lip, darker curved underside, pink-magenta edge reflection, concentrated highlights
            if (glT) foreach (var r in glT.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
            lipR.sharedMaterial = DrumMat(lipR.sharedMaterial, "M_HatchViolet_s2_drumLip2", m =>
            {
                C(m, "_MidColor", "#7A3ED8"); C(m, "_LowColor", "#2A0A5C"); C(m, "_HighColor", "#FFE2FA"); C(m, "_BandColor", "#B87AF6"); C(m, "_RimColor", "#FF5AD0");
                F(m, "_Brightness", 1.05f); F(m, "_Emission", 0.12f); F(m, "_Contrast", 2.2f); F(m, "_SpecStrength", 3.0f); F(m, "_SpecPower", 80f); F(m, "_HighlightSize", 12f);
                F(m, "_StreakStrength", 1.6f); F(m, "_EnvReflect", 0.4f); F(m, "_EnvTint", 0.9f); F(m, "_GlintStrength", 2.5f); F(m, "_ViewGradient", 0.25f);
            });
            // (5) layered depth: contact shadows behind / in front of the lip, dark groove where the flange meets the panel
            const float R = 4.2f;
            DrumPiece("DrumShadowBehindLip_drum02", parent, DrumStripMesh("DrumShadowBehindLip_drum02", o, ax, Dir, R - 0.02f, 0.30f, 1.60f, 128f), DrumShadowMat("M_DrumShadow_back", "#040A30", 0.85f));
            DrumPiece("DrumShadowFrontLip_drum02", parent, DrumStripMesh("DrumShadowFrontLip_drum02", o, ax, Dir, R - 0.045f, -0.30f, -0.95f, 125f), DrumShadowMat("M_DrumShadow_front", "#0A0628", 0.55f));
            var pv = panelT.GetComponent<MeshFilter>().sharedMesh.vertices; int N = Mathf.RoundToInt(2 * DrumPanelArc / DrumStep) + 1; const int GK = 6;
            var gv = new List<Vector3>(); var guv = new List<Vector2>(); var gt = new List<int>();
            for (int k = 0; k <= GK; k++)
            {
                float f = k / (float)GK;
                for (int i = 0; i < N; i++)
                {
                    var p0 = pv[i]; var p1 = pv[N + i]; var p = Vector3.Lerp(p0, p0 + (p1 - p0).normalized * 0.28f, f);
                    var axisPt = o + ax * Vector3.Dot(p - o, ax); p += (axisPt - p).normalized * 0.015f;
                    gv.Add(p); guv.Add(new Vector2(i / (float)(N - 1), f));
                }
            }
            for (int k = 0; k < GK; k++) for (int i = 0; i < N - 1; i++) { int p = k * N + i, q = p + N; gt.AddRange(new[] { p, q, p + 1, p + 1, q, q + 1 }); }
            var groove = new Mesh { name = "DrumFlangeGroove_drum02" }; groove.SetVertices(gv); groove.SetUVs(0, guv); groove.SetTriangles(gt, 0); groove.RecalculateNormals(); groove.RecalculateBounds();
            DrumPiece("DrumFlangeGroove_drum02", parent, groove, DrumShadowMat("M_DrumShadow_groove", "#0A0624", 0.75f));
            log.AppendLine("  drum refine: ovals 0.48 x 0.26 m (pitch 0.78 / 0.62, columns), wide flange, cobalt / deep ribs + ring mirrors off, saturated violet lip, bead dots off, 3 contact-shadow strips");
        }

        /// <summary>Opens the saved drum01 copy (READ only), applies drum_refine, renders R2 / R2_bg / portrait 33.5 / 38.5 / 44 into outDir/new,
        /// restores the start state and (save) writes the separate protected copy Drum2ScenePath (assets Art/S2v1Test/Art/Drum02).</summary>
        public static string DrumRefineRun(string outDir, bool save)
        {
            var log = new StringBuilder();
            log.AppendLine($"S2 DRUM refinement (lead 20325f06, owner ~09:45 strict order): base {DrumScenePath} (drum01), save {save}");
            drumMats.Clear(); drumMeshes.Clear();
            var scene = EditorSceneManager.OpenScene(DrumScenePath);
            var runner = Object.FindFirstObjectByType<RunnerController>();
            var cam = Camera.main; var brain = cam.GetComponent<CinemachineBrain>(); bool brainWas = brain && brain.enabled; if (brain) brain.enabled = false;
            var rig = Object.FindFirstObjectByType<RunnerCameraRig>(FindObjectsInactive.Include);
            var mascot = S2v1TestScene.MascotRenderers(runner);
            float runnerStart = runner.Distance;
            var runnerPos = runner.transform.position; var runnerRot = runner.transform.rotation;
            var camPos = cam.transform.position; var camRot = cam.transform.rotation; float camFov = cam.fieldOfView;
            Vector3 rigPos = rig ? rig.transform.position : Vector3.zero; Quaternion rigRot = rig ? rig.transform.rotation : Quaternion.identity;
            DrumRefine(new Ctx { runner = runner, cam = cam, log = log, outDir = outDir, mascot = mascot });
            RenderSet(runner, cam, $"{outDir}/new", new[] { 33.5f, 38.5f, 44f }, mascot);
            log.AppendLine($"rendered {outDir}/new");
            if (rig) { rig.aspectOverride = 0f; rig.transform.SetPositionAndRotation(rigPos, rigRot); }
            runner.TeleportTo(runnerStart, 0f);
            runner.transform.SetPositionAndRotation(runnerPos, runnerRot);
            cam.transform.SetPositionAndRotation(camPos, camRot); cam.fieldOfView = camFov;
            if (brain) brain.enabled = brainWas;
            if (save)
            {
                string dir = AssetDir + "/Drum02";
                Directory.CreateDirectory(dir);
                void Persist(Object ob, string path) { if (ob == null || AssetDatabase.Contains(ob)) return; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(ob, path); }
                foreach (var m in drumMeshes) Persist(m, $"{dir}/{m.name}.asset");
                foreach (var m in drumMats) Persist(m, $"{dir}/{m.name}.mat");
                AssetDatabase.SaveAssets();
                if (!EditorSceneManager.SaveScene(scene, Drum2ScenePath, true)) throw new System.Exception("saving " + Drum2ScenePath + " failed");
                log.AppendLine($"SAVED protected copy {Drum2ScenePath} ({drumMats.Count} materials + {drumMeshes.Count} meshes in {dir}); drum01 {DrumScenePath}, Pass 1 {TunScenePath}, art07 {S2v1TestScene.TestScenePath} and the main scene untouched");
            }
            Directory.CreateDirectory(outDir);
            File.WriteAllText($"{outDir}/summary.txt", log.ToString());
            return log.ToString();
        }

        /// <summary>Batch: Tools/unity_run.sh BubbleWash.EditorTools.S2ArtPass.DrumRefineBatch lead_drum2 -bwkOut Captures/s2art/drumNN [-bwkSave 1]</summary>
        public static void DrumRefineBatch()
        {
            try { Debug.Log("[BWK] S2 drum refinement:\n" + DrumRefineRun(Arg("-bwkOut") ?? "Captures/s2art/drum_refine_batch", Arg("-bwkSave") == "1")); EditorApplication.Exit(0); }
            catch (System.Exception e) { Debug.LogError("[BWK] S2 drum refinement failed: " + e); EditorApplication.Exit(1); }
        }
    }
}
