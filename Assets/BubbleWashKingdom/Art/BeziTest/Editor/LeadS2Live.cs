// Lead 33f8b735 (owner master directive 2026-11-28 16:55): live-Editor tools for the protected Bezi test scene ONLY
// (Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity). "unity command script run" is broken while the Bezi plugin is
// loaded (Roslyn conflict), so these run as normal compiled menu items through "unity command editor.invoke_menu".
// Renders never save: the scene is re-opened from disk afterwards so capture poses do not leak into the saved scene.
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using BubbleWash;
using BubbleWash.EditorTools;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.LeadLive
{
    public static class LeadS2Live
    {
        public const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string TagFile = "Captures/lead_1128b/render_tag.txt";
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        const BindingFlags BF = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

        static void Call(string method, params object[] args) =>
            typeof(S2v1TestScene).GetMethod(method, BF).Invoke(null, args);

        // lead 3e03275e 2026-11-29: in real play the mascot COLLECTS every coin / gem of its own lane that it has reached
        // (TrackItemRegistry.CheckHits: |dLat| <= HitHalfWidth, height window, then Consume -> fly to him -> hidden). Edit-mode posing left those
        // coins standing as giant gold discs between the camera and the mascot, which no player ever sees. Captures hide exactly those
        // (other lanes and everything ahead stay); Restore() re-shows them before the next pose. The scene is re-opened after every set anyway.
        static readonly System.Collections.Generic.List<GameObject> hidden = new System.Collections.Generic.List<GameObject>();
        static void HideCollected(RunnerController r)
        {
            RestoreCollected();
            foreach (var it in Object.FindObjectsByType<TrackItem>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (it.kind != TrackItemKind.Coin && it.kind != TrackItemKind.Gem) continue;
                if (it.distance > r.Distance) continue;
                if (Mathf.Abs(it.lateral - r.Lateral) > TrackItemRegistry.HitHalfWidth(it, r.laneWidth)) continue;
                if (it.height > r.Height + 1.3f || it.height < r.Height - 0.4f) continue;
                it.gameObject.SetActive(false); hidden.Add(it.gameObject);
            }
        }
        static void RestoreCollected()
        {
            foreach (var g in hidden) if (g) g.SetActive(true);
            hidden.Clear();
        }

        [MenuItem("Bubble Wash/Lead Live/Render Set (bezi01)")]
        public static void RenderSetMenu() => RenderSetFrom(TagFile, "Captures/lead_1128b/");

        // lead a76fe2fb 19:40: separate channel for the SECTIONS specialist (S3-S7) so it never shares the lead's tag / output files.
        // Tag file lines: 1 = output folder name, 2 = rear gameplay rig distances, 3 (optional) = FRONT evaluation-camera distances
        // (camera 3.4 m in front of the mascot, 1.35 m up, looking back at it, 55 deg, 16:9 - evaluation only, like the video's front shots).
        [MenuItem("Bubble Wash/Lead Live/Render Set SECTIONS (bezi01)")]
        public static void RenderSetSectionsMenu() => RenderSetFrom("Captures/sections_1128/render_tag.txt", "Captures/sections_1128/");

        // lead 0abea002 20:15: separate channel for the HALL specialist (S1 entrance hall, P01), same tag-file format.
        [MenuItem("Bubble Wash/Lead Live/Render Set HALL (bezi01)")]
        public static void RenderSetHallMenu() => RenderSetFrom("Captures/hall_1128/render_tag.txt", "Captures/hall_1128/");

        // lead d22c6cff 2026-11-29: separate channel for the MASCOT specialist (tag + outputs in Captures/mascot_1128/), same tag-file format.
        [MenuItem("Bubble Wash/Lead Live/Render Set MASCOT (bezi01)")]
        public static void RenderSetMascotMenu() => RenderSetFrom("Captures/mascot_1128/render_tag.txt", "Captures/mascot_1128/");

        // lead d22c6cff 2026-11-29 (owner 10:05 "complete composition at equivalent framing"): matched 16:9 views for ANY screen, same
        // formula as S2v1TestScene.PoseR2. Captures/lead_1128b/matched_views.txt: line 1 = output folder name (under Captures/lead_1128b/),
        // then one view per line: name|track d|back|height|lat|pitch|yaw|vfov[|runner lateral m]  ('#' = comment) -> <folder>/M_<name>_16x9.png
        [MenuItem("Bubble Wash/Lead Live/Render Matched (bezi01)")]
        public static void RenderMatchedMenu() => RenderMatchedFrom("Captures/lead_1128b/matched_views.txt", "Captures/lead_1128b/");

        // lead 3e03275e 2026-11-29 (owner 11:10 S1 production assignment): one matched-view + render-set + ops channel per specialist
        [MenuItem("Bubble Wash/Lead Live/Render Matched HALL (bezi01)")]
        public static void RenderMatchedHallMenu() => RenderMatchedFrom("Captures/hall_1128/matched_views.txt", "Captures/hall_1128/");
        [MenuItem("Bubble Wash/Lead Live/Render Matched LOOK (bezi01)")]
        public static void RenderMatchedLookMenu() => RenderMatchedFrom("Captures/look_1129/matched_views.txt", "Captures/look_1129/");
        [MenuItem("Bubble Wash/Lead Live/Render Set LOOK (bezi01)")]
        public static void RenderSetLookMenu() => RenderSetFrom("Captures/look_1129/render_tag.txt", "Captures/look_1129/");
        [MenuItem("Bubble Wash/Lead Live/Render Matched FX (bezi01)")]
        public static void RenderMatchedFxMenu() => RenderMatchedFrom("Captures/fx_1129/matched_views.txt", "Captures/fx_1129/");
        [MenuItem("Bubble Wash/Lead Live/Render Set FX (bezi01)")]
        public static void RenderSetFxMenu() => RenderSetFrom("Captures/fx_1129/render_tag.txt", "Captures/fx_1129/");
        [MenuItem("Bubble Wash/Lead Live/Render Matched CRITIC (bezi01)")]
        public static void RenderMatchedCriticMenu() => RenderMatchedFrom("Captures/critic_1129/matched_views.txt", "Captures/critic_1129/");
        [MenuItem("Bubble Wash/Lead Live/Render Set CRITIC (bezi01)")]
        public static void RenderSetCriticMenu() => RenderSetFrom("Captures/critic_1129/render_tag.txt", "Captures/critic_1129/");

        static void RenderMatchedFrom(string viewsFile, string outRoot)
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != BeziScene) { Debug.LogError("[LEAD] active scene is not bezi01: " + scene.path); return; }
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);
            var lines = File.ReadAllLines(viewsFile).Select(x => x.Trim()).Where(x => x.Length > 0 && !x.StartsWith("#")).ToArray();
            string outDir = outRoot + lines[0];
            Directory.CreateDirectory(outDir);
            try
            {
                var runner = Object.FindFirstObjectByType<RunnerController>();
                var cam = Camera.main;
                var brain = cam.GetComponent<CinemachineBrain>();
                if (brain) brain.enabled = false;
                foreach (var l in lines.Skip(1))
                {
                    var f = l.Split('|');
                    float P(int i) => float.Parse(f[i].Trim(), IC);
                    Call("PoseRunner", runner, P(1));
                    if (f.Length > 8) runner.TeleportTo(P(1), P(8));   // lead 3e03275e: optional runner lane offset (m, + = right)
                    HideCollected(runner);
                    var fr = runner.Frame;
                    Vector3 fwd = Vector3.ProjectOnPlane(fr.forward, Vector3.up).normalized, right = Vector3.Cross(Vector3.up, fwd);
                    Vector3 cp = runner.transform.position - fwd * P(2) + Vector3.up * P(3) + right * P(4);
                    cam.transform.SetPositionAndRotation(cp, Quaternion.LookRotation(fwd, Vector3.up) * Quaternion.Euler(P(5), P(6), 0f));
                    cam.fieldOfView = P(7);
                    CaptureTools.Render(cam, 1280, 720, $"{outDir}/M_{f[0].Trim()}_16x9.png");
                }
                File.WriteAllText($"{outDir}/DONE.txt", "matched views rendered " + System.DateTime.Now.ToString(IC));
            }
            catch (System.Exception e) { File.WriteAllText($"{outDir}/ERROR.txt", e.ToString()); Debug.LogException(e); }
            finally { RestoreCollected(); EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single); }
        }

        static void RenderSetFrom(string tagFile, string outRoot)
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != BeziScene) { Debug.LogError("[LEAD] active scene is not bezi01: " + scene.path); return; }
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);   // keep art edits, never the capture poses below
            string tag = File.Exists(tagFile) ? File.ReadAllText(tagFile).Trim() : "render";
            var lines = tag.Split('\n').Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();
            string outDir = outRoot + lines[0];
            var dists = (lines.Length > 1 ? lines[1] : "33.5,38.5,44").Split(',').Select(s => float.Parse(s, IC)).ToArray();
            Directory.CreateDirectory(outDir);
            var t0 = System.DateTime.Now;
            try
            {
                var runner = Object.FindFirstObjectByType<RunnerController>();
                var cam = Camera.main;
                var brain = cam.GetComponent<CinemachineBrain>();
                if (brain) brain.enabled = false;
                var mascot = (System.Collections.Generic.List<Renderer>)typeof(S2v1TestScene).GetMethod("MascotRenderers", BF).Invoke(null, new object[] { runner });
                Call("PoseR2", runner, cam);
                HideCollected(runner);
                CaptureTools.Render(cam, 1280, 720, $"{outDir}/R2_16x9.png");
                foreach (float d in dists)
                {
                    Call("PoseRig", runner, cam, d, 720f / 1280f);
                    HideCollected(runner);
                    CaptureTools.Render(cam, 720, 1280, string.Format(IC, "{0}/rig_d{1:0.0}_9x16.png", outDir, d));
                }
                var fdists = lines.Length > 2 ? lines[2].Split(',').Select(s => s.Trim()).Where(s => s.Length > 0 && s != "-").Select(s => float.Parse(s, IC)).ToArray() : new float[0];
                // optional line 4 = front camera "distance ahead, height, look-at height, vertical fov" (default 2.9, 0.85, 0.55, 58 = the video's low front shots)
                var fp = lines.Length > 3 ? lines[3].Split(',').Select(s => float.Parse(s.Trim(), IC)).ToArray() : new[] { 2.9f, 0.85f, 0.55f, 58f };
                foreach (float d in fdists)
                {
                    Call("PoseRig", runner, cam, d, 16f / 9f);
                    HideCollected(runner);
                    var fr = runner.Frame;
                    Vector3 fwd = Vector3.ProjectOnPlane(fr.forward, Vector3.up).normalized;
                    Vector3 tgt = runner.transform.position + Vector3.up * fp[2];
                    Vector3 cp = runner.transform.position + fwd * fp[0] + Vector3.up * fp[1];
                    cam.transform.SetPositionAndRotation(cp, Quaternion.LookRotation(tgt - cp, Vector3.up));
                    cam.fieldOfView = fp[3];
                    CaptureTools.Render(cam, 1280, 720, string.Format(IC, "{0}/front_d{1:0.0}_16x9.png", outDir, d));
                }
                File.WriteAllText($"{outDir}/DONE.txt", string.Format(IC, "rendered {0:0} s at {1}", (System.DateTime.Now - t0).TotalSeconds, System.DateTime.Now));
            }
            catch (System.Exception e) { File.WriteAllText($"{outDir}/ERROR.txt", e.ToString()); Debug.LogException(e); }
            finally { RestoreCollected(); EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single); }
        }
    }
}
