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
        public static void Apply()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != LeadS2Live.BeziScene) { Debug.LogError("[LEAD] not bezi01"); return; }
            var log = new StringBuilder();
            if (!AssetDatabase.IsValidFolder(MatDir)) AssetDatabase.CreateFolder("Assets/BubbleWashKingdom/Art/BeziTest", "Lead");
            var all = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            foreach (var raw in File.ReadAllLines(OpsFile))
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
                        default: log.AppendLine("UNKNOWN " + line); break;
                    }
                }
                catch (System.Exception e) { log.AppendLine("ERROR " + line + " : " + e.Message); }
            }
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            File.WriteAllText("Captures/lead_1128b/ops_log.txt", log.ToString());
        }
    }
}
