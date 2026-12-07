using Unity.Cinemachine;
using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// NEW START at his approved video frame 68 (2.833 s; owner GO 2026-12-07 14:28, evaluation
    /// Captures/umodeler_1207/newstart_2p83/NEW_START_2p83s_EVALUATION.md step S4): when the intro cinematic hands over to live play,
    /// the live gameplay camera starts EXACTLY at the frame-68 camera (pose fitted in work/cam68_use.json, vertical FOV 47.034) and then
    /// eases over <see cref="glideSeconds"/> (smoothstep) into the normal <see cref="RunnerCameraRig"/> follow pose. After the glide the
    /// rig is untouched. Nothing happens until <see cref="Begin"/> is called (by <see cref="BWKIntroCinematic"/>), and a scene without
    /// this component behaves exactly as before.
    /// Runs after RunnerCameraRig (100) and CameraDirector (110): each LateUpdate it reads the pose the rig just wrote to the vcam
    /// transform / lens and blends the frame-68 pose over it (the rig recomputes its pose from the track every frame, so it never reads
    /// back what this component wrote).
    /// </summary>
    [DefaultExecutionOrder(120)]
    public class BWKStartCameraHandover : MonoBehaviour
    {
        public RunnerController runner;
        public RunnerCameraRig rig;

        [Header("Frame-68 camera (world, from cam68_use.json; roll 0)")]
        public Vector3 camPosition = new Vector3(1.3338f, 1.1601f, 12.6061f);
        [Tooltip("Degrees; world rotation = Euler(pitch, yaw, 0) (same convention as work/patch_scene.py).")]
        public float camYawDeg = -3.51f;
        public float camPitchDeg = 10.27f;
        [Tooltip("Vertical FOV of his frame 68 at its full height (16:9 frame / 9:16 window: both 720 source px high).")]
        public float camVfovDeg = 47.034f;
        [Tooltip("His character's position in frame 68 (fit); only used for a log line that checks the runner is where the fit expects him.")]
        public Vector3 expectedRunnerPos = new Vector3(1.187f, 0.034f, 14.997f);

        [Header("Runner at the hand-over")]
        [Tooltip("Lateral offset of his character in frame 68 (cam68_use.json lat0). The lane system then eases him back to lane 0 (~0.3-0.4 s).")]
        public float startLateral = -0.317f;
        public bool applyStartLateral = true;

        [Header("Glide to the playable framing")]
        public float glideSeconds = 1.5f;

        public bool Active { get; private set; }
        public float GlideWeight => Active ? Smooth(t / Mathf.Max(0.01f, glideSeconds)) : 1f;

        Vector3 localPos;
        Quaternion localRot;
        float t, startVfov;

        static float Smooth(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }

        void Reset()
        {
            if (runner == null) runner = FindFirstObjectByType<RunnerController>();
            if (rig == null) rig = FindFirstObjectByType<RunnerCameraRig>();
        }

        /// <summary>Vertical FOV that shows the same picture as the clip when the clip is shown 'envelope' (cover) on a screen of
        /// <paramref name="screenAspect"/>: a screen wider than the clip crops the clip's top / bottom, so the live view narrows too.</summary>
        public static float CoverVfov(float clipVfovDeg, float clipAspect, float screenAspect)
        {
            if (screenAspect <= clipAspect + 1e-4f) return clipVfovDeg;   // height-fit, sides cropped: same vertical FOV
            float k = clipAspect / screenAspect;
            return 2f * Mathf.Atan(Mathf.Tan(clipVfovDeg * 0.5f * Mathf.Deg2Rad) * k) * Mathf.Rad2Deg;
        }

        /// <summary>Starts the hand-over: snaps the gameplay vcam to the frame-68 pose right now and glides into the rig.</summary>
        public void Begin(float vfovDeg)
        {
            if (runner == null || rig == null || runner.track == null)
            {
                Debug.LogWarning("[BWKStartCameraHandover] runner / rig / track missing - hand-over skipped (normal rig framing)");
                return;
            }
            if (applyStartLateral) runner.TeleportTo(runner.Distance, startLateral, runner.Height);
            TrackFrame f0 = runner.track.Evaluate(runner.Distance);
            Quaternion r0 = f0.FlatRotation, inv = Quaternion.Inverse(r0);
            localPos = inv * (camPosition - f0.position);
            localRot = inv * Quaternion.Euler(camPitchDeg, camYawDeg, 0f);
            startVfov = vfovDeg > 1f ? vfovDeg : camVfovDeg;
            float gap = Vector3.Distance(runner.transform.position, expectedRunnerPos);
            Debug.Log(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "[BWKStartCameraHandover] begin at s={0:F3} lateral={1:F3}; runner vs frame-68 fit {2:F3} m; vfov {3:F3}", runner.Distance, runner.Lateral, gap, startVfov));
            if (gap > 0.25f) Debug.LogWarning("[BWKStartCameraHandover] runner is " + gap.ToString("F2") + " m from the frame-68 fit position: check runner.startDistance / startLateral");
            t = 0f;
            Active = true;
            Apply(0f, false);   // the CinemachineBrain (order 0) reads the vcam before the rig (100): the first live frame already gets frame 68
        }

        // xcheck 2026-12-07: BWKIntroCinematic enables GameManager at the hand-over; its Start (RunIntro -> CameraDirector.Show(Intro) ->
        // RunnerCameraRig.PlayIntro) snaps the vcam to the rig's crane pose OFF-CYCLE, after Begin() and before the CinemachineBrain
        // (order 0) reads the vcam in LateUpdate -> one rendered frame would show the crane pose instead of frame 68. Update (order 120)
        // runs after every pending Start, so put back the pose this component wrote last. In every other frame nothing writes the vcam
        // between this component's LateUpdate and this Update, so this is a no-op there.
        Vector3 lastPos; Quaternion lastRot = Quaternion.identity; float lastFov, lastDutch; bool haveLast;

        void Update()
        {
            if (!Active || !haveLast || rig == null) return;
            rig.transform.SetPositionAndRotation(lastPos, lastRot);
            var vcam = rig.vcam;
            if (vcam != null) { vcam.Lens.FieldOfView = lastFov; vcam.Lens.Dutch = lastDutch; }
        }

        /// <summary>The frame-68 pose carried along the track to the runner's current distance (= the live camera at glide weight 0).
        /// Valid after <see cref="Begin"/>; used by the Play Mode test to find the seam frame.</summary>
        public bool StartPoseNow(out Vector3 pos, out Quaternion rot)
        {
            pos = camPosition; rot = Quaternion.Euler(camPitchDeg, camYawDeg, 0f);
            if (runner == null || runner.track == null || !haveLast) return false;
            TrackFrame f = runner.track.Evaluate(runner.Distance);
            pos = f.position + f.FlatRotation * localPos; rot = f.FlatRotation * localRot;
            return true;
        }

        void LateUpdate()
        {
            if (!Active) return;
            t += Time.deltaTime;
            if (t >= glideSeconds) { Active = false; return; }   // the rig's own pose of this frame stays: nothing to blend any more
            Apply(Smooth(t / Mathf.Max(0.01f, glideSeconds)), true);
        }

        void Apply(float w, bool blendWithRig)
        {
            Transform ct = rig.transform;
            TrackFrame f = runner.track.Evaluate(runner.Distance);
            Quaternion r = f.FlatRotation;
            Vector3 aPos = f.position + r * localPos;
            Quaternion aRot = r * localRot;
            var vcam = rig.vcam;
            if (!blendWithRig || w <= 0f)
            {
                ct.SetPositionAndRotation(aPos, aRot);
                if (vcam != null) { vcam.Lens.FieldOfView = startVfov; vcam.Lens.Dutch = 0f; }
            }
            else
            {
                // the rig wrote its pose / lens for this frame (order 100) before this LateUpdate (order 120)
                ct.SetPositionAndRotation(Vector3.Lerp(aPos, ct.position, w), Quaternion.Slerp(aRot, ct.rotation, w));
                if (vcam != null)
                {
                    vcam.Lens.FieldOfView = Mathf.Lerp(startVfov, vcam.Lens.FieldOfView, w);
                    vcam.Lens.Dutch = Mathf.Lerp(0f, vcam.Lens.Dutch, w);
                }
            }
            lastPos = ct.position; lastRot = ct.rotation; haveLast = true;
            if (vcam != null) { lastFov = vcam.Lens.FieldOfView; lastDutch = vcam.Lens.Dutch; } else { lastFov = startVfov; lastDutch = 0f; }
        }
    }
}
