// Mascot v7 (lead d22c6cff, 2026-11-29; owner: "rear-visible white soles with pink paw pads and natural swimming pose"): TEST-ONLY
// view-dependent leg pose for the protected test scene Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity. It is added to the
// bezi01 mascot Animator object ONLY by "Bubble Wash/Mascot Test/Build View Legs v7 (bezi01)" (MascotTest.cs) and removed by
// "Remove View Legs v7 (bezi01)" or "Revert to shared controller (bezi01)". Shared clips / controller / FBX / main scenes are never touched.
//
// Why: the original's REAR shots (1.5 / 2.5 / 3.00 s) show both soles with pink pads to the rear camera, its FRONT shots show them to the
// front camera; no single leg angle serves both (variant tests 2026-11-28 23:30-23:45). So the legs blend between the clips' pose (= sit v6b-2:
// legs forward-out, soles to the front camera) and a REAR pose (per-bone LOCAL deltas on top of the clips: legs back-out, soles + pads to the
// rear camera, feet at the lower body corners) by where the viewing camera is relative to his facing: the gameplay camera behind him -> rear
// pose; the celebration turn / front evaluation cameras -> front pose; smooth in between.
//  - Play Mode: LateUpdate after the Animator and MascotAnimatorDriver (order 60), Camera.main, the weight is smoothed (no pops through leans,
//    turns, jumps, bobbing); the clips' own leg motion is kept because the deltas are applied on top of the animated pose.
//  - Edit mode (live-Editor captures render several cameras in one editor tick): applied per camera in beginCameraRendering and undone in
//    endCameraRendering; the skinned renderers re-skin per render (forceMatrixRecalculationPerRender, edit mode only) - the 11-28 22:50
//    stale-skin finding. Scene / preview / reflection cameras are ignored.
using UnityEngine;
using UnityEngine.Rendering;

namespace BubbleWash.BeziTest
{
    [ExecuteAlways]
    [DefaultExecutionOrder(60)]
    public class MascotViewLegs : MonoBehaviour
    {
        [System.Serializable]
        public struct BoneDelta
        {
            public string path;        // relative to the Animator transform
            public Quaternion rot;     // local rotation delta, post-multiplied: rear = pose * rot
            public Vector3 pos;        // local position delta (added)
            public Vector3 scale;      // local scale factor
        }

        public Animator animator;
        public Transform facing;                          // rotates with him (celebration turn); its faceLocalAxis = his face direction
        public Vector3 faceLocalAxis = Vector3.forward;
        public float pivotHeight = 0.4f;                  // reference point above the Animator origin (m)
        public BoneDelta[] rear = new BoneDelta[0];
        [Range(0f, 1f)] public float strength = 1f;
        [Tooltip("cos(face direction, horizontal direction to the camera) at or below which the REAR pose is full (-0.5 = camera >= 120 deg off his face)")]
        public float rearFullCos = -0.5f;
        [Tooltip("cos at or above which the clips' FRONT pose is full (-0.1 = side views and everything in front keep the front pose)")]
        public float frontFullCos = -0.1f;
        public float blendSpeed = 3f;                     // Play Mode smoothing (weight per second)
        public bool editModeCaptures = true;

        [System.NonSerialized] public float lastWeight = -1f;

        Transform[] bones;
        Quaternion[] preR, setR;
        Vector3[] preP, setP, preS, setS;
        bool applied, hooked;
        Camera appliedCam;
        float w = -1f;

        void OnEnable()
        {
            Resolve();
            bool edit = !Application.isPlaying && editModeCaptures;
            if (edit && !hooked)
            {
                RenderPipelineManager.beginCameraRendering += OnBeginCamera;
                RenderPipelineManager.endCameraRendering += OnEndCamera;
                hooked = true;
            }
        }

        void OnDisable()
        {
            if (hooked)
            {
                RenderPipelineManager.beginCameraRendering -= OnBeginCamera;
                RenderPipelineManager.endCameraRendering -= OnEndCamera;
                hooked = false;
            }
            if (applied) Restore();
        }

