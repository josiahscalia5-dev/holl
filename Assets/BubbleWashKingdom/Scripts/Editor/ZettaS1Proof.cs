using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BubbleWash.EditorTools
{
    // Zetta STAGE 1 (12-09, owner-approved): pass 8b look kept; NEW = curved route (straight near his cameras, LEFT arc farther away) carrying the bent
    // Zetta shell (arches re-spaced to his frames, thin G1 pearl rings removed), water, extruded pink-gold rails + shelf, foam, stars, lights; his new
    // Zetta mascot (static textured mesh, own texture) fitted to his frames 252 / 228; Play Mode rig (ZettaRouteFollower).
    // Scene Scenes/Private/BWK_Zetta_Stage1.unity, renders Captures/zetta_1209/stage1/. Never touches earlier scenes / materials.
    public static class ZettaS1Proof
    {
        const string G = "C:/Users/josia/thanksgiving/Captures/kling_1208/g1/", ZO = "C:/Users/josia/thanksgiving/Captures/zetta_1209/stage1/", ROOTP = "C:/Users/josia/thanksgiving/";
        const float LS = 3.3342f;
        const string Kit = "Assets/BubbleWashKingdom/Art/Models/Kit/", MatDir = "Assets/BubbleWashKingdom/Art/Materials/ZettaS1/";
        const string ZD = "Assets/BubbleWashKingdom/Art/Projected/Zetta/", GenDir = ZD + "Stage1Gen/", MD = ZD + "Mascot/";
        const string ScenePath = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_Stage1.unity";

        [System.Serializable] public class Fr { public int f; public float[] pos; public float[] fwd; public float[] up; }
        [System.Serializable] public class Prm { public float F, vfov, R, L, yw, splashW; public Fr[] frames; }
        [System.Serializable] public class Look
        {
            public float[] goldBase, goldEmit, pinkEmit, yellowEmit, cyanEmit, foamBase, foamEmit, splashBase, splashEmit, ambient, fogColor, warmColor, pinkLColor;
            public float goldSmooth, goldMetal, bulbI, pinkI, yellowI, cyanI, fogDensity, warmI, warmRange, pinkLI, pinkLRange, bloomI, bloomT, bloomS, exposure, contrast, saturation, vignette,
                starInset, starScale, splashScale, splashDy;
            public int probe;
        }
        [System.Serializable] public class S1
        {
            public float zStart, radius, turnDeg, sMin, sMax, arch0, archDz, hw, railAx, railTopY, railBotY, railExp, shelfOut, mascotYaw, mascotPitch, mascotRoll, mascotDrop, mascotEmit, mascotSmooth,
                speed, lightS0, lightS1;
            public float[] box252, box228; public int useG1Rings, seqAll;
        }

        static Prm P; static Look K; static S1 S; static ZettaRouteDef RD; static Transform root; static System.Text.StringBuilder log = new System.Text.StringBuilder();
        static Color C(float[] a, float i = 1f) => new Color(a[0] * i, a[1] * i, a[2] * i, 1f);
        static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);
        static string N(float x) => x.ToString("0.####", CultureInfo.InvariantCulture);
        static Texture2D Load(string p) => AssetDatabase.LoadAssetAtPath<Texture2D>(p);

        static Material Mat(string name, float[] baseRGB, float metal, float smooth, float[] emit, float emitI = 1f, Texture tex = null, Texture nrm = null, float bump = 1f, Vector2? tile = null)
        {
            var sh = Shader.Find("Universal Render Pipeline/Lit"); string p = MatDir + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(p); if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, p); }
            m.shader = sh; m.SetColor("_BaseColor", C(baseRGB)); m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", smooth);
            m.SetTexture("_BaseMap", tex); m.SetTextureScale("_BaseMap", tile ?? Vector2.one);
            if (nrm != null) { m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", bump); m.SetTextureScale("_BumpMap", tile ?? Vector2.one); m.EnableKeyword("_NORMALMAP"); }
            else { m.SetTexture("_BumpMap", null); m.DisableKeyword("_NORMALMAP"); }
            if (emit != null && emit[0] + emit[1] + emit[2] > 0f) { m.SetColor("_EmissionColor", C(emit, emitI)); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; }
            else { m.SetColor("_EmissionColor", Color.black); m.DisableKeyword("_EMISSION"); }
            EditorUtility.SetDirty(m); return m;
        }

        static GameObject Put(string fbx, Vector3 pos, Quaternion rot, Vector3 scale, Material m, string name = null, Transform parent = null)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(Kit + fbx + ".fbx"); if (src == null) { log.AppendLine("MISSING " + fbx); return null; }
            var go = (GameObject)Object.Instantiate(src, pos, rot, parent != null ? parent : root); go.name = name ?? fbx; go.transform.localScale = scale;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = m; r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; }
            return go;
        }

        static GameObject MeshGO(string name, Mesh me, Material m, bool asset)
        {
            if (asset) { string p = GenDir + name + ".asset"; AssetDatabase.DeleteAsset(p); AssetDatabase.CreateAsset(me, p); }
            var g = new GameObject(name); g.transform.SetParent(root, false); g.AddComponent<MeshFilter>().sharedMesh = me;
            var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; return g;
        }

        static void Star(float thDeg, float s, float size, Material m, string name)
        {
            float R = P.R, th = thDeg * Mathf.Deg2Rad, rr = R - K.starInset * R;
            var outward = new Vector3(Mathf.Cos(th), Mathf.Sin(th), 0f);
            var tan = new Vector3(-Mathf.Sin(th), Mathf.Cos(th), 0f); if (Mathf.Cos(th) < 0f) tan = -tan;
            var up = (tan * Mathf.Abs(Mathf.Cos(th)) + Vector3.forward * Mathf.Max(0f, Mathf.Sin(th))).normalized;
            var lp = outward * rr;
            Put("G1_Star", ZettaRoute.Map(RD, new Vector3(lp.x, lp.y, s)), ZettaRoute.Rot(RD, s) * Quaternion.LookRotation(outward, up), Vector3.one * size * R * K.starScale, m, name);
        }

        static void Chev(float s, float w, Material m)
        {
            float h = 0.6f * w, t = 0.5f * w; var me = new Mesh { name = "ZS1_Chev" };
            me.vertices = new[] { new Vector3(-w, 0, -h), new Vector3(0, 0, 0), new Vector3(0, 0, -t), new Vector3(-w, 0, -h - t), new Vector3(w, 0, -h), new Vector3(w, 0, -h - t) };
            me.triangles = new[] { 0, 1, 2, 0, 2, 3, 1, 4, 5, 1, 5, 2 }; me.RecalculateNormals();
            var g = MeshGO("ZS1_Chevron", me, m, false); g.transform.SetPositionAndRotation(ZettaRoute.Map(RD, new Vector3(0, P.yw + 0.01f, s + h)), ZettaRoute.Rot(RD, s + h));
        }

        static Mesh Strip(float x0, float x1, float y, float sA, float sB, float ds, float vTile, string name)
        {
            int n = Mathf.CeilToInt((sB - sA) / ds) + 1; var v = new Vector3[2 * n]; var uv = new Vector2[2 * n]; var tri = new List<int>();
            for (int i = 0; i < n; i++)
            {
                float s = Mathf.Lerp(sA, sB, i / (n - 1f)); ZettaRoute.Eval(RD, s, out var c, out _, out var r);
                v[2 * i] = c + r * x0 + Vector3.up * y; v[2 * i + 1] = c + r * x1 + Vector3.up * y; uv[2 * i] = new Vector2(0f, s / vTile); uv[2 * i + 1] = new Vector2(1f, s / vTile);
                if (i > 0) { int b = 2 * i; tri.AddRange(new[] { b - 2, b, b - 1, b - 1, b, b + 1 }); }
            }
            var m = new Mesh { name = name, indexFormat = IndexFormat.UInt32 }; m.vertices = v; m.uv = uv; m.SetTriangles(tri, 0); m.RecalculateNormals(); m.RecalculateTangents(); m.RecalculateBounds(); return m;
        }

        static Mesh Extrude(Vector2[] prof, int side, float sA, float sB, float ds, float uTile, string name)
        {
            int np = prof.Length, ns = Mathf.CeilToInt((sB - sA) / ds) + 1; var v = new Vector3[np * ns]; var uv = new Vector2[np * ns]; var tri = new List<int>();
            for (int i = 0; i < ns; i++)
            {
                float s = Mathf.Lerp(sA, sB, i / (ns - 1f)); ZettaRoute.Eval(RD, s, out var c, out _, out var r);
                for (int j = 0; j < np; j++) { v[i * np + j] = c + r * (side * prof[j].x) + Vector3.up * prof[j].y; uv[i * np + j] = new Vector2(s / uTile, j / (np - 1f)); }
                if (i > 0) for (int j = 0; j < np - 1; j++)
                {
                    int A = (i - 1) * np + j, B = A + 1, Cc = i * np + j, D = Cc + 1;
                    if (side > 0) tri.AddRange(new[] { A, Cc, B, B, Cc, D }); else tri.AddRange(new[] { A, B, Cc, B, D, Cc });
                }
            }
            var m = new Mesh { name = name, indexFormat = IndexFormat.UInt32 }; m.vertices = v; m.uv = uv; m.SetTriangles(tri, 0); m.RecalculateNormals(); m.RecalculateTangents(); m.RecalculateBounds(); return m;
        }

        static Mesh BendMesh(Mesh src, Matrix4x4 M, float s0, float st, string name)
        {
            var v = src.vertices; var n = src.normals; var t = src.tangents; var Mn = M.inverse.transpose; bool hasN = n.Length == v.Length, hasT = t.Length == v.Length;
            var nv = new Vector3[v.Length]; var nn = new Vector3[v.Length]; var nt = new Vector4[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var p = M.MultiplyPoint3x4(v[i]); float s = s0 + p.z * st; ZettaRoute.Eval(RD, s, out var c, out var tg, out var r);
                nv[i] = c + r * p.x + Vector3.up * p.y;
                if (hasN) { var a = Mn.MultiplyVector(n[i]); a = new Vector3(a.x, a.y, a.z / st).normalized; nn[i] = (r * a.x + Vector3.up * a.y + tg * a.z).normalized; }
                if (hasT) { var a = M.MultiplyVector(new Vector3(t[i].x, t[i].y, t[i].z)); a = new Vector3(a.x, a.y, a.z * st).normalized; var w = r * a.x + Vector3.up * a.y + tg * a.z; nt[i] = new Vector4(w.x, w.y, w.z, t[i].w); }
            }
            var m = new Mesh { name = name, indexFormat = v.Length > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.vertices = nv; if (hasN) m.normals = nn; if (hasT) m.tangents = nt; m.uv = src.uv;
            m.subMeshCount = src.subMeshCount; for (int k = 0; k < src.subMeshCount; k++) m.SetTriangles(src.GetTriangles(k), k, false);
            if (!hasN) m.RecalculateNormals(); m.RecalculateBounds(); return m;
        }

        // local z of the Zetta shell's own gold arch (warm bulbs in its emission map, gold in its base map) + median bulb radius
        static float DetectArch(MeshFilter[] mfs, out float rBulb)
        {
            var em = new Texture2D(2, 2, TextureFormat.RGBA32, false); em.LoadImage(File.ReadAllBytes(ROOTP + ZD + "ZT_Emis_p8.png"));
            var bs = new Texture2D(2, 2, TextureFormat.RGBA32, false); bs.LoadImage(File.ReadAllBytes(ROOTP + ZD + "ZT_Base_p8.png"));
            int nb = 40; var hb = new float[nb]; var hg = new float[nb]; var rs = new List<float>();
            foreach (var mf in mfs)
            {
                var M = mf.transform.localToWorldMatrix; var v = mf.sharedMesh.vertices; var uv = mf.sharedMesh.uv; if (uv.Length != v.Length) continue;
                for (int i = 0; i < v.Length; i++)
                {
                    var p = M.MultiplyPoint3x4(v[i]); int b = Mathf.Clamp((int)(p.z / LS * nb), 0, nb - 1);
                    var e = em.GetPixelBilinear(uv[i].x, uv[i].y); var c = bs.GetPixelBilinear(uv[i].x, uv[i].y);
                    if (e.r > 0.7f && e.g > 0.5f && e.b > 0.25f && e.b < 0.9f * e.g) { hb[b]++; rs.Add(new Vector2(p.x, p.y).magnitude); }
                    if (c.r > 0.55f && c.g > 0.28f && c.g < 0.75f * c.r && c.b < 0.35f * c.r) hg[b]++;
                }
            }
            System.Func<float[], int> peak = h => { int bi = 0; float bv = -1f; for (int i = 0; i < nb; i++) { float s = h[(i + nb - 1) % nb] + 2f * h[i] + h[(i + 1) % nb]; if (s > bv) { bv = s; bi = i; } } return bi; };
            float sumB = 0f; foreach (var x in hb) sumB += x; int ib = peak(hb), ig = peak(hg);
            rs.Sort(); rBulb = rs.Count > 0 ? rs[rs.Count / 2] : -1f;
            log.AppendLine("arch hist bulbs " + string.Join(",", System.Array.ConvertAll(hb, x => ((int)x).ToString())));
            log.AppendLine("arch hist gold  " + string.Join(",", System.Array.ConvertAll(hg, x => ((int)x).ToString())));
            float z = ((sumB > 40f ? ib : ig) + 0.5f) * LS / nb; log.AppendLine("arch local z " + N(z) + " (bulb peak bin " + ib + ", gold peak bin " + ig + ") bulb r median " + N(rBulb));
            Object.DestroyImmediate(em); Object.DestroyImmediate(bs); return z;
        }

        static Texture2D RailGradient()
        {
            string p = MatDir + "ZS1_RailGrad.png"; int n = 256; var t = new Texture2D(4, n, TextureFormat.RGBA32, false);
            Color pinkD = new Color(0.78f, 0.14f, 0.50f), pink = new Color(1f, 0.36f, 0.70f), pinkL = new Color(1f, 0.62f, 0.84f), gold = new Color(1f, 0.60f, 0.18f), rim = new Color(1f, 0.82f, 0.93f);
            for (int j = 0; j < n; j++)
            {
                float v = j / (n - 1f); Color c = v < 0.12f ? Color.Lerp(pinkD, pink, v / 0.12f) : pink;
                float g = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.36f, 0.44f, v)) * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.60f, 0.68f, v)));
                c = Color.Lerp(c, gold, g); c = Color.Lerp(c, pinkL, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.80f, 0.92f, v)));
                if (v > 0.95f) c = Color.Lerp(c, rim, (v - 0.95f) / 0.05f);
                for (int i = 0; i < 4; i++) t.SetPixel(i, j, c);
            }
            t.Apply(); File.WriteAllBytes(ROOTP + p, t.EncodeToPNG()); Object.DestroyImmediate(t); AssetDatabase.ImportAsset(p);
            var ti = AssetImporter.GetAtPath(p) as TextureImporter; if (ti != null) { ti.wrapMode = TextureWrapMode.Clamp; ti.textureCompression = TextureImporterCompression.Uncompressed; ti.SaveAndReimport(); }
            return Load(p);
        }

        static void Shot(Camera cam, string path)
        {
            var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
            cam.targetTexture = rt; cam.Render(); var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply();
            RenderTexture.active = prev; cam.targetTexture = null; File.WriteAllBytes(path, tex.EncodeToPNG()); Object.DestroyImmediate(tex); rt.Release(); Object.DestroyImmediate(rt);
        }

        // ---- mascot fit ----
        static Transform mRoot, model; static Quaternion mLocal; static Vector3 rmin, rmax; static List<Vector3> mvs = new List<Vector3>();
        static void Place(float sm, float xm, float H)
        {
            float sc = H / (rmax.y - rmin.y); model.localScale = Vector3.one * sc; model.localRotation = mLocal;
            model.localPosition = new Vector3(-0.5f * (rmin.x + rmax.x) * sc, -rmin.y * sc - S.mascotDrop * H, -0.5f * (rmin.z + rmax.z) * sc);
            ZettaRoute.Eval(RD, sm, out var c, out var t, out var r); mRoot.SetPositionAndRotation(c + r * xm + Vector3.up * P.yw, Quaternion.LookRotation(t, Vector3.up));
        }
        static Vector4 MBox(Camera cam)
        {
            var M = model.localToWorldMatrix; var VP = cam.projectionMatrix * cam.worldToCameraMatrix; float l = 1e9f, t = 1e9f, rr = -1e9f, b = -1e9f;
            foreach (var v in mvs)
            {
                var w = M.MultiplyPoint3x4(v); var c = VP * new Vector4(w.x, w.y, w.z, 1f); if (c.w <= 0.01f) continue;
                float px = (c.x / c.w * 0.5f + 0.5f) * 1920f, py = (1f - (c.y / c.w * 0.5f + 0.5f)) * 1080f;
                l = Mathf.Min(l, px); rr = Mathf.Max(rr, px); t = Mathf.Min(t, py); if (w.y >= P.yw) b = Mathf.Max(b, py);
            }
            return new Vector4(l, t, rr, b);
        }
        static Vector4 Solve(Camera cam, float[] box, bool fitH, ref float sm, ref float xm, ref float H)
        {
            float tx = 0.5f * (box[0] + box[2]), tt = box[1], tb = box[3]; Vector4 b = Vector4.zero;
            for (int it = 0; it < 30; it++)
            {
                if (fitH) { Place(sm, xm, H); b = MBox(cam); H *= Mathf.Clamp((tb - tt) / Mathf.Max(1f, b.w - b.y), 0.7f, 1.4f); }
                Place(sm, xm, H); b = MBox(cam); Place(sm + 0.05f, xm, H); var b2 = MBox(cam); float dB = (b2.w - b.w) / 0.05f;
                if (Mathf.Abs(dB) > 1f) sm += Mathf.Clamp((tb - b.w) / dB, -0.6f, 0.6f);
                Place(sm, xm, H); b = MBox(cam); float depth = Vector3.Dot(mRoot.position - cam.transform.position, cam.transform.forward);
                xm += Mathf.Clamp((tx - 0.5f * (b.x + b.z)) * depth / P.F, -0.3f, 0.3f);
            }
            Place(sm, xm, H); return MBox(cam);
        }
        // upright from the model itself: centroid -> pom (top 3 % of points) = up; lower quarter (legs / feet stick forward) = forward
        static Quaternion AutoUpright(List<Vector3> pts)
        {
            Vector3 c = Vector3.zero; foreach (var p in pts) c += p; c /= pts.Count;
            var ys = pts.ConvertAll(p => p.y); ys.Sort(); float yTop = ys[(int)(ys.Count * 0.97f)];
            Vector3 top = Vector3.zero; int nt = 0; foreach (var p in pts) if (p.y >= yTop) { top += p; nt++; }
            var u = (top / Mathf.Max(1, nt) - c).normalized;
            var hs = pts.ConvertAll(p => Vector3.Dot(p - c, u)); hs.Sort(); float hLow = hs[(int)(hs.Count * 0.25f)];
            Vector3 low = Vector3.zero; int nlw = 0; foreach (var p in pts) if (Vector3.Dot(p - c, u) <= hLow) { low += p; nlw++; }
            var f = Vector3.ProjectOnPlane(low / Mathf.Max(1, nlw) - c, u).normalized;
            log.AppendLine("auto upright up " + u.ToString("F3") + " fwd " + f.ToString("F3"));
            return Quaternion.Inverse(Quaternion.LookRotation(f, u));
        }
        static void SetCam(Camera cam, Fr fr) { cam.transform.SetPositionAndRotation(V(fr.pos), Quaternion.LookRotation(V(fr.fwd), V(fr.up))); }

        public static void BuildAndRenderBatch()
        {
            try { Build(); } catch (System.Exception e) { log.AppendLine("EXCEPTION " + e); }
            File.WriteAllText(ZO + "zs1_unity_log.txt", log.ToString()); EditorApplication.Exit(0);
        }

        static void Build()
        {
            P = JsonUtility.FromJson<Prm>(File.ReadAllText(G + "g1_params.json")); K = JsonUtility.FromJson<Look>(File.ReadAllText(G + "g1_look.json"));
            S = JsonUtility.FromJson<S1>(File.ReadAllText(ZO + "s1_params.json")); RD = new ZettaRouteDef { zStart = S.zStart, radius = S.radius, turnDeg = S.turnDeg };
            Directory.CreateDirectory(ROOTP + MatDir); Directory.CreateDirectory(ROOTP + GenDir); AssetDatabase.Refresh();
            var mi = AssetImporter.GetAtPath(MD + "ZM_Mascot.fbx") as ModelImporter;
            if (mi != null && (mi.materialImportMode != ModelImporterMaterialImportMode.None || !mi.isReadable || mi.importAnimation)) { mi.materialImportMode = ModelImporterMaterialImportMode.None; mi.isReadable = true; mi.importAnimation = false; mi.SaveAndReimport(); }
            var mti = AssetImporter.GetAtPath(MD + "ZM_Base.jpg") as TextureImporter;
            if (mti != null && mti.textureCompression != TextureImporterCompression.CompressedHQ) { mti.textureCompression = TextureImporterCompression.CompressedHQ; mti.maxTextureSize = 2048; mti.anisoLevel = 4; mti.SaveAndReimport(); }

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            root = new GameObject("ZS1_Tunnel").transform; float R = P.R; var rnd = new System.Random(11);
            var mShell = Mat("ZS1_ShellTex", new float[] { 1, 1, 1 }, 1f, 1f, null, 1f, Load(ZD + "ZT_Base_p8.png"), Load(ZD + "ZT_Normal.png"), 1f);
            mShell.SetTexture("_MetallicGlossMap", Load(ZD + "ZT_MetalSmooth.png")); mShell.EnableKeyword("_METALLICSPECGLOSSMAP"); mShell.SetFloat("_Smoothness", 0.5f);
            mShell.SetTexture("_EmissionMap", Load(ZD + "ZT_Emis_p8.png")); mShell.SetColor("_EmissionColor", Color.white * 2.2f); mShell.EnableKeyword("_EMISSION"); mShell.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; EditorUtility.SetDirty(mShell);
            var mGold = Mat("ZS1_Gold", K.goldBase, K.goldMetal, K.goldSmooth, K.goldEmit);
            var mBulbW = Mat("ZS1_BulbWarm", new float[] { 1f, 0.85f, 0.55f }, 0f, 0.6f, new float[] { 1f, 0.72f, 0.35f }, K.bulbI * 1.5f);
            var mPink = Mat("ZS1_NeonPink", new float[] { 1, 0.4f, 0.8f }, 0f, 0.5f, K.pinkEmit, K.pinkI);
            var mYel = Mat("ZS1_NeonYellow", new float[] { 1, 0.9f, 0.4f }, 0f, 0.5f, K.yellowEmit, K.yellowI);
            var mCyan = Mat("ZS1_NeonCyan", new float[] { 0.4f, 1, 1 }, 0f, 0.5f, K.cyanEmit, K.cyanI);
            var mFoam = Mat("ZS1_Foam", K.foamBase, 0f, 0.25f, K.foamEmit); var mSplash = Mat("ZS1_Splash", K.splashBase, 0f, 0.55f, K.splashEmit);
            var mWater = Mat("ZS1_Water", new float[] { 0.05f, 0.25f, 0.8f }, 0f, 0.96f, new float[] { 0f, 0.05f, 0.16f }, 1f, null, Load(ZD + "ZT_WaterSmooth_N.png"), 0.35f, Vector2.one);
            var mBank = Mat("ZS1_Bank", new float[] { 0.85f, 0.38f, 0.55f }, 0.05f, 0.75f, null);
            var mChev = Mat("ZS1_ChevSolid", new float[] { 0.5f, 1f, 1f }, 0f, 0.5f, new float[] { 0.1f, 0.95f, 0.85f }, 2.0f); mChev.SetFloat("_Cull", 0f);
            var railTex = RailGradient(); var mRail = Mat("ZS1_RailPinkGold", new float[] { 1, 1, 1 }, 0.3f, 0.9f, null, 1f, railTex);
            mRail.SetTexture("_EmissionMap", railTex); mRail.SetColor("_EmissionColor", Color.white * 0.32f); mRail.EnableKeyword("_EMISSION"); mRail.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            var mBub = Mat("ZS1_Bubble", new float[] { 0.85f, 0.9f, 1f }, 0f, 0.98f, new float[] { 0.05f, 0.03f, 0.07f });
            mBub.SetFloat("_Surface", 1f); mBub.SetFloat("_Blend", 0f); mBub.SetFloat("_SrcBlend", 5f); mBub.SetFloat("_DstBlend", 10f); mBub.SetFloat("_ZWrite", 0f);
            mBub.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); mBub.renderQueue = 3000; mBub.SetColor("_BaseColor", new Color(0.85f, 0.9f, 1f, 0.16f));

            // shell: the Zetta segment (its own broad gold arch + warm bulbs) re-spaced to his arch period and bent along the route
            var segSrc = AssetDatabase.LoadAssetAtPath<GameObject>(ZD + "ZT_TunnelSegEmis.fbx");
            var tmp = (GameObject)Object.Instantiate(segSrc); tmp.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity); var mfs = tmp.GetComponentsInChildren<MeshFilter>(true);
            float zA = DetectArch(mfs, out float rB), st = S.archDz / LS; int nBent = 0, nStr = 0, nl = 0; var lroot = new GameObject("ZS1_Lights").transform;
            int k0 = Mathf.FloorToInt((S.sMin - S.arch0) / S.archDz) - 1, k1 = Mathf.CeilToInt((S.sMax - S.arch0) / S.archDz);
            for (int k = k0; k <= k1; k++)
            {
                float sA = S.arch0 + k * S.archDz, s0 = sA - zA * st; bool ev = ((k % 2) + 2) % 2 == 0;
                if (s0 + S.archDz <= S.zStart)
                {
                    var g = (GameObject)Object.Instantiate(segSrc, new Vector3(0f, 0f, s0), Quaternion.identity, root); g.name = "ZS1_Seg_" + k; g.transform.localScale = new Vector3(1f, 1f, st);
                    foreach (var r in g.GetComponentsInChildren<MeshRenderer>(true)) { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = mShell; r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; }
                    nStr++;
                }
                else for (int i = 0; i < mfs.Length; i++) { MeshGO("ZS1_Seg_" + k + "_" + i, BendMesh(mfs[i].sharedMesh, mfs[i].transform.localToWorldMatrix, s0, st, "ZS1_Seg_" + k + "_" + i), mShell, true); nBent++; }
                if (S.useG1Rings == 1) { Put("G1_GoldRing", ZettaRoute.Map(RD, new Vector3(0, 0, sA)), ZettaRoute.Rot(RD, sA), Vector3.one, mGold, "GRing_" + k); Put("G1_RingBulbs", ZettaRoute.Map(RD, new Vector3(0, 0, sA)), ZettaRoute.Rot(RD, sA), Vector3.one, mBulbW, "GBulbs_" + k); }
                Star(ev ? 14f : 24f, s0 + 0.55f * S.archDz, 0.42f, mPink, "StarPinkR_" + k); Star(ev ? 166f : 156f, s0 + 0.3f * S.archDz, 0.40f, mPink, "StarPinkL_" + k);
                Star(ev ? 40f : 140f, s0 + 0.15f * S.archDz, 0.30f, mPink, "StarPinkU_" + k); Star(ev ? 96f : 82f, s0 + 0.5f * S.archDz, 0.36f, mYel, "StarYellow_" + k);
                if (ev) Star(118f, s0 + 0.8f * S.archDz, 0.32f, mYel, "StarYellowL_" + k); else Star(62f, s0 + 0.75f * S.archDz, 0.30f, mCyan, "StarCyan_" + k);
                if (sA >= S.lightS0 && sA <= S.lightS1)
                {
                    for (int side = -1; side <= 1; side += 2)
                    { var l = new GameObject("Warm_" + k + "_" + side).AddComponent<Light>(); l.transform.SetParent(lroot); l.type = LightType.Point; l.color = C(K.warmColor); l.intensity = K.warmI * 0.6f; l.range = K.warmRange * R; l.shadows = LightShadows.None; l.transform.position = ZettaRoute.Map(RD, new Vector3(side * 0.7f * R, -0.2f * R, sA)); nl++; }
                    var lp = new GameObject("Pink_" + k).AddComponent<Light>(); lp.transform.SetParent(lroot); lp.type = LightType.Point; lp.color = C(K.pinkLColor); lp.intensity = K.pinkLI * 0.3f; lp.range = K.pinkLRange * R; lp.shadows = LightShadows.None;
                    lp.transform.position = ZettaRoute.Map(RD, new Vector3(0.62f * R, 0.1f * R, sA + 0.55f * P.L)); nl++;
                }
            }
            Object.DestroyImmediate(tmp); log.AppendLine("segments straight " + nStr + " bent meshes " + nBent + " lights " + nl + " stretch " + N(st));

            // water, extruded pink-gold rails (rounded band), pink shelf, chevrons, foam, bubbles - all along the same route
            float cx = S.hw + S.railAx, cyR = 0.5f * (S.railTopY + S.railBotY), ay = 0.5f * (S.railTopY - S.railBotY);
            MeshGO("ZS1_Water", Strip(-(cx + 0.06f), cx + 0.06f, P.yw, S.sMin, S.sMax, 0.4f, 1.65f, "ZS1_Water"), mWater, true);
            int np = 17; var prof = new Vector2[np];
            for (int j = 0; j < np; j++)
            {
                float a = Mathf.Lerp(-90f, 90f, j / (np - 1f)) * Mathf.Deg2Rad, co = Mathf.Cos(a), si = Mathf.Sin(a);
                prof[j] = new Vector2(cx - S.railAx * Mathf.Pow(Mathf.Abs(co), S.railExp), cyR + ay * Mathf.Sign(si) * Mathf.Pow(Mathf.Abs(si), S.railExp));
            }
            for (int side = -1; side <= 1; side += 2)
            {
                MeshGO("ZS1_Rail" + (side < 0 ? "L" : "R"), Extrude(prof, side, S.sMin, S.sMax, 0.25f, 2.0f, "ZS1_Rail" + side), mRail, true);
                float xa = side > 0 ? cx - 0.02f : -(cx + S.shelfOut), xb = side > 0 ? cx + S.shelfOut : -(cx - 0.02f);
                MeshGO("ZS1_Shelf" + (side < 0 ? "L" : "R"), Strip(xa, xb, S.railTopY - 0.005f, S.sMin, S.sMax, 0.5f, 2f, "ZS1_Shelf" + side), mBank, true);
                for (float s = S.sMin + 0.5f; s < S.sMax - 1f; s += 0.8f + (float)rnd.NextDouble() * 2.4f)
                {
                    int nc = 2 + rnd.Next(4);
                    for (int c = 0; c < nc; c++)
                    {
                        float sc = 0.5f + (float)rnd.NextDouble() * 1.2f, xo = cx + 0.03f + (float)rnd.NextDouble() * 0.08f * R, sf = s + c * 0.18f * R;
                        Put(rnd.Next(2) == 0 ? "G1_FoamA" : "G1_FoamB", ZettaRoute.Map(RD, new Vector3(side * xo, S.railTopY + 0.02f + 0.03f * R * c, sf)), ZettaRoute.Rot(RD, sf) * Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0), Vector3.one * sc, mFoam);
                    }
                }
            }
            for (float s = S.sMin + 0.4f; s < S.sMax - 1f; s += 1.7f) Chev(s, 0.55f * R, mChev);
            for (float sb = S.sMin + 1.5f; sb < S.sMax - 2f; sb += 2.2f) for (int b2 = 0; b2 < 2; b2++)
            {
                float thb = ((b2 == 0 ? 35f : 125f) + (float)rnd.NextDouble() * 30f) * Mathf.Deg2Rad, rb = (0.06f + (float)rnd.NextDouble() * 0.07f) * R, rp = 0.78f * R, s = sb + (float)rnd.NextDouble();
                var g = GameObject.CreatePrimitive(PrimitiveType.Sphere); g.name = "ZS1_Bubble"; g.transform.SetParent(root); Object.DestroyImmediate(g.GetComponent<Collider>());
                g.transform.position = ZettaRoute.Map(RD, new Vector3(Mathf.Cos(thb) * rp, Mathf.Sin(thb) * rp, s)); g.transform.localScale = Vector3.one * 2f * rb;
                var mr = g.GetComponent<MeshRenderer>(); mr.sharedMaterial = mBub; mr.shadowCastingMode = ShadowCastingMode.Off;
            }

            // light / fog / post exactly as pass 8b
            RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = C(K.ambient);
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = K.fogDensity; RenderSettings.fogColor = C(K.fogColor);
            var vgo = new GameObject("ZS1_Post"); var vol = vgo.AddComponent<Volume>(); vol.isGlobal = true; vol.priority = 10;
            string profPath = MatDir + "ZS1_Post.asset"; AssetDatabase.DeleteAsset(profPath); var pf = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(pf, profPath);
            var bloom = pf.Add<Bloom>(true); bloom.intensity.Override(K.bloomI * 0.8f); bloom.threshold.Override(K.bloomT + 0.1f); bloom.scatter.Override(K.bloomS);
            var tm = pf.Add<Tonemapping>(true); tm.mode.Override(TonemappingMode.Neutral);
            var ca = pf.Add<ColorAdjustments>(true); ca.postExposure.Override(K.exposure - 0.35f); ca.contrast.Override(K.contrast); ca.saturation.Override(K.saturation);
            var vg = pf.Add<Vignette>(true); vg.intensity.Override(K.vignette);
            foreach (var c in pf.components) AssetDatabase.AddObjectToAsset(c, pf); vol.sharedProfile = pf; AssetDatabase.SaveAssets();
            var cgo = new GameObject("ZS1_Cam"); var cam = cgo.AddComponent<Camera>(); var acd = cgo.AddComponent<UniversalAdditionalCameraData>();
            acd.renderPostProcessing = true; acd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; cgo.tag = "MainCamera";
            cam.fieldOfView = P.vfov; cam.nearClipPlane = 0.03f; cam.farClipPlane = 400f; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = C(K.fogColor); cam.allowHDR = true; cam.aspect = 1920f / 1080f;
            Fr f228 = null, f252 = null; foreach (var fr in P.frames) { if (fr.f == 228) f228 = fr; if (fr.f == 252) f252 = fr; }
            SetCam(cam, f252);
            EditorSceneManager.SaveScene(scene, ScenePath);
            if (K.probe == 1)
            {
                var pgo = new GameObject("ZS1_Probe"); var pr = pgo.AddComponent<ReflectionProbe>(); pr.mode = ReflectionProbeMode.Baked; pr.boxProjection = true;
                pr.size = new Vector3(2.4f * R, 2.4f * R, 30f); pr.resolution = 256; pgo.transform.position = new Vector3(0, -0.2f * R, V(f252.pos).z + 6f);
                bool ok = false; try { ok = Lightmapping.BakeReflectionProbe(pr, MatDir + "ZS1_Probe.exr"); } catch (System.Exception e) { log.AppendLine("probe exc " + e.Message); }
                log.AppendLine("probe baked " + ok);
            }

            // his Zetta mascot: static textured mesh, own texture (no recolour), upright rear view, fitted to his frames
            var mPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(MD + "ZM_Mascot.fbx"); var mTex = Load(MD + "ZM_Base.jpg");
            var mMas = Mat("ZS1_ZettaMascot", new float[] { 1, 1, 1 }, 0f, S.mascotSmooth, null, 1f, mTex);
            mMas.SetTexture("_EmissionMap", mTex); mMas.SetColor("_EmissionColor", Color.white * S.mascotEmit); mMas.EnableKeyword("_EMISSION"); mMas.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            mRoot = new GameObject("ZS1_MascotRoot").transform; var mgo = (GameObject)PrefabUtility.InstantiatePrefab(mPrefab); mgo.name = "ZS1_ZettaMascot"; model = mgo.transform; model.SetParent(mRoot, false);
            int nRend = 0; foreach (var r in mgo.GetComponentsInChildren<Renderer>(true)) { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = mMas; r.sharedMaterials = ms; r.enabled = true; r.shadowCastingMode = ShadowCastingMode.Off; nRend++; }
            model.localPosition = Vector3.zero; model.localRotation = Quaternion.identity; model.localScale = Vector3.one; rmin = Vector3.one * 1e9f; rmax = -rmin; int nv = 0;
            foreach (var mf in mgo.GetComponentsInChildren<MeshFilter>(true))
            {
                var M = model.worldToLocalMatrix * mf.transform.localToWorldMatrix; var vv = mf.sharedMesh.vertices; nv += vv.Length;
                for (int i = 0; i < vv.Length; i += 3) mvs.Add(M.MultiplyPoint3x4(vv[i]));
            }
            mLocal = Quaternion.AngleAxis(S.mascotRoll, Vector3.forward) * Quaternion.AngleAxis(S.mascotPitch, Vector3.right) * Quaternion.AngleAxis(S.mascotYaw, Vector3.up) * AutoUpright(mvs);
            foreach (var p in mvs) { var w = mLocal * p; rmin = Vector3.Min(rmin, w); rmax = Vector3.Max(rmax, w); }
            log.AppendLine("mascot renderers " + nRend + " verts " + nv + " rotated bounds " + rmin + " .. " + rmax);
            var splash = Put("G1_Splash", Vector3.zero, Quaternion.identity, Vector3.one, mSplash, "ZS1_Splash", mRoot);
            float sm = V(f252.pos).z + 3.1f, xm = 0.1f, H = 1.3f; SetCam(cam, f252); var b252 = Solve(cam, S.box252, true, ref sm, ref xm, ref H); float sm252 = sm, xm252 = xm;
            float sm2 = V(f228.pos).z + 3.1f, xm2 = 0.0f; SetCam(cam, f228); var b228 = Solve(cam, S.box228, false, ref sm2, ref xm2, ref H); float sm228 = sm2, xm228 = xm2;
            if (splash != null) { var sbnd = splash.GetComponentInChildren<MeshRenderer>().bounds; splash.transform.localScale = Vector3.one * (P.splashW * K.splashScale / Mathf.Max(sbnd.size.x, 1e-3f)); splash.transform.localPosition = Vector3.up * K.splashDy * H; }
            log.AppendLine("fit252 sm " + N(sm252) + " ahead " + N(sm252 - V(f252.pos).z) + " xm " + N(xm252) + " H " + N(H) + " box " + b252 + " target " + string.Join(",", S.box252));
            log.AppendLine("fit228 sm " + N(sm228) + " ahead " + N(sm228 - V(f228.pos).z) + " xm " + N(xm228) + " box " + b228 + " target " + string.Join(",", S.box228));
            System.Func<Vector4, string> bj = b => "[" + N(b.x) + "," + N(b.y) + "," + N(b.z) + "," + N(b.w) + "]";
            File.WriteAllText(ZO + "zs1_unity_numbers.json", "{\"archLocalZ\":" + N(zA) + ",\"bulbR\":" + N(rB) + ",\"stretch\":" + N(st) + ",\"H\":" + N(H) +
                ",\"box252\":" + bj(b252) + ",\"box228\":" + bj(b228) + ",\"ahead252\":" + N(sm252 - V(f252.pos).z) + ",\"x252\":" + N(xm252) + ",\"ahead228\":" + N(sm228 - V(f228.pos).z) + ",\"x228\":" + N(xm228) +
                ",\"route\":[" + N(S.zStart) + "," + N(S.radius) + "," + N(S.turnDeg) + "]}");

            // renders at his cameras (+ the 228-288 moving sequence); mascot offset interpolated 228 -> 252, held after
            foreach (var fr in P.frames)
            {
                if (S.seqAll == 0 && fr.f != 228 && fr.f != 252) continue;
                float a = Mathf.Clamp01((fr.f - 228f) / 24f), cz = V(fr.pos).z;
                SetCam(cam, fr); Place(cz + Mathf.Lerp(sm228 - V(f228.pos).z, sm252 - V(f252.pos).z, a), Mathf.Lerp(xm228, xm252, a), H);
                Shot(cam, ZO + "u" + fr.f + ".png");
                if (fr.f == 228 || fr.f == 252) { mRoot.gameObject.SetActive(false); Shot(cam, ZO + "u" + fr.f + "_nomascot.png"); mRoot.gameObject.SetActive(true); }
            }

            // Play Mode rig: camera + mascot follow the curved route from his f252 composition
            var rig = new GameObject("ZS1_PlayRig"); var fol = rig.AddComponent<ZettaRouteFollower>(); cam.transform.SetParent(rig.transform, true); mRoot.SetParent(rig.transform, true);
            fol.route = RD; fol.cam = cam.transform; fol.mascot = mRoot; fol.s0 = V(f252.pos).z; fol.camLocalPos = new Vector3(f252.pos[0], f252.pos[1], 0f);
            fol.camLocalRot = Quaternion.LookRotation(V(f252.fwd), V(f252.up)); fol.mascotAhead = sm252 - fol.s0; fol.mascotX = xm252; fol.mascotY = P.yw; fol.mascotLocalRot = Quaternion.identity; fol.speed = S.speed;
            fol.Apply(0f);
            EditorSceneManager.SaveScene(scene, ScenePath); AssetDatabase.SaveAssets(); log.AppendLine("ZS1DONE scene " + ScenePath);
        }
    }
}
