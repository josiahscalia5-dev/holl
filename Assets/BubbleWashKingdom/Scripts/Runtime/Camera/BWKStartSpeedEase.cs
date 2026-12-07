using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// pass604cam, OPTIONAL and separate from the camera fix: a short start-speed ease so the seam between his video (the camera moves
    /// ~1-2 m/s around frames 60-68) and live play does not jump to 9.6 m/s on the first live frame. While the runner waits, its travel is
    /// pre-scaled to <see cref="startSpeedMps"/>; from the first running frame the scale eases (smoothstep) to 1 over <see cref="easeSeconds"/>.
    /// Only the forward travel is scaled (RunnerController.externalSpeedScale); lanes, jumps, items, collisions and the rest of gameplay are
    /// unchanged, and after the ease the scale is exactly 1. TEST SCENE ONLY (BWKIntroInstaller adds it when this type exists); without this
    /// component RunnerController behaves exactly as before. Runs before RunnerController (-50).
    /// </summary>
    [DefaultExecutionOrder(-60)]
    public class BWKStartSpeedEase : MonoBehaviour
    {
        public RunnerController runner;
        [Tooltip("Forward speed on the first live frame (m/s). RunnerController.Begin starts at baseSpeed x 0.8 (9.6 m/s).")]
        public float startSpeedMps = 2f;
        [Tooltip("Seconds from the first live frame to the normal speed.")]
        public float easeSeconds = 1.5f;

        float t = -1f;

        void Reset() { if (runner == null) runner = FindFirstObjectByType<RunnerController>(); }

        float StartFactor => runner != null ? Mathf.Clamp01(startSpeedMps / Mathf.Max(0.1f, runner.baseSpeed * 0.8f)) : 1f;

        void Update()
        {
            if (runner == null) return;
            switch (runner.State)
            {
                case RunnerState.Waiting:
                    t = -1f;
                    runner.externalSpeedScale = StartFactor;   // the very first running step already uses it (Begin can happen mid-frame)
                    break;
                case RunnerState.Running:
                    if (t < 0f) t = 0f;
                    if (t >= easeSeconds) { runner.externalSpeedScale = 1f; break; }
                    float x = Mathf.Clamp01(t / Mathf.Max(0.01f, easeSeconds));
                    runner.externalSpeedScale = Mathf.Lerp(StartFactor, 1f, x * x * (3f - 2f * x));
                    t += Time.deltaTime;
                    break;
                default:
                    runner.externalSpeedScale = 1f;
                    break;
            }
        }

        void OnDisable() { if (runner != null) runner.externalSpeedScale = 1f; }
    }
}
