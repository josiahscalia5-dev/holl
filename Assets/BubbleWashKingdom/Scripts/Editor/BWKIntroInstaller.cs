using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Video;

namespace BubbleWash.EditorTools
{
    /// <summary>
    /// NEW START step S4 installer (owner GO 2026-12-07 14:28): adds <see cref="BWKIntroCinematic"/> + <see cref="BWKStartCameraHandover"/>
    /// to the isolated TEST scene ONLY (Scenes/Private/BWK_Opening_SpriteHybridTest.unity), wires his clips / posters from
    /// Art/Projected/Intro/ (gitignored: his private video) and the frame-68 camera from work/cam68_use.json.
    /// Refuses every other scene (Level01_RainbowRush, BWK_VideoRebuild_S1, any PROTECTED_* copy). Re-running updates the same object.
    /// Batch: Tools/unity_run.sh BubbleWash.EditorTools.BWKIntroInstaller.InstallBatch intro_install
    /// Remove again: BubbleWash.EditorTools.BWKIntroInstaller.UninstallBatch (deletes only the BWK_IntroCinematic object).
    /// </summary>
    public static class BWKIntroInstaller
    {
        public const string TestScene = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Opening_SpriteHybridTest.unity";
        const string IntroDir = "Assets/BubbleWashKingdom/Art/Projected/Intro/";
        // pass604cam: default = the frame-68 camera v2 that master602 / w15_ns68v2 used (was cam68_use.json; BWK_NS_CAMJSON still overrides)
        const string Cam68JsonDefault = "Captures/umodeler_1207/newstart_2p83/work/cam68v2_use.json";
        // xcheck 2026-12-07: the lead is still refining the start camera (work/cand80.json: corrected frame-68 pose / frame-80 target);
        // env BWK_NS_CAMJSON = another json with the same keys (pos, yaw_deg, pitch_deg, vfov_deg, lat0, s_start, runner_pos) overrides it.
        static string Cam68Json => string.IsNullOrEmpty(System.Environment.GetEnvironmentVariable("BWK_NS_CAMJSON")) ? Cam68JsonDefault : System.Environment.GetEnvironmentVariable("BWK_NS_CAMJSON");
        const string RootName = "BWK_IntroCinematic";

#pragma warning disable 0649   // filled by JsonUtility
        [System.Serializable]
        class Cam68
        {
            public float[] pos;
            public float vfov_deg;
            public float yaw_deg;
            public float pitch_deg;
            public float lat0;
            public float s_start;
            public float[] runner_pos;
        }
#pragma warning restore 0649

        static void Guard(string scenePath)
        {
            string p = scenePath.Replace('\\', '/');
            if (p != TestScene || p.Contains("PROTECTED_") || p.EndsWith("Level01_RainbowRush.unity") || p.EndsWith("BWK_VideoRebuild_S1.unity"))
                throw new System.InvalidOperationException("BWKIntroInstaller only edits " + TestScene + " (got " + p + ")");
        }

        [MenuItem("BubbleWash/New start/Install intro + hand-over (test scene only)")]
        public static void InstallMenu() => Install(false);

        public static void InstallBatch()
        {
            int code = 0;
            try { Install(true); }
            catch (System.Exception e) { Debug.LogError("[BWK] intro installer: FAILED: " + e); code = 1; }
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }

        public static void UninstallBatch()
        {
            int code = 0;
            try
            {
                var scene = EditorSceneManager.OpenScene(TestScene, OpenSceneMode.Single);
                Guard(scene.path);
                var go = GameObject.Find(RootName);
                if (go != null) { Object.DestroyImmediate(go); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene); }
                Debug.Log("[BWK] intro installer: uninstalled (" + (go != null ? "removed " : "no ") + RootName + ")");
            }
            catch (System.Exception e) { Debug.LogError("[BWK] intro installer: uninstall FAILED: " + e); code = 1; }
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }

        static T Load<T>(string file) where T : Object
        {
            var a = AssetDatabase.LoadAssetAtPath<T>(IntroDir + file);
            if (a == null) throw new FileNotFoundException("missing " + IntroDir + file + " (copy it from Captures/umodeler_1207/newstart_2p83/stage2/intro/ first)");
            return a;
        }

