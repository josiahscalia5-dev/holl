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

        [MenuItem("Bubble Wash/Lead Live/Render Set (bezi01)")]
        public static void RenderSetMenu()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != BeziScene) { Debug.LogError("[LEAD] active scene is not bezi01: " + scene.path); return; }
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);   // keep art edits, never the capture poses below
            string tag = File.Exists(TagFile) ? File.ReadAllText(TagFile).Trim() : "render";
            var lines = tag.Split('\n').Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();
            string outDir = "Captures/lead_1128b/" + lines[0];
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
                CaptureTools.Render(cam, 1280, 720, $"{outDir}/R2_16x9.png");
                foreach (float d in dists)
                {
                    Call("PoseRig", runner, cam, d, 720f / 1280f);
                    CaptureTools.Render(cam, 720, 1280, string.Format(IC, "{0}/rig_d{1:0.0}_9x16.png", outDir, d));
                }
                File.WriteAllText($"{outDir}/DONE.txt", string.Format(IC, "rendered {0:0} s at {1}", (System.DateTime.Now - t0).TotalSeconds, System.DateTime.Now));
            }
            catch (System.Exception e) { File.WriteAllText($"{outDir}/ERROR.txt", e.ToString()); Debug.LogException(e); }
            finally { EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single); }
        }
    }
}
