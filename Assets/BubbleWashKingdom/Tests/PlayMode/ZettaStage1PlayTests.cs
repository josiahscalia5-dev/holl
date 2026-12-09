using System.Collections;
using System.IO;
using System.Text;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace BubbleWash.Tests
{
    // Zetta Stage 1 (12-09): GENUINE Play Mode proof - the scene's ZettaRouteFollower moves camera + Zetta mascot along the curved route
    // (lane shift + hop); every frame rendered from the moving camera to BWK_ZS1_OUT + per-frame proof the mascot stays an assembled 3D mesh.
    public class ZettaStage1PlayTests
    {
        [UnityTest, Timeout(1500000)]
        public IEnumerator E_ZettaStage1PlayFromEnv()
        {
            string outDir = System.Environment.GetEnvironmentVariable("BWK_ZS1_OUT");
            if (string.IsNullOrEmpty(outDir)) { Assert.Ignore("BWK_ZS1_OUT not set"); yield break; }
            Directory.CreateDirectory(outDir);
            int fps = 20; int n = Mathf.RoundToInt(fps * 9f);
            Time.captureFramerate = fps;
            yield return EditorSceneManager.LoadSceneAsyncInPlayMode(System.Environment.GetEnvironmentVariable("BWK_ZS1_SCENE") ?? "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_Stage1.unity", new LoadSceneParameters(LoadSceneMode.Single));
            yield return null;
            var fol = Object.FindFirstObjectByType<ZettaRouteFollower>(); Assert.IsNotNull(fol, "no ZettaRouteFollower");
            var cam = fol.cam.GetComponent<Camera>(); cam.aspect = 1920f / 1080f;
            var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); var tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false);
            var mrs = fol.mascot.GetComponentsInChildren<MeshRenderer>(true);
            var sb = new StringBuilder(); int bad = 0; fol.t = 0f;
            sb.AppendLine("frame t routeS lane hop cam mascotRoot renderersOn verts sprites isPlaying");
            for (int i = 0; i < n; i++)
            {
                yield return null;
                cam.targetTexture = rt; cam.Render(); var prev = RenderTexture.active; RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply(); RenderTexture.active = prev; cam.targetTexture = null;
                File.WriteAllBytes(Path.Combine(outDir, "pm_" + i.ToString("0000") + ".jpg"), tex.EncodeToJPG(93));
                int on = 0, verts = 0;
                foreach (var r in mrs) if (r.enabled && r.gameObject.activeInHierarchy) { on++; var mf = r.GetComponent<MeshFilter>(); if (mf != null && mf.sharedMesh != null) verts += mf.sharedMesh.vertexCount; }
                int sprites = fol.mascot.GetComponentsInChildren<SpriteRenderer>(true).Length;
                if (on == 0 || verts < 1000 || sprites > 0) bad++;
                if (i % 10 == 0 || i == n - 1)
                    sb.AppendLine(i + " " + fol.t.ToString("0.00") + " " + fol.RouteS(fol.t).ToString("0.00") + " " + fol.LaneOffset(fol.t).ToString("0.00") + " " + fol.Hop(fol.t).ToString("0.00") + " " +
                        cam.transform.position.ToString("F2") + " " + fol.mascot.position.ToString("F2") + " " + on + " " + verts + " " + sprites + " " + Application.isPlaying);
            }
            sb.AppendLine("frames " + n + " bad " + bad);
            File.WriteAllText(Path.Combine(outDir, "zs1_play_proof.txt"), sb.ToString());
            Object.Destroy(rt);
            Assert.AreEqual(0, bad, "mascot not an assembled 3D mesh in some frames");
        }
    }
}
