using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace BubbleWash.EditorTools
{
    // Zetta FOAM pass (12-09, owner request ~15:10): on a COPY of the Stage 1 scene (BWK_Zetta_Stage1 untouched) the G1 foam pieces are replaced by his
    // Zetta foam GLB (FBX + own texture, lightly tinted cool white / pale lavender) as clustered banks at the wall base beside the water, never on the
    // water / arrows / mascot; renders at his cameras 252 / 228 -> Captures/zetta_1209/foam/; scene Scenes/Private/BWK_Zetta_Foam.unity.
    public static class ZettaFoamProof
    {
        const string G = "C:/Users/josia/thanksgiving/Captures/kling_1208/g1/", S1D = "C:/Users/josia/thanksgiving/Captures/zetta_1209/stage1/", ZO = "C:/Users/josia/thanksgiving/Captures/zetta_1209/foam/";
        const string Src = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_Stage1.unity", Dst = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_Foam.unity";
        const string FD = "Assets/BubbleWashKingdom/Art/Projected/Zetta/Foam/", MatP = "Assets/BubbleWashKingdom/Art/Materials/ZettaS1/ZF_Foam.mat";
        [System.Serializable] class Fr { public int f; public float[] pos, fwd, up; }
        [System.Serializable] class Prm { public Fr[] frames; }
        [System.Serializable] class S1 { public float zStart, radius, turnDeg, sMin, sMax, hw, railAx, railTopY; }

        public static void BuildAndRenderBatch()
        {
            var log = new System.Text.StringBuilder();
            try { Build(log); } catch (System.Exception e) { log.AppendLine("EXCEPTION " + e); }
            File.WriteAllText(ZO + "zf_unity_log.txt", log.ToString()); EditorApplication.Exit(0);
        }

        static void Shot(Camera cam, string path)
        {
            var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); cam.aspect = 1920f / 1080f;
            cam.targetTexture = rt; cam.Render(); var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply();
            RenderTexture.active = prev; cam.targetTexture = null; File.WriteAllBytes(path, tex.EncodeToPNG()); Object.DestroyImmediate(tex); rt.Release(); Object.DestroyImmediate(rt);
        }

        static void Build(System.Text.StringBuilder log)
        {
            Directory.CreateDirectory(ZO);
            var P = JsonUtility.FromJson<Prm>(File.ReadAllText(G + "g1_params.json")); var S = JsonUtility.FromJson<S1>(File.ReadAllText(S1D + "s1_params.json"));
            var RD = new ZettaRouteDef { zStart = S.zStart, radius = S.radius, turnDeg = S.turnDeg };
            AssetDatabase.Refresh();
            var mi = AssetImporter.GetAtPath(FD + "ZF_Foam.fbx") as ModelImporter;
            if (mi != null && mi.materialImportMode != ModelImporterMaterialImportMode.None) { mi.materialImportMode = ModelImporterMaterialImportMode.None; mi.importAnimation = false; mi.SaveAndReimport(); }
            AssetDatabase.DeleteAsset(Dst); bool cp = AssetDatabase.CopyAsset(Src, Dst); log.AppendLine("scene copy " + cp);
            var scene = EditorSceneManager.OpenScene(Dst, OpenSceneMode.Single);
            int removed = 0;
            foreach (var g in scene.GetRootGameObjects()) foreach (var t in g.GetComponentsInChildren<Transform>(true))
                if (t != null && (t.name.StartsWith("G1_FoamA") || t.name.StartsWith("G1_FoamB"))) { Object.DestroyImmediate(t.gameObject); removed++; }
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(FD + "ZF_Base.jpg"); if (tex == null) tex = AssetDatabase.LoadAssetAtPath<Texture2D>(FD + "ZF_Base.png");
            var m = AssetDatabase.LoadAssetAtPath<Material>(MatP); if (m == null) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, MatP); }
            m.SetTexture("_BaseMap", tex); m.SetColor("_BaseColor", new Color(0.95f, 0.93f, 1f)); m.SetFloat("_Metallic", 0f); m.SetFloat("_Smoothness", 0.3f);
            m.SetTexture("_EmissionMap", tex); m.SetColor("_EmissionColor", new Color(0.30f, 0.28f, 0.36f)); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; EditorUtility.SetDirty(m);
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(FD + "ZF_Foam.fbx");
            var pr = (GameObject)Object.Instantiate(src); var rs = pr.GetComponentsInChildren<Renderer>(); var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds); Object.DestroyImmediate(pr);
            var root = new GameObject("ZF_FoamBanks").transform; var rnd = new System.Random(7); int n = 0;
            for (int side = -1; side <= 1; side += 2)
                for (float s = S.sMin + 0.3f; s < S.sMax - 1f; s += 1.1f + (float)rnd.NextDouble() * 1.6f)
                {
                    int nc = 2 + rnd.Next(3);
                    for (int c = 0; c < nc; c++)
                    {
                        float sc = 0.42f + (float)rnd.NextDouble() * 0.4f, yaw = ((float)rnd.NextDouble() - 0.5f) * 50f + (rnd.Next(2) == 0 ? 0f : 180f);
                        float sf = s + c * (0.35f + (float)rnd.NextDouble() * 0.25f), xo = 1.0f + 0.5f * b.size.x * sc + (float)rnd.NextDouble() * 0.06f + (c % 2) * 0.05f;
                        ZettaRoute.Eval(RD, sf, out var p, out var tg, out var rr);
                        var pos = p + rr * (side * xo) + Vector3.up * (S.railTopY - 0.03f - b.min.y * sc);
                        var go = (GameObject)Object.Instantiate(src, pos, Quaternion.LookRotation(tg, Vector3.up) * Quaternion.Euler(0f, yaw, 0f), root);
                        go.name = "ZF_Foam"; go.transform.localScale = Vector3.one * sc; n++;
                        foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = m; r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; }
                    }
                }
            log.AppendLine("removed G1 foam " + removed + " placed Zetta foam " + n + " asset bounds " + b);
            var fol = Object.FindFirstObjectByType<ZettaRouteFollower>(); var cam = fol.cam.GetComponent<Camera>();
            foreach (var fr in P.frames)
            {
                if (fr.f != 228 && fr.f != 252) continue;
                fol.Apply((fr.pos[2] - fol.s0) / fol.speed);
                cam.transform.SetPositionAndRotation(new Vector3(fr.pos[0], fr.pos[1], fr.pos[2]), Quaternion.LookRotation(new Vector3(fr.fwd[0], fr.fwd[1], fr.fwd[2]), new Vector3(fr.up[0], fr.up[1], fr.up[2])));
                Shot(cam, ZO + "u" + fr.f + ".png");
            }
            fol.Apply(0f); EditorSceneManager.SaveScene(scene, Dst); AssetDatabase.SaveAssets(); log.AppendLine("ZFDONE " + Dst);
        }
    }
}
