// Mascot pose artist (workflow 7f86ccfe, OWNER 21:10 on PHONE_S3_v1.png: "I want him like the original: the pink character sitting on
// his booty ... like 8 out of 10"): a VERSIONED seated pose "sit v6" for the protected test scene
// Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity ONLY. Live-Editor menu items (run through Captures/lead_1128b/invoke.sh):
//  - Diagnose: which mascot / controller / clips the bezi01 runner uses, the posed "Slide" (0.25 s) bone layout in runner space,
//    the posed mesh parts (per material / per bone) bounds and the water surface under the runner pivot
//    -> Captures/mascot_1128/diag_<name>.txt (Captures/mascot_1128/diag_tag.txt: line 1 name, line 2 distances).
//  - Build Sit v6: copies the base controller's clips listed in Captures/mascot_1128/pose.txt into Art/BeziTest/Mascot/sit_v6/ with the
//    SAME clip names (the render tools and the runtime arm hold look "Slide" up by name), adds the pose of pose.txt as per-bone LOCAL
//    deltas measured on Slide at t0 (every clip keeps its own motion), routes them through Art/BeziTest/Mascot/Mascot_sit_v6
//    .overrideController assigned ONLY to the bezi01 mascot Animator, sets the visual offset (the Animator's own transform = the model
//    root inside SK_Mascot) and optional MascotAnimatorDriver fields -> Captures/mascot_1128/build_log.txt.
//  - Render Clip Check: rear rig + front eval renders of any clip at any time (lean / turn / jump checks), no save.
//  - Mascot Views: CaptureTools' mascot-alone M1..M4 renders (for Tools/mascot_owner_sheet.py --accept), no save.
//  - Revert: shared controller back, offset 0, driver fields back to the values before v6, scene bone pose back from scene_pose_backup.json.
//  - Bake Pose Into Scene (22:50): the live captures show the SAVED bone pose (no re-skin between SampleAnimation and Render), so Build and
//    this menu sample the effective Slide@0.25 into the scene bones and save; Render Clip Check renders a BakeMesh copy (true pose).
//  - v7 (2026-11-29, lead d22c6cff): Build View Legs v7 / Remove View Legs v7 = the view-dependent legs (Art/BeziTest/Mascot/MascotViewLegs.cs:
//    rear camera -> soles + pads to the rear camera like the original's rear shots, front camera -> the sit v6b-2 legs); Revert removes it too;
//    Render Clip Check renders the skinned mesh with per-render re-skinning instead of the BakeMesh swap (shows the view legs per camera).
// Never edits the shared clips / controller / FBX / materials or the main game scenes; v4 / v5 stay the complete fallback.
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using BubbleWash.EditorTools;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.MascotLive
{
    public static class MascotTest
    {
        const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string ArtRoot = "Assets/BubbleWashKingdom/Art/BeziTest";
        const string Dir = ArtRoot + "/Mascot";
        const string ClipDir = Dir + "/sit_v6";
        const string OverridePath = Dir + "/Mascot_sit_v6.overrideController";
        const string BaseCtrlPath = "Assets/BubbleWashKingdom/Animation/Mascot.controller";
        const string Out = "Captures/mascot_1128";
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        const BindingFlags BF = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

        // the driver values before v6 (diagnosed 21:25): restored by Revert
        static readonly (string field, float value)[] DriverDefaults =
            { ("seatedArmsRide", 1f), ("seatedArmsAction", 0.5f), ("armHoldRide", 0.7f), ("armHoldAction", 0.55f) };

        static readonly Dictionary<string, string> PreferredChild = new Dictionary<string, string>
        {
            { "root", "body" }, { "body", "head" }, { "head", "hat" }, { "hat", "hat_tip" }, { "hat_tip", "pompom" },
            { "arm.L", "hand.L" }, { "arm.R", "hand.R" }, { "leg.L", "foot.L" }, { "leg.R", "foot.R" },
        };

        // ------------------------------------------------------------------------------------------------ helpers
        static string F(float v) => v.ToString("0.000", IC);
        static string V(Vector3 v) => "(" + F(v.x) + "," + F(v.y) + "," + F(v.z) + ")";
        static float Wrap(float a) => a > 180f ? a - 360f : a;
        static string E(Quaternion q) { var e = q.eulerAngles; return string.Format(IC, "({0:0.0},{1:0.0},{2:0.0})", Wrap(e.x), Wrap(e.y), Wrap(e.z)); }

        static Vector3 V3(string s)
        {
            var p = s.Split(',').Select(x => float.Parse(x.Trim(), IC)).ToArray();
            return new Vector3(p[0], p[1], p[2]);
        }

        static string PathOf(Transform t)
        {
            var sb = new StringBuilder(t.name);
            for (var p = t.parent; p != null; p = p.parent) sb.Insert(0, p.name + "/");
            return "/" + sb;
        }

        static bool InBezi()
        {
            var s = EditorSceneManager.GetActiveScene();
            if (s.path == BeziScene) return true;
            Debug.LogError("[MASCOT] active scene is not bezi01: " + s.path);
            return false;
        }

        static RunnerController Runner() => Object.FindFirstObjectByType<RunnerController>();
        static Animator MascotAnimator(RunnerController r) => r != null ? r.GetComponentInChildren<Animator>(true) : null;

        static void CallS2(string method, params object[] args) =>
            typeof(S2v1TestScene).GetMethod(method, BF).Invoke(null, args);

        static string[] ReadLines(string path) =>
            File.Exists(path) ? File.ReadAllLines(path).Select(x => x.Trim()).Where(x => x.Length > 0 && !x.StartsWith("#")).ToArray() : new string[0];

        // ------------------------------------------------------------------------------------------------ scene pose (22:50 finding)
        // Live-Editor captures (LeadS2Live Render Set, CaptureMascotViews, Render Clip Check) call SampleAnimation and Camera.Render in the
        // SAME editor tick: the skinned mesh is not re-skinned in between, so every capture shows the bone pose SAVED in the scene (the
        // pre-v6 pose with the legs backward), whatever clip was sampled (proof: Captures/mascot_1128/chk_stale/ Slide / Jump / Bump render
        // identically). Fix inside the test scene only: bake the effective Slide@0.25 into the scene mascot's bones (recorded prefab-instance
        // overrides, saved), so the next editor tick skins that pose; Revert restores the original bone pose from scene_pose_backup.json.
        // Play Mode is unaffected (the Animator drives the bones from the override controller every frame).
        const string PoseBackup = Out + "/scene_pose_backup.json";

        [System.Serializable] class BoneRec { public string path; public Vector3 p; public Quaternion r; public Vector3 s; }
        [System.Serializable] class PoseRec { public List<BoneRec> bones = new List<BoneRec>(); }

        static Transform[] PoseBones(Animator animator) =>
            animator.GetComponentsInChildren<Transform>(true).Where(t => t != animator.transform && t.GetComponent<Renderer>() == null).ToArray();

        static void BackupScenePose(Animator animator, StringBuilder log)
        {
            if (File.Exists(PoseBackup)) { log.AppendLine("scene pose backup kept: " + PoseBackup); return; }
            var rec = new PoseRec();
            foreach (var t in PoseBones(animator))
                rec.bones.Add(new BoneRec { path = AnimationUtility.CalculateTransformPath(t, animator.transform), p = t.localPosition, r = t.localRotation, s = t.localScale });
            Directory.CreateDirectory(Out);
            File.WriteAllText(PoseBackup, JsonUtility.ToJson(rec, true));
            log.AppendLine("scene pose backup written: " + PoseBackup + " (" + rec.bones.Count + " transforms)");
        }

        static void RecordBones(Animator animator)
        {
            foreach (var t in PoseBones(animator))
            {
                if (PrefabUtility.IsPartOfPrefabInstance(t)) PrefabUtility.RecordPrefabInstancePropertyModifications(t);
                EditorUtility.SetDirty(t);
            }
        }

        /// <summary>Samples the Animator's effective clip (overrides applied) into the scene bones and records them (caller saves).</summary>
        static string BakeScenePose(Animator animator, string clipName, float t)
        {
            var clip = animator.runtimeAnimatorController != null
                ? animator.runtimeAnimatorController.animationClips.FirstOrDefault(c => c != null && c.name == clipName) : null;
            if (clip == null) return "bake skipped: no clip " + clipName;
            clip.SampleAnimation(animator.gameObject, t);
            RecordBones(animator);
            return "scene pose baked from " + AssetDatabase.GetAssetPath(clip) + " @" + t.ToString(IC);
        }

        static string RestoreScenePose(Animator animator)
        {
            if (!File.Exists(PoseBackup)) return "no scene pose backup - bones left as they are";
            var rec = JsonUtility.FromJson<PoseRec>(File.ReadAllText(PoseBackup));
            int n = 0;
            foreach (var b in rec.bones)
            {
                var t = animator.transform.Find(b.path);
                if (t == null) continue;
                t.localPosition = b.p; t.localRotation = b.r; t.localScale = b.s; n++;
            }
            RecordBones(animator);
            return "scene pose restored from " + PoseBackup + " (" + n + " transforms)";
        }

        /// <summary>Renders with the CURRENT bone pose: each enabled skinned renderer under the Animator is replaced by a temporary
        /// MeshRenderer holding its BakeMesh result (same materials / probes / layer) until Unswap. Never saved.</summary>
        static List<(SkinnedMeshRenderer smr, GameObject go)> SwapBaked(Animator animator)
        {
            var list = new List<(SkinnedMeshRenderer, GameObject)>();
            foreach (var smr in animator.GetComponentsInChildren<SkinnedMeshRenderer>(false))
            {
                if (!smr.enabled || smr.sharedMesh == null) continue;
                var mesh = new Mesh { name = smr.sharedMesh.name + "_baked", hideFlags = HideFlags.DontSave };
                smr.BakeMesh(mesh, true);
                var go = new GameObject(smr.name + "_baked_tmp") { hideFlags = HideFlags.DontSave, layer = smr.gameObject.layer };
                go.transform.SetPositionAndRotation(smr.transform.position, smr.transform.rotation);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterials = smr.sharedMaterials;
                mr.shadowCastingMode = smr.shadowCastingMode; mr.receiveShadows = smr.receiveShadows;
                mr.lightProbeUsage = smr.lightProbeUsage; mr.reflectionProbeUsage = smr.reflectionProbeUsage;
                mr.probeAnchor = smr.probeAnchor != null ? smr.probeAnchor : smr.transform;
                mr.renderingLayerMask = smr.renderingLayerMask;
                smr.enabled = false;
                list.Add((smr, go));
            }
            return list;
        }

        static void Unswap(List<(SkinnedMeshRenderer smr, GameObject go)> list)
        {
            foreach (var (smr, go) in list)
            {
                if (smr != null) smr.enabled = true;
                if (go == null) continue;
                var mf = go.GetComponent<MeshFilter>();
                if (mf != null && mf.sharedMesh != null) Object.DestroyImmediate(mf.sharedMesh);
                Object.DestroyImmediate(go);
            }
        }

        // ------------------------------------------------------------------------------------------------ model measurement
        class Model
        {
            public Transform root;                     // the Animator's transform (clip paths are relative to it)
            public Transform[] bones = new Transform[0];
            public readonly Dictionary<string, Transform> byName = new Dictionary<string, Transform>();
            public SkinnedMeshRenderer[] smrs = new SkinnedMeshRenderer[0];
            public readonly Dictionary<Transform, Vector3> tipLocal = new Dictionary<Transform, Vector3>();    // centroid of the bone's verts
            public readonly Dictionary<Transform, Vector3> padNormal = new Dictionary<Transform, Vector3>();   // avg PawPad normal (bone-local)
            public readonly Dictionary<Transform, Vector3> padCentre = new Dictionary<Transform, Vector3>();   // PawPad centroid (bone-local)
        }

        static Model Measure(Transform animRoot)
        {
            var m = new Model { root = animRoot };
            var arm = animRoot.Find("Armature");
            if (arm != null) m.bones = arm.GetComponentsInChildren<Transform>(true);
            foreach (var b in m.bones) if (!m.byName.ContainsKey(b.name)) m.byName[b.name] = b;
            m.smrs = animRoot.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var sum = new Dictionary<Transform, Vector3>(); var cnt = new Dictionary<Transform, int>();
            var nsum = new Dictionary<Transform, Vector3>(); var psum = new Dictionary<Transform, Vector3>(); var pcnt = new Dictionary<Transform, int>();
            foreach (var smr in m.smrs)
            {
                var mesh = smr.sharedMesh;
                if (mesh == null) continue;
                var bones = smr.bones; var bp = mesh.bindposes; var bw = mesh.boneWeights; var v = mesh.vertices; var nr = mesh.normals;
                if (bw.Length != v.Length || bp.Length != bones.Length) continue;
                for (int i = 0; i < v.Length; i++)
                {
                    int bi = bw[i].boneIndex0;
                    if (bi < 0 || bi >= bones.Length || bones[bi] == null || bw[i].weight0 < 0.5f) continue;
                    var t = bones[bi];
                    sum[t] = (sum.TryGetValue(t, out var s0) ? s0 : Vector3.zero) + bp[bi].MultiplyPoint3x4(v[i]);
                    cnt[t] = (cnt.TryGetValue(t, out var c0) ? c0 : 0) + 1;
                }
                if (nr.Length != v.Length) continue;
                var mats = smr.sharedMaterials;
                for (int k = 0; k < mesh.subMeshCount && k < mats.Length; k++)
                {
                    if (mats[k] == null || mats[k].name.IndexOf("PawPad", System.StringComparison.OrdinalIgnoreCase) < 0) continue;
                    var seen = new HashSet<int>();
                    foreach (int i in mesh.GetTriangles(k))
                    {
                        if (!seen.Add(i)) continue;
                        int bi = bw[i].boneIndex0;
                        if (bi < 0 || bi >= bones.Length || bones[bi] == null) continue;
                        var t = bones[bi];
                        nsum[t] = (nsum.TryGetValue(t, out var n0) ? n0 : Vector3.zero) + bp[bi].MultiplyVector(nr[i]);
                        psum[t] = (psum.TryGetValue(t, out var p0) ? p0 : Vector3.zero) + bp[bi].MultiplyPoint3x4(v[i]);
                        pcnt[t] = (pcnt.TryGetValue(t, out var q0) ? q0 : 0) + 1;
                    }
                }
            }
            foreach (var kv in sum) m.tipLocal[kv.Key] = kv.Value / cnt[kv.Key];
            foreach (var kv in psum) m.padCentre[kv.Key] = kv.Value / pcnt[kv.Key];
            // 21:55: the averaged PawPad normals disagree between the mirrored feet (foot.L's bind normals point inward), so the pad facing
            // is GEOMETRIC: from the centroid of the bone's dominant vertices to the centroid of its PawPad vertices (the sole side).
            foreach (var kv in m.padCentre)
            {
                Vector3 d = m.tipLocal.TryGetValue(kv.Key, out var tl) ? kv.Value - tl : Vector3.zero;
                if (d.sqrMagnitude > 1e-8f) m.padNormal[kv.Key] = d.normalized;
                else if (nsum.TryGetValue(kv.Key, out var ns) && ns.sqrMagnitude > 1e-12f) m.padNormal[kv.Key] = ns.normalized;
            }
            return m;
        }

        /// <summary>World direction of a bone: to its preferred child, else to the centroid of its dominantly weighted vertices.</summary>
        static Vector3 BoneDir(Model m, Transform b)
        {
            if (PreferredChild.TryGetValue(b.name, out var cn) && m.byName.TryGetValue(cn, out var c) && (c.position - b.position).sqrMagnitude > 1e-10f)
                return (c.position - b.position).normalized;
            if (m.tipLocal.TryGetValue(b, out var tl))
            {
                var d = b.TransformPoint(tl) - b.position;
                if (d.sqrMagnitude > 1e-10f) return d.normalized;
            }
            return b.up;
        }

        static void BonesTable(Model m, Transform frame, StringBuilder sb)
        {
            sb.AppendLine("  bone          parent       pos(runner)                dir(runner)                pad normal(runner)    local euler          len");
            foreach (var b in m.bones)
            {
                Vector3 p = frame.InverseTransformPoint(b.position), d = frame.InverseTransformDirection(BoneDir(m, b));
                string pad = m.padNormal.TryGetValue(b, out var pn) ? V(frame.InverseTransformDirection(b.TransformDirection(pn)).normalized) : "-";
                float len = 0f;
                if (PreferredChild.TryGetValue(b.name, out var cn) && m.byName.TryGetValue(cn, out var c)) len = (c.position - b.position).magnitude;
                else if (m.tipLocal.TryGetValue(b, out var tl)) len = (b.TransformPoint(tl) - b.position).magnitude;
                sb.AppendLine(string.Format(IC, "  {0,-13} {1,-12} {2,-26} {3,-26} {4,-21} {5,-20} {6:0.000}", b.name, b.parent != null ? b.parent.name : "-",
                    V(p), V(d), pad, E(b.localRotation), len));
            }
        }

        /// <summary>Posed mesh bounds in runner space: per renderer sub-mesh (material) and per dominant bone.</summary>
        static void PartBounds(Model m, Transform frame, StringBuilder sb)
        {
            var boneMin = new Dictionary<string, Vector3>(); var boneMax = new Dictionary<string, Vector3>(); var boneN = new Dictionary<string, int>();
            Vector3 allMin = Vector3.one * 1e9f, allMax = -Vector3.one * 1e9f;
            foreach (var smr in m.smrs)
            {
                var mesh = smr.sharedMesh;
                if (mesh == null) continue;
                var baked = new Mesh();
                smr.BakeMesh(baked, true);
                var v = baked.vertices;
                var bw = mesh.boneWeights; var bones = smr.bones; var mats = smr.sharedMaterials;
                var rp = new Vector3[v.Length];
                for (int i = 0; i < v.Length; i++) rp[i] = frame.InverseTransformPoint(smr.transform.position + smr.transform.rotation * v[i]);
                sb.AppendLine(string.Format(IC, "  renderer {0} mesh {1} verts {2} submeshes {3} lossyScale {4} enabled {5}", PathOf(smr.transform), mesh.name,
                    v.Length, mesh.subMeshCount, V(smr.transform.lossyScale), smr.enabled && smr.gameObject.activeInHierarchy));
                for (int k = 0; k < baked.subMeshCount; k++)
                {
                    var seen = new HashSet<int>(baked.GetTriangles(k));
                    if (seen.Count == 0) continue;
                    Vector3 mn = Vector3.one * 1e9f, mx = -Vector3.one * 1e9f, c = Vector3.zero;
                    foreach (int i in seen) { mn = Vector3.Min(mn, rp[i]); mx = Vector3.Max(mx, rp[i]); c += rp[i]; }
                    c /= seen.Count;
                    allMin = Vector3.Min(allMin, mn); allMax = Vector3.Max(allMax, mx);
                    sb.AppendLine(string.Format(IC, "    sub {0} {1,-22} verts {2,6} min {3} max {4} centre {5}", k, k < mats.Length && mats[k] != null ? mats[k].name : "-",
                        seen.Count, V(mn), V(mx), V(c)));
                }
                if (bw.Length == v.Length)
                    for (int i = 0; i < v.Length; i++)
                    {
                        int bi = bw[i].boneIndex0;
                        if (bi < 0 || bi >= bones.Length || bones[bi] == null || bw[i].weight0 < 0.5f) continue;
                        string n = bones[bi].name;
                        boneMin[n] = boneMin.TryGetValue(n, out var a) ? Vector3.Min(a, rp[i]) : rp[i];
                        boneMax[n] = boneMax.TryGetValue(n, out var b) ? Vector3.Max(b, rp[i]) : rp[i];
                        boneN[n] = (boneN.TryGetValue(n, out var c0) ? c0 : 0) + 1;
                    }
                Object.DestroyImmediate(baked);
            }
            sb.AppendLine("  whole mascot min " + V(allMin) + " max " + V(allMax) + " size " + V(allMax - allMin));
            FaceMetrics(m, frame, sb);
            foreach (var n in boneN.Keys.OrderBy(x => x))
                sb.AppendLine(string.Format(IC, "    bone verts {0,-10} n {1,6} min {2} max {3}", n, boneN[n], V(boneMin[n]), V(boneMax[n])));
        }

        /// <summary>Front-view face metrics in runner space (+z = toward the front eval camera): the cuff's lower edge above each eye vs the
        /// iris top, the mouth top between the eyes, the iris inner / lower edge and the paw pads (where they face, how far in front of the fur).</summary>
        static void FaceMetrics(Model m, Transform frame, StringBuilder sb)
        {
            foreach (var smr in m.smrs)
            {
                var mesh = smr.sharedMesh;
                if (mesh == null) continue;
                var baked = new Mesh();
                smr.BakeMesh(baked, true);
                var v = baked.vertices; var nr = baked.normals; var mats = smr.sharedMaterials;
                var rp = new Vector3[v.Length];
                for (int i = 0; i < v.Length; i++) rp[i] = frame.InverseTransformPoint(smr.transform.position + smr.transform.rotation * v[i]);
                HashSet<int> Sub(string matName)
                {
                    var hs = new HashSet<int>();
                    for (int k = 0; k < baked.subMeshCount && k < mats.Length; k++)
                        if (mats[k] != null && mats[k].name.StartsWith(matName)) hs.UnionWith(baked.GetTriangles(k));
                    return hs;
                }
                var cuff = Sub("M_HatCuff"); var iris = Sub("M_EyeIris"); var mouth = Sub("M_Mouth"); var fur = Sub("M_Fur"); var pad = Sub("M_PawPad");
                foreach (int side in new[] { -1, 1 })
                {
                    string s = side < 0 ? "L(-x)" : "R(+x)";
                    float cuffLow = 9f, irisTop = -9f, irisLow = 9f, irisIn = 9f, irisZ = -9f, cuffZ = -9f;
                    foreach (int i in cuff) { var p = rp[i]; if (p.x * side > 0.07f && p.x * side < 0.33f && p.z > 0.15f) { cuffLow = Mathf.Min(cuffLow, p.y); cuffZ = Mathf.Max(cuffZ, p.z); } }
                    foreach (int i in iris) { var p = rp[i]; if (p.x * side > 0f) { irisTop = Mathf.Max(irisTop, p.y); irisLow = Mathf.Min(irisLow, p.y); irisIn = Mathf.Min(irisIn, p.x * side); irisZ = Mathf.Max(irisZ, p.z); } }
                    sb.AppendLine(string.Format(IC, "  face {0}: cuff lower edge above the eye y {1} (front z {2}) | iris y {3}..{4} inner |x| {5} front z {6} | covered by the brim {7}",
                        s, F(cuffLow), F(cuffZ), F(irisLow), F(irisTop), F(irisIn), F(irisZ), F(Mathf.Max(0f, irisTop - cuffLow))));
                }
                float mouthTop = -9f, mouthLow = 9f, mouthHalfW = 0f;
                foreach (int i in mouth) { var p = rp[i]; if (Mathf.Abs(p.x) < 0.16f && p.y < 0.6f) { mouthTop = Mathf.Max(mouthTop, p.y); mouthLow = Mathf.Min(mouthLow, p.y); mouthHalfW = Mathf.Max(mouthHalfW, Mathf.Abs(p.x)); } }
                sb.AppendLine(string.Format(IC, "  face mouth (|x|<0.16, y<0.6): y {0}..{1} half width {2}", F(mouthLow), F(mouthTop), F(mouthHalfW)));
                // fur front surface per height band (to see whether the paws stand in front of the ball)
                var bands = new[] { 0.0f, 0.1f, 0.2f, 0.3f };
                var parts = new List<string>();
                foreach (float y0 in bands)
                {
                    float zf = -9f, xw = 0f;
                    foreach (int i in fur) { var p = rp[i]; if (p.y >= y0 && p.y < y0 + 0.1f && Mathf.Abs(p.x) < 0.6f) { zf = Mathf.Max(zf, p.z); xw = Mathf.Max(xw, Mathf.Abs(p.x)); } }
                    parts.Add(string.Format(IC, "y{0:0.0}: front z {1} half width {2}", y0, F(zf), F(xw)));
                }
                sb.AppendLine("  fur bands " + string.Join(" | ", parts));
                var bw = mesh.boneWeights; var sb2 = smr.bones;
                foreach (int side in new[] { -1, 1 })
                {
                    string fn = side < 0 ? "foot.L" : "foot.R";
                    Vector3 c = Vector3.zero; int cnt = 0; Vector3 mn = Vector3.one * 9f, mx = -Vector3.one * 9f;
                    foreach (int i in pad) { var p = rp[i]; if (i < bw.Length && bw[i].boneIndex0 < sb2.Length && sb2[bw[i].boneIndex0] != null && sb2[bw[i].boneIndex0].name == fn) { c += p; cnt++; mn = Vector3.Min(mn, p); mx = Vector3.Max(mx, p); } }
                    Vector3 fc = Vector3.zero; int fcnt = 0; Vector3 fmn = Vector3.one * 9f, fmx = -Vector3.one * 9f;
                    for (int i = 0; i < bw.Length && i < rp.Length; i++)
                        if (bw[i].weight0 >= 0.5f && bw[i].boneIndex0 < sb2.Length && sb2[bw[i].boneIndex0] != null && sb2[bw[i].boneIndex0].name == fn) { fc += rp[i]; fcnt++; fmn = Vector3.Min(fmn, rp[i]); fmx = Vector3.Max(fmx, rp[i]); }
                    if (cnt > 0 && fcnt > 0)
                        sb.AppendLine(string.Format(IC, "  {0} paw: verts centre {1} min {2} max {3} | pads n {4} centre {5} min {6} max {7} | sole facing (geometric) {8}",
                            fn, V(fc / fcnt), V(fmn), V(fmx), cnt, V(c / cnt), V(mn), V(mx), V((c / cnt - fc / fcnt).normalized)));
                }
                Object.DestroyImmediate(baked);
            }
        }

        static void WaterUnder(Transform frame, StringBuilder sb)
        {
            var p = frame.position;
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (!mr.enabled) continue;
                bool water = mr.name.IndexOf("Water", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                             mr.sharedMaterials.Any(x => x != null && x.name.IndexOf("Water", System.StringComparison.OrdinalIgnoreCase) >= 0);
                if (!water) continue;
                var b = mr.bounds;
                if (p.x < b.min.x - 1f || p.x > b.max.x + 1f || p.z < b.min.z - 1f || p.z > b.max.z + 1f) continue;
                var mf = mr.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null) continue;
                var mesh = mf.sharedMesh;
                if (!mesh.isReadable) { sb.AppendLine("    (mesh not readable) " + PathOf(mr.transform)); continue; }
                var v = mesh.vertices; var l2w = mr.transform.localToWorldMatrix;
                float top = float.MinValue, bot = float.MaxValue; int n = 0;
                for (int i = 0; i < v.Length; i++)
                {
                    var r = frame.InverseTransformPoint(l2w.MultiplyPoint3x4(v[i]));
                    if (Mathf.Abs(r.x) > 0.5f || Mathf.Abs(r.z) > 1.0f || Mathf.Abs(r.y) > 1.5f) continue;
                    top = Mathf.Max(top, r.y); bot = Mathf.Min(bot, r.y); n++;
                }
                if (n > 0)
                    sb.AppendLine(string.Format(IC, "    water {0} mats [{1}] verts near pivot {2}: y {3} .. {4}", PathOf(mr.transform),
                        string.Join(",", mr.sharedMaterials.Select(x => x != null ? x.name : "null")), n, F(bot), F(top)));
            }
        }

        // ------------------------------------------------------------------------------------------------ Diagnose
        [MenuItem("Bubble Wash/Mascot Test/Diagnose (bezi01)")]
        public static void DiagnoseMenu()
        {
            if (!InBezi()) return;
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);
            Directory.CreateDirectory(Out);
            var tag = ReadLines(Out + "/diag_tag.txt");
            string name = tag.Length > 0 ? tag[0] : "now";
            var dists = (tag.Length > 1 ? tag[1] : "130").Split(',').Select(s => float.Parse(s.Trim(), IC)).ToArray();
            var sb = new StringBuilder();
            try
            {
                var runner = Runner();
                var animator = MascotAnimator(runner);
                sb.AppendLine("MASCOT DIAG " + name + " at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC) + " scene " + scene.path);
                if (runner == null || animator == null) { sb.AppendLine("runner / animator missing"); return; }
                var modelRoot = animator.transform.parent;
                sb.AppendLine("runner " + PathOf(runner.transform) + "  visual " + (runner.visual != null ? PathOf(runner.visual) : "-"));
                sb.AppendLine("animator object " + PathOf(animator.transform) + "  model root " + (modelRoot != null ? PathOf(modelRoot) : "-"));
                sb.AppendLine("prefab source " + PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(animator.gameObject) + "  AnimatorBuilder.FbxPath " +
                              AnimatorBuilder.FbxPath + "  UseMascotV5 " + AnimatorBuilder.UseMascotV5);
                foreach (var t in new[] { runner.visual, modelRoot, animator.transform })
                    if (t != null) sb.AppendLine(string.Format(IC, "  local {0}: pos {1} rot {2} scale {3}", t.name, V(t.localPosition), E(t.localRotation), V(t.localScale)));
                var ctrl = animator.runtimeAnimatorController;
                sb.AppendLine("controller " + (ctrl != null ? ctrl.name + " [" + ctrl.GetType().Name + "] " + AssetDatabase.GetAssetPath(ctrl) : "null") +
                              "  applyRootMotion " + animator.applyRootMotion + "  avatar " + (animator.avatar != null ? animator.avatar.name : "null"));
                if (ctrl is AnimatorOverrideController oc) sb.AppendLine("  override base " + AssetDatabase.GetAssetPath(oc.runtimeAnimatorController));
                if (ctrl != null)
                    foreach (var ac in ctrl.animationClips.Where(x => x != null).Distinct())
                        sb.AppendLine(string.Format(IC, "  clip {0,-12} len {1:0.00} loop {2} bindings {3} path {4}", ac.name, ac.length, ac.isLooping,
                            AnimationUtility.GetCurveBindings(ac).Length, AssetDatabase.GetAssetPath(ac)));
                var drv = runner.GetComponent<MascotAnimatorDriver>();
                if (drv != null)
                {
                    var so = new SerializedObject(drv);
                    var it = so.GetIterator();
                    var parts = new List<string>();
                    for (bool enter = true; it.NextVisible(enter); enter = it.propertyType == SerializedPropertyType.Generic)
                        if (it.propertyType == SerializedPropertyType.Float) parts.Add(it.propertyPath + "=" + it.floatValue.ToString("0.###", IC));
                    sb.AppendLine("driver " + string.Join(" ", parts));
                }
                var m = Measure(animator.transform);
                sb.AppendLine("bones " + m.bones.Length + "  skinned renderers " + m.smrs.Length + "  pad normals on [" + string.Join(",", m.padNormal.Keys.Select(k => k.name)) + "]");
                foreach (float d in dists)
                {
                    CallS2("PoseRunner", runner, d);
                    var frame = runner.transform;
                    sb.AppendLine();
                    sb.AppendLine(string.Format(IC, "== d {0:0.0}: runner pos {1} fwd {2} up {3}  visual local rot {4} slope {5:0.0} curvature {6:0.000}", d,
                        V(frame.position), V(frame.forward), V(frame.up), runner.visual != null ? E(runner.visual.localRotation) : "-", runner.Frame.slope, runner.Frame.curvature));
                    sb.AppendLine(" water surface under the pivot (runner space y, |x|<0.5, |z|<1.0):");
                    WaterUnder(frame, sb);
                    sb.AppendLine(" bones (Slide @0.25):");
                    BonesTable(m, frame, sb);
                    sb.AppendLine(" posed mesh bounds (runner space):");
                    PartBounds(m, frame, sb);
                }
            }
            catch (System.Exception e) { sb.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally
            {
                File.WriteAllText(Out + "/diag_" + name + ".txt", sb.ToString());
                EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single);   // drop the capture pose, never saved
            }
        }

        // ------------------------------------------------------------------------------------------------ Build Sit v6
        static Dictionary<Transform, (Vector3 p, Quaternion r, Vector3 s)> Snap(IEnumerable<Transform> bones) =>
            bones.ToDictionary(b => b, b => (b.localPosition, b.localRotation, b.localScale));

        static void Restore(Dictionary<Transform, (Vector3 p, Quaternion r, Vector3 s)> snap)
        {
            foreach (var kv in snap) { kv.Key.localPosition = kv.Value.p; kv.Key.localRotation = kv.Value.r; kv.Key.localScale = kv.Value.s; }
        }

        static void ApplyOp(string[] a, Model m, StringBuilder log)
        {
            if (a.Length < 3 || !m.byName.TryGetValue(a[1], out var b)) { log.AppendLine("  op skipped (bone / args): " + string.Join("|", a)); return; }
            Vector3 d0 = BoneDir(m, b), p0 = b.position;
            switch (a[0])
            {
                case "rot":     // world (= runner) axes about the bone pivot, Quaternion.Euler(x,y,z) pre-multiplied
                    b.rotation = Quaternion.Euler(V3(a[2])) * b.rotation; break;
                case "lrot":    // the bone's own local axes
                    b.localRotation = b.localRotation * Quaternion.Euler(V3(a[2])); break;
                case "aim":     // point the bone (to its child / vertex centroid) along a runner-space direction; optional weight
                {
                    var q = Quaternion.FromToRotation(d0, V3(a[2]).normalized);
                    float w = a.Length > 3 ? float.Parse(a[3], IC) : 1f;
                    b.rotation = Quaternion.Slerp(Quaternion.identity, q, w) * b.rotation;
                    break;
                }
                case "twist":   // roll about the bone's own direction (deg)
                    b.rotation = Quaternion.AngleAxis(float.Parse(a[2], IC), d0) * b.rotation; break;
                case "sole":    // turn the PawPad normal of this bone onto a runner-space direction (full rotation)
                case "face":    // the same, but only by rolling about the bone direction (keeps the aim)
                {
                    if (!m.padNormal.TryGetValue(b, out var nl)) { log.AppendLine("  op skipped (no PawPad verts on " + b.name + ")"); return; }
                    Vector3 n = b.TransformDirection(nl).normalized, tgt = V3(a[2]).normalized;
                    if (a[0] == "sole") b.rotation = Quaternion.FromToRotation(n, tgt) * b.rotation;
                    else
                    {
                        Vector3 n2 = Vector3.ProjectOnPlane(n, d0), t2 = Vector3.ProjectOnPlane(tgt, d0);
                        if (n2.sqrMagnitude > 1e-8f && t2.sqrMagnitude > 1e-8f) b.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(n2, t2, d0), d0) * b.rotation;
                    }
                    break;
                }
                case "move":    // translate the bone pivot in runner space (m)
                    b.position += V3(a[2]); break;
                case "scale":   // multiply the bone's local scale
                    b.localScale = Vector3.Scale(b.localScale, V3(a[2])); break;
                default:
                    log.AppendLine("  unknown op: " + string.Join("|", a)); return;
            }
            string pad = m.padNormal.TryGetValue(b, out var pn) ? " pad " + V(b.TransformDirection(pn).normalized) : "";
            log.AppendLine("  " + string.Join("|", a) + "  dir " + V(d0) + " -> " + V(BoneDir(m, b)) + "  pos " + V(p0) + " -> " + V(b.position) + pad);
        }

        static AnimationClip BuildClip(AnimationClip src, GameObject go, Dictionary<string, Transform> byPath,
                                       Dictionary<Transform, (Vector3 p, Quaternion r, Vector3 s)> rest,
                                       Dictionary<string, (Quaternion r, Vector3 p, Vector3 s)> delta)
        {
            var clip = new AnimationClip { name = src.name, frameRate = src.frameRate };
            foreach (var b in AnimationUtility.GetCurveBindings(src))
            {
                bool tr = b.type == typeof(Transform) && delta.ContainsKey(b.path) &&
                          (b.propertyName.StartsWith("m_LocalRotation") || b.propertyName.StartsWith("m_LocalPosition") ||
                           b.propertyName.StartsWith("m_LocalScale") || b.propertyName.StartsWith("localEulerAngles"));
                if (!tr) AnimationUtility.SetEditorCurve(clip, b, AnimationUtility.GetEditorCurve(src, b));
            }
            foreach (var b in AnimationUtility.GetObjectReferenceCurveBindings(src))
                AnimationUtility.SetObjectReferenceCurve(clip, b, AnimationUtility.GetObjectReferenceCurve(src, b));
            int n = Mathf.Max(2, Mathf.RoundToInt(src.length * 30f));
            var paths = delta.Keys.Where(byPath.ContainsKey).ToArray();
            var keys = new List<Keyframe>[paths.Length, 10];
            for (int i = 0; i < paths.Length; i++) for (int c = 0; c < 10; c++) keys[i, c] = new List<Keyframe>();
            var prev = new Quaternion[paths.Length];
            for (int k = 0; k <= n; k++)
            {
                float t = src.length * k / n;
                Restore(rest);
                src.SampleAnimation(go, t);
                for (int i = 0; i < paths.Length; i++)
                {
                    var tr = byPath[paths[i]]; var d = delta[paths[i]];
                    Quaternion q = tr.localRotation * d.r;
                    if (k > 0 && Quaternion.Dot(prev[i], q) < 0f) q = new Quaternion(-q.x, -q.y, -q.z, -q.w);
                    prev[i] = q;
                    Vector3 p = tr.localPosition + d.p, s = Vector3.Scale(tr.localScale, d.s);
                    float[] val = { q.x, q.y, q.z, q.w, p.x, p.y, p.z, s.x, s.y, s.z };
                    for (int c = 0; c < 10; c++) keys[i, c].Add(new Keyframe(t, val[c]));
                }
            }
            string[] props = { "m_LocalRotation.x", "m_LocalRotation.y", "m_LocalRotation.z", "m_LocalRotation.w",
                               "m_LocalPosition.x", "m_LocalPosition.y", "m_LocalPosition.z", "m_LocalScale.x", "m_LocalScale.y", "m_LocalScale.z" };
            for (int i = 0; i < paths.Length; i++)
                for (int c = 0; c < 10; c++)
                {
                    var cv = new AnimationCurve(keys[i, c].ToArray());
                    for (int j = 0; j < cv.length; j++) cv.SmoothTangents(j, 0f);
                    AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve(paths[i], typeof(Transform), props[c]), cv);
                }
            AnimationUtility.SetAnimationClipSettings(clip, AnimationUtility.GetAnimationClipSettings(src));
            AnimationUtility.SetAnimationEvents(clip, AnimationUtility.GetAnimationEvents(src));
            clip.EnsureQuaternionContinuity();
            return clip;
        }

        static AnimationClip SaveClip(AnimationClip clip, string path)
        {
            var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
            if (existing == null) { AssetDatabase.CreateAsset(clip, path); return AssetDatabase.LoadAssetAtPath<AnimationClip>(path); }
            EditorUtility.CopySerialized(clip, existing);
            existing.name = Path.GetFileNameWithoutExtension(path);
            EditorUtility.SetDirty(existing);
            Object.DestroyImmediate(clip);
            return existing;
        }

        [MenuItem("Bubble Wash/Mascot Test/Build Sit v6 (bezi01)")]
        public static void BuildMenu()
        {
            if (!InBezi()) return;
            var log = new StringBuilder();
            log.AppendLine("BUILD sit_v6 at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC));
            GameObject tmp = null;
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.isDirty) EditorSceneManager.SaveScene(scene);
                var runner = Runner();
                var animator = MascotAnimator(runner);
                var baseCtrl = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(BaseCtrlPath);
                if (runner == null || animator == null || baseCtrl == null) { log.AppendLine("runner / animator / base controller missing"); return; }
                float t0 = 0.25f;
                var clipNames = new List<string> { "Slide", "LeanLeft", "LeanRight", "TurnLeft", "TurnRight", "Accelerate", "Splash", "Bump", "Jump", "Idle" };
                Vector3? offset = null;
                var driverSets = new List<(string f, float v)>();
                var ops = new List<string[]>();
                foreach (var l in ReadLines(Out + "/pose.txt"))
                {
                    var a = l.Split('|').Select(x => x.Trim()).ToArray();
                    switch (a[0])
                    {
                        case "t0": t0 = float.Parse(a[1], IC); break;
                        case "clips": clipNames = a[1].Split(',').Select(x => x.Trim()).Where(x => x.Length > 0).ToList(); break;
                        case "offset": offset = V3(a[1]); break;
                        case "driver": driverSets.Add((a[1], float.Parse(a[2], IC))); break;
                        default: ops.Add(a); break;
                    }
                }
                log.AppendLine("t0 " + t0 + "  clips " + string.Join(",", clipNames) + "  ops " + ops.Count + "  offset " + (offset.HasValue ? V(offset.Value) : "-"));

                // temporary copy of the scene model (never saved) at the origin, rotated like SK_Mascot under Visual: runner space = world
                var modelRoot = animator.transform.parent;
                tmp = Object.Instantiate(modelRoot.gameObject);
                tmp.hideFlags = HideFlags.HideAndDontSave;
                tmp.transform.SetPositionAndRotation(Vector3.zero, modelRoot.localRotation);
                tmp.transform.localScale = modelRoot.localScale;
                var tAnim = tmp.transform.Find(animator.transform.name);
                tAnim.localPosition = Vector3.zero;
                tAnim.localRotation = animator.transform.localRotation;
                var m = Measure(tAnim);
                var rest = Snap(m.bones);
                var byPath = m.bones.ToDictionary(b => AnimationUtility.CalculateTransformPath(b, tAnim), b => b);
                var srcClips = baseCtrl.animationClips.Where(c => c != null).Distinct().ToList();
                var slide = srcClips.FirstOrDefault(c => c.name == "Slide");
                if (slide == null) { log.AppendLine("no Slide clip in the base controller"); return; }

                Restore(rest);
                slide.SampleAnimation(tAnim.gameObject, t0);
                var before = Snap(m.bones);
                log.AppendLine("ops on Slide @" + t0.ToString(IC) + " (runner space: +x right, +y up, +z forward):");
                foreach (var op in ops) ApplyOp(op, m, log);
                var after = Snap(m.bones);
                var delta = new Dictionary<string, (Quaternion r, Vector3 p, Vector3 s)>();
                foreach (var b in m.bones)
                {
                    var o = before[b]; var nw = after[b];
                    bool same = Quaternion.Angle(o.r, nw.r) < 0.01f && (nw.p - o.p).sqrMagnitude < 1e-12f && (nw.s - o.s).sqrMagnitude < 1e-12f;
                    if (same) continue;
                    var ds = new Vector3(Mathf.Abs(o.s.x) > 1e-6f ? nw.s.x / o.s.x : 1f, Mathf.Abs(o.s.y) > 1e-6f ? nw.s.y / o.s.y : 1f, Mathf.Abs(o.s.z) > 1e-6f ? nw.s.z / o.s.z : 1f);
                    string path = AnimationUtility.CalculateTransformPath(b, tAnim);
                    delta[path] = (Quaternion.Inverse(o.r) * nw.r, nw.p - o.p, ds);
                    log.AppendLine(string.Format(IC, "  delta {0,-44} rot {1:0.0} deg {2}  pos {3}  scale {4}", path, Quaternion.Angle(o.r, nw.r), E(Quaternion.Inverse(o.r) * nw.r), V(nw.p - o.p), V(ds)));
                }
                log.AppendLine(" posed v6 (temp copy, runner space, before the visual offset):");
                BonesTable(m, tmp.transform, log);
                PartBounds(m, tmp.transform, log);

                if (!AssetDatabase.IsValidFolder(Dir)) AssetDatabase.CreateFolder(ArtRoot, "Mascot");
                if (!AssetDatabase.IsValidFolder(ClipDir)) AssetDatabase.CreateFolder(Dir, "sit_v6");
                var built = new Dictionary<AnimationClip, AnimationClip>();
                foreach (var cn in clipNames)
                {
                    var src = srcClips.FirstOrDefault(c => c.name == cn);
                    if (src == null) { log.AppendLine("  clip " + cn + " not in the base controller - skipped"); continue; }
                    var nc = BuildClip(src, tAnim.gameObject, byPath, rest, delta);
                    var saved = SaveClip(nc, ClipDir + "/" + cn + ".anim");
                    built[src] = saved;
                    log.AppendLine(string.Format(IC, "  built {0} <- {1} ({2:0.00} s)", AssetDatabase.GetAssetPath(saved), AssetDatabase.GetAssetPath(src), src.length));
                }
                Object.DestroyImmediate(tmp); tmp = null;

                var ov = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(OverridePath);
                if (ov == null)
                {
                    ov = new AnimatorOverrideController(baseCtrl) { name = "Mascot_sit_v6" };
                    AssetDatabase.CreateAsset(ov, OverridePath);
                }
                else ov.runtimeAnimatorController = baseCtrl;
                var list = new List<KeyValuePair<AnimationClip, AnimationClip>>(ov.overridesCount);
                ov.GetOverrides(list);
                for (int i = 0; i < list.Count; i++)
                    list[i] = new KeyValuePair<AnimationClip, AnimationClip>(list[i].Key, built.TryGetValue(list[i].Key, out var nc2) ? nc2 : null);
                ov.ApplyOverrides(list);
                EditorUtility.SetDirty(ov);
                AssetDatabase.SaveAssets();

                animator.runtimeAnimatorController = ov;
                EditorUtility.SetDirty(animator);
                var seen = ov.animationClips.Where(c => c != null && c.name == "Slide").Distinct().ToList();
                log.AppendLine("override " + OverridePath + " assigned to " + PathOf(animator.transform) + "; name lookup 'Slide' -> " +
                               string.Join(", ", seen.Select(c => AssetDatabase.GetAssetPath(c))));
                if (offset.HasValue)
                {
                    log.AppendLine("visual offset " + PathOf(animator.transform) + " localPosition " + V(animator.transform.localPosition) + " -> " + V(offset.Value));
                    animator.transform.localPosition = offset.Value;
                    EditorUtility.SetDirty(animator.transform);
                }
                var drv = runner.GetComponent<MascotAnimatorDriver>();
                if (drv != null && driverSets.Count > 0)
                {
                    var so = new SerializedObject(drv);
                    foreach (var (f, v) in driverSets)
                    {
                        var p = so.FindProperty(f);
                        if (p == null || p.propertyType != SerializedPropertyType.Float) { log.AppendLine("driver field not found: " + f); continue; }
                        log.AppendLine(string.Format(IC, "driver {0}: {1} -> {2}", f, p.floatValue, v));
                        p.floatValue = v;
                    }
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                // 22:50: the live-Editor captures show the SAVED bone pose (no re-skin between SampleAnimation and Render) -> bake it
                BackupScenePose(animator, log);
                log.AppendLine(BakeScenePose(animator, "Slide", t0));
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                log.AppendLine("scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally
            {
                if (tmp != null) Object.DestroyImmediate(tmp);
                Directory.CreateDirectory(Out);
                File.WriteAllText(Out + "/build_log.txt", log.ToString());
            }
        }

        // ------------------------------------------------------------------------------------------------ Revert
        [MenuItem("Bubble Wash/Mascot Test/Revert to shared controller (bezi01)")]
        public static void RevertMenu()
        {
            if (!InBezi()) return;
            var log = new StringBuilder("REVERT at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC) + "\n");
            var scene = EditorSceneManager.GetActiveScene();
            var runner = Runner();
            var animator = MascotAnimator(runner);
            if (animator != null)
            {
                animator.runtimeAnimatorController = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(BaseCtrlPath);
                animator.transform.localPosition = Vector3.zero;
                EditorUtility.SetDirty(animator); EditorUtility.SetDirty(animator.transform);
                log.AppendLine("controller -> " + BaseCtrlPath + ", offset -> 0");
                log.AppendLine(RestoreScenePose(animator));
                log.AppendLine(RemoveViewLegs(animator));
            }
            var drv = runner != null ? runner.GetComponent<MascotAnimatorDriver>() : null;
            if (drv != null)
            {
                var so = new SerializedObject(drv);
                foreach (var (f, v) in DriverDefaults) { var p = so.FindProperty(f); if (p != null) { log.AppendLine(f + " " + p.floatValue + " -> " + v); p.floatValue = v; } }
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Directory.CreateDirectory(Out);
            File.WriteAllText(Out + "/revert_log.txt", log.ToString());
        }

        // ------------------------------------------------------------------------------------------------ Bake Pose Into Scene
        // Captures/mascot_1128/bake_tag.txt (optional): line 1 "Clip@time" (default Slide@0.25, from the Animator's controller incl. overrides).
        [MenuItem("Bubble Wash/Mascot Test/Bake Pose Into Scene (bezi01)")]
        public static void BakePoseMenu()
        {
            if (!InBezi()) return;
            var scene = EditorSceneManager.GetActiveScene();
            var log = new StringBuilder("BAKE POSE at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC) + "\n");
            try
            {
                var animator = MascotAnimator(Runner());
                if (animator == null) { log.AppendLine("no mascot animator"); return; }
                var tag = ReadLines(Out + "/bake_tag.txt");
                var p = (tag.Length > 0 ? tag[0] : "Slide@0.25").Split('@');
                float t = p.Length > 1 ? float.Parse(p[1], IC) : 0.25f;
                BackupScenePose(animator, log);
                log.AppendLine(BakeScenePose(animator, p[0].Trim(), t));
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                log.AppendLine("scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally { Directory.CreateDirectory(Out); File.WriteAllText(Out + "/bake_log.txt", log.ToString()); }
        }

        // ------------------------------------------------------------------------------------------------ View Legs v7 (2026-11-29)
        // Mascot v7 (lead d22c6cff): the REAR pose of the view-dependent legs (Art/BeziTest/Mascot/MascotViewLegs.cs, bezi01 mascot only).
        // Captures/mascot_1128/pose_rear_v7.txt: settings "t0|0.25", "from|base" (ops start from the SHARED controller's Slide = the v5 legs
        // backward, like the v7 variant tests) or "from|current", optional "strength|1", "rearFullCos|-0.5", "frontFullCos|-0.1",
        // "blendSpeed|3", "pivotHeight|0.4"; every other line = a pose.txt op (aim / move / sole / rot / scale ...). The legs' REAR locals
        // minus the current controller's Slide@t0 (= sit v6b-2, the FRONT pose) become per-bone local deltas on the component; scene saved.
        const string RearPoseFile = Out + "/pose_rear_v7.txt";
        static readonly string[] ViewLegBones = { "leg.L", "foot.L", "leg.R", "foot.R" };

        [MenuItem("Bubble Wash/Mascot Test/Build View Legs v7 (bezi01)")]
        public static void BuildViewLegsMenu()
        {
            if (!InBezi()) return;
            var log = new StringBuilder("BUILD VIEW LEGS v7 at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC) + "\n");
            GameObject tmp = null;
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.isDirty) EditorSceneManager.SaveScene(scene);
                var runner = Runner();
                var animator = MascotAnimator(runner);
                var baseCtrl = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(BaseCtrlPath);
                if (runner == null || animator == null || baseCtrl == null || animator.runtimeAnimatorController == null) { log.AppendLine("runner / animator / controller missing"); return; }
                float t0 = 0.25f; string from = "base";
                var set = new Dictionary<string, float>();
                var ops = new List<string[]>();
                foreach (var l in ReadLines(RearPoseFile))
                {
                    var a = l.Split('|').Select(x => x.Trim()).ToArray();
                    switch (a[0])
                    {
                        case "t0": t0 = float.Parse(a[1], IC); break;
                        case "from": from = a[1]; break;
                        case "strength": case "rearFullCos": case "frontFullCos": case "blendSpeed": case "pivotHeight": set[a[0]] = float.Parse(a[1], IC); break;
                        default: ops.Add(a); break;
                    }
                }
                log.AppendLine("pose file " + RearPoseFile + "  t0 " + t0.ToString(IC) + "  from " + from + "  ops " + ops.Count);
                var effCtrl = animator.runtimeAnimatorController;
                var startClip = (from == "current" ? effCtrl : baseCtrl).animationClips.FirstOrDefault(c => c != null && c.name == "Slide");
                var frontClip = effCtrl.animationClips.FirstOrDefault(c => c != null && c.name == "Slide");
                if (startClip == null || frontClip == null) { log.AppendLine("no Slide clip"); return; }
                log.AppendLine("rear ops start from " + AssetDatabase.GetAssetPath(startClip) + ", front pose = " + AssetDatabase.GetAssetPath(frontClip) + " (controller " + effCtrl.name + ")");

                // temporary copy of the scene model (never saved) at the origin, rotated like SK_Mascot under Visual: runner space = world
                var modelRoot = animator.transform.parent;
                tmp = Object.Instantiate(modelRoot.gameObject);
                tmp.hideFlags = HideFlags.HideAndDontSave;
                tmp.transform.SetPositionAndRotation(Vector3.zero, modelRoot.localRotation);
                tmp.transform.localScale = modelRoot.localScale;
                var tAnim = tmp.transform.Find(animator.transform.name);
                tAnim.localPosition = Vector3.zero;
                tAnim.localRotation = animator.transform.localRotation;
                var m = Measure(tAnim);
                var rest = Snap(m.bones);

                Restore(rest);
                startClip.SampleAnimation(tAnim.gameObject, t0);
                log.AppendLine("REAR ops (runner space: +x right, +y up, +z forward = his face / travel):");
                foreach (var op in ops) ApplyOp(op, m, log);
                var rearPose = ViewLegBones.Where(m.byName.ContainsKey).ToDictionary(n => n, n => (p: m.byName[n].localPosition, r: m.byName[n].localRotation, s: m.byName[n].localScale));
                log.AppendLine(" REAR pose (temp copy, runner space, before the visual offset):");
                BonesTable(m, tmp.transform, log);
                PartBounds(m, tmp.transform, log);

                Restore(rest);
                frontClip.SampleAnimation(tAnim.gameObject, t0);
                var deltas = new List<BubbleWash.BeziTest.MascotViewLegs.BoneDelta>();
                foreach (var n in ViewLegBones)
                {
                    if (!rearPose.TryGetValue(n, out var rp)) { log.AppendLine("  bone missing: " + n); continue; }
                    var b = m.byName[n];
                    var d = new BubbleWash.BeziTest.MascotViewLegs.BoneDelta
                    {
                        path = AnimationUtility.CalculateTransformPath(b, tAnim),
                        rot = Quaternion.Inverse(b.localRotation) * rp.r,
                        pos = rp.p - b.localPosition,
                        scale = new Vector3(rp.s.x / b.localScale.x, rp.s.y / b.localScale.y, rp.s.z / b.localScale.z),
                    };
                    deltas.Add(d);
                    log.AppendLine(string.Format(IC, "  delta {0,-24} rot {1:0.0} deg {2}  pos {3}  scale {4}  (front local pos {5} rot {6} -> rear {7} {8})", d.path,
                        Quaternion.Angle(Quaternion.identity, d.rot), E(d.rot), V(d.pos), V(d.scale), V(b.localPosition), E(b.localRotation), V(rp.p), E(rp.r)));
                }
                Object.DestroyImmediate(tmp); tmp = null;

                var comp = animator.GetComponent<BubbleWash.BeziTest.MascotViewLegs>();
                bool added = comp == null;
                if (added) comp = animator.gameObject.AddComponent<BubbleWash.BeziTest.MascotViewLegs>();
                comp.animator = animator;
                comp.facing = animator.transform.parent;
                var faceWorld = Vector3.ProjectOnPlane(runner.Frame.forward, comp.facing.up);
                comp.faceLocalAxis = comp.facing.InverseTransformDirection(faceWorld.sqrMagnitude > 1e-6f ? faceWorld.normalized : runner.transform.forward).normalized;
                comp.rear = deltas.ToArray();
                if (set.TryGetValue("strength", out var sv)) comp.strength = sv;
                if (set.TryGetValue("rearFullCos", out var rc)) comp.rearFullCos = rc;
                if (set.TryGetValue("frontFullCos", out var fc)) comp.frontFullCos = fc;
                if (set.TryGetValue("blendSpeed", out var bs)) comp.blendSpeed = bs;
                if (set.TryGetValue("pivotHeight", out var ph)) comp.pivotHeight = ph;
                comp.Resolve();
                EditorUtility.SetDirty(comp);
                if (PrefabUtility.IsPartOfPrefabInstance(comp)) PrefabUtility.RecordPrefabInstancePropertyModifications(comp);
                log.AppendLine(string.Format(IC, "component {0} on {1}: facing {2} faceLocalAxis {3} (face world {4}, runner fwd {5}) strength {6} rearFullCos {7} frontFullCos {8} blendSpeed {9} pivotHeight {10}",
                    added ? "ADDED" : "updated", PathOf(animator.transform), PathOf(comp.facing), V(comp.faceLocalAxis), V(comp.facing.TransformDirection(comp.faceLocalAxis)),
                    V(runner.Frame.forward), comp.strength, comp.rearFullCos, comp.frontFullCos, comp.blendSpeed, comp.pivotHeight));
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                log.AppendLine("scene saved");
                Directory.CreateDirectory(Out + "/v7");
                File.WriteAllText(Out + "/v7/view_legs_component.json", EditorJsonUtility.ToJson(comp, true));
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally
            {
                if (tmp != null) Object.DestroyImmediate(tmp);
                Directory.CreateDirectory(Out);
                File.WriteAllText(Out + "/view_legs_log.txt", log.ToString());
            }
        }

        static string RemoveViewLegs(Animator animator)
        {
            var comp = animator != null ? animator.GetComponent<BubbleWash.BeziTest.MascotViewLegs>() : null;
            if (comp == null) return "view legs: none";
            Object.DestroyImmediate(comp);
            foreach (var s in animator.GetComponentsInChildren<SkinnedMeshRenderer>(true)) s.forceMatrixRecalculationPerRender = false;
            return "view legs component removed from " + PathOf(animator.transform);
        }

        [MenuItem("Bubble Wash/Mascot Test/Remove View Legs v7 (bezi01)")]
        public static void RemoveViewLegsMenu()
        {
            if (!InBezi()) return;
            var scene = EditorSceneManager.GetActiveScene();
            string r = RemoveViewLegs(MascotAnimator(Runner()));
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Directory.CreateDirectory(Out);
            File.WriteAllText(Out + "/view_legs_log.txt", "REMOVE at " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", IC) + "\n" + r + "\nscene saved\n");
        }

        // ------------------------------------------------------------------------------------------------ Render Clip Check
        // v7 (2026-11-29): renders the skinned mascot itself with per-render re-skinning (forceMatrixRecalculationPerRender) instead of the
        // BakeMesh swap, so the view-dependent legs (MascotViewLegs) show per camera; without the component it is the true sampled pose too.
        // Captures/mascot_1128/check_tag.txt: line 1 output folder, line 2 distance, line 3 "Clip@time,Clip@time,..." (from the Animator's
        // current controller incl. overrides), optional line 4 front camera "ahead,height,lookY,fov" (default = LeadS2Live's 2.9,0.85,0.55,58).
        [MenuItem("Bubble Wash/Mascot Test/Render Clip Check (bezi01)")]
        public static void RenderCheckMenu()
        {
            if (!InBezi()) return;
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);
            var lines = ReadLines(Out + "/check_tag.txt");
            if (lines.Length < 3) { Debug.LogError("[MASCOT] check_tag.txt needs 3 lines"); return; }
            string outDir = Out + "/" + lines[0];
            Directory.CreateDirectory(outDir);
            float d = float.Parse(lines[1], IC);
            var fp = lines.Length > 3 ? lines[3].Split(',').Select(s => float.Parse(s.Trim(), IC)).ToArray() : new[] { 2.9f, 0.85f, 0.55f, 58f };
            try
            {
                var runner = Runner();
                var cam = Camera.main;
                var brain = cam.GetComponent<CinemachineBrain>();
                if (brain) brain.enabled = false;
                var animator = MascotAnimator(runner);
                var clips = animator.runtimeAnimatorController.animationClips;
                // v7: the skinned renderers re-skin per render (true sampled pose + the view-dependent legs per camera); reopened unsaved below
                foreach (var s in animator.GetComponentsInChildren<SkinnedMeshRenderer>(true)) s.forceMatrixRecalculationPerRender = true;
                foreach (var item in lines[2].Split(',').Select(x => x.Trim()).Where(x => x.Length > 0))
                {
                    var p = item.Split('@');
                    float t = p.Length > 1 ? float.Parse(p[1], IC) : 0.25f;
                    var clip = clips.FirstOrDefault(c => c != null && c.name == p[0]);
                    if (clip == null) { File.AppendAllText(outDir + "/missing.txt", item + "\n"); continue; }
                    CallS2("PoseRig", runner, cam, d, 720f / 1280f);
                    clip.SampleAnimation(animator.gameObject, t);
                    CaptureTools.Render(cam, 720, 1280, string.Format(IC, "{0}/rig_{1}_{2:0.00}_9x16.png", outDir, p[0], t));
                    CallS2("PoseRig", runner, cam, d, 16f / 9f);
                    clip.SampleAnimation(animator.gameObject, t);
                    Vector3 fwd = Vector3.ProjectOnPlane(runner.Frame.forward, Vector3.up).normalized;
                    Vector3 tgt = runner.transform.position + Vector3.up * fp[2];
                    Vector3 cp = runner.transform.position + fwd * fp[0] + Vector3.up * fp[1];
                    cam.transform.SetPositionAndRotation(cp, Quaternion.LookRotation(tgt - cp, Vector3.up));
                    cam.fieldOfView = fp[3];
                    CaptureTools.Render(cam, 1280, 720, string.Format(IC, "{0}/front_{1}_{2:0.00}_16x9.png", outDir, p[0], t));
                }
                File.WriteAllText(outDir + "/DONE.txt", "done " + System.DateTime.Now.ToString("HH:mm:ss", IC));
            }
            catch (System.Exception e) { File.WriteAllText(outDir + "/ERROR.txt", e.ToString()); Debug.LogException(e); }
            finally { EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single); }
        }

        // ------------------------------------------------------------------------------------------------ Mascot Views (M1..M4)
        // Captures/mascot_1128/views_tag.txt: line 1 output folder -> CaptureTools' mascot-alone M1 rear / M2 side / M3 front / M4 three-quarter
        // (S2 hero spot, Slide @0.25, neutral backdrop) for Tools/mascot_owner_sheet.py --accept. No save.
        [MenuItem("Bubble Wash/Mascot Test/Mascot Views (bezi01)")]
        public static void ViewsMenu()
        {
            if (!InBezi()) return;
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.isDirty) EditorSceneManager.SaveScene(scene);
            var lines = ReadLines(Out + "/views_tag.txt");
            string outDir = Out + "/" + (lines.Length > 0 ? lines[0] : "views");
            try
            {
                typeof(CaptureTools).GetMethod("CaptureMascotViews", BF).Invoke(null, new object[] { outDir + "/mascot" });
                File.WriteAllText(outDir + "/DONE.txt", "done " + System.DateTime.Now.ToString("HH:mm:ss", IC));
            }
            catch (System.Exception e) { Directory.CreateDirectory(outDir); File.WriteAllText(outDir + "/ERROR.txt", e.ToString()); Debug.LogException(e); }
            finally { EditorSceneManager.OpenScene(BeziScene, OpenSceneMode.Single); }
        }
    }
}
