// Lead c96bcb4a 2026-11-29 (owner 08:20: S2 water + splash controlled experiment) - protected Bezi test scene ONLY
// (Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity). The main game scene and every shared material stay untouched.
// Install:  (1) W01_WaterBed = Slide_01's water surface (submesh 0) offset 2-14 cm down along its normal (deeper in the middle), with
//               the pale BWK/WaterBedS2 floor material, as a child of Slide_01;
//           (2) Slide_01 material slot 0 -> M_W01_Water (copy of M_Water_art_spec, shader BWK/WaterS2T = translucent water);
//           (3) the S2 decor chevrons (Chevrons_01_M_Arrow) lowered under the water surface;
//           (4) the scene camera's Depth + Opaque texture overrides -> On (the active "Mobile" pipeline asset has both off);
//           exact previous values -> Captures/lead_c96b/w01_rollback.json; scene saved.
// Revert:   restores all four from the rollback file and deletes the bed object; scene saved.
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace BubbleWash.LeadLive
{
    public static class WaterW01
    {
        const string BeziScene = "Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity";
        const string Dir = "Assets/BubbleWashKingdom/Art/BeziTest/Lead/W01";
        const string SlidePath = "Level01_RainbowRush/Environment/Slide/Slide_01";
        const string ChevPath = "Level01_RainbowRush/Environment/DecorChevrons/Chevrons_01_M_Arrow";
        const string Rollback = "Captures/lead_c96b/w01_rollback.json";
        const string LogFile = "Captures/lead_c96b/w01_log.txt";
        const string ParamFile = "Captures/lead_c96b/w01_params.txt";   // optional: bed_edge, bed_centre, chev_drop (metres)

        [System.Serializable] class RB
        {
            public string slideMat0;
            public string chevMat;
            public Vector3 chevLocalPos;
            public bool chevMoved;
            public int camColor, camDepth;
        }

        static GameObject Find(string path)
        {
            var parts = path.Split('/');
            var root = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            if (root == null) return null;
            var t = root.transform.Find(string.Join("/", parts.Skip(1)));
            return t ? t.gameObject : null;
        }

        static Dictionary<string, float> Params()
        {
            var d = new Dictionary<string, float> { { "bed_edge", 0.02f }, { "bed_centre", 0.13f }, { "chev_drop", 0.05f } };
            if (File.Exists(ParamFile))
                foreach (var l in File.ReadAllLines(ParamFile))
                {
                    var kv = l.Split('=');
                    if (kv.Length == 2 && float.TryParse(kv[1].Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var v))
                        d[kv[0].Trim()] = v;
                }
            return d;
        }

        [MenuItem("Bubble Wash/Lead Live/W01 Water Install (bezi01)")]
        public static void Install()
        {
            var log = new System.Text.StringBuilder("W01 install " + System.DateTime.Now.ToString("s") + "\n");
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.path != BeziScene) { log.AppendLine("ABORT: active scene is not bezi01: " + scene.path); return; }
                if (!AssetDatabase.IsValidFolder(Dir)) AssetDatabase.CreateFolder("Assets/BubbleWashKingdom/Art/BeziTest/Lead", "W01");
                var p = Params();
                var slide = Find(SlidePath);
                if (slide == null) { log.AppendLine("ABORT: Slide_01 not found"); return; }
                var mf = slide.GetComponent<MeshFilter>();
                var mr = slide.GetComponent<MeshRenderer>();
                var mats = mr.sharedMaterials;
                var rb = File.Exists(Rollback) ? JsonUtility.FromJson<RB>(File.ReadAllText(Rollback)) : null;
                if (rb == null)
                {
                    rb = new RB { slideMat0 = AssetDatabase.GetAssetPath(mats[0]) };
                    var chev0 = Find(ChevPath);
                    if (chev0 != null) { rb.chevLocalPos = chev0.transform.localPosition; rb.chevMoved = true; }
                    var cd0 = Camera.main ? Camera.main.GetComponent<UniversalAdditionalCameraData>() : null;
                    if (cd0 != null) { rb.camColor = (int)cd0.requiresColorOption; rb.camDepth = (int)cd0.requiresDepthOption; }
                    Directory.CreateDirectory(Path.GetDirectoryName(Rollback));
                    File.WriteAllText(Rollback, JsonUtility.ToJson(rb, true));
                    log.AppendLine("rollback saved: " + Rollback);
                }
                var srcWater = AssetDatabase.LoadAssetAtPath<Material>(rb.slideMat0);

                // (1) bed mesh from submesh 0 (the water surface): same uv, offset down along the normal
                var src = mf.sharedMesh;
                var idx = src.GetIndices(0);
                var verts = src.vertices; var norms = src.normals; var uvs = src.uv;
                var map = new Dictionary<int, int>();
                var nv = new List<Vector3>(); var nn = new List<Vector3>(); var nu = new List<Vector2>();
                var ni = new int[idx.Length];
                for (int k = 0; k < idx.Length; k++)
                {
                    int vi = idx[k];
                    if (!map.TryGetValue(vi, out int o))
                    {
                        o = nv.Count; map[vi] = o;
                        float across = Mathf.Abs(uvs[vi].x - 0.5f) * 2f;
                        float centre = Mathf.Clamp01(1f - across);
                        float d = Mathf.Lerp(p["bed_edge"], p["bed_centre"], Mathf.Pow(centre, 0.7f));
                        nv.Add(verts[vi] - norms[vi] * d); nn.Add(norms[vi]); nu.Add(uvs[vi]);
                    }
                    ni[k] = o;
                }
                var bed = new Mesh { name = "SM_W01_WaterBed", indexFormat = nv.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
                bed.SetVertices(nv); bed.SetNormals(nn); bed.SetUVs(0, nu); bed.SetTriangles(ni, 0); bed.RecalculateBounds();
                string bedPath = Dir + "/SM_W01_WaterBed.asset";
                var oldBed = AssetDatabase.LoadAssetAtPath<Mesh>(bedPath);
                if (oldBed != null) { EditorUtility.CopySerialized(bed, oldBed); bed = oldBed; } else AssetDatabase.CreateAsset(bed, bedPath);

                var bedMatPath = Dir + "/M_W01_WaterBed.mat";
                var bedMat = AssetDatabase.LoadAssetAtPath<Material>(bedMatPath);
                if (bedMat == null) { bedMat = new Material(Shader.Find("BWK/WaterBedS2")) { name = "M_W01_WaterBed" }; AssetDatabase.CreateAsset(bedMat, bedMatPath); }
                if (srcWater != null) { bedMat.SetFloat("_Width", srcWater.GetFloat("_Width")); bedMat.SetFloat("_VTile", srcWater.GetFloat("_VTile")); }

                var bedT = slide.transform.Find("W01_WaterBed");
                if (bedT == null)
                {
                    var go = new GameObject("W01_WaterBed");
                    Undo.RegisterCreatedObjectUndo(go, "W01 bed");
                    go.transform.SetParent(slide.transform, false);
                    go.AddComponent<MeshFilter>(); go.AddComponent<MeshRenderer>();
                    bedT = go.transform;
                }
                bedT.localPosition = Vector3.zero; bedT.localRotation = Quaternion.identity; bedT.localScale = Vector3.one;
                bedT.GetComponent<MeshFilter>().sharedMesh = bed;
                var bmr = bedT.GetComponent<MeshRenderer>();
                bmr.sharedMaterial = bedMat;
                bmr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                log.AppendLine($"bed: {nv.Count} verts {ni.Length / 3} tris, depth edge {p["bed_edge"]} centre {p["bed_centre"]}");

                // (2) translucent water material (copy keeps every BWK/Water value)
                var wPath = Dir + "/M_W01_Water.mat";
                var wMat = AssetDatabase.LoadAssetAtPath<Material>(wPath);
                if (wMat == null && srcWater != null)
                {
                    wMat = new Material(srcWater) { name = "M_W01_Water" };
                    wMat.shader = Shader.Find("BWK/WaterS2T");
                    AssetDatabase.CreateAsset(wMat, wPath);
                    log.AppendLine("water material created from " + rb.slideMat0);
                }
                Undo.RecordObject(mr, "W01 water");
                mats[0] = wMat; mr.sharedMaterials = mats;
                PrefabUtility.RecordPrefabInstancePropertyModifications(mr);

                // (3) chevrons under the surface; their material (transparent queue 3000 in the spec clone) becomes an OPAQUE
                //     clone so the arrows are part of the opaque texture the water refracts (a transparent arrow below the
                //     water surface is hidden by the water's depth)
                var chev = Find(ChevPath);
                if (chev != null && rb.chevMoved)
                {
                    Undo.RecordObject(chev.transform, "W01 chevrons");
                    chev.transform.localPosition = rb.chevLocalPos;
                    chev.transform.position -= Vector3.up * p["chev_drop"];
                    PrefabUtility.RecordPrefabInstancePropertyModifications(chev.transform);
                    log.AppendLine($"chevrons lowered {p["chev_drop"]} m");
                    var cr = chev.GetComponent<MeshRenderer>();
                    if (cr != null && cr.sharedMaterial != null)
                    {
                        if (string.IsNullOrEmpty(rb.chevMat))
                        {
                            rb.chevMat = AssetDatabase.GetAssetPath(cr.sharedMaterial);
                            File.WriteAllText(Rollback, JsonUtility.ToJson(rb, true));
                        }
                        var aPath = Dir + "/M_W01_Arrow.mat";
                        var aMat = AssetDatabase.LoadAssetAtPath<Material>(aPath);
                        if (aMat == null)
                        {
                            aMat = new Material(AssetDatabase.LoadAssetAtPath<Material>(rb.chevMat)) { name = "M_W01_Arrow" };
                            aMat.SetFloat("_SrcBlend", 1f); aMat.SetFloat("_DstBlend", 0f); aMat.SetFloat("_ZWrite", 1f);
                            aMat.renderQueue = 2450;
                            AssetDatabase.CreateAsset(aMat, aPath);
                            log.AppendLine("arrow material: opaque clone of " + rb.chevMat);
                        }
                        Undo.RecordObject(cr, "W01 arrow");
                        cr.sharedMaterial = aMat;
                        PrefabUtility.RecordPrefabInstancePropertyModifications(cr);
                    }
                }

                // (4) camera depth + opaque textures for this scene's camera only
                var cam = Camera.main;
                var cd = cam ? cam.GetComponent<UniversalAdditionalCameraData>() : null;
                if (cd != null)
                {
                    Undo.RecordObject(cd, "W01 camera");
                    cd.requiresColorOption = CameraOverrideOption.On;
                    cd.requiresDepthOption = CameraOverrideOption.On;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(cd);
                    log.AppendLine("camera " + cam.name + ": depth + opaque texture ON");
                }
                AssetDatabase.SaveAssets();
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                log.AppendLine("scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally { Directory.CreateDirectory(Path.GetDirectoryName(LogFile)); File.AppendAllText(LogFile, log + "\n"); Debug.Log("[W01] " + log); }
        }

        [MenuItem("Bubble Wash/Lead Live/W01 Water Revert (bezi01)")]
        public static void Revert()
        {
            var log = new System.Text.StringBuilder("W01 revert " + System.DateTime.Now.ToString("s") + "\n");
            try
            {
                var scene = EditorSceneManager.GetActiveScene();
                if (scene.path != BeziScene) { log.AppendLine("ABORT: not bezi01"); return; }
                if (!File.Exists(Rollback)) { log.AppendLine("ABORT: no rollback file"); return; }
                var rb = JsonUtility.FromJson<RB>(File.ReadAllText(Rollback));
                var slide = Find(SlidePath);
                var mr = slide.GetComponent<MeshRenderer>();
                var mats = mr.sharedMaterials;
                mats[0] = AssetDatabase.LoadAssetAtPath<Material>(rb.slideMat0); mr.sharedMaterials = mats;
                PrefabUtility.RecordPrefabInstancePropertyModifications(mr);
                var bedT = slide.transform.Find("W01_WaterBed");
                if (bedT != null) Object.DestroyImmediate(bedT.gameObject);
                var chev = Find(ChevPath);
                if (chev != null && rb.chevMoved) { chev.transform.localPosition = rb.chevLocalPos; PrefabUtility.RecordPrefabInstancePropertyModifications(chev.transform); }
                if (chev != null && !string.IsNullOrEmpty(rb.chevMat))
                {
                    var cr = chev.GetComponent<MeshRenderer>();
                    cr.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(rb.chevMat);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(cr);
                }
                var cd = Camera.main ? Camera.main.GetComponent<UniversalAdditionalCameraData>() : null;
                if (cd != null) { cd.requiresColorOption = (CameraOverrideOption)rb.camColor; cd.requiresDepthOption = (CameraOverrideOption)rb.camDepth; PrefabUtility.RecordPrefabInstancePropertyModifications(cd); }
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                log.AppendLine("restored slot 0 = " + rb.slideMat0 + ", chevrons, camera; bed removed; scene saved");
            }
            catch (System.Exception e) { log.AppendLine("ERROR " + e); Debug.LogException(e); }
            finally { File.AppendAllText(LogFile, log + "\n"); Debug.Log("[W01] " + log); }
        }
    }
}
