using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace BubbleWash.EditorTools
{
    // G1 kit tunnel proof (lead G1, 2026-12-09): Blender kit pieces (Art/Models/Kit/G1_*.fbx) assembled along the tunnel axis (+Z),
    // URP materials calibrated in Unity, the owner's recovered Kling cameras (Captures/kling_1208/g1/g1_params.json) -> renders
    // into Captures/kling_1208/g1/unity/, private scene Scenes/Private/BWK_Zetta_TunnelP8b.unity. Never touches other scenes on disk.
    public static class ZettaP8bProof
    {
        const string G = "C:/Users/josia/thanksgiving/Captures/kling_1208/g1/"; const string ZO = "C:/Users/josia/thanksgiving/Captures/zetta_1209/unity_p8b/"; const float LS = 3.3342f;
        const string Kit = "Assets/BubbleWashKingdom/Art/Models/Kit/";
        const string MatDir = "Assets/BubbleWashKingdom/Art/Materials/KitG1/";
        const string TexDir = "Assets/BubbleWashKingdom/Art/Textures/KitG1/";
        const string ScenePath = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_TunnelP8b.unity";
        const string MascotScene = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Opening_SpriteHybridTest.unity";

        [System.Serializable] public class Fr { public int f; public float[] pos; public float[] fwd; public float[] up; }
        [System.Serializable] public class Prm { public float F, vfov, R, L, yw, halfW, yBank, mascotH, mascotDepth, splashW; public int W, H, nSections; public Fr[] frames; public float[] mascotPaw; }
        [System.Serializable] public class Look
        {
            public float[] wallTint, wallEmit, goldBase, goldEmit, bulbEmit, pinkEmit, yellowEmit, cyanEmit, waterBase, waterTile, railTint, railEmit, chevEmit,
                foamBase, foamEmit, splashBase, splashEmit, ambient, fogColor, coreEmit, warmColor, pinkLColor;
            public float wallSmooth, wallMetal, goldSmooth, goldMetal, bulbI, pinkI, yellowI, cyanI, waterSmooth, waterBump, railSmooth, railMetal, chevI,
                fogDensity, coreI, warmI, warmRange, pinkLI, pinkLRange, bloomI, bloomT, bloomS, exposure, contrast, saturation, vignette,
                starInset, starScale, mascotScale, artFrac, footDrop, mascotDx, splashScale, splashDy;
            public int probe, renderW, renderH;
        }

        static Prm P; static Look K; static Transform root; static System.Text.StringBuilder log = new System.Text.StringBuilder();
        static Color C(float[] a, float i = 1f) => new Color(a[0] * i, a[1] * i, a[2] * i, 1f);
        static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

        static Material Mat(string name, float[] baseRGB, float metal, float smooth, float[] emit, float emitI = 1f, Texture tex = null, Texture nrm = null, float bump = 1f, Vector2? tile = null)
        {
            var sh = Shader.Find("Universal Render Pipeline/Lit");
            string p = MatDir + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, p); }
            m.shader = sh;
            m.SetColor("_BaseColor", C(baseRGB)); m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", smooth);
            m.SetTexture("_BaseMap", tex); m.SetTextureScale("_BaseMap", tile ?? Vector2.one);
            if (nrm != null) { m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", bump); m.SetTextureScale("_BumpMap", tile ?? Vector2.one); m.EnableKeyword("_NORMALMAP"); }
            else { m.SetTexture("_BumpMap", null); m.DisableKeyword("_NORMALMAP"); }
            if (emit != null && emit[0] + emit[1] + emit[2] > 0f) { m.SetColor("_EmissionColor", C(emit, emitI)); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; }
            else { m.SetColor("_EmissionColor", Color.black); m.DisableKeyword("_EMISSION"); }
            EditorUtility.SetDirty(m); return m;
        }

        static GameObject Put(string fbx, Vector3 pos, Quaternion rot, Vector3 scale, Material m, string name = null)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(Kit + fbx + ".fbx");
            if (src == null) { log.AppendLine("MISSING " + fbx); return null; }
            var go = (GameObject)Object.Instantiate(src, pos, rot, root);
            go.name = name ?? fbx; go.transform.localScale = scale;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = m;
                r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            }
            return go;
        }

        static void Star(float thDeg, float z, float size, Material m, string name)
        {
            float R = P.R, th = thDeg * Mathf.Deg2Rad, rr = R - K.starInset * R;
            var outward = new Vector3(Mathf.Cos(th), Mathf.Sin(th), 0f);
            var tan = new Vector3(-Mathf.Sin(th), Mathf.Cos(th), 0f); if (Mathf.Cos(th) < 0f) tan = -tan;
            var up = (tan * Mathf.Abs(Mathf.Cos(th)) + Vector3.forward * Mathf.Max(0f, Mathf.Sin(th))).normalized;
            Put("G1_Star", outward * rr + Vector3.forward * z, Quaternion.LookRotation(outward, up), Vector3.one * size * R * K.starScale, m, name);
        }

        static GameObject Prim(PrimitiveType t, Vector3 p, Quaternion q, Vector3 sc, Material m, string n)
        {
            var g = GameObject.CreatePrimitive(t); g.name = n; g.transform.SetParent(root); g.transform.SetPositionAndRotation(p, q); g.transform.localScale = sc;
            Object.DestroyImmediate(g.GetComponent<Collider>()); var r = g.GetComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; return g;
        }

        static void ChevSolid(Vector3 c, float w, Material m)
        {
            float h = 0.6f * w, t = 0.5f * w; var me = new Mesh();
            me.vertices = new[] { new Vector3(-w, 0, -h), new Vector3(0, 0, 0), new Vector3(0, 0, -t), new Vector3(-w, 0, -h - t), new Vector3(w, 0, -h), new Vector3(w, 0, -h - t) };
            me.triangles = new[] { 0, 1, 2, 0, 2, 3, 1, 4, 5, 1, 5, 2 }; me.RecalculateNormals();
            var g = new GameObject("ZT_Chevron"); g.transform.SetParent(root); g.transform.position = c + Vector3.forward * h;
            g.AddComponent<MeshFilter>().sharedMesh = me; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off;
        }

        static void PutZ(float z, System.Collections.Generic.Dictionary<string, Material> mm)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/BubbleWashKingdom/Art/Projected/Zetta/ZT_TunnelSegEmis.fbx");
            if (src == null) { log.AppendLine("MISSING ZT_TunnelSeg"); return; }
            var go = (GameObject)Object.Instantiate(src, new Vector3(0, 0, z), Quaternion.identity, root); go.name = "ZT_Seg_" + z.ToString("0.0");
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material mat = mm["ZT_Wall"]; foreach (var kv in mm) if (r.gameObject.name.StartsWith(kv.Key)) mat = kv.Value;
                var ms = new Material[r.sharedMaterials.Length]; for (int i = 0; i < ms.Length; i++) ms[i] = mat;
                r.sharedMaterials = ms; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
                if (z == 0f) log.AppendLine("ZT part " + r.gameObject.name + " " + r.bounds);
            }
        }

        static void Shot(Camera cam, string path)
        {
            int W = K.renderW > 0 ? K.renderW : 1920, H = K.renderH > 0 ? K.renderH : 1080;
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
            cam.targetTexture = rt; cam.Render();
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = prev; cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG()); Object.DestroyImmediate(tex); rt.Release(); Object.DestroyImmediate(rt);
        }

        public static void BuildAndRenderBatch()
        {
            P = JsonUtility.FromJson<Prm>(File.ReadAllText(G + "g1_params.json"));
            K = JsonUtility.FromJson<Look>(File.ReadAllText(G + "g1_look.json"));
            Directory.CreateDirectory(G + "unity"); Directory.CreateDirectory(MatDir);
            AssetDatabase.Refresh();
            var ti = AssetImporter.GetAtPath(TexDir + "G1_WaterRipple_N.png") as TextureImporter;
            if (ti != null && ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); }
            var tiR = AssetImporter.GetAtPath(TexDir + "G1_RailGrad.png") as TextureImporter;
            if (tiR != null && tiR.wrapMode != TextureWrapMode.Clamp) { tiR.wrapMode = TextureWrapMode.Clamp; tiR.SaveAndReimport(); }
            var texWall = AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + "G1_WallSlots.png");
            var texRipple = AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + "G1_WaterRipple_N.png");
            var texRail = AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + "G1_RailGrad.png");

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Directory.CreateDirectory(ZO);
            root = new GameObject("G1_Kit").transform;
            float R = P.R, L = P.L;
            var mWall = Mat("ZTU_Wall", K.wallTint, K.wallMetal, K.wallSmooth, K.wallEmit); var mSlot = Mat("ZTU_Slot", new float[] { 0.015f, 0.008f, 0.03f }, 0f, 0.2f, null);
            var mGold = Mat("ZTU_Gold", K.goldBase, K.goldMetal, K.goldSmooth, K.goldEmit);
            var mBulb = Mat("ZTU_Bulb", new float[] { 1, 0.9f, 0.7f }, 0f, 0.6f, K.bulbEmit, K.bulbI);
            var mPink = Mat("ZTU_NeonPink", new float[] { 1, 0.4f, 0.8f }, 0f, 0.5f, K.pinkEmit, K.pinkI);
            var mYel = Mat("ZTU_NeonYellow", new float[] { 1, 0.9f, 0.4f }, 0f, 0.5f, K.yellowEmit, K.yellowI);
            var mCyan = Mat("ZTU_NeonCyan", new float[] { 0.4f, 1, 1 }, 0f, 0.5f, K.cyanEmit, K.cyanI);
            var mWater = Mat("ZTU_Water", K.waterBase, 0f, K.waterSmooth, null, 1f, null, texRipple, K.waterBump, new Vector2(K.waterTile[0], K.waterTile[1]));
            var mRail = Mat("ZTU_Rail", new float[] { 0.8f, 0.5f, 0.6f }, 0.35f, 0.62f, null, 1f, texRail);
            var mChev = Mat("ZTU_Chevron", new float[] { 0.5f, 1, 1 }, 0f, 0.7f, K.chevEmit, K.chevI);
            var mFoam = Mat("ZTU_Foam", K.foamBase, 0f, 0.25f, K.foamEmit);
            var mSplash = Mat("ZTU_Splash", K.splashBase, 0f, 0.55f, K.splashEmit);
            var mCore = Mat("ZTU_Core", new float[] { 1, 1, 1 }, 0f, 0f, K.coreEmit, K.coreI);

            int N = P.nSections; var rnd = new System.Random(11);
            string ZD = "Assets/BubbleWashKingdom/Art/Projected/Zetta/";
            var tiN = AssetImporter.GetAtPath(ZD + "ZT_Normal.png") as TextureImporter; if (tiN != null && tiN.textureType != TextureImporterType.NormalMap) { tiN.textureType = TextureImporterType.NormalMap; tiN.SaveAndReimport(); }
            var tiM = AssetImporter.GetAtPath(ZD + "ZT_MetalSmooth.png") as TextureImporter; if (tiM != null && tiM.sRGBTexture) { tiM.sRGBTexture = false; tiM.SaveAndReimport(); }
            var mShell = Mat("ZTU_ShellTex", new float[] { 1, 1, 1 }, 1f, 1f, null, 1f, AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_Base_p8.png"), AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_Normal.png"), 1f);
            mShell.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_MetalSmooth.png")); mShell.EnableKeyword("_METALLICSPECGLOSSMAP"); mShell.SetFloat("_Smoothness", 0.5f); mShell.SetTexture("_EmissionMap", AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_Emis_p8.png")); mShell.SetColor("_EmissionColor", Color.white * 2.2f); mShell.EnableKeyword("_EMISSION"); mShell.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; EditorUtility.SetDirty(mShell);
            log.AppendLine("shell maps " + (mShell.GetTexture("_BaseMap") != null) + " " + (mShell.GetTexture("_BumpMap") != null) + " " + (mShell.GetTexture("_MetallicGlossMap") != null));
            var mBulbW = Mat("ZTU_BulbWarm", new float[] { 1f, 0.85f, 0.55f }, 0f, 0.6f, new float[] { 1f, 0.72f, 0.35f }, K.bulbI * 1.5f);
            var mm = new System.Collections.Generic.Dictionary<string, Material> { { "ZT_Wall", mShell }, { "ZT_Shell", mShell }, { "ZT_Bulb", mBulbW }, { "ZT_StarPink", mShell }, { "ZT_StarCyan", mShell }, { "ZT_StarYellow", mShell } };
            int kk = 0;
            for (float zs = 0f; zs < N * L + LS; zs += LS, kk++)
            {
                PutZ(zs, mm); bool ev = kk % 2 == 0;
                Put("G1_GoldRing", new Vector3(0, 0, zs - 0.03f), Quaternion.identity, Vector3.one, mGold, "GRing_" + kk);
                Put("G1_RingBulbs", new Vector3(0, 0, zs - 0.03f), Quaternion.identity, Vector3.one, mBulbW, "GBulbs_" + kk);
                Star(ev ? 14f : 24f, zs + 0.55f * LS, 0.42f, mPink, "StarPinkR_" + kk);
                Star(ev ? 166f : 156f, zs + 0.3f * LS, 0.40f, mPink, "StarPinkL_" + kk);
                Star(ev ? 40f : 140f, zs + 0.15f * LS, 0.30f, mPink, "StarPinkU_" + kk);
                Star(ev ? 96f : 82f, zs + 0.5f * LS, 0.36f, mYel, "StarYellow_" + kk);
                if (ev) Star(118f, zs + 0.8f * LS, 0.32f, mYel, "StarYellowL_" + kk);
                if (kk % 2 == 1) Star(62f, zs + 0.75f * LS, 0.30f, mCyan, "StarCyan_" + kk);
            }
            float zEnd = N * L + LS, hwW = 0.78f * R, rr = 0.14f * R, yW = P.yw;
            var tiW = AssetImporter.GetAtPath(ZD + "ZT_WaterSmooth_N.png") as TextureImporter; if (tiW != null && tiW.textureType != TextureImporterType.NormalMap) { tiW.textureType = TextureImporterType.NormalMap; tiW.SaveAndReimport(); } var mWaterB = Mat("ZTU_WaterBlueP8", new float[] { 0.05f, 0.25f, 0.8f }, 0f, 0.96f, new float[] { 0f, 0.05f, 0.16f }, 1f, null, AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_WaterSmooth_N.png"), 0.35f, new Vector2(1f, 40f));
            var mRailP = Mat("ZTU_RailPinkP8", new float[] { 1f, 0.45f, 0.66f }, 0.35f, 0.92f, new float[] { 0.06f, 0.02f, 0.03f });
            var mBank = Mat("ZTU_BankPink", new float[] { 0.85f, 0.38f, 0.55f }, 0.05f, 0.75f, null);
            var mChevS = Mat("ZTU_ChevSolid", new float[] { 0.5f, 1f, 1f }, 0f, 0.5f, new float[] { 0.1f, 0.95f, 0.85f }, 2.0f); mChevS.SetFloat("_Cull", 0f);
            Prim(PrimitiveType.Cube, new Vector3(0, yW - 0.01f, zEnd / 2), Quaternion.identity, new Vector3(2 * hwW, 0.02f, zEnd), mWaterB, "ZT_Water");
            for (int sd = -1; sd <= 1; sd += 2)
            {
                Prim(PrimitiveType.Cylinder, new Vector3(sd * (hwW + 0.7f * rr), yW + 0.35f * rr, zEnd / 2), Quaternion.Euler(90, 0, 0), new Vector3(2 * rr, zEnd / 2, 2 * rr), mRailP, "ZT_Rail" + sd);
                float xb0 = hwW + 1.4f * rr, xb1 = Mathf.Max(0.98f * R, xb0 + 0.02f * R); Prim(PrimitiveType.Cube, new Vector3(sd * (xb0 + xb1) / 2, yW + 0.5f * rr, zEnd / 2), Quaternion.Euler(0, 0, sd * 8f), new Vector3(xb1 - xb0, 0.03f, zEnd), mBank, "ZT_Bank" + sd);
            }
            for (float zc = 0.4f; zc < zEnd - 1f; zc += 1.7f) ChevSolid(new Vector3(0, yW + 0.01f, zc), 0.55f * R, mChevS);
            var mBub = Mat("ZTU_Bubble", new float[] { 0.85f, 0.9f, 1f }, 0f, 0.98f, new float[] { 0.05f, 0.03f, 0.07f });
            mBub.SetFloat("_Surface", 1f); mBub.SetFloat("_Blend", 0f); mBub.SetFloat("_SrcBlend", 5f); mBub.SetFloat("_DstBlend", 10f); mBub.SetFloat("_ZWrite", 0f);
            mBub.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); mBub.renderQueue = 3000; mBub.SetColor("_BaseColor", new Color(0.85f, 0.9f, 1f, 0.16f));
            for (float zb = 1.5f; zb < zEnd - 2f; zb += 2.2f) for (int b2 = 0; b2 < 2; b2++)
            {
                float thb = ((b2 == 0 ? 35f : 125f) + (float)rnd.NextDouble() * 30f) * Mathf.Deg2Rad, rb = (0.06f + (float)rnd.NextDouble() * 0.07f) * R, rp = 0.78f * R;
                Prim(PrimitiveType.Sphere, new Vector3(Mathf.Cos(thb) * rp, Mathf.Sin(thb) * rp, zb + (float)rnd.NextDouble()), Quaternion.identity, Vector3.one * 2f * rb, mBub, "ZT_Bubble");
            }
            float xb = Mathf.Sqrt(Mathf.Max(R * R - P.yBank * P.yBank, 0f)) - 0.015f * R;
            float chevStep = Mathf.Max(1.2f, 1.5f * L);
            
            for (int side = -1; side <= 1; side += 2)
                for (float z = 0.5f; z < N * L; z += 0.8f + (float)rnd.NextDouble() * 2.4f)
                {
                    int nc = 2 + rnd.Next(4);
                    for (int c = 0; c < nc; c++)
                    {
                        float s = 0.5f + (float)rnd.NextDouble() * 1.2f, xo = hwW + 1.2f * rr + (float)rnd.NextDouble() * 0.08f * R;
                        Put(rnd.Next(2) == 0 ? "G1_FoamA" : "G1_FoamB", new Vector3(side * xo, yW + 0.45f * rr + 0.03f * R * c, z + c * 0.18f * R), Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0), Vector3.one * s, mFoam);
                    }
                }
            var core = GameObject.CreatePrimitive(PrimitiveType.Quad); core.name = "G1_CoreGlow"; core.transform.SetParent(root);
            core.transform.position = new Vector3(0, 0, N * L - 0.3f); core.transform.localScale = new Vector3(1.4f * R, 1.4f * R, 1); core.GetComponent<MeshRenderer>().sharedMaterial = mCore;
            Object.DestroyImmediate(core.GetComponent<Collider>());

            // light: flat ambient, exp2 fog toward the bright core, warm ring lights + pink star spill near the camera path
            RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = C(K.ambient);
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = K.fogDensity; RenderSettings.fogColor = C(K.fogColor);
            float z0 = V(P.frames[0].pos).z - 1.5f * L, z1 = V(P.frames[P.frames.Length - 1].pos).z + 8f;
            var lroot = new GameObject("G1_Lights").transform; int nl = 0;
            for (int k = 0; k <= N; k++)
            {
                float z = k * LS; if (z < z0 || z > z1) continue;
                for (int side = -1; side <= 1; side += 2)
                {
                    var l = new GameObject("Warm_" + k + "_" + side).AddComponent<Light>(); l.transform.SetParent(lroot);
                    l.type = LightType.Point; l.color = C(K.warmColor); l.intensity = K.warmI * 0.6f; l.range = K.warmRange * R; l.shadows = LightShadows.None;
                    l.transform.position = new Vector3(side * 0.7f * R, -0.2f * R, z); nl++;
                }
                var lp = new GameObject("Pink_" + k).AddComponent<Light>(); lp.transform.SetParent(lroot);
                lp.type = LightType.Point; lp.color = C(K.pinkLColor); lp.intensity = K.pinkLI * 0.3f; lp.range = K.pinkLRange * R; lp.shadows = LightShadows.None;
                lp.transform.position = new Vector3(0.62f * R, 0.1f * R, z + 0.55f * L); nl++;
            }
            log.AppendLine("lights " + nl);

            var vgo = new GameObject("G1_Post"); var vol = vgo.AddComponent<Volume>(); vol.isGlobal = true; vol.priority = 10;
            string profPath = MatDir + "ZTU_Post.asset"; AssetDatabase.DeleteAsset(profPath);
            var prof = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(prof, profPath);
            var bloom = prof.Add<Bloom>(true); bloom.intensity.Override(K.bloomI * 0.8f); bloom.threshold.Override(K.bloomT + 0.1f); bloom.scatter.Override(K.bloomS);
            var tm = prof.Add<Tonemapping>(true); tm.mode.Override(TonemappingMode.Neutral);
            var ca = prof.Add<ColorAdjustments>(true); ca.postExposure.Override(K.exposure - 0.35f); ca.contrast.Override(K.contrast); ca.saturation.Override(K.saturation);
            var vg = prof.Add<Vignette>(true); vg.intensity.Override(K.vignette);
            foreach (var c in prof.components) AssetDatabase.AddObjectToAsset(c, prof);
            vol.sharedProfile = prof; AssetDatabase.SaveAssets();

            var cgo = new GameObject("G1_Cam"); var cam = cgo.AddComponent<Camera>(); var acd = cgo.AddComponent<UniversalAdditionalCameraData>();
            acd.renderPostProcessing = true; acd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            cam.fieldOfView = P.vfov; cam.nearClipPlane = 0.03f; cam.farClipPlane = 400f; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = C(K.fogColor); cam.allowHDR = true;
            var f0 = P.frames[0]; cam.transform.SetPositionAndRotation(V(f0.pos), Quaternion.LookRotation(V(f0.fwd), V(f0.up)));

            EditorSceneManager.SaveScene(scene, ScenePath);
            if (K.probe == 1)
            {
                var pgo = new GameObject("G1_Probe"); var pr = pgo.AddComponent<ReflectionProbe>(); pr.mode = ReflectionProbeMode.Baked; pr.boxProjection = true;
                pr.size = new Vector3(2.4f * R, 2.4f * R, 30f); pr.resolution = 256; pgo.transform.position = new Vector3(0, -0.2f * R, V(f0.pos).z + 6f);
                bool ok = false; try { ok = Lightmapping.BakeReflectionProbe(pr, TexDir + "G1_Probe.exr"); } catch (System.Exception e) { log.AppendLine("probe exc " + e.Message); }
                log.AppendLine("probe baked " + ok);
            }

            // mascot: copy the game's sprite mascot quad (his art) from the sprite-hybrid test scene (source scene is never saved)
            SceneManager.SetActiveScene(scene); GameObject mascot = null; VRSpriteRig rigRef = null; float mAspect = 1f; bool unitQuad = false;
            // Zetta tunnel test: scenery only (no mascot)
            Vector3 paw = V(P.mascotPaw); GameObject splash = null;
            if (mascot != null)
            {
                mascot.SetActive(true); var mr = mascot.GetComponent<MeshRenderer>(); mr.enabled = true;
                foreach (var mb in mascot.GetComponentsInChildren<MonoBehaviour>(true)) Object.DestroyImmediate(mb);
                var mf = mascot.GetComponent<MeshFilter>(); if (mf == null) mf = mascot.AddComponent<MeshFilter>(); if (mf.sharedMesh == null) { var tq = GameObject.CreatePrimitive(PrimitiveType.Quad); mf.sharedMesh = tq.GetComponent<MeshFilter>().sharedMesh; Object.DestroyImmediate(tq); unitQuad = true; } var mesh = mf.sharedMesh; var bb = mesh.bounds;
                float Hw = P.mascotH * K.mascotScale, s = Hw / (bb.size.y * K.artFrac);
                var dirH = paw - V(f0.pos); dirH.y = 0f;
                mascot.transform.rotation = Quaternion.LookRotation(dirH.normalized, Vector3.up);
                mascot.transform.localScale = unitQuad ? new Vector3(s * mAspect, s, s) : Vector3.one * s;
                var right = mascot.transform.right;
                mascot.transform.position = new Vector3(paw.x, paw.y - (bb.center.y - bb.extents.y) * s - K.footDrop * Hw, paw.z) + right * K.mascotDx * Hw - right * bb.center.x * s;
                log.AppendLine("mascot unitQuad " + unitQuad + " aspect " + mAspect + " mesh bounds " + bb + " scale " + s + " shader " + (mr.sharedMaterial ? mr.sharedMaterial.shader.name : "none"));
                splash = Put("G1_Splash", paw + Vector3.up * K.splashDy * Hw, Quaternion.LookRotation(dirH.normalized, Vector3.up), Vector3.one, mSplash);
                if (splash != null)
                {
                    var sb = splash.GetComponentInChildren<MeshRenderer>().bounds; float sw = Mathf.Max(sb.size.x, 1e-3f);
                    splash.transform.localScale = Vector3.one * (P.splashW * K.splashScale / sw);
                }
            }
            else log.AppendLine("MASCOT NOT FOUND");

            {   // his LAYERED mascot (his own art): VRSpriteRig + VRSpriteMascot copied intact, quad placed at his paw, rebuilt for the camera every frame
                var srcR = EditorSceneManager.OpenScene(MascotScene, OpenSceneMode.Additive); VRSpriteRig r0 = null;
                foreach (var g in srcR.GetRootGameObjects()) { r0 = g.GetComponentInChildren<VRSpriteRig>(true); if (r0 != null) break; }
                GameObject mroot = r0 != null ? Object.Instantiate(r0.gameObject) : null;
                if (mroot != null) SceneManager.MoveGameObjectToScene(mroot, scene);
                EditorSceneManager.CloseScene(srcR, true);
                var smc = mroot != null ? mroot.GetComponent<VRSpriteMascot>() : null;
                if (smc != null && smc.spriteRenderer != null)
                {
                    mroot.SetActive(true); rigRef = mroot.GetComponent<VRSpriteRig>(); var qd = smc.spriteRenderer;
                    foreach (var rr2 in mroot.GetComponentsInChildren<Renderer>(true)) if (rr2 != qd) rr2.enabled = false;
                    qd.enabled = true; qd.gameObject.SetActive(true); var qt = qd.transform; qt.SetParent(null);
                    float Hw = P.mascotH * K.mascotScale, Hs = Hw / Mathf.Max(K.artFrac, 0.05f); var dirH = paw - V(f0.pos); dirH.y = 0f;
                    qt.rotation = Quaternion.LookRotation(dirH.normalized, Vector3.up); qt.localScale = new Vector3(Hs * rigRef.spriteSizePx.x / rigRef.spriteSizePx.y, Hs, 1f);
                    qt.position = paw + Vector3.up * (-K.footDrop * Hw) + qt.right * (K.mascotDx * Hw);
                    rigRef.BuildFor(cam); var mfq = qt.GetComponent<MeshFilter>();
                    bool okR = mfq != null && mfq.sharedMesh != null && mfq.sharedMesh.vertexCount > 0;
                    log.AppendLine("layered rig built " + okR + " verts " + (okR ? mfq.sharedMesh.vertexCount : 0) + " Hs " + Hs + " showing " + smc.ShowingSprite);
                    if (okR)
                    {
                        mascot = qt.gameObject;
                        splash = Put("G1_Splash", paw + Vector3.up * K.splashDy * Hw, Quaternion.LookRotation(dirH.normalized, Vector3.up), Vector3.one, mSplash);
                        if (splash != null) { var sb = splash.GetComponentInChildren<MeshRenderer>().bounds; splash.transform.localScale = Vector3.one * (P.splashW * K.splashScale / Mathf.Max(sb.size.x, 1e-3f)); }
                    }
                    else { Object.DestroyImmediate(qt.gameObject); Object.DestroyImmediate(mroot); rigRef = null; }
                }
                else log.AppendLine("layered rig NOT FOUND");
            }
            {   // his assembled game mascot: SK_Mascot (3D, scene materials) copied from a game scene (source scenes never saved), posed by its own clip, on the water + splash
                foreach (var sp in new[] { MascotScene, "Assets/BubbleWashKingdom/Scenes/Level01_RainbowRush.unity" })
                {
                    if (mascot != null) break;
                    var srcS = EditorSceneManager.OpenScene(sp, OpenSceneMode.Additive);
                    foreach (var g in srcS.GetRootGameObjects()) foreach (var t in g.GetComponentsInChildren<Transform>(true)) if (mascot == null && t.name == "SK_Mascot") mascot = Object.Instantiate(t.gameObject);
                    if (mascot != null) { mascot.name = "ZT_Mascot"; SceneManager.MoveGameObjectToScene(mascot, scene); log.AppendLine("mascot from " + sp); }
                    EditorSceneManager.CloseScene(srcS, true);
                }
                if (mascot != null && rigRef == null)
                {
                    mascot.transform.SetParent(null); foreach (var t in mascot.GetComponentsInChildren<Transform>(true)) t.gameObject.SetActive(true);
                    var an = mascot.GetComponentInChildren<Animator>(true); AnimationClip pick = null;
                    if (an != null && an.runtimeAnimatorController != null) foreach (var c in an.runtimeAnimatorController.animationClips) { var cn = c.name.ToLower(); if (pick == null || cn.Contains("slide") || cn.Contains("sit") || cn.Contains("swim")) pick = c; }
                    if (pick != null) { pick.SampleAnimation(an.gameObject, 0.2f); log.AppendLine("mascot pose " + pick.name); }
                    foreach (var mb in mascot.GetComponentsInChildren<MonoBehaviour>(true)) Object.DestroyImmediate(mb);
                    var rs = mascot.GetComponentsInChildren<Renderer>(true); foreach (var r in rs) r.enabled = true;
                    if (rs.Length > 0)
                    {
                        var dirH = paw - V(f0.pos); dirH.y = 0f; mascot.transform.rotation = Quaternion.LookRotation(dirH.normalized, Vector3.up); mascot.transform.localScale = Vector3.one;
                        Bounds bb = rs[0].bounds; foreach (var r in rs) bb.Encapsulate(r.bounds); float Hw = P.mascotH * K.mascotScale; mascot.transform.localScale = Vector3.one * (Hw / Mathf.Max(bb.size.y, 1e-3f));
                        bb = rs[0].bounds; foreach (var r in rs) bb.Encapsulate(r.bounds); mascot.transform.position += new Vector3(paw.x - bb.center.x, P.yw - 0.02f * Hw - bb.min.y, paw.z - bb.center.z);
                        log.AppendLine("mascot placed h " + Hw + " bounds " + bb + " renderers " + rs.Length);
                        splash = Put("G1_Splash", paw + Vector3.up * K.splashDy * Hw, Quaternion.LookRotation(dirH.normalized, Vector3.up), Vector3.one, mSplash);
                        if (splash != null) { var sb = splash.GetComponentInChildren<MeshRenderer>().bounds; splash.transform.localScale = Vector3.one * (P.splashW * K.splashScale / Mathf.Max(sb.size.x, 1e-3f)); }
                    }
                }
            }
            Vector3 mOff = mascot ? mascot.transform.position - V(f0.pos) : Vector3.zero, sOff = splash ? splash.transform.position - V(f0.pos) : Vector3.zero;
            foreach (var fr in P.frames)
            {
                cam.transform.SetPositionAndRotation(V(fr.pos), Quaternion.LookRotation(V(fr.fwd), V(fr.up)));
                if (mascot) mascot.transform.position = V(fr.pos) + mOff;
                if (splash) splash.transform.position = V(fr.pos) + sOff;
                if (rigRef != null) rigRef.BuildFor(cam); Shot(cam, ZO + "u" + fr.f + ".png");
                if (fr.f == 228 || fr.f == 252)
                {
                    if (mascot) mascot.SetActive(false); if (splash) splash.SetActive(false);
                    Shot(cam, ZO + "u" + fr.f + "_nomascot.png");
                    if (mascot) mascot.SetActive(true); if (splash) splash.SetActive(true);
                }
            }
            if (mascot) mascot.transform.position = V(f0.pos) + mOff; if (splash) splash.transform.position = V(f0.pos) + sOff;
            cam.transform.SetPositionAndRotation(V(f0.pos), Quaternion.LookRotation(V(f0.fwd), V(f0.up)));
            EditorSceneManager.SaveScene(scene, ScenePath); AssetDatabase.SaveAssets();
            log.AppendLine("ZTDONE frames " + P.frames.Length); File.WriteAllText(ZO + "zt_unity_log.txt", log.ToString()); EditorApplication.Exit(0);
            File.WriteAllText(ZO + "render_log.txt", log.ToString()); Debug.Log("[G1] " + log);
        }
    }
}