        public void Resolve()
        {
            int n = rear != null ? rear.Length : 0;
            bones = new Transform[n];
            preR = new Quaternion[n]; setR = new Quaternion[n];
            preP = new Vector3[n]; setP = new Vector3[n]; preS = new Vector3[n]; setS = new Vector3[n];
            applied = false;
            if (animator == null) return;
            for (int i = 0; i < n; i++) bones[i] = animator.transform.Find(rear[i].path);
            // edit mode: re-skin per render so each capture camera shows its own leg pose; Play Mode: off (LateUpdate is before skinning)
            bool edit = !Application.isPlaying && editModeCaptures;
            foreach (var s in animator.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (s != null) s.forceMatrixRecalculationPerRender = edit;
        }

        /// <summary>0 = the clips' front pose, 1 = the full rear pose, for a camera at camPos.</summary>
        public float TargetWeight(Vector3 camPos)
        {
            if (animator == null) return 0f;
            var f = facing != null ? facing : animator.transform;
            Vector3 up = f.up;
            Vector3 face = Vector3.ProjectOnPlane(f.TransformDirection(faceLocalAxis), up);
            Vector3 toCam = Vector3.ProjectOnPlane(camPos - (animator.transform.position + up * pivotHeight), up);
            if (face.sqrMagnitude < 1e-6f || toCam.sqrMagnitude < 1e-4f) return Mathf.Max(0f, w);   // camera straight above: keep
            float c = Vector3.Dot(face.normalized, toCam.normalized);
            float t = Mathf.Clamp01((c - frontFullCos) / (rearFullCos - frontFullCos));
            return t * t * (3f - 2f * t) * strength;
        }

        void Apply(float weight)
        {
            if (bones == null) return;
            for (int i = 0; i < bones.Length; i++)
            {
                var b = bones[i];
                if (b == null) continue;
                var d = rear[i];
                preR[i] = b.localRotation; preP[i] = b.localPosition; preS[i] = b.localScale;
                if (weight > 1e-4f)
                {
                    b.localRotation = Quaternion.Slerp(preR[i], preR[i] * d.rot, weight);
                    b.localPosition = preP[i] + d.pos * weight;
                    b.localScale = Vector3.Scale(preS[i], Vector3.LerpUnclamped(Vector3.one, d.scale, weight));
                }
                setR[i] = b.localRotation; setP[i] = b.localPosition; setS[i] = b.localScale;
            }
            applied = true;
        }

        void Restore()
        {
            if (bones != null)
                for (int i = 0; i < bones.Length; i++)
                {
                    var b = bones[i];
                    if (b == null) continue;
                    b.localRotation = preR[i]; b.localPosition = preP[i]; b.localScale = preS[i];
                }
            applied = false;
        }

        void LateUpdate()
        {
            if (!Application.isPlaying || bones == null) return;
            // lead 265ec023 2026-11-29 FIX (owner: long white diagonal lines + giant white triangles in real gameplay): the Animator rewrites
            // only the channels its clips animate - the leg ROTATIONS, not their position / scale. The old all-or-nothing check saw the fresh
            // rotation, skipped the undo, and the position delta + the 1.2x foot scale stacked EVERY frame (feet x1.2^n, legs drifting away ->
            // giant soles at the run start, then stretched white sole / leg skin across the screen). Now every channel the Animator did not
            // rewrite since our last write is undone on its own before the new delta is applied, so nothing can ever stack.
            if (applied)
            {
                for (int i = 0; i < bones.Length; i++)
                {
                    var b = bones[i];
                    if (b == null) continue;
                    if (b.localRotation == setR[i]) b.localRotation = preR[i];
                    if (b.localPosition == setP[i]) b.localPosition = preP[i];
                    if (b.localScale == setS[i]) b.localScale = preS[i];
                }
                applied = false;
            }
            var cam = Camera.main;
            if (cam == null) return;
            float target = TargetWeight(cam.transform.position);
            w = w < 0f ? target : Mathf.MoveTowards(w, target, blendSpeed * Time.deltaTime);
            lastWeight = w;
            Apply(w);
        }

        void OnBeginCamera(ScriptableRenderContext ctx, Camera cam)
        {
            if (Application.isPlaying || !editModeCaptures || cam == null || cam.cameraType != CameraType.Game || bones == null) return;
            if (applied) Restore();   // a missed end callback: never stack the delta
            lastWeight = TargetWeight(cam.transform.position);
            Apply(lastWeight);
            appliedCam = cam;
        }

        void OnEndCamera(ScriptableRenderContext ctx, Camera cam)
        {
            // only the camera that applied the pose undoes it (a nested camera ending inside its render must not)
            if (Application.isPlaying || !applied || cam != appliedCam) return;
            Restore();
            appliedCam = null;
        }
    }
}
