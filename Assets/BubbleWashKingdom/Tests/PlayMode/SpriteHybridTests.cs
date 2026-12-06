using System.Collections;
using System.IO;
using System.Text;
using NUnit.Framework;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
#if UNITY_EDITOR
using UnityEditor.Media;
#endif

namespace BubbleWash.Tests
{
    /// <summary>
    /// 2.5D hybrid TEST proof (owner brief 2026-12-05 ~15:48). Runs ONLY with BWK_SH_SCENE set (ignored otherwise, so every other test
    /// run is unchanged). Real Play Mode in the isolated test scene (Scenes/Private/BWK_Opening_SpriteHybridTest.unity):
    ///  1. opening (runner waiting at the opening spot, opening pose): the locked compare camera VR_CompareCam_0s rendered at 1920x1080
    ///     and 3840x2160 (= his approved original's size) + the portrait gameplay camera at 1080x1920;
    ///  2. the complete opening segment (BWK_SH_START..BWK_SH_END track metres) driven by the autopilot (lane changes, coins / gems),
    ///     forced jumps (BWK_SH_JUMPS), recorded through the gameplay camera 720x1280 @30 (MP4 + stills + 1080x1920 stills at
    ///     BWK_SH_STILLS), with a per-frame CSV (sprite shown / view yaw / roll / anchor vs the 3D body / jump) and render counters.
    /// BWK_SH_SPRITE=1 shows his sprite, 0 = the existing 3D mascot in the SAME scene (fair performance comparison).
    /// Numbers are editor batch numbers on this PC (Intel N150 iGPU), never a device measurement.
    /// </summary>
    public class SpriteHybridTests
    {
        static string Env(string key, string fallback)
        {
            var v = System.Environment.GetEnvironmentVariable(key);
            return string.IsNullOrEmpty(v) ? fallback : v;
        }

        static float EnvF(string key, float fallback) =>
            float.TryParse(Env(key, ""), System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out var f) ? f : fallback;

        static void Shot(Camera cam, int w, int h, string path)
        {
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            var tx = new Texture2D(w, h, TextureFormat.RGBA32, false);
            float a0 = cam.aspect; bool e0 = cam.enabled;
            cam.enabled = true; cam.aspect = (float)w / h;
            CaptureUtil.RenderHdr(cam, rt); CaptureUtil.ReadBack(rt, tx);
            cam.aspect = a0; cam.enabled = e0;
            File.WriteAllBytes(path, tx.EncodeToPNG());
            Object.Destroy(rt); Object.Destroy(tx);
        }

