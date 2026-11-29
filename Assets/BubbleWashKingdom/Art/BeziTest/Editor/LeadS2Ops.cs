// Lead 33f8b735 (owner master directive 2026-11-28 16:55): live-Editor art operations for the protected Bezi test scene ONLY.
// Ops file Captures/lead_1128b/ops.txt, one op per line ('#' = comment):
//   swap|<renderer hierarchy-path suffix or name prefix>|<source material name or *>|<new material name>
//       -> clones the source material ONCE into Assets/BubbleWashKingdom/Art/BeziTest/Lead/<new>.mat (never edits the original)
//          and assigns the clone on every matching renderer slot (tune it afterwards with "unity command material.set_properties").
//   xf|<hierarchy path>|px,py,pz|rx,ry,rz|sx,sy,sz        (local; "-" keeps a value)
//   active|<hierarchy path>|0 or 1
//   light|<hierarchy path>|intensity|r,g,b|range           ("-" keeps a value)
// The scene is saved after the ops (rollback: Captures/bezi_1128/rollback_pass1/).
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.LeadLive
{
    public static class LeadS2Ops
    {
        const string OpsFile = "Captures/lead_1128b/ops.txt";
        const string MatDir = "Assets/BubbleWashKingdom/Art/BeziTest/Lead";
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;

        static string PathOf(Transform t)
        {
            var sb = new StringBuilder(t.name);
            for (var p = t.parent; p != null; p = p.parent) sb.Insert(0, p.name + "/");
            return "/" + sb;
        }

        static bool Match(Transform t, string key) =>
            key.StartsWith("/") ? PathOf(t).EndsWith(key) || PathOf(t) == key : t.name.StartsWith(key);

        [MenuItem("Bubble Wash/Lead Live/Dump S2 Renderers (bezi01)")]
        public static void Dump()
        {
            if (EditorSceneManager.GetActiveScene().path != LeadS2Live.BeziScene) { Debug.LogError("[LEAD] not bezi01"); return; }
            var sb = new StringBuilder();
            foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                         .OrderBy(r => r.bounds.center.z))
            {
                if (r is ParticleSystemRenderer) continue;
                var b = r.bounds;
                sb.AppendLine(string.Format(IC, "{0}\tactive={1}\tc=({2:0.0},{3:0.0},{4:0.0})\tsize=({5:0.0},{6:0.0},{7:0.0})\tmats={8}",
                    PathOf(r.transform), r.gameObject.activeInHierarchy && r.enabled, b.center.x, b.center.y, b.center.z, b.size.x, b.size.y, b.size.z,
                    string.Join(",", r.sharedMaterials.Select(m => m ? m.name + "{" + m.shader.name + "}" : "null"))));
            }
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                sb.AppendLine(string.Format(IC, "LIGHT {0}\t{1}\ti={2:0.00}\tc=({3:0.00},{4:0.00},{5:0.00})\trange={6:0.0}\tpos=({7:0.0},{8:0.0},{9:0.0})\tactive={10}",
                    PathOf(l.transform), l.type, l.intensity, l.color.r, l.color.g, l.color.b, l.range, l.transform.position.x, l.transform.position.y, l.transform.position.z, l.isActiveAndEnabled));
            File.WriteAllText("Captures/lead_1128b/renderers.txt", sb.ToString());
        }

        static Vector3? V3(string s)
        {
            if (string.IsNullOrEmpty(s) || s.Trim() == "-") return null;
            var p = s.Split(',').Select(x => float.Parse(x.Trim(), IC)).ToArray();
            return new Vector3(p[0], p[1], p[2]);
        }

        [MenuItem("Bubble Wash/Lead Live/Apply Ops (bezi01)")]
        public static void Apply() => ApplyFrom(OpsFile, "Captures/lead_1128b/ops_log.txt");

        // lead a76fe2fb 19:40: the SECTIONS specialist's own ops file / log (never shares the lead's ops.txt)
        [MenuItem("Bubble Wash/Lead Live/Apply Ops SECTIONS (bezi01)")]
        public static void ApplySections() => ApplyFrom("Captures/sections_1128/ops.txt", "Captures/sections_1128/ops_log.txt");

        // lead 0abea002 20:15: the HALL specialist's own ops file / log (S1 entrance hall, track < 40 m)
        [MenuItem("Bubble Wash/Lead Live/Apply Ops HALL (bezi01)")]
        public static void ApplyHall() => ApplyFrom("Captures/hall_1128/ops.txt", "Captures/hall_1128/ops_log.txt");

        // lead d22c6cff 2026-11-29: the MASCOT specialist's own ops file / log
        [MenuItem("Bubble Wash/Lead Live/Apply Ops MASCOT (bezi01)")]
        public static void ApplyMascot() => ApplyFrom("Captures/mascot_1128/ops.txt", "Captures/mascot_1128/ops_log.txt");

        // lead 3e03275e 2026-11-29: S1 production channels (LOOK = lighting / materials, FX = splash / water FX)
        [MenuItem("Bubble Wash/Lead Live/Apply Ops LOOK (bezi01)")]
        public static void ApplyLook() => ApplyFrom("Captures/look_1129/ops.txt", "Captures/look_1129/ops_log.txt");
        [MenuItem("Bubble Wash/Lead Live/Apply Ops FX (bezi01)")]
        public static void ApplyFx() => ApplyFrom("Captures/fx_1129/ops.txt", "Captures/fx_1129/ops_log.txt");

        static void ApplyFrom(string opsFile, string logFile)
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != LeadS2Live.BeziScene) { Debug.LogError("[LEAD] not bezi01"); return; }
            var log = new StringBuilder();
            if (!AssetDatabase.IsValidFolder(MatDir)) AssetDatabase.CreateFolder("Assets/BubbleWashKingdom/Art/BeziTest", "Lead");
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            foreach (var raw in File.ReadAllLines(opsFile))
            {
                var line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#")) continue;
                var f = line.Split('|');
                try
                {
                    switch (f[0])
                    {
                        case "swap":
                        {
                            string dst = $"{MatDir}/{f[3]}.mat";
                            var clone = AssetDatabase.LoadAssetAtPath<Material>(dst);
                            int n = 0;
                            foreach (var t in all.Where(t => Match(t, f[1])))
                            {
                                var r = t.GetComponent<Renderer>();
                                if (r == null) continue;
                                var mats = r.sharedMaterials;
                                for (int i = 0; i < mats.Length; i++)
                                {
                                    if (mats[i] == null || (f[2] != "*" && mats[i].name != f[2])) continue;
                                    if (mats[i] == clone) continue;
                                    if (clone == null)
                                    {
                                        clone = new Material(mats[i]) { name = f[3] };
                                        AssetDatabase.CreateAsset(clone, dst);
                                    }
                                    mats[i] = clone; n++;
                                }
                                r.sharedMaterials = mats;
                            }
                            log.AppendLine($"swap {f[1]} {f[2]} -> {dst}: {n} slots");
                            break;
                        }
                        case "xf":
                        {
                            int n = 0;
                            foreach (var t in all.Where(t => PathOf(t) == f[1]))
                            {
                                var p = V3(f.Length > 2 ? f[2] : null); var e = V3(f.Length > 3 ? f[3] : null); var s = V3(f.Length > 4 ? f[4] : null);
                                if (p.HasValue) t.localPosition = p.Value;
                                if (e.HasValue) t.localEulerAngles = e.Value;
                                if (s.HasValue) t.localScale = s.Value;
                                n++;
                            }
                            log.AppendLine($"xf {f[1]}: {n}");
                            break;
                        }
                        case "active":
                        {
                            int n = 0;
                            foreach (var t in all.Where(t => PathOf(t) == f[1])) { t.gameObject.SetActive(f[2] == "1"); n++; }
                            log.AppendLine($"active {f[1]}={f[2]}: {n}");
                            break;
                        }
                        case "light":
                        {
                            int n = 0;
                            foreach (var t in all.Where(t => PathOf(t) == f[1]))
                            {
                                var l = t.GetComponent<Light>(); if (l == null) continue;
                                if (f[2] != "-") l.intensity = float.Parse(f[2], IC);
                                var c = V3(f[3]); if (c.HasValue) l.color = new Color(c.Value.x, c.Value.y, c.Value.z);
                                if (f.Length > 4 && f[4] != "-") l.range = float.Parse(f[4], IC);
                                n++;
                            }
                            log.AppendLine($"light {f[1]}: {n}");
                            break;
                        }
                        case "dupat":
                        {
                            // dupat|<source path>|<pose path>|<new name>|scale|axial offset m (along the pose's forward)
                            var src = all.FirstOrDefault(t => PathOf(t) == f[1]);
                            var pose = all.FirstOrDefault(t => PathOf(t) == f[2]);
                            if (src == null || pose == null) { log.AppendLine("dupat missing " + line); break; }
                            var oldGo = all.FirstOrDefault(t => t != null && t.name == f[3] && t.parent == src.parent);
                            if (oldGo != null) Object.DestroyImmediate(oldGo.gameObject);
                            var go = Object.Instantiate(src.gameObject, src.parent);
                            go.name = f[3];
                            go.SetActive(true);
                            float sc = f.Length > 4 && f[4] != "-" ? float.Parse(f[4], IC) : 1f;
                            float off = f.Length > 5 && f[5] != "-" ? float.Parse(f[5], IC) : 0f;
                            // match the source's own axis convention: keep its rotation relative to the tunnel by copying the pose's world rotation
                            go.transform.SetPositionAndRotation(pose.position + pose.forward * off, pose.rotation);
                            go.transform.localScale = src.localScale * sc;
                            log.AppendLine($"dupat {f[1]} at {f[2]} -> {f[3]} scale {sc} off {off}");
                            all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
                            break;
                        }
                        case "post":
                        {
                            // post|<VolumeComponent type name>|<parameter field>|<value: float | bool | r,g,b,a | x,y,z,w>   (BeziTest profile only)
                            const string profPath = "Assets/BubbleWashKingdom/Art/BeziTest/PostFX_Art.asset";
                            var prof = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.VolumeProfile>(profPath);
                            var comp = prof == null ? null : prof.components.FirstOrDefault(c => c.GetType().Name == f[1]);
                            if (comp == null) { log.AppendLine("post: no " + f[1]); break; }
                            var fld = comp.GetType().GetField(f[2]);
                            var par = fld?.GetValue(comp) as UnityEngine.Rendering.VolumeParameter;
                            if (par == null) { log.AppendLine("post: no field " + f[2]); break; }
                            var vp = par.GetType().GetProperty("value");
                            var vt = vp.PropertyType;
                            object val;
                            if (vt == typeof(float)) val = float.Parse(f[3], IC);
                            else if (vt == typeof(int)) val = int.Parse(f[3], IC);
                            else if (vt == typeof(bool)) val = f[3] == "1" || f[3] == "true";
                            else
                            {
                                var p4 = f[3].Split(',').Select(x => float.Parse(x.Trim(), IC)).ToArray();
                                if (vt == typeof(Color)) val = new Color(p4[0], p4[1], p4[2], p4.Length > 3 ? p4[3] : 1f);
                                else val = new Vector4(p4[0], p4[1], p4.Length > 2 ? p4[2] : 0f, p4.Length > 3 ? p4[3] : 0f);
                            }
                            par.overrideState = true;
                            vp.SetValue(par, val);
                            EditorUtility.SetDirty(comp); EditorUtility.SetDirty(prof);
                            log.AppendLine($"post {f[1]}.{f[2]} = {f[3]}");
                            break;
                        }
                        case "import":
                        {
                            // import|<source file outside Assets (fbx/png)>|<file name under Art/BeziTest/Studio/>
                            const string dir = "Assets/BubbleWashKingdom/Art/BeziTest/Studio";
                            if (!AssetDatabase.IsValidFolder(dir)) AssetDatabase.CreateFolder("Assets/BubbleWashKingdom/Art/BeziTest", "Studio");
                            string dstPath = $"{dir}/{f[2]}";
                            File.Copy(f[1], dstPath, true);
                            AssetDatabase.ImportAsset(dstPath, ImportAssetOptions.ForceUpdate);
                            log.AppendLine($"import {f[1]} -> {dstPath}");
                            break;
                        }
                        case "placed":
                        {
                            // placed|<model asset path>|<group name>|d0|step|count|lateral|height|scale|roll deg|slotmap "Slot=asset.mat;Slot2=asset2.mat" (substring match on slot name)
                            var model = AssetDatabase.LoadAssetAtPath<GameObject>(f[1]);
                            var track = Object.FindFirstObjectByType<TrackPath>();
                            if (model == null || track == null) { log.AppendLine("placed: missing model/track " + f[1]); break; }
                            var env = all.First(t => PathOf(t) == "/Level01_RainbowRush/Environment");
                            var old = env.Find(f[2]);
                            if (old != null) Object.DestroyImmediate(old.gameObject);
                            var group = new GameObject(f[2]).transform; group.SetParent(env, false);
                            float d0 = float.Parse(f[3], IC), step = float.Parse(f[4], IC); int count = int.Parse(f[5], IC);
                            float lat = float.Parse(f[6], IC), h = float.Parse(f[7], IC), sc = float.Parse(f[8], IC), roll = float.Parse(f[9], IC);
                            var map = new List<(string slot, Material m)>();
                            if (f.Length > 10)
                                foreach (var kv in f[10].Split(';').Where(x => x.Contains("=")))
                                {
                                    var p = kv.Split('=');
                                    var mm = AssetDatabase.LoadAssetAtPath<Material>(p[1].Trim());
                                    if (mm != null) map.Add((p[0].Trim(), mm)); else log.AppendLine("  slotmap missing " + p[1]);
                                }
                            for (int k = 0; k < count; k++)
                            {
                                var fr = track.Evaluate(d0 + k * step);
                                var go = (GameObject)PrefabUtility.InstantiatePrefab(model, group);
                                PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                                go.name = $"{f[2]}_{k:00}";
                                // lead a76fe2fb 19:15: keep the model's own root rotation / scale (an FBX imported outside Art/Models keeps
                                // Blender's axis conversion on its root; overwriting it laid the ARCH rings flat as a horizontal bar)
                                go.transform.SetPositionAndRotation(fr.FlatPoint(lat, h), fr.FlatRotation * Quaternion.Euler(0f, 0f, roll) * model.transform.localRotation);
                                go.transform.localScale = Vector3.Scale(model.transform.localScale, Vector3.one * sc);
                                foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                                {
                                    var mats = r.sharedMaterials;
                                    for (int i = 0; i < mats.Length; i++)
                                    {
                                        if (mats[i] == null) continue;
                                        var hit = map.FirstOrDefault(x => mats[i].name.Contains(x.slot));
                                        if (hit.m != null) mats[i] = hit.m;
                                    }
                                    r.sharedMaterials = mats;
                                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                                }
                            }
                            log.AppendLine($"placed {f[1]} x{count} as {f[2]} d0={d0} step={step}");
                            all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
                            break;
                        }
                        case "blobd":
                        {
                            // lead a76fe2fb: blobd|<name>|track d|lateral|height|size m|r,g,b|strength|core|softness|near fade m
                            // soft ADDITIVE glow card (clone of the scene's M_PinkHaze = BWK/LightBlob mode 1) facing back along the track,
                            // under Environment/LeadFX; the near fade hides it before the camera reaches it (never reads as a flat sheet)
                            var track = Object.FindFirstObjectByType<TrackPath>();
                            var env = all.First(t => PathOf(t) == "/Level01_RainbowRush/Environment");
                            var hazeR = all.Where(t => t.name == "StarGlow_00_M_PinkHaze").Select(t => t.GetComponent<Renderer>()).FirstOrDefault(r => r != null);
                            if (track == null || hazeR == null) { log.AppendLine("blobd: missing track / M_PinkHaze source"); break; }
                            Transform fx = env.Find("LeadFX");
                            if (fx == null) { fx = new GameObject("LeadFX").transform; fx.SetParent(env, false); }
                            var oldB = fx.Find(f[1]);
                            if (oldB != null) Object.DestroyImmediate(oldB.gameObject);
                            var frb = track.Evaluate(float.Parse(f[2], IC));
                            var q = GameObject.CreatePrimitive(PrimitiveType.Quad);
                            Object.DestroyImmediate(q.GetComponent<Collider>());
                            q.name = f[1];
                            q.transform.SetParent(fx, false);
                            q.transform.SetPositionAndRotation(frb.FlatPoint(float.Parse(f[3], IC), float.Parse(f[4], IC)), frb.FlatRotation);
                            q.transform.localScale = Vector3.one * float.Parse(f[5], IC);
                            string mp = $"{MatDir}/M_{f[1]}.mat";
                            var bm = AssetDatabase.LoadAssetAtPath<Material>(mp);
                            if (bm == null) { bm = new Material(hazeR.sharedMaterial) { name = "M_" + f[1] }; AssetDatabase.CreateAsset(bm, mp); }
                            var bc = V3(f[6]).Value;
                            bm.SetColor("_Color", new Color(bc.x, bc.y, bc.z, 1f));
                            bm.SetFloat("_Strength", float.Parse(f[7], IC));
                            bm.SetFloat("_Core", float.Parse(f[8], IC));
                            bm.SetFloat("_Softness", float.Parse(f[9], IC));
                            if (f.Length > 10) bm.SetFloat("_NearFade", float.Parse(f[10], IC));
                            EditorUtility.SetDirty(bm);
                            var qr = q.GetComponent<MeshRenderer>();
                            qr.sharedMaterial = bm;
                            qr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                            qr.receiveShadows = false;
                            log.AppendLine($"blobd {f[1]} at d={f[2]} size {f[5]} -> {mp}");
                            all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
                            break;
                        }
                        case "turn":
                        {
                            // lead a76fe2fb: turn|<hierarchy path>|x,y,z|self or world  - extra rotation (Transform.Rotate) on every match
                            int n = 0; var e = V3(f[2]).Value;
                            foreach (var t in all.Where(t => PathOf(t) == f[1]))
                            { t.Rotate(e, f.Length > 3 && f[3] == "world" ? Space.World : Space.Self); n++; }
                            log.AppendLine($"turn {f[1]} {f[2]}: {n}");
                            break;
                        }
                        case "info":
                        {
                            foreach (var t in all.Where(t => PathOf(t) == f[1]))
                                log.AppendLine(string.Format(IC, "info {0}: pos={1} rot={2} scale={3} fwd={4} active={5}", f[1], t.position.ToString("F2"), t.eulerAngles.ToString("F1"), t.localScale.ToString("F2"), t.forward.ToString("F2"), t.gameObject.activeSelf));
                            break;
                        }
                        default: log.AppendLine("UNKNOWN " + line); break;
                    }
                }
                catch (System.Exception e) { log.AppendLine("ERROR " + line + " : " + e.Message); }
            }
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            File.WriteAllText(logFile, log.ToString());
        }
    }
}
