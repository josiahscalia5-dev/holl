// Lead c96bcb4a 2026-11-29 (owner 08:20: after water + splash, "the golden illuminated door frame") - protected Bezi test scene ONLY.
// Analyze: measures the S2 door hatch (SM_DoorHatch_s2 LOD0): per submesh material / vertex count / bounds, and the bulb submesh
// split into connected bulbs (centroid, radius) + the ring they sit on -> Captures/lead_c96b/door_analyze.txt. Changes nothing.
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BubbleWash.LeadLive
{
    public static class DoorW01
    {
        const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string HatchPath = "Level01_RainbowRush/Environment/HallExtras_r7/SM_DoorHatch_s2/SM_DoorHatch_s2/DoorHatch_LOD0";
        const string Out = "Captures/lead_c96b/door_analyze.txt";

        internal static GameObject Find(string path)
        {
            var parts = path.Split('/');
            var root = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            if (root == null) return null;
            var t = root.transform.Find(string.Join("/", parts.Skip(1)));
            return t ? t.gameObject : null;
        }

        // connected components of a submesh (vertices merged by position, 1 mm)
        internal static List<List<int>> Components(Mesh m, int sub)
        {
            var idx = m.GetIndices(sub); var v = m.vertices;
            var key = new Dictionary<Vector3Int, int>(); var rep = new int[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var k = Vector3Int.RoundToInt(v[i] * 1000f);
                if (!key.TryGetValue(k, out int r)) { r = i; key[k] = i; }
                rep[i] = r;
            }
            var parent = Enumerable.Range(0, v.Length).ToArray();
            int F(int a) { while (parent[a] != a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; }
            void U(int a, int b) { a = F(a); b = F(b); if (a != b) parent[a] = b; }
            for (int t = 0; t < idx.Length; t += 3) { U(rep[idx[t]], rep[idx[t + 1]]); U(rep[idx[t]], rep[idx[t + 2]]); }
            var used = new HashSet<int>(idx);
            return used.GroupBy(i => F(rep[i])).Select(g => g.ToList()).ToList();
        }

        [MenuItem("Bubble Wash/Lead Live/W01 Door Analyze (bezi01)")]
        public static void Analyze()
        {
            var sb = new StringBuilder("door analyze " + System.DateTime.Now.ToString("s") + "\n");
            try
            {
                if (EditorSceneManager.GetActiveScene().path != BeziScene) { sb.AppendLine("ABORT not bezi01"); return; }
                var go = Find(HatchPath);
                if (go == null) { sb.AppendLine("ABORT hatch not found"); return; }
                var mf = go.GetComponent<MeshFilter>(); var mr = go.GetComponent<MeshRenderer>(); var m = mf.sharedMesh;
                var tr = go.transform;
                sb.AppendLine($"mesh {AssetDatabase.GetAssetPath(m)} '{m.name}' verts {m.vertexCount} subs {m.subMeshCount}");
                sb.AppendLine($"transform pos {tr.position:F3} rot {tr.rotation.eulerAngles:F1} lossyScale {tr.lossyScale:F3} parent {tr.parent.name} parentScale {tr.parent.lossyScale:F3}");
                var v = m.vertices;
                for (int s = 0; s < m.subMeshCount; s++)
                {
                    var ids = new HashSet<int>(m.GetIndices(s));
                    var b = new Bounds(v[ids.First()], Vector3.zero); foreach (var i in ids) b.Encapsulate(v[i]);
                    sb.AppendLine($"sub {s} mat {(s < mr.sharedMaterials.Length && mr.sharedMaterials[s] ? mr.sharedMaterials[s].name : "-")} verts {ids.Count} local bounds c {b.center:F3} size {b.size:F3}");
                }
                int bs = System.Array.FindIndex(mr.sharedMaterials, x => x != null && x.name.Contains("Bulb"));
                if (bs >= 0)
                {
                    var comps = Components(m, bs);
                    var cents = comps.Select(c => { var cc = Vector3.zero; foreach (var i in c) cc += v[i]; return cc / c.Count; }).ToList();
                    var rad = comps.Select((c, k) => c.Max(i => (v[i] - cents[k]).magnitude)).ToList();
                    var ringC = cents.Aggregate(Vector3.zero, (a, x) => a + x) / cents.Count;
                    sb.AppendLine($"bulbs: {comps.Count} components, ring centre (local) {ringC:F3}");
                    for (int k = 0; k < comps.Count; k++)
                    {
                        var d = cents[k] - ringC;
                        sb.AppendLine($"  bulb {k}: c {cents[k]:F3} r {rad[k]:F3} verts {comps[k].Count} ringR(xy) {new Vector2(d.x, d.y).magnitude:F3} ang {Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg:F1} world {tr.TransformPoint(cents[k]):F2}");
                    }
                }
                int gs = System.Array.FindIndex(mr.sharedMaterials, x => x != null && x.name == "M_Gold_art");
                if (gs >= 0)
                {
                    var ids = new HashSet<int>(m.GetIndices(gs));
                    var c0 = ids.Aggregate(Vector3.zero, (a, i) => a + v[i]) / ids.Count;
                    var rs = ids.Select(i => new Vector2(v[i].x - c0.x, v[i].y - c0.y).magnitude).OrderBy(x => x).ToList();
                    var zs = ids.Select(i => v[i].z).OrderBy(x => x).ToList();
                    sb.AppendLine($"gold: centre {c0:F3} radial p5 {rs[(int)(rs.Count * .05)]:F3} p50 {rs[rs.Count / 2]:F3} p95 {rs[(int)(rs.Count * .95)]:F3} z min {zs[0]:F3} max {zs[zs.Count - 1]:F3}");
                }
            }
            catch (System.Exception e) { sb.AppendLine("ERROR " + e); }
            finally { Directory.CreateDirectory("Captures/lead_c96b"); File.WriteAllText(Out, sb.ToString()); Debug.Log("[DOOR W01] analyzed -> " + Out); }
        }
    }
}