        [UnityTest, Timeout(1200000)]
        public IEnumerator D_SpriteHybridOpeningFromEnv()
        {
            string scenePath = Env("BWK_SH_SCENE", "");
            if (scenePath.Length == 0)
            {
                Assert.Ignore("sprite-hybrid proof runs only with BWK_SH_SCENE set");
                yield break;
            }
            bool useSprite = Env("BWK_SH_SPRITE", "1") != "0";
            string name = Env("BWK_SH_NAME", useSprite ? "sh_sprite" : "sh_3d");
            float start = EnvF("BWK_SH_START", 8.69f), end = EnvF("BWK_SH_END", 72f), lat0 = EnvF("BWK_SH_LAT0", -0.16f);
            string outDir = Path.GetFullPath(Env("BWK_SH_OUT", Path.Combine(Application.dataPath, "..", "Captures", "sprite_hybrid_1205", "play")));
            Directory.CreateDirectory(outDir);
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            GameManager.CaptureMode = true;
            RunnerCameraRig.ForcedAspect = 9f / 16f;
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(scenePath, new LoadSceneParameters(LoadSceneMode.Single));
#endif
            yield return null;
            var gm = Object.FindFirstObjectByType<GameManager>();
            Assert.IsNotNull(gm, "GameManager missing in " + scenePath);
            var runner = gm.runner;
            var sm = Object.FindFirstObjectByType<VRSpriteMascot>();
            Assert.IsNotNull(sm, "VRSpriteMascot rig missing in " + scenePath);
            sm.useSprite = useSprite;
            var rigc = sm.GetComponent<VRSpriteRig>();
            bool useRig = Env("BWK_SH_RIG", "1") != "0";
            if (rigc != null) rigc.enabled = useSprite && useRig;
            gm.autopilot.enabled = Env("BWK_SH_AUTOPILOT", "1") != "0";   // 0 = only the forced jumps / lane changes below steer him
            var summary = new StringBuilder();
            summary.AppendLine("scene=" + scenePath + "\nvariant=" + (useSprite ? (rigc != null && rigc.enabled ? "SPRITE RIG (his art in 8 articulated layers, VRSpriteRig)" : "SPRITE (his approved standalone art, one image)") : "3D (existing it422 mascot)"));

            // ---- 1. the opening moment (runner waiting at the opening spot, opening pose; the intro crane is running):
            //         the locked compare camera VR_CompareCam_0s = his approved frame. From here on the game advances in fixed 1/30 s steps,
            //         so the intro and the run play exactly as in the game and no render ever skips game time.
            Time.captureFramerate = 30;
            var cam = Camera.main;
            int w = (int)EnvF("BWK_SH_W", 1080f), h = (int)EnvF("BWK_SH_H", 1920f);   // owner: a continuous recording at MOBILE resolution
            cam.aspect = (float)w / h;
            foreach (var r in Object.FindObjectsByType<RunnerCameraRig>(FindObjectsInactive.Include, FindObjectsSortMode.None)) r.aspectOverride = (float)w / h;
            foreach (var canvas in Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None))
            {
                canvas.renderMode = RenderMode.ScreenSpaceCamera; canvas.worldCamera = cam; canvas.planeDistance = 0.5f;
            }
            runner.TeleportTo(start, lat0);
            for (int i = 0; i < 8; i++) yield return null;   // particles / splash / pose settle in real Play Mode
            runner.TeleportTo(start, lat0);
            yield return null;
            var cmpGo = GameObject.Find("VR_CompareCam_0s");
            Assert.IsNotNull(cmpGo, "VR_CompareCam_0s missing");
            var cmp = cmpGo.GetComponent<Camera>();
            sm.calibrationCamera = cmp;
            summary.AppendLine("opening state=" + runner.State + " s=" + runner.Distance.ToString("F2", inv) + " lateral=" + runner.Lateral.ToString("F2", inv));
            cmp.aspect = 1920f / 1080f; sm.Apply(cmp, 0f); if (rigc != null && rigc.enabled) rigc.BuildFor(cmp);
            Shot(cmp, 1920, 1080, Path.Combine(outDir, name + "_compare_1920x1080.png"));
            cmp.aspect = 3840f / 2160f; sm.Apply(cmp, 0f); if (rigc != null && rigc.enabled) rigc.BuildFor(cmp);
            Shot(cmp, 3840, 2160, Path.Combine(outDir, name + "_compare_3840x2160.png"));
            summary.AppendLine("compare: sprite shown=" + sm.ShowingSprite + " viewYaw=" + sm.ViewYaw.ToString("F1", inv) + " delta=" + sm.ViewYawDelta.ToString("F1", inv) + " roll=" + sm.AppliedRoll.ToString("F2", inv));
            runner.TeleportTo(start, 0f);   // back to the lane the game starts in (no artificial sideways slide at the start)
            yield return null;
            Shot(cam, 1080, 1920, Path.Combine(outDir, name + "_gameplay_opening_1080x1920.png"));
            summary.AppendLine("gameplay camera first view of him: baseline yaw " + sm.BaselineYaw(cam).ToString("F1", inv) + " deg (art drawn at " + sm.refViewYaw.ToString("F1", inv) + " deg in the compare view)");
            {   // lead 04c7e289 12-06: exact phone start + compare camera poses, so the quick pass can render the real phone start view (fast_keep view)
                var ct = cam.transform; var p = ct.position; var f = ct.forward; var u = ct.up;
                summary.AppendLine("phone start camera: pos=" + p.x.ToString("F4", inv) + "," + p.y.ToString("F4", inv) + "," + p.z.ToString("F4", inv)
                    + " fwd=" + f.x.ToString("F4", inv) + "," + f.y.ToString("F4", inv) + "," + f.z.ToString("F4", inv)
                    + " up=" + u.x.ToString("F4", inv) + "," + u.y.ToString("F4", inv) + "," + u.z.ToString("F4", inv)
                    + " vfov=" + cam.fieldOfView.ToString("F3", inv) + " aspect=" + cam.aspect.ToString("F4", inv));
                var cp = cmp.transform.position; var cf = cmp.transform.forward;
                summary.AppendLine("compare camera: pos=" + cp.x.ToString("F4", inv) + "," + cp.y.ToString("F4", inv) + "," + cp.z.ToString("F4", inv)
                    + " fwd=" + cf.x.ToString("F4", inv) + "," + cf.y.ToString("F4", inv) + "," + cf.z.ToString("F4", inv) + " vfov=" + cmp.fieldOfView.ToString("F3", inv));
            }