        static void PosterImport(string file)
        {
            if (AssetImporter.GetAtPath(IntroDir + file) is TextureImporter ti)
            {
                bool dirty = ti.mipmapEnabled || ti.npotScale != TextureImporterNPOTScale.None || ti.maxTextureSize < 2048 || !ti.sRGBTexture;
                ti.mipmapEnabled = false; ti.npotScale = TextureImporterNPOTScale.None; ti.sRGBTexture = true;
                ti.maxTextureSize = Mathf.Max(ti.maxTextureSize, 2048); ti.wrapMode = TextureWrapMode.Clamp;
                if (dirty) ti.SaveAndReimport();
            }
        }

        static void Install(bool batch)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new System.InvalidOperationException("leave Play Mode first");
            var active = EditorSceneManager.GetActiveScene();
            if (!batch && active.path != TestScene && active.isDirty) throw new System.InvalidOperationException("save or discard the open scene first");
            var scene = active.path == TestScene ? active : EditorSceneManager.OpenScene(TestScene, OpenSceneMode.Single);
            Guard(scene.path);

            AssetDatabase.Refresh();
            PosterImport("intro_9x16_poster_f000.png");
            PosterImport("intro_16x9_poster_f000.png");
            var clip916 = Load<VideoClip>("intro_9x16.mp4");
            var clip169 = Load<VideoClip>("intro_16x9.mp4");
            var p916 = Load<Texture2D>("intro_9x16_poster_f000.png");
            var p169 = Load<Texture2D>("intro_16x9_poster_f000.png");
            if (!File.Exists(Cam68Json)) throw new FileNotFoundException(Cam68Json);
            var cam = JsonUtility.FromJson<Cam68>(File.ReadAllText(Cam68Json));
            if (cam == null || cam.pos == null || cam.pos.Length != 3) throw new InvalidDataException("bad " + Cam68Json);

            var gm = Object.FindFirstObjectByType<GameManager>(FindObjectsInactive.Include);
            if (gm == null || gm.runner == null) throw new System.InvalidOperationException("GameManager / runner missing in " + TestScene);
            var rig = Object.FindFirstObjectByType<RunnerCameraRig>(FindObjectsInactive.Include);
            if (rig == null) throw new System.InvalidOperationException("RunnerCameraRig missing in " + TestScene);

            var go = GameObject.Find(RootName);
            if (go == null) go = new GameObject(RootName);
            var hand = go.GetComponent<BWKStartCameraHandover>();
            if (hand == null) hand = go.AddComponent<BWKStartCameraHandover>();   // never ?? on Unity objects (fake null in the Editor)
            var intro = go.GetComponent<BWKIntroCinematic>();
            if (intro == null) intro = go.AddComponent<BWKIntroCinematic>();

            hand.runner = gm.runner; hand.rig = rig;
            hand.camPosition = new Vector3(cam.pos[0], cam.pos[1], cam.pos[2]);
            hand.camYawDeg = cam.yaw_deg; hand.camPitchDeg = cam.pitch_deg; hand.camVfovDeg = cam.vfov_deg;
            hand.startLateral = cam.lat0;
            if (cam.runner_pos != null && cam.runner_pos.Length == 3) hand.expectedRunnerPos = new Vector3(cam.runner_pos[0], cam.runner_pos[1], cam.runner_pos[2]);

            intro.gameManager = gm; intro.runner = gm.runner; intro.rig = rig; intro.handover = hand;
            intro.clipPortrait = clip916; intro.clipLandscape = clip169;
            intro.posterPortrait = p916; intro.posterLandscape = p169;
            // the hand-over frame = the clip's LAST frame (68 for frames 0..68); both clips must end on the same source frame
            if (clip169.frameCount < 2) throw new InvalidDataException("16:9 clip reports " + clip169.frameCount + " frames (import not finished?)");
            if (clip916.frameCount != clip169.frameCount) throw new InvalidDataException("clip frame counts differ: 9:16 " + clip916.frameCount + " vs 16:9 " + clip169.frameCount);
            intro.handoverFrame = (int)clip169.frameCount - 1;
            EditorUtility.SetDirty(hand); EditorUtility.SetDirty(intro);

