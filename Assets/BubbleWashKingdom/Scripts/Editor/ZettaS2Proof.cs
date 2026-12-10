using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BubbleWash.EditorTools
{
    // Zetta STAGE 2 PART A (12-09, owner-approved, 24 pts): on a COPY of the foam scene (BWK_Zetta_Foam untouched) -> BWK_Zetta_S2A.unity.
    // Root causes of the washed-out look fixed: bright flat lavender ambient (0.9,0.75,1), lavender exp2 fog + lavender clear colour (washed every far / through-hole
    // pixel), heavy flat emission on mascot / foam, muted Zetta base colours. NEW: his segmented Zetta tunnel (walls deep violet clear-coat, gold rim, warm emissive
    // bulbs) bent along the Stage 1 route; thin rounded neon tube stars replace the chunky ones; recoloured mascot texture copy; his Zetta splash; glossy water
    // (scrolling ripples) / rails; glowing arrows; softer lower foam; box-projected reflection probes; master library prefabs. All values in s2a/s2_params.json.
    public static class ZettaS2Proof
    {
        const string R0 = "C:/Users/josia/thanksgiving/", G = R0 + "Captures/kling_1208/g1/", S1D = R0 + "Captures/zetta_1209/stage1/", ZO = R0 + "Captures/zetta_1209/s2a/";
        const string Src = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_Foam.unity", Dst = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_S2A.unity";
        const string Z = "Assets/BubbleWashKingdom/Art/Projected/Zetta/", MatDir = "Assets/BubbleWashKingdom/Art/Materials/ZettaS2/", Lib = Z + "Library/", Gen = Z + "S2Gen/";
        const float LS = 3.3342f;
        [System.Serializable] class Fr { public int f; public float[] pos, fwd, up; }
        [System.Serializable] class Prm { public float R, yw; public Fr[] frames; }
        [System.Serializable] class S1 { public float zStart, radius, turnDeg, sMin, sMax, arch0, archDz; }
        [System.Serializable] class S2
        {
            public float segScale, wallSmooth, wallMetal, clearCoat, goldSmooth, bulbI, starTube, starI, waterSmooth, waterBump, railEmit, chevI, foamScale, foamDrop, foamEmit, foamKeep,
                fogDensity, exposure, contrast, saturation, bloomI, bloomT, bloomS, warmMul, mascotEmit, splashScale, splashX, mascotH;
            public int probeRes, bendAll; public float rimZScale = 1f, rimRScale = 1f, waterMetal = 0f, splashAlpha = 0.86f; public float starSize = 1f, starR = 0.93f, farFoamStep = 5.5f; public float wallCoat = -1f, wallBump = 1f, wallEmit = 0f, goldEmit = 0.12f, railMetal = 0.35f, railComplex = 1f, playS0 = 0f; public float[] chevCol; public float[] foamBanks, foamBase; public string mascotTex, wallTex;
            public string segDir = "Seg39/", segFbx = "Seg39/ZT39_game.fbx", wallN = "", wallMR = "", rimTex = "", rimN = "", rimMR = ""; public float starI794 = 6f, backR = 0f, procStars = 1f, altNoProc = 1f, starYelDeg = 35f, starCyanDeg = 85f;
            public float[] segCentre, wallTint, goldBase, bulbCol, pinkCol, yellowCol, cyanCol, waterBase, ambSky, ambEq, ambGround, fogCol, splashTint;
        }
        static float bR = 1f, bZ = 1f, bZ0; static S1 Q; static S2 K; static Prm P; static ZettaRouteDef RD; static System.Text.StringBuilder log = new System.Text.StringBuilder();
        static Color C(float[] a, float m = 1f) => new Color(a[0] * m, a[1] * m, a[2] * m, 1f);

        static Material M(string name, bool complex, Color baseC, float metal, float smooth, Texture baseTex = null, Texture nrm = null, Color? emit = null, Texture emitTex = null)
        {
            var sh = Shader.Find(complex ? "Universal Render Pipeline/Complex Lit" : "Universal Render Pipeline/Lit"); string p = MatDir + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(p); if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, p); }
            m.shader = sh; m.SetColor("_BaseColor", baseC); m.SetTexture("_BaseMap", baseTex); m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", smooth);
            if (nrm != null) { m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", 1f); m.EnableKeyword("_NORMALMAP"); } else { m.SetTexture("_BumpMap", null); m.DisableKeyword("_NORMALMAP"); }
            if (complex && K.clearCoat > 0f) { m.SetFloat("_ClearCoat", 1f); m.SetFloat("_ClearCoatMask", K.clearCoat); m.SetFloat("_ClearCoatSmoothness", 0.95f); m.EnableKeyword("_CLEARCOAT"); }
            if (emit.HasValue) { m.SetColor("_EmissionColor", emit.Value); m.SetTexture("_EmissionMap", emitTex); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; }
            else { m.SetColor("_EmissionColor", Color.black); m.DisableKeyword("_EMISSION"); }
            EditorUtility.SetDirty(m); return m;
        }
        static Texture2D Tex(string stem, bool normal)
        {
            string p = null; foreach (var f in Directory.GetFiles(R0 + Z + K.segDir, stem + ".*")) if (!f.EndsWith(".meta")) p = Z + K.segDir + Path.GetFileName(f);
            if (p == null) { log.AppendLine("MISSING tex " + stem); return null; }
            var ti = AssetImporter.GetAtPath(p) as TextureImporter; if (ti != null && normal && ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(p);
        }
        static Texture2D TexLin(string stem) { var t = Tex(stem, false); if (t == null) return null; string tp = AssetDatabase.GetAssetPath(t); var ti = AssetImporter.GetAtPath(tp) as TextureImporter; if (ti != null && ti.sRGBTexture) { ti.sRGBTexture = false; ti.SaveAndReimport(); t = AssetDatabase.LoadAssetAtPath<Texture2D>(tp); } return t; }
        static void MRMap(Material m, Texture t) { if (t == null) return; m.SetTexture("_MetallicGlossMap", t); m.EnableKeyword("_METALLICSPECGLOSSMAP"); m.SetFloat("_Metallic", 1f); m.SetFloat("_Smoothness", 1f); m.SetFloat("_SmoothnessTextureChannel", 0f); EditorUtility.SetDirty(m); }
        static bool IsStar(string n) { int i; return n.StartsWith("Part ") && int.TryParse(n.Substring(5), out i) && ((i >= 3 && i <= 12) || (i >= 35 && i <= 39)); }
        static void SetMats(GameObject g, Material m) { foreach (var r in g.GetComponentsInChildren<Renderer>(true)) { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = m; r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; } }

        static Mesh BendMesh(Mesh src, Matrix4x4 Mx, float s0, float st, string name)
        {
            var v = src.vertices; var n = src.normals; var t = src.tangents; var Mn = Mx.inverse.transpose; bool hasN = n.Length == v.Length, hasT = t.Length == v.Length;
            var nv = new Vector3[v.Length]; var nn = new Vector3[v.Length]; var nt = new Vector4[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var p = Mx.MultiplyPoint3x4(v[i]); p = new Vector3(p.x * bR, p.y * bR, bZ0 + (p.z - bZ0) * bZ); float s = s0 + p.z * st; ZettaRoute.Eval(RD, s, out var c, out var tg, out var r); nv[i] = c + r * p.x + Vector3.up * p.y;
                if (hasN) { var a = Mn.MultiplyVector(n[i]); a = new Vector3(a.x / bR, a.y / bR, a.z / (bZ * st)).normalized; nn[i] = (r * a.x + Vector3.up * a.y + tg * a.z).normalized; }
                if (hasT) { var a = Mx.MultiplyVector(new Vector3(t[i].x, t[i].y, t[i].z)); a = new Vector3(a.x * bR, a.y * bR, a.z * bZ * st).normalized; var w = r * a.x + Vector3.up * a.y + tg * a.z; nt[i] = new Vector4(w.x, w.y, w.z, t[i].w); }
            }
            var m = new Mesh { name = name, indexFormat = v.Length > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.vertices = nv; if (hasN) m.normals = nn; if (hasT) m.tangents = nt; m.uv = src.uv; m.subMeshCount = src.subMeshCount;
            for (int k = 0; k < src.subMeshCount; k++) m.SetTriangles(src.GetTriangles(k), k, false);
            if (!hasN) m.RecalculateNormals(); m.RecalculateBounds(); return m;
        }
        static Mesh StarTube(float tube)
        {
            var pts = new List<Vector2>(); for (int i = 0; i < 10; i++) { float a = Mathf.PI / 2f + i * Mathf.PI / 5f, r = i % 2 == 0 ? 0.5f : 0.22f; pts.Add(new Vector2(Mathf.Cos(a) * r, Mathf.Sin(a) * r)); }
            for (int it = 0; it < 3; it++) { var q = new List<Vector2>(); for (int i = 0; i < pts.Count; i++) { var a = pts[i]; var b = pts[(i + 1) % pts.Count]; q.Add(Vector2.Lerp(a, b, 0.25f)); q.Add(Vector2.Lerp(a, b, 0.75f)); } pts = q; }
            int n = pts.Count, seg = 8; var v = new List<Vector3>(); var tri = new List<int>();
            for (int i = 0; i < n; i++)
            {
                var p = pts[i]; var d = (pts[(i + 1) % n] - pts[(i + n - 1) % n]).normalized; var nr = new Vector2(d.y, -d.x);
                for (int j = 0; j < seg; j++) { float a = j * 2f * Mathf.PI / seg; var o = nr * (Mathf.Cos(a) * tube); v.Add(new Vector3(p.x + o.x, p.y + o.y, Mathf.Sin(a) * tube)); }
            }
            for (int i = 0; i < n; i++) for (int j = 0; j < seg; j++) { int a = i * seg + j, b = i * seg + (j + 1) % seg, c = ((i + 1) % n) * seg + j, d2 = ((i + 1) % n) * seg + (j + 1) % seg; tri.AddRange(new[] { a, c, b, b, c, d2 }); }
            var m = new Mesh { name = "ZS2_NeonStarTube" }; m.SetVertices(v); m.SetTriangles(tri, 0); m.RecalculateNormals(); m.RecalculateBounds(); return m;
        }
        static GameObject Star(Mesh mesh, Material m, float thDeg, float s, float size, Transform parent)
        {
            float th = thDeg * Mathf.Deg2Rad; var outward = new Vector3(Mathf.Cos(th), Mathf.Sin(th), 0f); var circ = new Vector3(-Mathf.Sin(th), Mathf.Cos(th), 0f); if (circ.y < 0f) circ = -circ;
            var up = Mathf.Abs(Mathf.Cos(th)) > 0.5f ? circ : Vector3.forward; var lp = outward * (P.R * K.starR); size *= K.starSize;
            var g = new GameObject("ZS2_NeonStar"); g.transform.SetParent(parent, false); g.AddComponent<MeshFilter>().sharedMesh = mesh; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off;
            g.transform.SetPositionAndRotation(ZettaRoute.Map(RD, new Vector3(lp.x, lp.y, s)), ZettaRoute.Rot(RD, s) * Quaternion.LookRotation(-outward, up)); g.transform.localScale = Vector3.one * size; return g;
        }
        static void Shot(Camera cam, string path)
        {
            var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); cam.aspect = 1920f / 1080f; cam.targetTexture = rt; cam.Render(); var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply(); RenderTexture.active = prev; cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG()); Object.DestroyImmediate(tex); rt.Release(); Object.DestroyImmediate(rt);
        }
        static List<GameObject> Find(UnityEngine.SceneManagement.Scene sc, System.Func<string, bool> pred)
        { var l = new List<GameObject>(); foreach (var g in sc.GetRootGameObjects()) foreach (var t in g.GetComponentsInChildren<Transform>(true)) if (pred(t.name)) l.Add(t.gameObject); return l; }

        public static void BuildAndRenderBatch()
        {
            try { Build(); } catch (System.Exception e) { log.AppendLine("EXCEPTION " + e); }
            File.WriteAllText(ZO + "zs2_unity_log.txt", log.ToString()); EditorApplication.Exit(0);
        }

        static void Build()
        {
            P = JsonUtility.FromJson<Prm>(File.ReadAllText(G + "g1_params.json")); Q = JsonUtility.FromJson<S1>(File.ReadAllText(S1D + "s1_params.json")); K = JsonUtility.FromJson<S2>(File.ReadAllText(ZO + "s2_params.json"));
            RD = new ZettaRouteDef { zStart = Q.zStart, radius = Q.radius, turnDeg = Q.turnDeg };
            foreach (var d in new[] { MatDir, Lib, Gen }) Directory.CreateDirectory(R0 + d); AssetDatabase.Refresh();
            foreach (var fbx in new[] { Z + K.segFbx, Z + "Splash/ZSP.fbx" }) { var mi = AssetImporter.GetAtPath(fbx) as ModelImporter; if (mi != null && mi.materialImportMode != ModelImporterMaterialImportMode.None) { mi.materialImportMode = ModelImporterMaterialImportMode.None; mi.importAnimation = false; mi.SaveAndReimport(); } }
            AssetDatabase.DeleteAsset(Dst); log.AppendLine("scene copy " + AssetDatabase.CopyAsset(Src, Dst)); var sc = EditorSceneManager.OpenScene(Dst, OpenSceneMode.Single);
            int nOld = 0; foreach (var g in Find(sc, n => n.StartsWith("ZS1_Seg_") || n.StartsWith("StarPink") || n.StartsWith("StarYellow") || n.StartsWith("StarCyan") || n == "ZS1_Probe")) if (g != null) { Object.DestroyImmediate(g); nOld++; }
            log.AppendLine("removed old shell / chunky stars / probe objects " + nOld);

            // master materials (Art/Materials/ZettaS2)
            var mWall = M("ZS2_WallViolet", true, C(K.wallTint), K.wallMetal, K.wallSmooth, Tex(string.IsNullOrEmpty(K.wallTex) ? "ZT39_tex0" : K.wallTex, false), Tex(string.IsNullOrEmpty(K.wallN) ? "ZT39_tex2" : K.wallN, true)); if (!string.IsNullOrEmpty(K.wallMR)) MRMap(mWall, TexLin(K.wallMR));
            // round 5: walls without silver mirror look (own clear coat, softened normals, saturated violet-lavender self-light)
            if (K.wallCoat >= 0f) mWall.SetFloat("_ClearCoatMask", K.wallCoat); if (mWall.GetTexture("_BumpMap") != null) mWall.SetFloat("_BumpScale", K.wallBump);
            if (K.wallEmit > 0f) { mWall.SetColor("_EmissionColor", C(K.wallTint, K.wallEmit)); mWall.SetTexture("_EmissionMap", mWall.GetTexture("_BaseMap")); mWall.EnableKeyword("_EMISSION"); mWall.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; }
            var mGold = M("ZS2_GoldArch", true, C(K.goldBase), 1f, K.goldSmooth, null, Tex("ZT39_tex5", true), C(K.goldBase, K.goldEmit));
            var mRim = mGold; if (!string.IsNullOrEmpty(K.rimTex)) { var rt = Tex(K.rimTex, false); mRim = M("ZS2_RimTextured", true, Color.white, 1f, 1f, rt, string.IsNullOrEmpty(K.rimN) ? null : Tex(K.rimN, true), C(K.goldBase, K.goldEmit), rt); MRMap(mRim, TexLin(K.rimMR)); if (mRim.GetTexture("_BumpMap") != null) mRim.SetFloat("_BumpScale", K.wallBump); }
            var mBulb = M("ZS2_BulbWarm", false, C(K.bulbCol), 0f, 0.7f, null, null, C(K.bulbCol, K.bulbI));
            var mPink = M("ZS2_NeonPink", false, C(K.pinkCol), 0f, 0.6f, null, null, C(K.pinkCol, K.starI)); var mYel = M("ZS2_NeonYellow", false, C(K.yellowCol), 0f, 0.6f, null, null, C(K.yellowCol, K.starI));
            var mCyan = M("ZS2_NeonCyan", false, C(K.cyanCol), 0f, 0.6f, null, null, C(K.cyanCol, K.starI)); foreach (var m in new[] { mPink, mYel, mCyan }) m.SetFloat("_Cull", 0f);
            var mPink2 = M("ZS2_NeonPink794", false, C(K.pinkCol), 0f, 0.6f, null, null, C(K.pinkCol, K.starI794)); var mYel2 = M("ZS2_NeonYellow794", false, C(K.yellowCol), 0f, 0.6f, null, null, C(K.yellowCol, K.starI794));
            var mCyan2 = M("ZS2_NeonCyan794", false, C(K.cyanCol), 0f, 0.6f, null, null, C(K.cyanCol, K.starI794)); foreach (var m in new[] { mPink2, mYel2, mCyan2 }) m.SetFloat("_Cull", 0f);
            var mBack = M("ZS2_HoleBacking", false, new Color(0.035f, 0.012f, 0.07f), 0f, 0.1f); mBack.SetFloat("_Cull", 0f);
            var mWater = M("ZS2_WaterDeep", false, C(K.waterBase), K.waterMetal, K.waterSmooth, null, AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "ZT_WaterSmooth_N.png"), new Color(0f, 0.02f, 0.08f)); mWater.SetFloat("_BumpScale", K.waterBump);
            var railTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/BubbleWashKingdom/Art/Materials/ZettaS1/ZS1_RailGrad.png");
            var mRail = M("ZS2_RailPinkGold", K.railComplex > 0.5f, Color.white, K.railMetal, 0.95f, railTex, null, Color.white * K.railEmit, railTex);
            var chc = K.chevCol != null && K.chevCol.Length == 3 ? C(K.chevCol) : new Color(0.05f, 1f, 0.85f); var mChev = M("ZS2_ChevTurquoise", false, Color.Lerp(chc, Color.white, 0.3f), 0f, 0.8f, null, null, chc * K.chevI); mChev.SetFloat("_Cull", 0f);
            var mtex = AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "Mascot/" + (string.IsNullOrEmpty(K.mascotTex) ? "ZM_Base_s2.png" : K.mascotTex));
            var mMas = M("ZS2_ZettaMascot", false, Color.white, 0f, 0.2f, mtex, null, Color.white * K.mascotEmit, mtex);
            var ftex = AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "Foam/ZF_Base.jpg"); if (ftex == null) ftex = AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "Foam/ZF_Base.png");
            var mFoam = M("ZS2_FoamSoft", false, K.foamBase != null && K.foamBase.Length == 3 ? C(K.foamBase) : new Color(0.93f, 0.91f, 1f), 0f, 0.3f, ftex, null, new Color(0.3f, 0.28f, 0.36f) * K.foamEmit, ftex);
            var stex = AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "Splash/ZSP_tex0.png"); if (stex == null) stex = AssetDatabase.LoadAssetAtPath<Texture2D>(Z + "Splash/ZSP_tex0.jpg");
            var mSplash = M("ZS2_SplashMilky", false, new Color(K.splashTint[0], K.splashTint[1], K.splashTint[2], K.splashAlpha), 0f, 0.92f, stex, null, new Color(0.22f, 0.32f, 0.4f), stex);
            mSplash.SetFloat("_Surface", 1f); mSplash.SetFloat("_Blend", 0f); mSplash.SetFloat("_SrcBlend", 5f); mSplash.SetFloat("_DstBlend", 10f); mSplash.SetFloat("_ZWrite", 0f); mSplash.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); mSplash.renderQueue = 3000;

            // his segmented Zetta tunnel along the route (rim centre at each calibrated arch position; straight segments = prefab instances, curved = bent meshes)
            var segSrc = AssetDatabase.LoadAssetAtPath<GameObject>(Z + K.segFbx); var troot = new GameObject("ZS2_Tunnel").transform; float st = Q.archDz / LS;
            var tmp = new GameObject("tmp"); var ti = (GameObject)Object.Instantiate(segSrc, tmp.transform); ti.transform.localRotation = Quaternion.Euler(0f, -90f, 0f); ti.transform.localScale = Vector3.one * K.segScale;
            ti.transform.localPosition = new Vector3(K.segCentre[0], K.segCentre[1], K.segCentre[2]) * K.segScale; var mfs = ti.GetComponentsInChildren<MeshFilter>(true);
            float zRim = 0f, zMin = 1e9f, zMax = -1e9f; foreach (var mf in mfs) { var b = mf.GetComponent<MeshRenderer>().bounds; if (mf.name == "Part 2") { zRim = b.center.z; bZ0 = b.min.z; } zMin = Mathf.Min(zMin, b.min.z); zMax = Mathf.Max(zMax, b.max.z); }
            var keep = new List<MeshFilter>(); foreach (var mf in mfs) { if (mf.name == "Part 1" || mf.name == "Part 2" || IsStar(mf.name)) keep.Add(mf); else if (Mathf.Abs(mf.GetComponent<MeshRenderer>().bounds.center.z - zRim) < 0.25f * (zMax - zMin)) keep.Add(mf); }
            log.AppendLine("seg39 parts " + mfs.Length + " kept " + keep.Count + " rim z " + zRim.ToString("0.000") + " seg z " + zMin.ToString("0.00") + ".." + zMax.ToString("0.00"));
            Bounds zb1 = new Bounds(); foreach (var mf in mfs) if (mf.name == "Part 1") zb1 = mf.GetComponent<MeshRenderer>().bounds; var zsmap = new Dictionary<string, Material>(); string zsl = "";
            foreach (var mf in keep) if (IsStar(mf.name)) { var sbc = mf.GetComponent<MeshRenderer>().bounds.center; float sax = (sbc.x - zb1.center.x) / zb1.extents.x, say = (sbc.y - zb1.center.y) / zb1.extents.y, san = Mathf.Atan2(Mathf.Abs(sax), say) * Mathf.Rad2Deg; var ssm = san < K.starYelDeg ? mYel2 : san < K.starCyanDeg ? mCyan2 : mPink2; zsmap[mf.name] = ssm; zsl += mf.name + ":" + san.ToString("0") + ssm.name.Substring(8, 1) + " "; }
            log.AppendLine("794 stars " + zsmap.Count + " " + zsl + " wallC " + zb1.center.ToString("0.00") + " ext " + zb1.extents.ToString("0.00"));
            System.Func<MeshFilter, Material> pick = mf => mf.name == "Part 1" ? mWall : mf.name == "Part 2" ? mRim : zsmap.ContainsKey(mf.name) ? zsmap[mf.name] : mBulb;
            int k0 = Mathf.FloorToInt((Q.sMin - Q.arch0) / Q.archDz) - 1, k1 = Mathf.CeilToInt((Q.sMax - Q.arch0) / Q.archDz), nb = 0; GameObject firstStraight = null;
            var starMesh = StarTube(K.starTube); string sp = Gen + "ZS2_NeonStarTube.asset"; AssetDatabase.DeleteAsset(sp); AssetDatabase.CreateAsset(starMesh, sp); var sroot = new GameObject("ZS2_NeonStars").transform;
            for (int k = k0; k <= k1; k++)
            {
                float sA = Q.arch0 + k * Q.archDz, s0 = sA - zRim * st; bool ev = ((k % 2) + 2) % 2 == 0;
                if (K.bendAll == 0 && s0 + Q.archDz <= Q.zStart)
                {
                    var par = new GameObject("ZS2_Seg_" + k); par.transform.SetParent(troot, false); par.transform.localPosition = new Vector3(0f, 0f, s0); par.transform.localScale = new Vector3(1f, 1f, st);
                    var inst = (GameObject)Object.Instantiate(ti, par.transform); inst.transform.localPosition = ti.transform.localPosition; inst.transform.localRotation = ti.transform.localRotation; inst.transform.localScale = ti.transform.localScale;
                    foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true)) { bool kp = false; foreach (var q in keep) if (q.name == mf.name) kp = true; if (!kp) { Object.DestroyImmediate(mf.gameObject); continue; } SetMats(mf.gameObject, pick(mf)); }
                    if (firstStraight == null) firstStraight = par;
                }
                else foreach (var mf in keep)
                {
                    bR = mf.name == "Part 2" ? K.rimRScale : 1f; bZ = mf.name == "Part 2" ? K.rimZScale : 1f; var me = BendMesh(mf.sharedMesh, mf.transform.localToWorldMatrix, s0, st, "ZS2_Seg_" + k + "_" + mf.name.Replace(" ", "")); string p = Gen + me.name + ".asset"; AssetDatabase.DeleteAsset(p); AssetDatabase.CreateAsset(me, p);
                    var g = new GameObject(me.name); g.transform.SetParent(troot, false); g.AddComponent<MeshFilter>().sharedMesh = me; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = pick(mf); r.shadowCastingMode = ShadowCastingMode.Off; nb++;
                }
                if (K.procStars > 0.5f) { Star(starMesh, mPink, ev ? 12f : 22f, sA + (ev ? 0.45f : 0.75f) * Q.archDz, ev ? 0.42f : 0.36f, sroot); Star(starMesh, mPink, ev ? 168f : 158f, sA + (ev ? 0.35f : 0.7f) * Q.archDz, ev ? 0.40f : 0.34f, sroot);
                Star(starMesh, mPink, 48f, sA + 0.6f * Q.archDz, 0.26f, sroot); Star(starMesh, mPink, 132f, sA + 0.42f * Q.archDz, 0.26f, sroot);
                Star(starMesh, mYel, 92f, sA + 0.5f * Q.archDz, 0.30f, sroot); Star(starMesh, mCyan, ev ? 64f : 116f, sA + 0.36f * Q.archDz, 0.22f, sroot); }
            }
            if (K.backR > 0f)
            {   // round 6: dark backing tube outside the perforated wall -> his holes read as dark slots (no see-through to bright scenery)
                var hbv = new List<Vector3>(); var hbt = new List<int>(); int hna = 56, hns = 0;
                for (float hs = Q.sMin - 4f; hs <= Q.sMax + 4f; hs += 0.3f, hns++) { ZettaRoute.Eval(RD, hs, out var hc0, out var htg, out var hrr); for (int ia = 0; ia < hna; ia++) { float hang = ia * 2f * Mathf.PI / hna; hbv.Add(hc0 + hrr * (zb1.center.x + zb1.extents.x * K.backR * Mathf.Cos(hang)) + Vector3.up * (zb1.center.y + zb1.extents.y * K.backR * Mathf.Sin(hang))); } }
                for (int ib = 0; ib + 1 < hns; ib++) for (int ia = 0; ia < hna; ia++) { int ia1 = (ia + 1) % hna; hbt.Add(ib * hna + ia); hbt.Add((ib + 1) * hna + ia); hbt.Add(ib * hna + ia1); hbt.Add(ib * hna + ia1); hbt.Add((ib + 1) * hna + ia); hbt.Add((ib + 1) * hna + ia1); }
                var hbm = new Mesh { name = "ZS2_HoleBacking", indexFormat = IndexFormat.UInt32 }; hbm.SetVertices(hbv); hbm.SetTriangles(hbt, 0); hbm.RecalculateNormals(); hbm.RecalculateBounds(); string hbp = Gen + "ZS2_HoleBacking.asset"; AssetDatabase.DeleteAsset(hbp); AssetDatabase.CreateAsset(hbm, hbp);
                var hgo = new GameObject("ZS2_HoleBacking"); hgo.transform.SetParent(troot, false); hgo.AddComponent<MeshFilter>().sharedMesh = hbm; var hren = hgo.AddComponent<MeshRenderer>(); hren.sharedMaterial = mBack; hren.shadowCastingMode = ShadowCastingMode.Off; log.AppendLine("hole backing verts " + hbv.Count);
            }
            Object.DestroyImmediate(tmp); log.AppendLine("segments bent meshes " + nb + " neon stars " + sroot.childCount);

            // water / rails / arrows / foam / mascot / splash
            foreach (var g in Find(sc, n => n == "ZS1_Water")) { SetMats(g, mWater); var u = g.GetComponent<BWKUVScroll>() ?? g.AddComponent<BWKUVScroll>(); u.speed = new Vector2(0.02f, -0.45f); }
            foreach (var g in Find(sc, n => n == "ZS1_RailL" || n == "ZS1_RailR")) SetMats(g, mRail);
            foreach (var g in Find(sc, n => n == "ZS1_Chevron")) SetMats(g, mChev);
            int fk = 0, fr = 0;
            if (K.foamBanks != null && K.foamBanks.Length >= 6)
            {   // owner foam PLACEMENT correction: distinct banks at the screen positions of his frames 228 / 252 (ray from his camera to the bank height), sparse far banks
                var fsrc = AssetDatabase.LoadAssetAtPath<GameObject>(Z + "Foam/ZF_Foam.fbx"); var fp = (GameObject)Object.Instantiate(fsrc); var fb = fp.GetComponentInChildren<Renderer>().bounds; Object.DestroyImmediate(fp);
                foreach (var g in Find(sc, n => n == "ZF_Foam")) { Object.DestroyImmediate(g); fr++; }
                var froot = new GameObject("ZS2_FoamBanks").transform; var rnd = new System.Random(5); var banks = new List<Vector4>(); float ty = Mathf.Tan(0.5f * 47f * Mathf.Deg2Rad), yP = -0.12f;
                for (int i = 0; i + 5 < K.foamBanks.Length; i += 6)
                {
                    Fr cf = null; foreach (var f in P.frames) if (f.f == (int)K.foamBanks[i]) cf = f; if (cf == null) continue;
                    var rot = Quaternion.LookRotation(new Vector3(cf.fwd[0], cf.fwd[1], cf.fwd[2]), new Vector3(cf.up[0], cf.up[1], cf.up[2])); var pos = new Vector3(cf.pos[0], cf.pos[1], cf.pos[2]);
                    var dir = rot * new Vector3((K.foamBanks[i + 1] / 1920f * 2f - 1f) * ty * 16f / 9f, (1f - K.foamBanks[i + 2] / 1080f * 2f) * ty, 1f); if (dir.y > -0.01f) continue;
                    float t = (yP - pos.y) / dir.y; var hit = pos + dir * t; bool dup = false; foreach (var bk in banks) if (bk.y == K.foamBanks[i + 3] && Mathf.Abs(bk.x - hit.z) < 1.0f) dup = true;
                    log.AppendLine("foam bank f" + K.foamBanks[i] + " px " + K.foamBanks[i + 1] + "," + K.foamBanks[i + 2] + " -> s " + hit.z.ToString("0.00") + " x " + hit.x.ToString("0.00") + (dup ? " (dup, skipped)" : ""));
                    if (!dup) banks.Add(new Vector4(hit.z, K.foamBanks[i + 3], K.foamBanks[i + 4], K.foamBanks[i + 5]));
                }
                int side0 = 1; for (float s = Q.zStart; s < Q.sMax - 2f; s += K.farFoamStep, side0 = -side0) banks.Add(new Vector4(s + (float)rnd.NextDouble() * 1.5f, side0, 0.34f + (float)rnd.NextDouble() * 0.1f, 2f));
                foreach (var bk in banks)
                    for (int c = 0; c < (int)bk.w; c++)
                    {
                        float sc2 = bk.z * (0.85f + (float)rnd.NextDouble() * 0.3f), sf = bk.x + (c - 0.5f * (bk.w - 1f)) * 0.55f * bk.z * (0.8f + (float)rnd.NextDouble() * 0.4f);
                        float xo = 1.0f + 0.5f * fb.size.x * sc2 + 0.03f + (float)rnd.NextDouble() * 0.05f, yaw = bk.y * (12f + (float)rnd.NextDouble() * 20f) + (rnd.Next(2) == 0 ? 0f : 180f);
                        ZettaRoute.Eval(RD, sf, out var pp2, out var tg2, out var rr2);
                        var g = (GameObject)Object.Instantiate(fsrc, pp2 + rr2 * (bk.y * xo) + Vector3.up * (-0.24f - K.foamDrop - fb.min.y * sc2), Quaternion.LookRotation(tg2, Vector3.up) * Quaternion.Euler(0f, yaw, 0f), froot);
                        g.name = "ZF_Foam"; g.transform.localScale = Vector3.one * sc2; SetMats(g, mFoam); fk++;
                    }
                log.AppendLine("foam authored banks " + banks.Count + " copies " + fk + " (old copies removed " + fr + ")");
            }
            else
            {
                foreach (var g in Find(sc, n => n == "ZF_Foam")) { if (((fk++ * 7919) % 100) >= K.foamKeep * 100f) { Object.DestroyImmediate(g); fr++; continue; } g.transform.localScale *= K.foamScale; g.transform.position += Vector3.down * K.foamDrop; SetMats(g, mFoam); }
                log.AppendLine("foam kept " + (fk - fr) + " removed " + fr);
            }
            var fol = Object.FindFirstObjectByType<ZettaRouteFollower>(); if (K.playS0 > 0f) { fol.s0 = K.playS0; EditorUtility.SetDirty(fol); } /* round 5: Play Mode starts at his camera 228 */ var cam = fol.cam.GetComponent<Camera>(); var mroot = fol.mascot;
            foreach (var r in mroot.GetComponentsInChildren<Renderer>(true)) if (r.name.Contains("ZettaMascot") || r.transform.parent.name.Contains("ZettaMascot")) { var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = mMas; r.sharedMaterials = ms; }
            foreach (var g in Find(sc, n => n == "ZS1_Splash")) g.SetActive(false);
            var spSrc = AssetDatabase.LoadAssetAtPath<GameObject>(Z + "Splash/ZSP.fbx"); GameObject splash0 = null;
            for (int sd = -1; sd <= 1; sd += 2)
            {
                var g = (GameObject)Object.Instantiate(spSrc, mroot); g.name = "ZS2_Splash" + (sd < 0 ? "L" : "R"); g.transform.localPosition = new Vector3(sd * K.splashX * K.mascotH, -0.02f, 0.05f * K.mascotH);
                g.transform.localRotation = Quaternion.Euler(0f, sd * 35f, 0f); g.transform.localScale = new Vector3(sd, 1f, 1f) * K.splashScale; SetMats(g, mSplash); if (splash0 == null) splash0 = g;
            }

            // light: deep violet trilight ambient + violet fog / clear colour (root cause of the washed-out look), stronger warm arch lights, new post profile
            RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = C(K.ambSky); RenderSettings.ambientEquatorColor = C(K.ambEq); RenderSettings.ambientGroundColor = C(K.ambGround);
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogColor = C(K.fogCol); RenderSettings.fogDensity = K.fogDensity; cam.backgroundColor = C(K.fogCol);
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None)) if (l.name.StartsWith("Warm_")) l.intensity *= K.warmMul;
            var vol = Object.FindFirstObjectByType<Volume>(); string pp = MatDir + "ZS2_Post.asset"; AssetDatabase.DeleteAsset(pp); var pf = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(pf, pp);
            var bl = pf.Add<Bloom>(true); bl.intensity.Override(K.bloomI); bl.threshold.Override(K.bloomT); bl.scatter.Override(K.bloomS); pf.Add<Tonemapping>(true).mode.Override(TonemappingMode.Neutral);
            var ca = pf.Add<ColorAdjustments>(true); ca.postExposure.Override(K.exposure); ca.contrast.Override(K.contrast); ca.saturation.Override(K.saturation); pf.Add<Vignette>(true).intensity.Override(0.22f);
            foreach (var c in pf.components) AssetDatabase.AddObjectToAsset(c, pf); vol.sharedProfile = pf; AssetDatabase.SaveAssets();
            EditorSceneManager.SaveScene(sc, Dst);
            int pb = 0; foreach (var s in new[] { 11.5f, 17.5f, 24f })
            {
                var pg = new GameObject("ZS2_Probe_" + pb); var pr = pg.AddComponent<ReflectionProbe>(); pr.mode = ReflectionProbeMode.Baked; pr.boxProjection = true; pr.resolution = K.probeRes; pr.size = new Vector3(2.7f * P.R, 2.7f * P.R, 7f);
                pg.transform.SetPositionAndRotation(ZettaRoute.Map(RD, new Vector3(0f, -0.25f * P.R, s)), ZettaRoute.Rot(RD, s)); bool ok = false;
                try { ok = Lightmapping.BakeReflectionProbe(pr, MatDir + "ZS2_Probe_" + pb + ".exr"); } catch (System.Exception e) { log.AppendLine("probe exc " + e.Message); }
                log.AppendLine("probe " + pb + " baked " + ok); pb++;
            }

            // renders at his cameras
            foreach (var f in P.frames)
            {
                if (f.f != 228 && f.f != 252) continue; fol.Apply((f.pos[2] - fol.s0) / fol.speed);
                cam.transform.SetPositionAndRotation(new Vector3(f.pos[0], f.pos[1], f.pos[2]), Quaternion.LookRotation(new Vector3(f.fwd[0], f.fwd[1], f.fwd[2]), new Vector3(f.up[0], f.up[1], f.up[2])));
                Shot(cam, ZO + "u" + f.f + ".png"); if (K.altNoProc > 0.5f && sroot.childCount > 0) { sroot.gameObject.SetActive(false); Shot(cam, ZO + "u" + f.f + "_np.png"); sroot.gameObject.SetActive(true); } if (f.f == 252) { mroot.gameObject.SetActive(false); Shot(cam, ZO + "u252_nomascot.png"); mroot.gameObject.SetActive(true); }
            }
            fol.Apply(0f); EditorSceneManager.SaveScene(sc, Dst);

            // master library prefabs (reusable optimized Zetta assets)
            if (firstStraight != null) PrefabUtility.SaveAsPrefabAsset(firstStraight, Lib + "ZS2_TunnelSection.prefab");
            if (sroot.childCount > 0) PrefabUtility.SaveAsPrefabAsset(sroot.GetChild(0).gameObject, Lib + "ZS2_NeonStar.prefab"); if (splash0 != null) PrefabUtility.SaveAsPrefabAsset(splash0, Lib + "ZS2_Splash.prefab");
            PrefabUtility.SaveAsPrefabAsset(mroot.gameObject, Lib + "ZS2_MascotRoot.prefab"); var foam1 = Find(sc, n => n == "ZF_Foam"); if (foam1.Count > 0) PrefabUtility.SaveAsPrefabAsset(foam1[0], Lib + "ZS2_FoamBank.prefab");
            AssetDatabase.SaveAssets(); log.AppendLine("ZS2DONE " + Dst);
        }
    }
}
