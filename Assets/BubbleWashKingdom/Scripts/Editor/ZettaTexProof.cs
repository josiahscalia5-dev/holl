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
    // into Captures/kling_1208/g1/unity/, private scene Scenes/Private/BWK_Zetta_TunnelTex.unity. Never touches other scenes on disk.
    public static class ZettaTexProof
    {
        const string G = "C:/Users/josia/thanksgiving/Captures/kling_1208/g1/"; const string ZO = "C:/Users/josia/thanksgiving/Captures/zetta_1209/unity_tex/"; const float LS = 3.3342f;
        const string Kit = "Assets/BubbleWashKingdom/Art/Models/Kit/";
        const string MatDir = "Assets/BubbleWashKingdom/Art/Materials/KitG1/";
        const string TexDir = "Assets/BubbleWashKingdom/Art/Textures/KitG1/";
        const string ScenePath = "Assets/BubbleWashKingdom/Scenes/Private/BWK_Zetta_TunnelTex.unity";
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

        static void PutZ(float z, System.Collections.Generic.Dictionary<string, Material> mm)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/BubbleWashKingdom/Art/Projected/Zetta/ZT_TunnelSegTex.fbx");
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
            for (int k = 0; k < N; k++)
            {
                float z = k * L;
                Put("G1_Water", new Vector3(0, 0, z), Quaternion.identity, Vector3.one, mWater, "Water_" + k);
                Put("G1_Rails", new Vector3(0, 0, z), Quaternion.identity, Vector3.one, mRail, "Rails_" + k);
            }
            string ZD = "Assets/BubbleWashKingdom/Art/Projected/Zetta/";
            var tiN = AssetImporter.GetAtPath(ZD + "ZT_Normal.png") as TextureImporter; if (tiN != null && tiN.textureType != TextureImporterType.NormalMap) { tiN.textureType = TextureImporterType.NormalMap; tiN.SaveAndReimport(); }
            var tiM = AssetImporter.GetAtPath(ZD + "ZT_MetalSmooth.png") as TextureImporter; if (tiM != null && tiM.sRGBTexture) { tiM.sRGBTexture = false; tiM.SaveAndReimport(); }
            var mShell = Mat("ZTU_ShellTex", new float[] { 1, 1, 1 }, 1f, 1f, null, 1f, AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_Base_deep.png"), AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_Normal.png"), 1f);
            mShell.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(ZD + "ZT_MetalSmooth.png")); mShell.EnableKeyword("_METALLICSPECGLOSSMAP"); EditorUtility.SetDirty(mShell);
            log.AppendLine("shell maps " + (mShell.GetTexture("_BaseMap") != null) + " " + (mShell.GetTexture("_BumpMap") != null) + " " + (mShell.GetTexture("_MetallicGlossMap") != null));
            var mm = new System.Collections.Generic.Dictionary<string, Material> { { "ZT_Wall", mShell }, { "ZT_Shell", mShell }, { "ZT_Bulb", mBulb }, { "ZT_StarPink", mPink }, { "ZT_StarCyan", mCyan }, { "ZT_StarYellow", mYel } };
            for (float zs = 0f; zs < N * L + LS; zs += LS) PutZ(zs, mm);
            float xb = Mathf.Sqrt(Mathf.Max(R * R - P.yBank * P.yBank, 0f)) - 0.015f * R;
            float chevStep = Mathf.Max(1.2f, 1.5f * L);
            for (float z = 0.6f; z < N * L - 1f; z += chevStep) Put("G1_Chevron", new Vector3(0, P.yw + 0.004f, z), Quaternion.identity, Vector3.one * 0.5f * R, mChev);
            for (int side = -1; side <= 1; side += 2)
                for (float z = 0f; z < N * L; z += 0.16f * R + (float)rnd.NextDouble() * 0.12f * R)
                {
                    float s = 0.8f + (float)rnd.NextDouble() * 0.6f;
                    Put(rnd.Next(2) == 0 ? "G1_FoamA" : "G1_FoamB", new Vector3(side * (xb - 0.08f * R), P.yBank - 0.015f * R, z), Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0), Vector3.one * s, mFoam);
                }
            var core = GameObject.CreatePrimitive(PrimitiveType.Quad); core.name = "G1_CoreGlow"; core.transform.SetParent(root);
            core.transform.position = new Vector3(0, 0, N * L - 0.3f); core.transform.localScale = new Vector3(2.2f * R, 2.2f * R, 1); core.GetComponent<MeshRenderer>().sharedMaterial = mCore;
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
                    l.type = LightType.Point; l.color = C(K.warmColor); l.intensity = K.warmI; l.range = K.warmRange * R; l.shadows = LightShadows.None;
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
            var bloom = prof.Add<Bloom>(true); bloom.intensity.Override(K.bloomI); bloom.threshold.Override(K.bloomT); bloom.scatter.Override(K.bloomS);
            var tm = prof.Add<Tonemapping>(true); tm.mode.Override(TonemappingMode.ACES);
            var ca = prof.Add<ColorAdjustments>(true); ca.postExposure.Override(K.exposure); ca.contrast.Override(K.contrast); ca.saturation.Override(K.saturation);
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
            SceneManager.SetActiveScene(scene); GameObject mascot = null; float mAspect = 1f; bool unitQuad = false;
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

            Vector3 mOff = mascot ? mascot.transform.position - V(f0.pos) : Vector3.zero, sOff = splash ? splash.transform.position - V(f0.pos) : Vector3.zero;
            foreach (var fr in P.frames)
            {
                cam.transform.SetPositionAndRotation(V(fr.pos), Quaternion.LookRotation(V(fr.fwd), V(fr.up)));
                if (mascot) mascot.transform.position = V(fr.pos) + mOff;
                if (splash) splash.transform.position = V(fr.pos) + sOff;
                Shot(cam, ZO + "u" + fr.f + ".png");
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
