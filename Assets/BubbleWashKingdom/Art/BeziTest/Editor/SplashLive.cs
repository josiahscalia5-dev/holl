// Water / splash VFX artist (2026-11-29, owner 07:05 "lightweight animated 3D splash-crown geometry and particle droplets"):
// SPLASH v2 procedural milk crowns + mesh-particle milk droplets in the protected Bezi test scene ONLY
// (Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity). Touches only the runner's SplashCrowns values / crown meshes and
// the two new droplet ParticleSystems (SplashDropsV2_L / _R under the crown holder). Generator + notes: Captures/studio_1128/waterfx/.
//  - Install: (1) first use only: copies the CURRENT crown meshes + SplashCrowns values to Art/BeziTest/SpecWater/Splash_prev/ (meshes
//    as .asset + splash_prev.json); (2) reads the folder named on line 1 of Captures/studio_1128/waterfx/splash_dir.txt (optional line 2
//    = hero frame for edit-mode stills), loads the .bwkm frames, saves them under Art/BeziTest/SpecWater/Splash_v2/<folder>/ and
//    installs them like S2ArtPass.Splash(); adds / updates the droplet systems; saves the scene.
//  - Revert: restores Splash_prev exactly and removes the droplet systems; saves the scene.
// Edit-mode stills: droplet systems are simulated before a camera renders if they hold no particles (editor only, never in Play Mode).
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using BubbleWash.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace BubbleWash.LeadLive
{
    [InitializeOnLoad]
    public static class SplashLive
    {
        const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string PrevDir = "Assets/BubbleWashKingdom/Art/BeziTest/SpecWater/Splash_prev";
        const string V2Dir = "Assets/BubbleWashKingdom/Art/BeziTest/SpecWater/Splash_v2";
        const string DirFile = "Captures/studio_1128/waterfx/splash_dir.txt";
        const string LogFile = "Captures/studio_1128/waterfx/logs/splash_live.txt";
        const string DropPrefix = "SplashDropsV2_";
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;

        [System.Serializable] class Man { public int frames; public float fps; public string[] L, R; public float[] pivot_L, pivot_R; public string bead; }
        [System.Serializable] class Prev
        {
            public string[] frames, framesRight, crownMesh, mats0, mats1;
            public Vector3[] pos, scale, baseScale; public Quaternion[] rot, baseRotation; public int[] phase; public float fps; public bool[] enabled;
        }

        static readonly List<ParticleSystem> drops = new List<ParticleSystem>();
        static double nextScan;

        static SplashLive()
        {
            RenderPipelineManager.beginCameraRendering += OnCamera;
            EditorSceneManager.sceneOpened += (s, m) => { drops.Clear(); nextScan = 0; };
        }

        static void OnCamera(ScriptableRenderContext ctx, Camera cam)
        {
            if (Application.isPlaying) return;
            if (drops.Count == 0 || drops.Any(p => p == null))
            {
                if (EditorApplication.timeSinceStartup < nextScan) return;
                nextScan = EditorApplication.timeSinceStartup + 2.0;
                drops.Clear();
                drops.AddRange(Object.FindObjectsByType<ParticleSystem>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).Where(p => p.name.StartsWith(DropPrefix)));
            }
            foreach (var p in drops) if (p != null && p.particleCount == 0) p.Simulate(1.6f, true, true);
        }

        static Mesh ReadBwkm(string path)
        {
            var mi = typeof(S2v1TestScene).GetMethod("ReadBwkm", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
            var args = new object[] { path, null };
            return (Mesh)mi.Invoke(null, args);
        }

        static string Rel(string p) => p.Replace('\\', '/');

        static SplashCrowns FindCrowns(out RunnerController runner)
        {
            runner = Object.FindFirstObjectByType<RunnerController>();
            if (runner == null) return null;
            return runner.GetComponentsInChildren<SplashCrowns>(true).FirstOrDefault(c => c.crowns != null && c.crowns.Length >= 2 && c.crowns[0] != null && c.crowns[1] != null);
        }

        static string SaveMeshCopy(Mesh m, string dir)
        {
            if (m == null) return "";
            var p = dir + "/" + m.name + ".asset";
            if (AssetDatabase.LoadAssetAtPath<Mesh>(p) == null) AssetDatabase.CreateAsset(Object.Instantiate(m), p);
            return p;
        }

        static void SavePrev(SplashCrowns sc, StringBuilder log)
        {
            if (File.Exists(PrevDir + "/splash_prev.json")) { log.AppendLine("prev: already saved (kept) " + PrevDir); return; }
            Directory.CreateDirectory(PrevDir);
            AssetDatabase.Refresh();
            var pv = new Prev
            {
                frames = (sc.frames ?? new Mesh[0]).Select(m => SaveMeshCopy(m, PrevDir)).ToArray(),
                framesRight = (sc.framesRight ?? new Mesh[0]).Select(m => SaveMeshCopy(m, PrevDir)).ToArray(),
                crownMesh = sc.crowns.Select(c => SaveMeshCopy(c.sharedMesh, PrevDir)).ToArray(),
                mats0 = sc.crowns.Select(c => c.GetComponent<MeshRenderer>().sharedMaterials.Length > 0 ? AssetDatabase.GetAssetPath(c.GetComponent<MeshRenderer>().sharedMaterials[0]) : "").ToArray(),
                mats1 = sc.crowns.Select(c => c.GetComponent<MeshRenderer>().sharedMaterials.Length > 1 ? AssetDatabase.GetAssetPath(c.GetComponent<MeshRenderer>().sharedMaterials[1]) : "").ToArray(),
                pos = sc.crowns.Select(c => c.transform.localPosition).ToArray(),
                rot = sc.crowns.Select(c => c.transform.localRotation).ToArray(),
                scale = sc.crowns.Select(c => c.transform.localScale).ToArray(),
                enabled = sc.crowns.Select(c => c.GetComponent<MeshRenderer>().enabled).ToArray(),
                baseScale = sc.baseScale, baseRotation = sc.baseRotation, phase = sc.phase, fps = sc.fps,
            };
            File.WriteAllText(PrevDir + "/splash_prev.json", JsonUtility.ToJson(pv, true));
            AssetDatabase.SaveAssets();
            log.AppendLine("prev: saved " + pv.frames.Length + " + " + pv.framesRight.Length + " frames -> " + PrevDir);
        }

        [MenuItem("Bubble Wash/Lead Live/Install Splash Frames (bezi01)")]
        public static void Install()
        {
            var log = new StringBuilder("Install Splash Frames " + System.DateTime.Now.ToString("s") + "\n");
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.path != BeziScene) { log.AppendLine("ABORT: active scene is not bezi01: " + scene.path); return; }
                var sc = FindCrowns(out var runner);
                if (sc == null) { log.AppendLine("ABORT: no SplashCrowns with two crowns on the runner"); return; }
                SavePrev(sc, log);
                var lines = File.ReadAllLines(DirFile).Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();
                string dir = lines[0];
                int hero = lines.Length > 1 ? int.Parse(lines[1], IC) : 3;
                var man = JsonUtility.FromJson<Man>(File.ReadAllText(Path.Combine(dir, "manifest.json")));
                string outDir = V2Dir + "/" + Path.GetFileName(dir.TrimEnd('/', '\\'));
                Directory.CreateDirectory(outDir);
                AssetDatabase.Refresh();
                Mesh Save(string file, string prefix)
                {
                    var m = ReadBwkm(Path.Combine(dir, file));
                    m.name = prefix + Path.GetFileNameWithoutExtension(file);
                    var p = outDir + "/" + m.name + ".asset";
                    var old = AssetDatabase.LoadAssetAtPath<Mesh>(p);
                    if (old != null) { EditorUtility.CopySerialized(m, old); old.name = m.name; EditorUtility.SetDirty(old); Object.DestroyImmediate(m); return old; }
                    AssetDatabase.CreateAsset(m, p);
                    return m;
                }
                var fl = man.L.Select(f => Save(f, "SM_FX_SplashV2_")).ToArray();
                var fr = man.R.Select(f => Save(f, "SM_FX_SplashV2_")).ToArray();
                var bead = Save(string.IsNullOrEmpty(man.bead) ? "bead.bwkm" : man.bead, "SM_FX_SplashV2_");
                AssetDatabase.SaveAssets();

                var mr0 = sc.crowns[0].GetComponent<MeshRenderer>();
                var milk = mr0.sharedMaterials.FirstOrDefault(m => m != null && m.name.StartsWith("M_FX_Milk")) ?? AssetDatabase.LoadAssetAtPath<Material>("Assets/BubbleWashKingdom/Art/S2v1Test/Art/Materials/M_FX_Milk_art.mat");
                var bubble = mr0.sharedMaterials.Length > 1 && mr0.sharedMaterials[1] != null ? mr0.sharedMaterials[1] : AssetDatabase.LoadAssetAtPath<Material>("Assets/BubbleWashKingdom/Art/Materials/M_FX_Bubble.mat");
                var holder = sc.crowns[0].transform.parent;
                var rt = runner.transform;
                var rel = Quaternion.Inverse(holder.rotation) * rt.rotation;
                Vector3 Piv(float[] p) => holder.InverseTransformPoint(rt.TransformPoint(new Vector3(p[0], p[1], p[2])));
                var piv = new[] { Piv(man.pivot_L), Piv(man.pivot_R) };
                int n = fl.Length;
                var phase = new[] { 0, n / 2 };
                for (int i = 0; i < 2; i++)
                {
                    var mf = sc.crowns[i];
                    Undo.RecordObject(mf.transform, "splash v2"); Undo.RecordObject(mf, "splash v2");
                    mf.transform.localPosition = piv[i];
                    mf.transform.localRotation = rel;
                    mf.transform.localScale = Vector3.one;
                    var fam = i == 0 ? fl : fr;
                    mf.sharedMesh = fam[((hero + phase[i]) % n + n) % n];
                    var mr = mf.GetComponent<MeshRenderer>();
                    mr.sharedMaterials = bubble != null ? new[] { milk, bubble } : new[] { milk, milk };
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.receiveShadows = true;
                    mr.enabled = true;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mf.transform);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mf);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mr);
                }
                Undo.RecordObject(sc, "splash v2");
                sc.frames = fl;
                sc.framesRight = fr;
                sc.baseScale = new[] { Vector3.one, Vector3.one };
                sc.baseRotation = new[] { rel, rel };
                sc.phase = phase;
                if (man.fps > 0) sc.fps = man.fps;
                PrefabUtility.RecordPrefabInstancePropertyModifications(sc);
                EditorUtility.SetDirty(sc);
                log.AppendLine(string.Format(IC, "crowns: {0} + {1} frames from {2} -> {3}; hero {4}; holder {5} rel {6}; pivots L {7} R {8}; tris L {9} R {10}; milk {11} bubble {12}",
                    fl.Length, fr.Length, dir, outDir, hero, holder.name, rel.eulerAngles, piv[0].ToString("F3"), piv[1].ToString("F3"),
                    sc.crowns[0].sharedMesh.triangles.Length / 3, sc.crowns[1].sharedMesh.triangles.Length / 3, milk ? milk.name : "-", bubble ? bubble.name : "-"));

                for (int i = 0; i < 2; i++) Drops(holder, i, piv[i], rel, bead, milk, log);
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                drops.Clear(); nextScan = 0;
                log.AppendLine("scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally { Directory.CreateDirectory(Path.GetDirectoryName(LogFile)); File.AppendAllText(LogFile, log + "\n"); Debug.Log("[SPLASH v2] " + log); }
        }

        /// <summary>Round milk droplets per foot: mesh particles (bead sphere, milk material) thrown up / outward / slightly back from the
        /// crown, falling back to the water; local space so they stay with the slide; ~20 alive per foot (mobile budget).</summary>
        static void Drops(Transform holder, int i, Vector3 piv, Quaternion rel, Mesh bead, Material milk, StringBuilder log)
        {
            string name = DropPrefix + (i == 0 ? "L" : "R");
            var t = holder.Find(name);
            if (t == null)
            {
                var go = new GameObject(name);
                Undo.RegisterCreatedObjectUndo(go, "splash v2 drops");
                go.transform.SetParent(holder, false);
                go.AddComponent<ParticleSystem>();
                t = go.transform;
            }
            float sx = i == 0 ? -1f : 1f;
            t.localPosition = piv + rel * new Vector3(sx * 0.30f, 0.12f, 0.12f);
            t.localRotation = rel;
            t.localScale = Vector3.one;
            var ps = t.GetComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.duration = 1f; main.loop = true; main.prewarm = true; main.playOnAwake = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.38f, 0.6f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(1.7f, 2.8f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.028f, 0.062f);
            main.gravityModifier = 0.85f;
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            main.maxParticles = 36;
            main.startColor = Color.white;
            var em = ps.emission; em.enabled = true; em.rateOverTime = 42f;
            var sh = ps.shape; sh.enabled = true; sh.shapeType = ParticleSystemShapeType.Cone; sh.angle = 28f; sh.radius = 0.16f; sh.radiusThickness = 1f;
            sh.rotation = Quaternion.FromToRotation(Vector3.forward, new Vector3(sx * 0.75f, 1.0f, -0.12f).normalized).eulerAngles;
            var sol = ps.sizeOverLifetime; sol.enabled = true; sol.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, 1f, 1f, 0.55f));
            var r = t.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Mesh;
            r.mesh = bead;
            r.sharedMaterial = milk;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = true;
            r.alignment = ParticleSystemRenderSpace.Local;
            r.enableGPUInstancing = true;
            EditorUtility.SetDirty(ps); EditorUtility.SetDirty(r);
            ps.Simulate(1.6f, true, true);
            log.AppendLine(string.Format(IC, "drops {0}: local {1} rate 42 life 0.38-0.6 speed 1.7-2.8 size 0.028-0.062 max 36 -> alive {2}", name, t.localPosition.ToString("F3"), ps.particleCount));
        }

        [MenuItem("Bubble Wash/Lead Live/Revert Splash (bezi01)")]
        public static void Revert()
        {
            var log = new StringBuilder("Revert Splash " + System.DateTime.Now.ToString("s") + "\n");
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.path != BeziScene) { log.AppendLine("ABORT: active scene is not bezi01: " + scene.path); return; }
                var sc = FindCrowns(out var runner);
                if (sc == null) { log.AppendLine("ABORT: no SplashCrowns"); return; }
                if (!File.Exists(PrevDir + "/splash_prev.json")) { log.AppendLine("ABORT: no " + PrevDir + "/splash_prev.json"); return; }
                var pv = JsonUtility.FromJson<Prev>(File.ReadAllText(PrevDir + "/splash_prev.json"));
                Mesh M(string p) => string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Mesh>(p);
                Material Mat(string p) => string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Material>(p);
                sc.frames = pv.frames.Select(M).ToArray();
                sc.framesRight = pv.framesRight.Select(M).ToArray();
                sc.baseScale = pv.baseScale; sc.baseRotation = pv.baseRotation; sc.phase = pv.phase; sc.fps = pv.fps;
                for (int i = 0; i < sc.crowns.Length && i < pv.pos.Length; i++)
                {
                    var mf = sc.crowns[i];
                    mf.transform.localPosition = pv.pos[i]; mf.transform.localRotation = pv.rot[i]; mf.transform.localScale = pv.scale[i];
                    mf.sharedMesh = M(pv.crownMesh[i]);
                    var mr = mf.GetComponent<MeshRenderer>();
                    var m1 = Mat(pv.mats1[i]);
                    mr.sharedMaterials = m1 != null ? new[] { Mat(pv.mats0[i]), m1 } : new[] { Mat(pv.mats0[i]) };
                    mr.enabled = pv.enabled[i];
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mf.transform);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mf);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(mr);
                    EditorUtility.SetDirty(mf); EditorUtility.SetDirty(mr);
                }
                PrefabUtility.RecordPrefabInstancePropertyModifications(sc);
                EditorUtility.SetDirty(sc);
                var holder = sc.crowns[0].transform.parent;
                foreach (var s in new[] { "L", "R" })
                {
                    var t = holder.Find(DropPrefix + s);
                    if (t != null) { Object.DestroyImmediate(t.gameObject); log.AppendLine("removed " + DropPrefix + s); }
                }
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                drops.Clear();
                log.AppendLine("restored " + pv.frames.Length + " + " + pv.framesRight.Length + " frames from " + PrevDir + "; scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally { Directory.CreateDirectory(Path.GetDirectoryName(LogFile)); File.AppendAllText(LogFile, log + "\n"); Debug.Log("[SPLASH v2] " + log); }
        }
    }
}