            // pass604cam (owner ~16:55 "Make the actual mobile gameplay camera your highest priority"): the live phone camera keeps his
            // frame-68 framing during play (BWKPhoneFollowCamera; replaces the hand-over glide back to the far RunnerCameraRig pose in THIS scene).
            // env BWK_NS_PHONECAM=0 removes it again (= the w15 behaviour).
            string phoneNote;
            var phone = go.GetComponent<BWKPhoneFollowCamera>();
            if (System.Environment.GetEnvironmentVariable("BWK_NS_PHONECAM") == "0")
            {
                if (phone != null) Object.DestroyImmediate(phone);
                phoneNote = "phone camera OFF (BWK_NS_PHONECAM=0)";
            }
            else
            {
                if (phone == null) phone = go.AddComponent<BWKPhoneFollowCamera>();
                phone.runner = gm.runner; phone.rig = rig;
                phone.sprite = Object.FindFirstObjectByType<VRSpriteMascot>(FindObjectsInactive.Include);
                phone.refTrackDistance = cam.s_start; phone.refYawDeg = cam.yaw_deg; phone.refPitchDeg = cam.pitch_deg; phone.vfovDeg = cam.vfov_deg;
                phone.refPosition = hand.camPosition;
                EditorUtility.SetDirty(phone);
                phoneNote = "phone camera ON (sprite " + (phone.sprite != null ? phone.sprite.name : "MISSING -> runner-root fallback") + ", target centre " + phone.targetScreen
                    + " art height " + phone.targetHeightFrac + ", align runner at start " + phone.alignRunnerAtStart + ")";
            }

            // OPTIONAL start-speed ease (only if BWKStartSpeedEase + the RunnerController.externalSpeedScale patch are installed; looked up by
            // name so this installer compiles without them). env BWK_NS_SPEEDEASE=0 removes it.
            string easeNote = "start-speed ease not installed (type BubbleWash.BWKStartSpeedEase absent)";
            var easeType = System.Type.GetType("BubbleWash.BWKStartSpeedEase, BubbleWash.Runtime");
            if (easeType != null)
            {
                var ease = go.GetComponent(easeType);
                if (System.Environment.GetEnvironmentVariable("BWK_NS_SPEEDEASE") == "0")
                {
                    if (ease != null) Object.DestroyImmediate(ease);
                    easeNote = "start-speed ease OFF (BWK_NS_SPEEDEASE=0)";
                }
                else
                {
                    if (ease == null) ease = go.AddComponent(easeType);
                    var so = new SerializedObject(ease);
                    var pr = so.FindProperty("runner");
                    if (pr != null) pr.objectReferenceValue = gm.runner;
                    so.ApplyModifiedPropertiesWithoutUndo();
                    var ps = so.FindProperty("startSpeedMps"); var pe = so.FindProperty("easeSeconds");
                    easeNote = "start-speed ease ON (" + (ps != null ? ps.floatValue.ToString("F1") : "?") + " m/s -> normal over " + (pe != null ? pe.floatValue.ToString("F1") : "?") + " s)";
                }
            }

            string note = Mathf.Abs(gm.runner.startDistance - cam.s_start) > 0.05f
                ? " WARNING runner.startDistance " + gm.runner.startDistance.ToString("F3") + " != frame-68 s_start " + cam.s_start.ToString("F3") + " (stage-1 config sets it; the hand-over uses the runner's actual start)"
                : "";
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new System.IO.IOException("could not save " + TestScene);
            Debug.Log("[BWK] intro installer: installed in " + TestScene + ": clips " + clip916.width + "x" + clip916.height + " / " + clip169.width + "x" + clip169.height
                + " frames " + clip916.frameCount + "/" + clip169.frameCount + " (hand-over frame " + intro.handoverFrame + "), camera json " + Cam68Json + " pos " + hand.camPosition + " yaw " + hand.camYawDeg + " pitch " + hand.camPitchDeg + " vfov " + hand.camVfovDeg + note + "; " + phoneNote + "; " + easeNote);
        }
    }
}
