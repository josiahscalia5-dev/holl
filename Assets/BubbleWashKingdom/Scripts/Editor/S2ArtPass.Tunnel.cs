using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.EditorTools
{
    /// <summary>
    /// OWNER 2026-11-28 08:29 STRICT TUNNEL-ONLY DIRECTIVE (lead 20325f06): the red-X region of the ORIGINAL 3.00 s frame = the upper
    /// perforated curved drum / arch above and around the gold bulb ring. Local changes only (protected copies, no shared .mat asset,
    /// no global light / post, no gameplay, camera or path change):
    ///  - the mouth band (MouthLedRim_s2art, metal_walls) moves 2.4 m toward the door and is stretched x2.2 along the axis = the
    ///    ORIGINAL's broad, rounded, glossy violet entrance band (its screen size ~1.5x the gold ring's); its thin magenta lip is dimmed
    ///    to a soft edge light (no neon strip), its glints stay soft pink-violet;
    ///  - the mouth drum (MouthDrum_r7_00, one mesh from the door to the mouth wall) is split at the band and at the gold bulb ring into
    ///    three submeshes on a per-renderer mesh copy: violet outer drum | COBALT / electric-blue polished section with navy dash rows and
    ///    concentrated cyan-blue sheen, warm gold mirror near the ring | blue-violet drum inside the ring (layered, navy recesses);
    ///  - the nested LedRim_s2 arches deeper in the tunnel: blue-violet lacquer metal with lit crowns / dark undersides, their magenta
    ///    lips and glints dimmed (not a stack of uniform thin neon outlines).
    /// Measured (live renders Captures/s2art/tun01/live_*): the scene's global grade turns raw blue (#6C7BD7) into violet (#7668B0),
    /// so the cobalt section's ramp is pre-compensated toward cyan-blue (never a global post change).
    /// Use: -bwkSteps "...,tun_redx" in PreviewBatch, or TunnelRun / TunnelBatch on the saved protected art07 scene (S2v1_Test.unity is
    /// only READ; the result is saved as the separate copy Scenes/Private/S2v1_Test_tun01.unity = rollback is the untouched art07 scene).
    /// </summary>
    public static partial class S2ArtPass
    {
        const float TunBandBack = 2.4f;   // m toward the door (track distance HallMouthD + 6 - 2.4)
        const float TunBandDepth = 2.2f;  // axial stretch of the band
        static readonly List<Material> tunMats = new List<Material>();

        static Material TunVariant(Material src, string name, System.Action<Material> edit)
        {
            var m = tunMats.FirstOrDefault(x => x.name == name);
            if (m != null) return m;
            m = new Material(src) { name = name };
            edit(m);
            tunMats.Add(m);
            return m;
        }

        static string TunBase(Material m) => m == null ? "" : (srcOf.TryGetValue(m, out var s0) ? s0.name : m.name);

        [ArtStep("tun_redx")]
        static void TunRedX(Ctx c)
        {
            TunBand(c.log);
            TunDrum(c.log);
            TunDeep(c.log);
        }

        static void TunBand(StringBuilder log)
        {
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var band = all.FirstOrDefault(t => t.name.StartsWith("MouthLedRim_s2"));
            var tp = Object.FindFirstObjectByType<TrackPath>();
            if (band == null || tp == null) { log.AppendLine("  tun band: no MouthLedRim_s2 (run metal_walls first) / TrackPath - skipped"); return; }
            var f = tp.Evaluate(SceneBuilder.HallMouthD + 6f - TunBandBack);
            band.SetPositionAndRotation(f.FlatPoint(0f, 2.3f), f.FlatRotation);   // 2.3 = SceneBuilder.TunnelCenter (as MetalMouthBand)
            band.localScale = new Vector3(1f, 1f, TunBandDepth);
            foreach (var lg in band.GetComponentsInChildren<LODGroup>(true)) lg.RecalculateBounds();
            int n = 0;
            foreach (var r in band.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    var b = TunBase(mats[i]);
                    if (b.StartsWith("M_HatchViolet_s2"))
                        mats[i] = TunVariant(mats[i], "M_HatchViolet_s2_tunband", m =>
                        {
                            // ORIGINAL: broad violet lacquer band, glossy crown with pink-violet highlights, darker underside
                            C(m, "_MidColor", "#6E4CD2"); C(m, "_LowColor", "#1A0A50"); C(m, "_HighColor", "#F6D2FF");
                            C(m, "_BandColor", "#B88CF6"); C(m, "_RimColor", "#FF86E0");
                            F(m, "_EnvReflect", 0.30f); F(m, "_EnvTint", 0.85f); F(m, "_StreakStrength", 1.3f); F(m, "_HighlightSize", 6f);
                            F(m, "_Contrast", 2.1f); F(m, "_Brightness", 1.0f); F(m, "_Emission", 0.16f); F(m, "_FogAmount", 0.15f);
                            F(m, "_SpecStrength", 1.8f); F(m, "_SpecPower", 48f); F(m, "_Sparkle", 0f);
                        });
                    else if (b.StartsWith("M_RimGlow_s2"))
                        mats[i] = TunVariant(mats[i], "M_RimGlow_s2_tunband", m =>
                        {
                            // no thin neon strip: a soft pink-violet edge light only
                            C(m, "_Color", "#C860FF"); F(m, "_Intensity", 0.35f); F(m, "_CoreWhite", 0f); F(m, "_HaloBoost", 0.6f); F(m, "_FogAmount", 0.3f);
                        });
                    else if (b.StartsWith("M_RimSpark_s2"))
                        mats[i] = TunVariant(mats[i], "M_RimSpark_s2_tunband", m =>
                        {
                            // localized soft pink-violet glints (never crisp white fairy lights)
                            C(m, "_Color", "#FF70D8"); F(m, "_Intensity", 0.9f); F(m, "_CoreWhite", 0.08f); F(m, "_FogAmount", 0.3f);
                        });
                    else continue;
                    n++;
                }
                r.sharedMaterials = mats;
            }
            log.AppendLine(string.Format(IC, "  tun band: {0} moved to {1:0.0} m along ({2}), axial x{3}, {4} slots restyled", band.name,
                SceneBuilder.HallMouthD + 6f - TunBandBack, band.position, TunBandDepth, n));
        }

        static void TunDrum(StringBuilder log)
        {
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var dt = all.FirstOrDefault(t => t.name == "MouthDrum_r7_00");
            var band = all.FirstOrDefault(t => t.name.StartsWith("MouthLedRim_s2"));
            var ring = all.FirstOrDefault(t => t.name == "MouthDrumRing_s2");
            var mf = dt ? dt.GetComponent<MeshFilter>() : null;
            var r = dt ? dt.GetComponent<MeshRenderer>() : null;
            if (mf == null || r == null || band == null || ring == null || mf.sharedMesh == null || mf.sharedMesh.subMeshCount != 1)
            { log.AppendLine("  tun drum: MouthDrum_r7_00 / band / MouthDrumRing_s2 missing or already split - skipped"); return; }
            var src = r.sharedMaterials[0];
            // per-renderer mesh copy, three submeshes split by the band plane and the gold ring plane (seams hidden under both)
            var mesh = Object.Instantiate(mf.sharedMesh);
            mesh.name = mf.sharedMesh.name + "_tun3";
            var v = mesh.vertices; var tri = mesh.GetTriangles(0);
            var s = new[] { new List<int>(), new List<int>(), new List<int>() };
            for (int i = 0; i + 2 < tri.Length; i += 3)
            {
                var cw = dt.TransformPoint((v[tri[i]] + v[tri[i + 1]] + v[tri[i + 2]]) / 3f);
                int k = Vector3.Dot(cw - band.position, band.forward) < 0f ? 0 : (Vector3.Dot(cw - ring.position, ring.forward) < 0f ? 1 : 2);
                s[k].Add(tri[i]); s[k].Add(tri[i + 1]); s[k].Add(tri[i + 2]);
            }
            mesh.subMeshCount = 3;
            for (int k = 0; k < 3; k++) mesh.SetTriangles(s[k], k);
            mf.sharedMesh = mesh;
            newMeshes.Add(mesh);
            System.Action<Material> navy = m =>
            {
                // recesses: near-black navy slots (ORIGINAL dark10 #363E8B), no back-lit holes, no pink / lilac veil terms
                C(m, "_HoleColor", "#03051A"); C(m, "_HoleGlow", "#0A1238"); F(m, "_GlowChance", 0f); F(m, "_HoleDarken", 0.16f);
                F(m, "_SheenStrength", 0f); F(m, "_Sparkle", 0f); F(m, "_Glow", 0.02f);
            };
            var violet = TunVariant(src, "M_DrumWall_tunViolet", m =>
            {
                // outer drum (door -> band): darker saturated violet metal, deep recesses, pink-violet light near the band
                C(m, "_DoorRampDark", "#12053A"); C(m, "_DoorRampMid", "#6A2CC4"); C(m, "_DoorRampCeil", "#5634CC"); C(m, "_DoorRampHigh", "#B474F2");
                F(m, "_DoorRampDeepBlue", 0f); F(m, "_DoorRampCap", 0.66f); F(m, "_HoleDarken", 0.2f);
            });
            var cobalt = TunVariant(src, "M_DrumWall_tunCobalt", m =>
            {
                // band -> gold ring: cobalt / electric-blue polished metal (pre-compensated for the violet grade), dark dash rows,
                // concentrated cyan-blue sheen, warm gold mirror next to the ring, darker body between the highlights
                C(m, "_DoorRampDark", "#010630"); C(m, "_DoorRampMid", "#0F38C4"); C(m, "_DoorRampCeil", "#0C42DC"); C(m, "_DoorRampHigh", "#2CA0FF");
                F(m, "_DoorRampDeepBlue", 0f); F(m, "_DoorRampCeilAmount", 1f); F(m, "_DoorRampCap", 0.5f); F(m, "_DoorRampScale", 0.9f);
                F(m, "_CeilingWidth", 0.62f);
                C(m, "_BaySheenColor", "#30D0FF"); F(m, "_BaySheen", 0.16f); F(m, "_MirrorF0", 0.22f);
                C(m, "_DoorSheenColor", "#1C8CFF"); F(m, "_DoorSheenPower", 34f);
                F(m, "_PinkSpillStrength", 0f);
                C(m, "_MirrorGold", "#D07820"); C(m, "_MirrorRim", "#142670"); C(m, "_MirrorCore", "#0A1C60"); C(m, "_MirrorWall", "#030A2C");
                C(m, "_DoorWarmColor", "#4A2408");
                navy(m);
            });
            var deep = TunVariant(src, "M_DrumWall_tunDeep", m =>
            {
                // inside the gold ring: blue-violet metal, layered light and shadow (navy recesses, cobalt top, violet sides)
                C(m, "_DoorRampDark", "#04083E"); C(m, "_DoorRampMid", "#2A3ACC"); C(m, "_DoorRampCeil", "#1E44D8"); C(m, "_DoorRampHigh", "#7C90FF");
                F(m, "_DoorRampDeepBlue", 0f); F(m, "_DoorRampCap", 0.58f); F(m, "_DoorRampScale", 1.1f);
                C(m, "_DoorSheenColor", "#2A5AD8"); F(m, "_DoorSheenPower", 18f);
                C(m, "_PinkSpill", "#8A48FF"); F(m, "_PinkSpillStrength", 0.05f);
                C(m, "_MirrorRim", "#3A2C9A"); C(m, "_MirrorGold", "#B0601C"); C(m, "_MirrorCore", "#22267A");
                navy(m);
            });
            r.sharedMaterials = new[] { violet, cobalt, deep };
            log.AppendLine($"  tun drum: {dt.name} split {s[0].Count / 3} / {s[1].Count / 3} / {s[2].Count / 3} tris (violet / cobalt / deep) from {src.name}");
        }

        static void TunDeep(StringBuilder log)
        {
            int n = 0;
            foreach (var t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                         .Where(t => t.name == "LedRim_s2" && t.parent && t.parent.name == "Rings"))
                foreach (var r in t.GetComponentsInChildren<Renderer>(true))
                {
                    var mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)
                    {
                        var b = TunBase(mats[i]);
                        if (b.StartsWith("M_HatchViolet_s2"))
                            mats[i] = TunVariant(mats[i], "M_HatchViolet_s2_tundeep", m =>
                            {
                                // nested arches = dimensional blue-violet metal: lit crown, dark underside, streak highlights
                                C(m, "_MidColor", "#4A3CD0"); C(m, "_LowColor", "#0A0838"); C(m, "_HighColor", "#C8B4FF");
                                C(m, "_BandColor", "#7C70F2"); C(m, "_RimColor", "#D070F0");
                                F(m, "_EnvReflect", 0.3f); F(m, "_StreakStrength", 0.7f); F(m, "_Contrast", 2.2f); F(m, "_Emission", 0.08f);
                                F(m, "_Brightness", 1.0f); F(m, "_FogAmount", 0.35f);
                            });
                        else if (b.StartsWith("M_RimGlow_s2"))
                            mats[i] = TunVariant(mats[i], "M_RimGlow_s2_tundeep", m => { C(m, "_Color", "#B04CFF"); F(m, "_Intensity", 0.45f); F(m, "_HaloBoost", 0.5f); });
                        else if (b.StartsWith("M_RimSpark_s2"))
                            mats[i] = TunVariant(mats[i], "M_RimSpark_s2_tundeep", m => { F(m, "_Intensity", 0.5f); });
                    }
                    r.sharedMaterials = mats; n++;
                }
            log.AppendLine($"  tun deep arches: {n} LedRim_s2 renderers restyled (blue-violet metal, dimmed lips)");
        }

        public const string TunScenePath = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_tun01.unity";

        /// <summary>Opens the saved protected art07 scene (READ only), applies tun_redx, renders R2 / R2_bg / portrait rig 33.5 / 38.5 /
        /// 44 m into outDir/new, restores the start state and (save) writes the separate protected copy TunScenePath with its
        /// mesh / material copies in Art/S2v1Test/Art/Tun01 (gitignored). Usable from the live Editor (script run) or TunnelBatch.</summary>
        public static string TunnelRun(string outDir, bool save)
        {
            var log = new StringBuilder();
            log.AppendLine($"S2 TUNNEL red-X pass (lead 20325f06, owner 08:29): base {S2v1TestScene.TestScenePath} (art07), save {save}");
            tunMats.Clear();
            var scene = EditorSceneManager.OpenScene(S2v1TestScene.TestScenePath);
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
            var ctx = new Ctx { runner = runner, cam = cam, log = log, outDir = outDir, mascot = mascot };
            TunRedX(ctx);
            RenderSet(runner, cam, $"{outDir}/new", new[] { 33.5f, 38.5f, 44f }, mascot);
            log.AppendLine($"rendered {outDir}/new");
            if (rig) { rig.aspectOverride = 0f; rig.transform.SetPositionAndRotation(rigPos, rigRot); }
            runner.TeleportTo(runnerStart, 0f);
            runner.transform.SetPositionAndRotation(runnerPos, runnerRot);
            cam.transform.SetPositionAndRotation(camPos, camRot); cam.fieldOfView = camFov;
            if (brain) brain.enabled = brainWas;
            if (save)
            {
                string dir = AssetDir + "/Tun01";
                Directory.CreateDirectory(dir);
                void Persist(Object o, string path)
                {
                    if (o == null || AssetDatabase.Contains(o)) return;
                    AssetDatabase.DeleteAsset(path);
                    AssetDatabase.CreateAsset(o, path);
                }
                foreach (var m in newMeshes.Where(m => m.name.EndsWith("_tun3"))) Persist(m, $"{dir}/{m.name}.asset");
                foreach (var m in tunMats) Persist(m, $"{dir}/{m.name}.mat");
                AssetDatabase.SaveAssets();
                if (!EditorSceneManager.SaveScene(scene, TunScenePath, true)) throw new System.Exception("saving " + TunScenePath + " failed");
                log.AppendLine($"SAVED protected copy {TunScenePath} ({tunMats.Count} materials + mesh in {dir}); art07 scene {S2v1TestScene.TestScenePath} and the main scene untouched");
            }
            Directory.CreateDirectory(outDir);
            File.WriteAllText($"{outDir}/summary.txt", log.ToString());
            return log.ToString();
        }

        /// <summary>Batch: Tools/unity_run.sh BubbleWash.EditorTools.S2ArtPass.TunnelBatch lead_tun -bwkOut Captures/s2art/tunNN [-bwkSave 1]</summary>
        public static void TunnelBatch()
        {
            try
            {
                Debug.Log("[BWK] S2 tunnel pass:\n" + TunnelRun(Arg("-bwkOut") ?? "Captures/s2art/tun_batch", Arg("-bwkSave") == "1"));
                EditorApplication.Exit(0);
            }
            catch (System.Exception e) { Debug.LogError("[BWK] S2 tunnel pass failed: " + e); EditorApplication.Exit(1); }
        }
    }
}
