using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// lead 17a21286 2026-12-01 (Video Rebuild S1 only): the contact splash (curled water sheet, crest fingers, beads, drops) that
    /// travels WITH the mascot. It lives under the runner root, so it follows lanes and curves; it pulses like moving water and
    /// collapses while the mascot is airborne (jump), then splashes back on landing. Edit-mode still captures keep the authored pose.
    /// </summary>
    public class VRSplashFollow : MonoBehaviour
    {
        public RunnerController runner;
        public float pulse = 0.08f;        // vertical breathing of the sheet (fraction)
        public float pulseSpeed = 9f;      // rad / s
        public float sway = 0.04f;         // sideways breathing (fraction)
        public float collapseSpeed = 8f;   // presence change per second (airborne <-> grounded)
        [Tooltip("character specialist 2026-12-06 (sprite hybrid test scene): while airborne the splash stays ON THE WATER (it no longer rises with the mascot).")]
        public bool pinToWater = false;
        Vector3 baseLocalPos;

        Vector3 baseScale;
        float presence = 1f;
        bool captured;

        void Capture()
        {
            if (captured) return;
            baseScale = transform.localScale;
            baseLocalPos = transform.localPosition;
            captured = true;
        }

        void OnEnable() => Capture();

        void Update()
        {
            Capture();
            bool grounded = runner == null || runner.Grounded;
            presence = Mathf.MoveTowards(presence, grounded ? 1f : 0f, Time.deltaTime * collapseSpeed);
            float t = Time.time * pulseSpeed;
            float sy = 1f + Mathf.Sin(t) * pulse + Mathf.Sin(t * 2.3f + 1.1f) * pulse * 0.4f;
            float sx = 1f + Mathf.Sin(t * 0.7f + 0.5f) * sway;
            float p = Mathf.Max(0.001f, presence);
            transform.localScale = new Vector3(baseScale.x * sx * p, baseScale.y * sy * p, baseScale.z * p);
            if (pinToWater && runner != null && Application.isPlaying)
            {
                transform.localPosition = baseLocalPos;
                transform.position -= runner.transform.up * runner.Height;
            }
        }
    }
}