            // ---- 2. ONE continuous recording: the rest of the intro crane, the hand-over to gameplay and the opening segment (no cuts, no teleports)
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 2 };
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
#if UNITY_EDITOR
            var attrs = new VideoTrackAttributes { frameRate = new MediaRational(30), width = (uint)w, height = (uint)h, includeAlpha = false, bitRateMode = UnityEditor.VideoBitrateMode.High };
            var encoder = new MediaEncoder(Path.Combine(outDir, name + "_9x16.mp4"), attrs);
#endif
            int introFrames = 0;
            // forced lane changes "s:delta,..." (BWK_SH_LANES, e.g. 18:-1,23:1,28:1,34:-1) = the same swipes a player makes
            var laneAt = new System.Collections.Generic.List<Vector2>();
            foreach (var tok in Env("BWK_SH_LANES", "").Split(','))
            {
                var kv = tok.Split(':');
                if (kv.Length == 2 && float.TryParse(kv[0].Trim(), System.Globalization.NumberStyles.Float, inv, out var ls) && int.TryParse(kv[1].Trim(), out var ld)) laneAt.Add(new Vector2(ls, ld));
            }
            laneAt.Sort((p1, p2) => p1.x.CompareTo(p2.x));
            int laneIdx = 0;
            var jumpAt = new System.Collections.Generic.List<float>();
            foreach (var tok in Env("BWK_SH_JUMPS", "13.5,31,52").Split(','))
                if (float.TryParse(tok.Trim(), System.Globalization.NumberStyles.Float, inv, out var js)) jumpAt.Add(js);
            jumpAt.Sort();
            var stillAt = new System.Collections.Generic.List<float>();
            foreach (var tok in Env("BWK_SH_STILLS", "10,14,17,21,26,32,40,50,60,68").Split(','))
                if (float.TryParse(tok.Trim(), System.Globalization.NumberStyles.Float, inv, out var ss)) stillAt.Add(ss);
            stillAt.Sort();
            int jumpIdx = 0, stillIdx = 0, jumps = 0, landings = 0, laneChanges = 0, bumps = 0, frames = 0, stills = 0, rearChecks = 0, rearViolations = 0, spriteFrames = 0, fallbackFrames = 0;
            System.Action onJ = () => jumps++, onL = () => landings++, onLane = () => laneChanges++, onBump = () => bumps++;
            runner.Jumped += onJ; runner.Landed += onL; runner.LaneChanged += onLane; runner.Bumped += onBump;
            int coins0 = gm.items.Coins, gems0 = gm.items.Gems;
            float maxJumpH = 0f, maxYawDelta = 0f, minYawDelta = 0f, maxRoll = float.MinValue, minRoll = float.MaxValue;
            var csv = new StringBuilder("frame,s,lateral,height,grounded,lane,sprite_shown,view_yaw,view_yaw_delta,roll,anchor_vs_body_m,cam_dot\n");
            var recDraw = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            var recBatch = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
            var recSetPass = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            var recTris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            var recVerts = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Vertices Count");
            var recMain = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Main Thread", 1);
            var draw = new System.Collections.Generic.List<long>(); var batch = new System.Collections.Generic.List<long>(); var setp = new System.Collections.Generic.List<long>();
            var tris = new System.Collections.Generic.List<long>(); var verts = new System.Collections.Generic.List<long>(); var mainMs = new System.Collections.Generic.List<double>();
            float realStart = Time.realtimeSinceStartup;
            while ((!gm.RunStarted || runner.Distance < end) && !gm.Celebrating && frames < 30 * 60)
            {
                if (!gm.RunStarted) introFrames++;
                if (gm.RunStarted && jumpIdx < jumpAt.Count && runner.Distance >= jumpAt[jumpIdx]) { if (runner.Grounded) runner.Jump(); jumpIdx++; }
                if (gm.RunStarted && laneIdx < laneAt.Count && runner.Distance >= laneAt[laneIdx].x) { runner.ChangeLane((int)laneAt[laneIdx].y); laneIdx++; }
                yield return null;
                if (!runner.Grounded) maxJumpH = Mathf.Max(maxJumpH, runner.Height);
                if (recDraw.Valid) draw.Add(recDraw.LastValue);
                if (recBatch.Valid) batch.Add(recBatch.LastValue);
                if (recSetPass.Valid) setp.Add(recSetPass.LastValue);
                if (recTris.Valid) tris.Add(recTris.LastValue);
                if (recVerts.Valid) verts.Add(recVerts.LastValue);
                if (recMain.Valid) mainMs.Add(recMain.LastValue * 1e-6);
                if (sm.ShowingSprite) spriteFrames++; else if (useSprite) fallbackFrames++;
                // the 3D body (still animated, not drawn) vs the sprite anchor: the sprite must ride on it (no sliding / floating)
                float bodyGap = 0f;
                if (sm.mascotRenderers != null && sm.mascotRenderers.Length > 0 && sm.mascotRenderers[0] != null)
                {
                    var bb = sm.mascotRenderers[0].bounds; foreach (var r in sm.mascotRenderers) if (r != null) bb.Encapsulate(r.bounds);
                    bodyGap = Vector3.Distance(bb.ClosestPoint(sm.AnchorWorld), sm.AnchorWorld);
                }
                if (useSprite && sm.ShowingSprite)
                {
                    maxYawDelta = Mathf.Max(maxYawDelta, sm.ViewYawDelta); minYawDelta = Mathf.Min(minYawDelta, sm.ViewYawDelta);
                    maxRoll = Mathf.Max(maxRoll, sm.AppliedRoll); minRoll = Mathf.Min(minRoll, sm.AppliedRoll);
                }
                float camDot = Vector3.Dot(cam.transform.forward, runner.transform.forward);
                csv.AppendLine(string.Format(inv, "{0},{1:F3},{2:F3},{3:F3},{4},{5},{6},{7:F2},{8:F2},{9:F2},{10:F3},{11:F3}", frames, runner.Distance, runner.Lateral, runner.Height,
                    runner.Grounded ? 1 : 0, runner.Lane, sm.ShowingSprite ? 1 : 0, sm.ViewYaw, sm.ViewYawDelta, sm.AppliedRoll, bodyGap, camDot));
                CaptureUtil.RenderHdr(cam, rt);
                CaptureUtil.ReadBack(rt, tex);
#if UNITY_EDITOR
                encoder.AddFrame(tex);
#endif
                if (frames % 15 == 0 && stills < 80)
                    File.WriteAllBytes(Path.Combine(outDir, string.Format(inv, "{0}_{1:00}_d{2:000.0}.jpg", name, stills++, runner.Distance)), tex.EncodeToJPG(92));
                if (gm.RunStarted && stillIdx < stillAt.Count && runner.Distance >= stillAt[stillIdx])
                {
                    Shot(cam, 1080, 1920, Path.Combine(outDir, string.Format(inv, "{0}_hi_s{1:00.0}_h{2:F2}_lat{3:F2}.png", name, runner.Distance, runner.Height, runner.Lateral)));
                    stillIdx++;
                }
                if (runner.State == RunnerState.Running) { rearChecks++; if (camDot < 0.35f) rearViolations++; }
                frames++;
            }
#if UNITY_EDITOR
            encoder.Dispose();
#endif
            Time.captureFramerate = 0;
            float realSeconds = Time.realtimeSinceStartup - realStart;
            runner.Jumped -= onJ; runner.Landed -= onL; runner.LaneChanged -= onLane; runner.Bumped -= onBump;
            recDraw.Dispose(); recBatch.Dispose(); recSetPass.Dispose(); recTris.Dispose(); recVerts.Dispose(); recMain.Dispose();
            string Med(System.Collections.Generic.List<long> l) { if (l.Count == 0) return "n/a"; l.Sort(); return l[l.Count / 2].ToString(inv) + " (p90 " + l[(int)(l.Count * 0.9f)].ToString(inv) + ")"; }
            string MedD(System.Collections.Generic.List<double> l) { if (l.Count == 0) return "n/a"; l.Sort(); return l[l.Count / 2].ToString("F2", inv) + " ms (p90 " + l[(int)(l.Count * 0.9f)].ToString("F2", inv) + ")"; }
            summary.AppendLine(string.Format(inv, "frames={0}\nvideoSeconds={1:F2}\nstartS={2:F1}\nendS={3:F1}\ncoins={4}\ngems={5}\njumpsRequested={6}\njumps={7}\nlandings={8}\nmaxJumpHeight={9:F2}\nlaneChanges={10}\nbumps={11}\nrearChecks={12}\nrearViolations={13}",
                frames, frames / 30f, start, runner.Distance, gm.items.Coins - coins0, gm.items.Gems - gems0, jumpAt.Count, jumps, landings, maxJumpH, laneChanges, bumps, rearChecks, rearViolations));
            summary.AppendLine(string.Format(inv, "spriteFrames={0}\nfallbackTo3DFrames={1}\nviewYawDelta range={2:F1}..{3:F1} deg (fallback beyond +-{4:F0})\nappliedRoll range={5:F1}..{6:F1} deg",
                spriteFrames, fallbackFrames, minYawDelta, maxYawDelta, sm.maxViewYawDelta, minRoll == float.MaxValue ? 0f : minRoll, maxRoll == float.MinValue ? 0f : maxRoll));
            summary.AppendLine("introFrames=" + introFrames + " (intro crane + hand-over to gameplay, recorded before the run starts)");
            summary.AppendLine("render counters per frame (median, p90; editor batch, includes the capture render): drawCalls=" + Med(draw) + " batches=" + Med(batch) + " setPass=" + Med(setp) + " triangles=" + Med(tris) + " vertices=" + Med(verts));
            summary.AppendLine("mainThread=" + MedD(mainMs) + "; editorCaptureFps=" + (realSeconds > 0f ? frames / realSeconds : 0f).ToString("F1", inv) + " (Intel N150 iGPU, editor batch with MP4 capture - NOT a device measurement)");
            File.WriteAllText(Path.Combine(outDir, name + "_summary.txt"), summary.ToString());
            File.WriteAllText(Path.Combine(outDir, name + "_frames.csv"), csv.ToString());
            Object.Destroy(rt); Object.Destroy(tex);
            RunnerCameraRig.ForcedAspect = 0f;
            Assert.Greater(runner.Distance, start + (end - start) * 0.8f, "mascot did not travel the segment");
            Assert.AreEqual(0, rearViolations, "camera was not behind the mascot during gameplay");
        }
    }
}
