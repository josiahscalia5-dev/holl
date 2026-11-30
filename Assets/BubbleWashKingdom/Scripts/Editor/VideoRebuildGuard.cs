// Old-scene lockout guard - owner order 2026-11-30 ~18:50 (first owner rule in CLAUDE.md).
//
// The rejected visual foundation (Scenes/Private/S2v1_Test_bezi01.unity and its copies, the 11-26/27 auto-built hall / slide /
// tunnel, the old machinery / track / lighting models, the Echo-2 / Splat2Mesh set and the camera-facing video murals) must never
// enter the new protected visual scene Scenes/Private/BWK_VideoRebuild_S1.unity, which is built from an EMPTY scene plus an
// explicit allow-list of working gameplay objects.
//
// This file adds three guards (none of them deletes or rewrites anything):
//   1. VideoRebuildGuard.Scan(scene): machine-generated deny-list scan of every GameObject, component, serialized reference,
//      mesh, material, texture, prefab source and script in a scene + a presence check of the gameplay systems.
//      Menu: BWK / Video Rebuild Guard / Scan Open Scenes. Reports: Captures/step1_1130/guard/scan/.
//   2. VideoRebuildSaveGuard (AssetModificationProcessor): refuses to save BWK_VideoRebuild_S1.unity while the scan finds denied
//      content (the scene is dropped from the save list and the reason is logged).
//   3. VideoRebuildGuardHooks: every time a rejected scene is opened, the path, mode and the calling stack are written to
//      Logs/video_rebuild_guard.log, so an installer that silently reopens bezi01 is visible with its exact caller.
//
// Deny rules = the built-in list below + Assets/BubbleWashKingdom/Scripts/Editor/VideoRebuildGuard_DenyList.txt (optional).
// Rollback: delete this file (and the deny-list text file); nothing else depends on it.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BubbleWash.EditorTools
{
    public static class VideoRebuildGuard
    {
        public const string GuardedScenePath = "Assets/BubbleWashKingdom/Scenes/Private/BWK_VideoRebuild_S1.unity";
        public const string DenyListFile = "Assets/BubbleWashKingdom/Scripts/Editor/VideoRebuildGuard_DenyList.txt";
        public const string ReportDir = "Captures/step1_1130/guard/scan";
        public const string LogFile = "Logs/video_rebuild_guard.log";

        /// <summary>Set by the allow-list builder while it reads gameplay objects from the main scene (read-only, closed without saving).</summary>
        public static string ImportContext = "";

        // ---------------------------------------------------------------- built-in deny rules (always on)
        static readonly string[] BuiltInDeniedPrefixes =
        {
            "Assets/BubbleWashKingdom/Generated/Level01/",
            "Assets/BubbleWashKingdom/Generated/CurveA_1130/",
            "Assets/BubbleWashKingdom/Generated/EntranceP1_1130/",
            "Assets/BubbleWashKingdom/Art/BeziTest/",
            "Assets/BubbleWashKingdom/Art/Projected/",
            "Assets/BubbleWashKingdom/Art/S2v1Test/",
            "Assets/BubbleWashKingdom/Art/Models/Machinery/",
            "Assets/BubbleWashKingdom/Art/Models/Track/",
            "Assets/BubbleWashKingdom/Art/Models/Lighting/",
            "Assets/BubbleWashKingdom/Prefabs/PF_WashDoor_Master",
            "Assets/BubbleWashKingdom/Art/Models/Props/SM_Foam_",
            "Assets/BubbleWashKingdom/Art/Models/Props/SM_NeonStar",
            "Assets/BubbleWashKingdom/Art/Models/Props/SM_Shirt",
        };

        static readonly string[] BuiltInDeniedScenePrefixes =
        {
            "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test",
            "Assets/BubbleWashKingdom/Scenes/Private/BubbleWash_PortraitReview",
            "Assets/BubbleWashKingdom/Scenes/Test_S5_Shot0825",
        };

        const string BuiltInDeniedNamePattern =
            @"^(Environment|Lighting|PostFX Volume|Hall(_.*|Shell.*|Extras.*)?|Slide(_\d+.*)?|SlideShell.*|Tunnel(_.*)?|HallExtras.*|S1Comp_.*|S2Comp_.*|" +
            @"EchoS1Set.*|Mouth(Wall|Drum).*|ARCH4_.*|LedRim_.*|MarqueeRing.*|RingLight_.*|ReflectionProbe_.*|" +
            @"SM_(DoorHatch|BrushRoller|MouthWall|HallConsole|ControlPanel|Chamber|Agitator|CyanPipe|GoldPipe|Tunnel_Module|Slide_Module|DrumRim|NeonStarTube|Starburst).*|" +
            @"BrushHero.*|ConsoleHero.*|CyanTubeArch.*|MachineTower.*|VideoMural.*|.*S2M_.*|PF_WashDoor.*)$";

        static readonly string[] BuiltInDeniedScripts = { "MuralFaceCamera", "SplineMeshDeformer" };

        /// <summary>Gameplay components that must be present in the new scene (presence check, not a save blocker).</summary>
        public static readonly string[] RequiredGameplay =
        {
            "RunnerController", "SwipeInput", "MascotAnimatorDriver", "TrackPath", "SplineContainer", "TrackItemRegistry", "TrackItem",
            "RunnerCameraRig", "CameraDirector", "CinemachineCamera", "CinemachineBrain", "GameManager", "HUDController", "Animator", "Camera",
        };

        // ---------------------------------------------------------------- rules (built-in + optional text file)
        public sealed class Rules
        {
            public readonly List<string> DeniedPrefixes = new List<string>(BuiltInDeniedPrefixes);
            public readonly List<string> DeniedScenePrefixes = new List<string>(BuiltInDeniedScenePrefixes);
            public readonly HashSet<string> DeniedGuids = new HashSet<string>();
            public readonly List<string> AllowPrefixes = new List<string>();
            public readonly HashSet<string> AllowGuids = new HashSet<string>();
            public readonly HashSet<string> DeniedScripts = new HashSet<string>(BuiltInDeniedScripts);
            public readonly List<Regex> DeniedNames = new List<Regex> { new Regex(BuiltInDeniedNamePattern, RegexOptions.IgnoreCase) };
            public int FileRules;

            public static Rules Load()
            {
                var r = new Rules();
                if (!File.Exists(DenyListFile)) return r;
                foreach (var raw in File.ReadAllLines(DenyListFile))
                {
                    var line = raw.Trim();
                    int hash = line.IndexOf(" #", StringComparison.Ordinal);
                    if (hash >= 0) line = line.Substring(0, hash).Trim();
                    if (line.Length == 0 || line.StartsWith("#")) continue;
                    int colon = line.IndexOf(':');
                    if (colon <= 0) continue;
                    var key = line.Substring(0, colon).Trim().ToLowerInvariant();
                    var val = line.Substring(colon + 1).Trim();
                    if (val.Length == 0) continue;
                    switch (key)
                    {
                        case "prefix": r.DeniedPrefixes.Add(val); break;
                        case "scene": r.DeniedScenePrefixes.Add(val); break;
                        case "guid": r.DeniedGuids.Add(val.ToLowerInvariant()); break;
                        case "allow-prefix": r.AllowPrefixes.Add(val); break;
                        case "allow-guid": r.AllowGuids.Add(val.ToLowerInvariant()); break;
                        case "script": r.DeniedScripts.Add(val); break;
                        case "name": r.DeniedNames.Add(new Regex(val, RegexOptions.IgnoreCase)); break;
                        default: continue;
                    }
                    r.FileRules++;
                }
                return r;
            }

            public bool AssetDenied(string assetPath, out string why)
            {
                why = null;
                if (string.IsNullOrEmpty(assetPath)) return false;
                var guid = AssetDatabase.AssetPathToGUID(assetPath);
                if (!string.IsNullOrEmpty(guid) && AllowGuids.Contains(guid)) return false;
                foreach (var a in AllowPrefixes) if (assetPath.StartsWith(a, StringComparison.OrdinalIgnoreCase)) return false;
                if (!string.IsNullOrEmpty(guid) && DeniedGuids.Contains(guid)) { why = "denied guid " + guid; return true; }
                foreach (var p in DeniedPrefixes)
                    if (assetPath.StartsWith(p, StringComparison.OrdinalIgnoreCase)) { why = "denied path " + p; return true; }
                foreach (var p in DeniedScenePrefixes)
                    if (assetPath.StartsWith(p, StringComparison.OrdinalIgnoreCase)) { why = "denied scene " + p; return true; }
                return false;
            }

            public bool SceneDenied(string scenePath)
            {
                if (string.IsNullOrEmpty(scenePath)) return false;
                foreach (var p in DeniedScenePrefixes)
                    if (scenePath.StartsWith(p, StringComparison.OrdinalIgnoreCase)) return true;
                return false;
            }

            public bool NameDenied(string objectName) => DeniedNames.Any(rx => rx.IsMatch(objectName));
        }

        // ---------------------------------------------------------------- scan
        public sealed class ScanResult
        {
            public bool Pass;
            public string ScenePath = "";
            public string SceneGuid = "";
            public int ObjectCount;
            public int ComponentCount;
            public int ReferenceCount;
            public readonly List<string> Roots = new List<string>();
            public readonly List<string> Hits = new List<string>();
            public readonly List<string> Notes = new List<string>();
            public readonly SortedDictionary<string, List<string>> Gameplay = new SortedDictionary<string, List<string>>();
            public readonly List<string> GameplayMissing = new List<string>();
            public string Report = "";
            public string ReportFile = "";
        }

        static string PathOf(Transform t)
        {
            var sb = new StringBuilder(t.name);
            for (var p = t.parent; p != null; p = p.parent) sb.Insert(0, p.name + "/");
            return sb.ToString();
        }

        public static ScanResult Scan(Scene scene, bool writeFiles)
        {
            var rules = Rules.Load();
            var res = new ScanResult { ScenePath = scene.path ?? "" };
            res.SceneGuid = string.IsNullOrEmpty(scene.path) ? "(unsaved)" : AssetDatabase.AssetPathToGUID(scene.path);
            foreach (var g in RequiredGameplay) res.Gameplay[g] = new List<string>();
            var checkedMaterials = new HashSet<Material>();

            foreach (var root in scene.GetRootGameObjects())
            {
                var all = root.GetComponentsInChildren<Transform>(true);
                res.Roots.Add(root.name + "  (" + all.Length + " objects)");
                foreach (var t in all)
                {
                    var go = t.gameObject;
                    var path = PathOf(t);
                    res.ObjectCount++;
                    if (rules.NameDenied(go.name)) res.Hits.Add("NAME    " + path);
                    if (PrefabUtility.IsPartOfPrefabInstance(go))
                    {
                        var pp = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(go);
                        if (rules.AssetDenied(pp, out var whyP)) res.Hits.Add("PREFAB  " + path + " -> " + pp + "  (" + whyP + ")");
                    }
                    foreach (var c in go.GetComponents<Component>())
                    {
                        if (c == null) { res.Notes.Add("missing script on " + path); continue; }
                        res.ComponentCount++;
                        var typeName = c.GetType().Name;
                        if (res.Gameplay.TryGetValue(typeName, out var list) && list.Count < 6) list.Add(path);
                        if (rules.DeniedScripts.Contains(typeName)) res.Hits.Add("SCRIPT  " + path + " : " + typeName);
                        if (c is Renderer rend)
                            foreach (var m in rend.sharedMaterials)
                                if (m != null && checkedMaterials.Add(m)) CheckMaterial(m, path, rules, res);
                        var so = new SerializedObject(c);
                        var it = so.GetIterator();
                        while (it.Next(true))
                        {
                            if (it.propertyType != SerializedPropertyType.ObjectReference) continue;
                            var o = it.objectReferenceValue;
                            if (o == null) continue;
                            res.ReferenceCount++;
                            var ap = AssetDatabase.GetAssetPath(o);
                            if (!string.IsNullOrEmpty(ap))
                            {
                                if (rules.AssetDenied(ap, out var whyR))
                                    res.Hits.Add("REF     " + path + " : " + typeName + "." + it.propertyPath + " -> " + ap + "  (" + whyR + ")");
                                if (o is Material om && checkedMaterials.Add(om)) CheckMaterial(om, path, rules, res);
                                if (o is GameObject og && rules.NameDenied(og.name))
                                    res.Hits.Add("REFNAME " + path + " : " + typeName + "." + it.propertyPath + " -> asset object " + og.name);
                            }
                            else
                            {
                                Scene os = default;
                                if (o is Component oc && oc != null) os = oc.gameObject.scene;
                                else if (o is GameObject og2 && og2 != null) os = og2.scene;
                                if (os.IsValid() && os != scene)
                                    res.Hits.Add("XSCENE  " + path + " : " + typeName + "." + it.propertyPath + " -> object in " + os.path);
                            }
                        }
                    }
                }
            }

            if (SceneManager.GetActiveScene() == scene)
            {
                var sky = RenderSettings.skybox;
                if (sky != null && rules.AssetDenied(AssetDatabase.GetAssetPath(sky), out var whyS)) res.Hits.Add("SKYBOX  " + AssetDatabase.GetAssetPath(sky) + "  (" + whyS + ")");
                var lda = Lightmapping.lightingDataAsset;
                if (lda != null) res.Notes.Add("lighting data asset: " + AssetDatabase.GetAssetPath(lda));
            }

            foreach (var kv in res.Gameplay) if (kv.Value.Count == 0) res.GameplayMissing.Add(kv.Key);
            res.Pass = res.Hits.Count == 0;
            res.Report = BuildReport(res, rules);
            if (writeFiles) res.ReportFile = WriteReport(res);
            return res;
        }

        static void CheckMaterial(Material m, string ownerPath, Rules rules, ScanResult res)
        {
            var mp = AssetDatabase.GetAssetPath(m);
            if (rules.AssetDenied(mp, out var whyM)) res.Hits.Add("MAT     " + ownerPath + " -> " + mp + "  (" + whyM + ")");
            foreach (var prop in m.GetTexturePropertyNames())
            {
                var tex = m.GetTexture(prop);
                if (tex == null) continue;
                var tp = AssetDatabase.GetAssetPath(tex);
                if (rules.AssetDenied(tp, out var whyT)) res.Hits.Add("TEX     " + ownerPath + " -> " + mp + "." + prop + " -> " + tp + "  (" + whyT + ")");
            }
        }

        static string BuildReport(ScanResult r, Rules rules)
        {
            var sb = new StringBuilder();
            sb.AppendLine("# Video Rebuild Guard scan");
            sb.AppendLine("- time: " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"));
            sb.AppendLine("- scene: " + (string.IsNullOrEmpty(r.ScenePath) ? "(unsaved new scene)" : r.ScenePath) + "   guid: " + r.SceneGuid);
            sb.AppendLine("- RESULT: " + (r.Pass ? "PASS - no denied (old visual) content found" : "FAIL - " + r.Hits.Count + " denied items"));
            sb.AppendLine("- checked: " + r.ObjectCount + " objects, " + r.ComponentCount + " components, " + r.ReferenceCount + " object references");
            sb.AppendLine("- rules: " + rules.DeniedPrefixes.Count + " denied path prefixes, " + rules.DeniedScenePrefixes.Count + " denied scenes, " +
                          rules.DeniedGuids.Count + " denied guids, " + rules.DeniedNames.Count + " name patterns, " + rules.DeniedScripts.Count +
                          " denied scripts (" + rules.FileRules + " from " + DenyListFile + ")");
            sb.AppendLine();
            sb.AppendLine("## Root hierarchy");
            foreach (var x in r.Roots) sb.AppendLine("- " + x);
            sb.AppendLine();
            sb.AppendLine("## Denied hits (" + r.Hits.Count + ")");
            foreach (var h in r.Hits.Take(400)) sb.AppendLine("- " + h);
            if (r.Hits.Count > 400) sb.AppendLine("- ... " + (r.Hits.Count - 400) + " more");
            sb.AppendLine();
            sb.AppendLine("## Gameplay systems present");
            foreach (var kv in r.Gameplay)
                sb.AppendLine("- " + kv.Key + ": " + (kv.Value.Count == 0 ? "MISSING" : string.Join(" | ", kv.Value)));
            if (r.Notes.Count > 0)
            {
                sb.AppendLine();
                sb.AppendLine("## Notes");
                foreach (var n in r.Notes.Take(100)) sb.AppendLine("- " + n);
            }
            return sb.ToString();
        }

        static string WriteReport(ScanResult r)
        {
            Directory.CreateDirectory(ReportDir);
            var file = Path.Combine(ReportDir, "SCAN_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".md");
            File.WriteAllText(file, r.Report);
            File.WriteAllText(Path.Combine(ReportDir, "LATEST.md"), r.Report);
            return file;
        }

        public static string Sha256(string path)
        {
            if (!File.Exists(path)) return "(missing)";
            using (var sha = SHA256.Create())
            using (var fs = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(fs)).Replace("-", "").ToLowerInvariant();
        }

        public static void Log(string msg)
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(LogFile));
                File.AppendAllText(LogFile, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + msg + System.Environment.NewLine);
            }
            catch (Exception) { /* logging must never break the editor */ }
        }

        [MenuItem("BWK/Video Rebuild Guard/Scan Open Scenes")]
        static void MenuScan()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                var s = SceneManager.GetSceneAt(i);
                if (!s.isLoaded) continue;
                var r = Scan(s, true);
                if (r.Pass) Debug.Log("[VideoRebuildGuard] " + s.path + " PASS\n" + r.Report);
                else Debug.LogError("[VideoRebuildGuard] " + s.path + " FAIL (" + r.Hits.Count + " denied items)\n" + r.Report);
            }
        }
    }

    /// <summary>Refuses to save the guarded scene while it contains denied (old visual) content.</summary>
    public class VideoRebuildSaveGuard : AssetModificationProcessor
    {
        static string[] OnWillSaveAssets(string[] paths)
        {
            if (paths == null || !paths.Any(p => string.Equals(p, VideoRebuildGuard.GuardedScenePath, StringComparison.OrdinalIgnoreCase))) return paths;
            var scene = SceneManager.GetSceneByPath(VideoRebuildGuard.GuardedScenePath);
            if (!scene.IsValid() || !scene.isLoaded) return paths;
            var r = VideoRebuildGuard.Scan(scene, true);
            if (r.Pass) { VideoRebuildGuard.Log("save allowed: " + scene.path + " (scan PASS)"); return paths; }
            var msg = "SAVE BLOCKED: " + scene.path + " contains " + r.Hits.Count + " denied (old visual) items - see " + r.ReportFile;
            VideoRebuildGuard.Log(msg);
            Debug.LogError("[VideoRebuildGuard] " + msg + "\n" + string.Join("\n", r.Hits.Take(30)));
            return paths.Where(p => !string.Equals(p, VideoRebuildGuard.GuardedScenePath, StringComparison.OrdinalIgnoreCase)).ToArray();
        }
    }

    /// <summary>Logs every opening of a rejected visual-source scene with the calling stack (who reopened it, and how).</summary>
    [InitializeOnLoad]
    static class VideoRebuildGuardHooks
    {
        static VideoRebuildGuardHooks()
        {
            EditorSceneManager.sceneOpened -= OnOpened;
            EditorSceneManager.sceneOpened += OnOpened;
        }

        static void OnOpened(Scene scene, OpenSceneMode mode)
        {
            try
            {
                var rules = VideoRebuildGuard.Rules.Load();
                if (!rules.SceneDenied(scene.path)) return;
                var ctx = string.IsNullOrEmpty(VideoRebuildGuard.ImportContext) ? "no declared context" : VideoRebuildGuard.ImportContext;
                var msg = "REJECTED VISUAL SOURCE OPENED: " + scene.path + " mode=" + mode + " context=" + ctx +
                          " | caller: " + System.Environment.StackTrace.Replace(System.Environment.NewLine, " <- ");
                VideoRebuildGuard.Log(msg);
                Debug.LogWarning("[VideoRebuildGuard] " + msg);
            }
            catch (Exception) { /* never break scene opening */ }
        }
    }
}
