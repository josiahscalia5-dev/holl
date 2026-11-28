using System.Collections.Generic;
using System.Globalization;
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
    /// OWNER 2026-11-28 ~09:20 (lead 20325f06): match the ENTIRE purple washer drum of the ORIGINAL 3.00 s frame - structure, not
    /// colour: (1) perforated purple panels with big recessed ovals in columns, (2) broad cobalt inner drum, (3) thick rounded glossy
    /// violet lip with pink highlights, (4) layered outer rim + curved side panels. Measured in the pass-1 scene (live probe): the door
    /// hatch's plain violet lining (DoorHatch sub 0, off-centre: 3.9-4.8 m from the drum axis on the left, 5-6 m on the right) filled
    /// areas 1 / 4 and left a see-through GAP on the right (the far hall wall showed between the 4.2 m mouth drum and the lining).
    /// Selective structural fix on the protected copy only (no gameplay object, collider, camera or path change):
    ///  - DoorPanelRing: a perforated drum panel ring (ruled surface) from 22 % into the hatch lining (the rest of the lining stays as
    ///    the narrow glossy flange) back to the lip, closing the gap; drum-wall UVs (u around, 0.5 = ceiling; v = m.y / 4) so the
    ///    existing BWK/DrumWall shader draws big side-wall ovals (0.9 x 0.46 m, 1.15 m pitch, columns 1 m apart), recessed (parallax
    ///    0.22 m, dark navy-black, countersink lip, AO halo), curved panel seams; floor sector (+-55 deg) left to the slide / foam;
    ///  - DoorLipTube: a thick rounded violet lip (tube r 0.44 m on the band plane, +-128 deg) in glossy BWK/Gold violet with pink
    ///    rim light + soft pink-white glint beads; the flat stretched LedRim band (tun_redx) is hidden.
    /// Use: -bwkSteps "...,tun_redx,drum_struct" in PreviewBatch, or DrumRun / DrumBatch on the saved pass-1 copy (S2v1_Test_tun01.unity
    /// READ only; result saved as Scenes/Private/S2v1_Test_drum01.unity = rollbacks Pass 1 + art07 stay untouched).
    /// </summary>
    public static partial class S2ArtPass
    {
        const float DrumFlangeFrac = 0.22f, DrumPanelBack = -0.2f, DrumPanelArc = 125f, DrumLipTube = 0.44f, DrumLipArc = 128f, DrumStep = 2.5f;
        static readonly List<Material> drumMats = new List<Material>();
        static readonly List<Mesh> drumMeshes = new List<Mesh>();

        static GameObject DrumPiece(string name, Transform parent, Mesh mesh, Material mat)
        {
            var old = parent.Find(name);
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            go.transform.localScale = Vector3.one;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.Off;
            drumMeshes.Add(mesh); newMeshes.Add(mesh);
            return go;
        }

        static Material DrumMat(Material src, string name, System.Action<Material> edit)
        {
            var m = new Material(src) { name = name };
            edit(m);
            drumMats.Add(m); tunMats.Add(m);
            return m;
        }

        [ArtStep("drum_struct")]
        static void DrumStruct(Ctx c)
        {
            var log = c.log;
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var band = all.FirstOrDefault(t => t.name.StartsWith("MouthLedRim_s2"));
            var drumT = all.FirstOrDefault(t => t.name == "MouthDrum_r7_00");
            var hatch = all.FirstOrDefault(t => t.name == "SM_DoorHatch_s2" && t.parent != null && t.parent.name == "HallExtras_r7");
            var hmf = hatch ? hatch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.name == "DoorHatch_LOD0") : null;
            if (band == null || drumT == null || hmf == null) { log.AppendLine("  drum struct: band / MouthDrum_r7_00 / DoorHatch_LOD0 missing - skipped"); return; }
            var o = band.position; var ax = band.forward;
            var up0 = Vector3.ProjectOnPlane(Vector3.up, ax).normalized; var rt0 = Vector3.Cross(up0, ax);
            Vector3 Dir(float deg) { float r = deg * Mathf.Deg2Rad; return up0 * Mathf.Cos(r) + rt0 * Mathf.Sin(r); }
            float AngOf(Vector3 d) => Mathf.Atan2(Vector3.Dot(d, rt0), Vector3.Dot(d, up0)) * Mathf.Rad2Deg;
            float AD(float a, float b) { float d = Mathf.Abs(a - b) % 360f; return d > 180f ? 360f - d : d; }

            // samples about the band axis: the hatch violet lining (sub 0) and the mouth drum near the lip
            var lin = new List<(float a, float al, float r)>();
            { var v = hmf.sharedMesh.vertices; foreach (var i in hmf.sharedMesh.GetIndices(0).Distinct()) { var d = hmf.transform.TransformPoint(v[i]) - o; float al = Vector3.Dot(d, ax); var rd = d - ax * al; lin.Add((AngOf(rd), al, rd.magnitude)); } }
            var dmf = drumT.GetComponent<MeshFilter>(); var drumR = drumT.GetComponent<MeshRenderer>();
            var drm = new List<(float a, float al, float r)>();
            { var v = dmf.sharedMesh.vertices; for (int i = 0; i < v.Length; i++) { var d = dmf.transform.TransformPoint(v[i]) - o; float al = Vector3.Dot(d, ax); if (al < -1.5f || al > 0.5f) continue; var rd = d - ax * al; drm.Add((AngOf(rd), al, rd.magnitude)); } }

            int N = Mathf.RoundToInt(2 * DrumPanelArc / DrumStep) + 1;
            var fAl = new float[N]; var fR = new float[N]; var bR = new float[N]; var ok = new bool[N];
            for (int i = 0; i < N; i++)
            {
                float a = -DrumPanelArc + i * DrumStep;
                var db = drm.Where(s => AD(s.a, a) < 6f).ToList();
                bR[i] = db.Count > 0 ? db.Average(s => s.r) : 4.2f;
                var bin = lin.Where(s => AD(s.a, a) < 6f).ToList();
                if (bin.Count < 6) continue;
                float alMin = bin.Min(s => s.al), alMax = bin.Max(s => s.al);
                float alF = alMin + DrumFlangeFrac * (alMax - alMin);
                var near = bin.Where(s => Mathf.Abs(s.al - alF) < 0.25f).ToList();
                if (near.Count == 0) continue;
                fAl[i] = alF; fR[i] = near.Min(s => s.r) - 0.03f; ok[i] = true;
            }
            int valid = ok.Count(x => x);
            if (valid == 0) { log.AppendLine("  drum struct: no hatch lining samples - skipped"); return; }
            for (int i = 0; i < N; i++) if (!ok[i]) { int j = Enumerable.Range(0, N).Where(k => ok[k]).OrderBy(k => Mathf.Abs(k - i)).First(); fAl[i] = fAl[j]; fR[i] = fR[j]; }
            float[] Smooth(float[] x) { var y = new float[N]; for (int i = 0; i < N; i++) { float s = 0, w = 0; for (int k = -3; k <= 3; k++) { int j = Mathf.Clamp(i + k, 0, N - 1); float ww = 4 - Mathf.Abs(k); s += x[j] * ww; w += ww; } y[i] = s / w; } return y; }
            fAl = Smooth(fAl); fR = Smooth(fR); bR = Smooth(bR);

            // (1) + (4): perforated door panel ring, drum-wall UVs (u = around, 0.5 = ceiling, arc-length corrected; v = m.y / 4)
            const int K = 12; const float MY0 = 43.3f, VT = 4f;
            var verts = new List<Vector3>(); var uvs = new List<Vector2>(); var tris = new List<int>();
            for (int k = 0; k <= K; k++)
            {
                float t = k / (float)K;
                for (int i = 0; i < N; i++)
                {
                    float a = -DrumPanelArc + i * DrumStep;
                    float al = Mathf.Lerp(fAl[i], DrumPanelBack, t);
                    float r = Mathf.Lerp(fR[i], bR[i] - 0.03f, Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t * 1.6f)));
                    verts.Add(o + ax * al + Dir(a) * r);
                    uvs.Add(new Vector2(0.47f - a / 360f * (r / 4.2f), (MY0 + al) / VT));
                }
            }
            for (int k = 0; k < K; k++) for (int i = 0; i < N - 1; i++) { int a0 = k * N + i, b0 = a0 + N; tris.AddRange(new[] { a0, b0, a0 + 1, a0 + 1, b0, b0 + 1 }); }
            var panel = new Mesh { name = "DoorPanelRing_drum01" };
            panel.SetVertices(verts); panel.SetUVs(0, uvs); panel.SetTriangles(tris, 0); panel.RecalculateNormals();
            int mid = N * (K / 2) + N / 2; var pm = verts[mid]; var inward = (o + ax * Vector3.Dot(pm - o, ax)) - pm;
            if (Vector3.Dot(panel.normals[mid], inward) < 0f) { for (int q = 0; q < tris.Count; q += 3) { int s = tris[q]; tris[q] = tris[q + 1]; tris[q + 1] = s; } panel.SetTriangles(tris, 0); panel.RecalculateNormals(); }
            panel.RecalculateTangents(); panel.RecalculateBounds();
            var panelMat = DrumMat(drumR.sharedMaterials[0], "M_DrumWall_drumPanel", m =>
            {
                // ORIGINAL areas 1 / 4: muted blue-violet polished panels, big recessed vertical ovals in columns, curved panel seams
                C(m, "_DoorRampDark", "#140A3C"); C(m, "_DoorRampMid", "#5838B8"); C(m, "_DoorRampCeil", "#4C3CC4"); C(m, "_DoorRampHigh", "#A890F0");
                F(m, "_DoorRampCap", 0.66f); F(m, "_DoorRampDeepBlue", 0f);
                F(m, "_SideZone", 0.08f); F(m, "_SideSlotLength", 0.90f); F(m, "_SideSlotWidth", 0.46f); F(m, "_SideSlotPitch", 1.15f); F(m, "_SideRowPitch", 1.0f);
                F(m, "_SlotVariation", 0.35f); F(m, "_SlotVarPerSlot", 1f); F(m, "_DoorSlotNear", 1f); F(m, "_DoorSlotFar", 1f); F(m, "_DoorSlotAspect", 1f);
                F(m, "_DoorRowSpread", 1f); F(m, "_SeamMargin", 0f); F(m, "_SlotDropout", 0f);
                F(m, "_HoleDepth", 0.22f); F(m, "_InnerWall", 0.4f); F(m, "_HoleDarken", 0.14f); C(m, "_HoleColor", "#04030F"); C(m, "_HoleGlow", "#0A0820");
                F(m, "_GlowChance", 0f); F(m, "_HoleAO", 0.6f); F(m, "_HoleAOWidth", 0.08f); F(m, "_LipWidth", 0.06f);
                F(m, "_DoorPanelCurve", 0.4f); F(m, "_SeamHighlight", 0.15f); C(m, "_SeamColor", "#3A2878");
                F(m, "_SheenStrength", 0.05f); F(m, "_Sparkle", 0f); C(m, "_PinkSpill", "#C050FF"); F(m, "_PinkSpillStrength", 0.15f);
            });
            var parent = drumT.parent;
            DrumPiece("DoorPanelRing_drum01", parent, panel, panelMat);
            var dm = drumR.sharedMaterials; dm[0] = panelMat; drumR.sharedMaterials = dm;   // the drum's own outer zone matches (mostly covered)
            log.AppendLine(string.Format(IC, "  drum panel ring: {0} verts, lining samples {1}/{2}, front along {3:0.00}..{4:0.00} r {5:0.00}..{6:0.00}, back r {7:0.00}..{8:0.00}",
                verts.Count, valid, N, fAl.Min(), fAl.Max(), fR.Min(), fR.Max(), bR.Min(), bR.Max()));

            // (3): thick rounded glossy violet lip (tube arc) + soft pink-white glints; the flat stretched band is hidden
            int NA = Mathf.RoundToInt(2 * DrumLipArc / DrumStep) + 1; const int NS = 20;
            var lv = new List<Vector3>(); var ln = new List<Vector3>(); var luv = new List<Vector2>(); var lt = new List<int>();
            var centres = new List<(Vector3 c, Vector3 d)>();
            for (int i = 0; i < NA; i++)
            {
                float a = -DrumLipArc + i * DrumStep; var d = Dir(a);
                float rdr = 4.2f;
                var db = drm.Where(s => AD(s.a, a) < 6f).ToList(); if (db.Count > 0) rdr = db.Average(s => s.r);
                var cc = o + d * (rdr - 0.03f - DrumLipTube * 0.45f);
                centres.Add((cc, d));
                for (int s = 0; s <= NS; s++)
                {
                    float th = s / (float)NS * Mathf.PI * 2f;
                    var nrm = d * Mathf.Cos(th) + ax * Mathf.Sin(th);
                    lv.Add(cc + nrm * DrumLipTube); ln.Add(nrm); luv.Add(new Vector2(i / (float)(NA - 1), s / (float)NS));
                }
            }
            for (int i = 0; i < NA - 1; i++) for (int s = 0; s < NS; s++) { int a0 = i * (NS + 1) + s, b0 = a0 + NS + 1; lt.AddRange(new[] { a0, a0 + 1, b0, a0 + 1, b0 + 1, b0 }); }
            { var tn = Vector3.Cross(lv[lt[1]] - lv[lt[0]], lv[lt[2]] - lv[lt[0]]); if (Vector3.Dot(tn, ln[lt[0]]) < 0f) for (int q = 0; q < lt.Count; q += 3) { int s = lt[q]; lt[q] = lt[q + 1]; lt[q + 1] = s; } }
            var lip = new Mesh { name = "DoorLipTube_drum01" };
            lip.SetVertices(lv); lip.SetNormals(ln); lip.SetUVs(0, luv); lip.SetTriangles(lt, 0); lip.RecalculateTangents(); lip.RecalculateBounds();
            Material bodySrc = null, sparkSrc = null;
            foreach (var r in band.GetComponentsInChildren<Renderer>(true))
            {
                foreach (var m in r.sharedMaterials) { if (m == null) continue; if (m.name.StartsWith("M_HatchViolet_s2")) bodySrc = m; else if (m.name.StartsWith("M_RimSpark_s2")) sparkSrc = m; }
                r.enabled = false;
            }
            var lipMat = DrumMat(bodySrc, "M_HatchViolet_s2_drumLip", m =>
            {
                // ORIGINAL area 3: thick glossy violet lip, pink rim light, bright streak highlights, darker underside
                C(m, "_MidColor", "#8052E2"); C(m, "_LowColor", "#2A1068"); C(m, "_HighColor", "#FFD2FA"); C(m, "_BandColor", "#C898FF"); C(m, "_RimColor", "#FF86E4");
                F(m, "_EnvReflect", 0.5f); F(m, "_EnvTint", 0.85f); F(m, "_StreakStrength", 2.2f); F(m, "_HighlightSize", 6f); F(m, "_SpecStrength", 2.2f); F(m, "_SpecPower", 40f);
                F(m, "_Contrast", 1.9f); F(m, "_Brightness", 1.12f); F(m, "_Emission", 0.22f); F(m, "_FogAmount", 0.15f); F(m, "_Sparkle", 0f);
            });
            DrumPiece("DoorLipTube_drum01", parent, lip, lipMat);
            var sphGo = GameObject.CreatePrimitive(PrimitiveType.Sphere); var sph = sphGo.GetComponent<MeshFilter>().sharedMesh; Object.DestroyImmediate(sphGo);
            var ci = new List<CombineInstance>();
            for (int i = 0; i < centres.Count; i += 5)
            {
                var (cc, d) = centres[i];
                float a = -DrumLipArc + i * DrumStep; if (Mathf.Abs(a) > 112f) continue;
                var p = cc + (-d * 0.62f - ax * 0.78f).normalized * (DrumLipTube * 1.01f);
                ci.Add(new CombineInstance { mesh = sph, transform = Matrix4x4.TRS(p, Quaternion.identity, Vector3.one * 0.13f) });
            }
            var gl = new Mesh { name = "DoorLipGlints_drum01" }; gl.CombineMeshes(ci.ToArray(), true, true); gl.RecalculateBounds();
            var glMat = DrumMat(sparkSrc, "M_RimSpark_s2_drumLip", m => { C(m, "_Color", "#FF8AE0"); F(m, "_Intensity", 1.8f); F(m, "_CoreWhite", 0.3f); F(m, "_FogAmount", 0.3f); });
            DrumPiece("DoorLipGlints_drum01", parent, gl, glMat);
            log.AppendLine($"  drum lip tube: {lv.Count} verts, {ci.Count} glints; flat band {band.name} hidden");
        }

        public const string DrumScenePath = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_drum01.unity";

        /// <summary>Opens the saved protected pass-1 copy (READ only), applies drum_struct, renders R2 / R2_bg / portrait rig 33.5 / 38.5 / 44
        /// into outDir/new, restores the start state and (save) writes the separate protected copy DrumScenePath (assets Art/S2v1Test/Art/Drum01).</summary>
        public static string DrumRun(string outDir, bool save)
        {
            var log = new StringBuilder();
            log.AppendLine($"S2 DRUM structure pass (lead 20325f06, owner ~09:20): base {TunScenePath} (pass 1), save {save}");
            drumMats.Clear(); drumMeshes.Clear();
            var scene = EditorSceneManager.OpenScene(TunScenePath);
            var runner = Object.FindFirstObjectByType<RunnerController>();
            var cam = Camera.main;
            var brain = cam.GetComponent<CinemachineBrain>();
            bool brainWas = brain && brain.enabled;
            if (brain) brain.enabled = false;
            var rig = Object.FindFirstObjectByType<RunnerCameraRig>(FindObjectsInactive.Include);
            var mascot = S2v1TestScene.MascotRenderers(runner);
            float runnerStart = runner.Distance;
            var runnerPos = runner.transform.position; var runnerRot = runner.transform.rotation;
            var camPos = cam.transform.position; var camRot = cam.transform.rotation; float camFov = cam.fieldOfView;
            Vector3 rigPos = rig ? rig.transform.position : Vector3.zero; Quaternion rigRot = rig ? rig.transform.rotation : Quaternion.identity;
            DrumStruct(new Ctx { runner = runner, cam = cam, log = log, outDir = outDir, mascot = mascot });
            RenderSet(runner, cam, $"{outDir}/new", new[] { 33.5f, 38.5f, 44f }, mascot);
            log.AppendLine($"rendered {outDir}/new");
            if (rig) { rig.aspectOverride = 0f; rig.transform.SetPositionAndRotation(rigPos, rigRot); }
            runner.TeleportTo(runnerStart, 0f);
            runner.transform.SetPositionAndRotation(runnerPos, runnerRot);
            cam.transform.SetPositionAndRotation(camPos, camRot); cam.fieldOfView = camFov;
            if (brain) brain.enabled = brainWas;
            if (save)
            {
                string dir = AssetDir + "/Drum01";
                Directory.CreateDirectory(dir);
                void Persist(Object ob, string path) { if (ob == null || AssetDatabase.Contains(ob)) return; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(ob, path); }
                foreach (var m in drumMeshes) Persist(m, $"{dir}/{m.name}.asset");
                foreach (var m in drumMats) Persist(m, $"{dir}/{m.name}.mat");
                AssetDatabase.SaveAssets();
                if (!EditorSceneManager.SaveScene(scene, DrumScenePath, true)) throw new System.Exception("saving " + DrumScenePath + " failed");
                log.AppendLine($"SAVED protected copy {DrumScenePath} ({drumMats.Count} materials + {drumMeshes.Count} meshes in {dir}); Pass 1 {TunScenePath}, art07 {S2v1TestScene.TestScenePath} and the main scene untouched");
            }
            Directory.CreateDirectory(outDir);
            File.WriteAllText($"{outDir}/summary.txt", log.ToString());
            return log.ToString();
        }

        /// <summary>Batch: Tools/unity_run.sh BubbleWash.EditorTools.S2ArtPass.DrumBatch lead_drum -bwkOut Captures/s2art/drumNN [-bwkSave 1]</summary>
        public static void DrumBatch()
        {
            try { Debug.Log("[BWK] S2 drum pass:\n" + DrumRun(Arg("-bwkOut") ?? "Captures/s2art/drum_batch", Arg("-bwkSave") == "1")); EditorApplication.Exit(0); }
            catch (System.Exception e) { Debug.LogError("[BWK] S2 drum pass failed: " + e); EditorApplication.Exit(1); }
        }
    }
}
