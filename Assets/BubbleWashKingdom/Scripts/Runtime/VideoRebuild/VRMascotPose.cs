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
    /// it35 (owner 07:40 "the original has smaller arms"): the approved frame shows two short stubby arms held out SIDEWAYS (the slide
    /// clip raises them above the shoulder). With shapeArms on, LateUpdate (after the Animator) turns each upper-arm bone so the arm
    /// points sideways at armElevation / armForward in the leaning body frame; the hand keeps its animated bend. Visual only.
    /// it37: runs AFTER MascotAnimatorDriver (execution order 50), whose LateUpdate aims the seated arms "up-outward beside the brim"
    /// every frame (it35 Play Mode still showed the raised arm); before the camera rigs (100 / 110). The shared driver is untouched.
    /// </summary>
    [DefaultExecutionOrder(60)]
    public class VRMascotPose : MonoBehaviour
    {
        public RunnerController runner;
        [Tooltip("Roll in degrees about the runner's travel axis; + = top leans to the mascot's left (seen from behind).")]
        public float openingRoll = 12f;
        public float swayAmplitude = 6f;
        public float swayFrequency = 0.45f;   // Hz
        public float blendTime = 1.2f;        // s from the opening lean into the sway after the run starts
        [Tooltip("it40: opening turn (deg about the body's up axis, + = toward the tunnel on his right); blends to 0 when the run starts.")]
        public float openingYaw = 0f;

        [Header("Arms held out sideways (it35)")]
        public bool shapeArms;
        [Tooltip("Degrees above the horizontal, in the leaning body frame.")]
        public float armElevation = 5f;
        [Tooltip("Degrees toward the travel direction.")]
        public float armForward = 10f;
        public Transform armL, handL, armR, handR;
        [Tooltip("it45: shorter arms by BONE scale (smooth skinning blend) instead of a mesh shrink (which left a sawtooth seam).")]
        public float armBoneScale = 1f;
        public float handBoneScale = 1f;
        [Tooltip("it53: how much the arm aim follows the body roll (0 = arms stay level in the world, 1 = they lean with the body).")]
        public float armRollFollow = 1f;

        [Header("Little feet forward (it53)")]
        [Tooltip("it53 (lead 280d69f7): the slide pose pointed foot.R back at the camera (its sole showed from behind, also in play). " +
                 "With shapeLegs on, LateUpdate aims each leg forward, legDown below the horizontal and legOut to its side.")]
        public bool shapeLegs;
        public float legDown = 25f;
        public float legOut = 15f;
        public Transform legL, footL, legR, footR;

        Quaternion baseRot;                   // model rotation without any roll
        bool captured;
        float runTime;
        float currentRoll, currentYaw;

        static Quaternion Pose(float roll, float yaw) => Quaternion.AngleAxis(roll, Vector3.forward) * Quaternion.AngleAxis(yaw, Vector3.up);

        void Capture()
        {
            if (captured) return;
            // the scene stores the model WITH the opening roll applied in the parent (Visual) space
            baseRot = Quaternion.Inverse(Pose(openingRoll, openingYaw)) * transform.localRotation;
            currentRoll = openingRoll; currentYaw = openingYaw;
            captured = true;
        }

        void OnEnable() => Capture();

        void Update()
        {
            Capture();
            bool running = runner != null && runner.State == RunnerState.Running;
            float roll = openingRoll, yaw = openingYaw;
            if (running)
            {
                runTime += Time.deltaTime;
                float k = Mathf.SmoothStep(0f, 1f, runTime / Mathf.Max(0.01f, blendTime));
                // the sway starts at its left peak so the opening lean flows straight into it
                float sway = swayAmplitude * Mathf.Cos(2f * Mathf.PI * swayFrequency * runTime);
                roll = Mathf.Lerp(openingRoll, sway, k);
                yaw = Mathf.Lerp(openingYaw, 0f, k);   // in play he faces the travel direction again
            }
            currentRoll = roll; currentYaw = yaw;
            transform.localRotation = Pose(roll, yaw) * baseRot;
        }

        void LateUpdate()
        {
            if (shapeArms) ApplyArms(currentRoll, currentYaw);
            if (shapeLegs) ApplyLegs(currentRoll, currentYaw);
        }

        /// <summary>it53: aims each leg forward-down-out in the leaning body frame (also called once by the editor assembler for stills).</summary>
        public void ApplyLegs(float rollDeg, float yawDeg = 0f)
        {
            var parent = transform.parent != null ? transform.parent : transform;
            Quaternion frame = parent.rotation * Pose(rollDeg, yawDeg);
            float d = legDown * Mathf.Deg2Rad, o = legOut * Mathf.Deg2Rad;
            Aim(legL, footL, frame * new Vector3(-Mathf.Cos(d) * Mathf.Sin(o), -Mathf.Sin(d), Mathf.Cos(d) * Mathf.Cos(o)));
            Aim(legR, footR, frame * new Vector3(Mathf.Cos(d) * Mathf.Sin(o), -Mathf.Sin(d), Mathf.Cos(d) * Mathf.Cos(o)));
        }

        /// <summary>Turns the upper-arm bones so each arm points sideways (also called once by the editor assembler for stills).</summary>
        public void ApplyArms(float rollDeg, float yawDeg = 0f)
        {
            var parent = transform.parent != null ? transform.parent : transform;
            Quaternion frame = parent.rotation * Pose(rollDeg * armRollFollow, yawDeg);
            float e = armElevation * Mathf.Deg2Rad, f = armForward * Mathf.Deg2Rad;
            if (armBoneScale != 1f || handBoneScale != 1f)
            {
                foreach (var b in new[] { armL, armR }) if (b != null) b.localScale = Vector3.one * armBoneScale;
                foreach (var b in new[] { handL, handR }) if (b != null) b.localScale = Vector3.one * handBoneScale;
            }
            Aim(armL, handL, frame * new Vector3(-Mathf.Cos(e) * Mathf.Cos(f), Mathf.Sin(e), Mathf.Cos(e) * Mathf.Sin(f)));
            Aim(armR, handR, frame * new Vector3(Mathf.Cos(e) * Mathf.Cos(f), Mathf.Sin(e), Mathf.Cos(e) * Mathf.Sin(f)));
        }

        static void Aim(Transform arm, Transform hand, Vector3 dir)
        {
            if (arm == null || hand == null) return;
            Vector3 cur = hand.position - arm.position;
            if (cur.sqrMagnitude < 1e-10f) return;
            arm.rotation = Quaternion.FromToRotation(cur.normalized, dir.normalized) * arm.rotation;
        }
    }
}
