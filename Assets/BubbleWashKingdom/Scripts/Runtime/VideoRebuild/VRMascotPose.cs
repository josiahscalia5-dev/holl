using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// lead 17a21286 2026-12-01 (Video Rebuild S1 only, owner: "yes, make the hat lean ... the more it looks like the original the
    /// better"): the approved video's pink character leans ~12 deg to his left at 0.00 s, is nearly upright at 1 s and leans slightly
    /// right at 3 s - a live balancing sway while he slides. This sits on the mascot MODEL (child of the runner's Visual, which the
    /// RunnerController rewrites every frame for its own curve / steer lean), so both add up. Waiting (opening screen): the opening
    /// lean. Running: eases from the opening lean into a gentle sway. Edit-mode still captures keep the authored opening pose.
    /// Scene-only: added by the VR_S1 assembler to this scene's runner; the main game is untouched. No colliders, no gameplay state.
    /// </summary>
    public class VRMascotPose : MonoBehaviour
    {
        public RunnerController runner;
        [Tooltip("Roll in degrees about the runner's travel axis; + = top leans to the mascot's left (seen from behind).")]
        public float openingRoll = 12f;
        public float swayAmplitude = 6f;
        public float swayFrequency = 0.45f;   // Hz
        public float blendTime = 1.2f;        // s from the opening lean into the sway after the run starts

        Quaternion baseRot;                   // model rotation without any roll
        bool captured;
        float runTime;

        void Capture()
        {
            if (captured) return;
            // the scene stores the model WITH the opening roll applied in the parent (Visual) space
            baseRot = Quaternion.Inverse(Quaternion.AngleAxis(openingRoll, Vector3.forward)) * transform.localRotation;
            captured = true;
        }

        void OnEnable() => Capture();

        void Update()
        {
            Capture();
            bool running = runner != null && runner.State == RunnerState.Running;
            float roll = openingRoll;
            if (running)
            {
                runTime += Time.deltaTime;
                float k = Mathf.SmoothStep(0f, 1f, runTime / Mathf.Max(0.01f, blendTime));
                // the sway starts at its left peak so the opening lean flows straight into it
                float sway = swayAmplitude * Mathf.Cos(2f * Mathf.PI * swayFrequency * runTime);
                roll = Mathf.Lerp(openingRoll, sway, k);
            }
            transform.localRotation = Quaternion.AngleAxis(roll, Vector3.forward) * baseRot;
        }
    }
}
