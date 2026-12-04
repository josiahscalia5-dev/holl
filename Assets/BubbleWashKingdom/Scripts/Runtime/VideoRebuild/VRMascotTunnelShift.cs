using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// unity:mascot-v2-shift 2026-12-03 (Video Rebuild S1 only; owner 21:10 "the new v2 mascot may shift slightly toward the centre of the
    /// lane, but ONLY inside the tunnel AFTER the approved opening shot, the smallest amount necessary"): slides the O3 v2 mascot VISUAL
    /// (its per-part shift holders = the bones of the O3 part SkinnedMeshRenderers) sideways toward the slide centre as a function of the
    /// track distance s. Exactly 0 for s &lt;= s0 (the approved opening shot), smoothstep ramp to the full shift at s1, held after.
    /// Direction = the runner's banked right axis, sign = toward the centre (-sign(Lateral), softened over latFull). The runner, its
    /// colliders, lane, camera and every other object are untouched; edit-mode captures (opening compare render) never run this.
    /// Added by the VR_S1 assembler only when the config key mascot_o3.tunnel_shift exists; the main game is untouched.
    /// </summary>
    [DefaultExecutionOrder(70)]
    public class VRMascotTunnelShift : MonoBehaviour
    {
        public RunnerController runner;
        public Transform[] holders = new Transform[0];
        [Tooltip("Full sideways shift in metres (toward the slide centre).")]
        public float shift = 0.075f;
        [Tooltip("Track distance up to which the shift is exactly 0 (end of the approved opening shot).")]
        public float s0 = 12f;
        [Tooltip("Track distance at which the full shift is reached.")]
        public float s1 = 25f;
        [Tooltip("|Lateral| (m) at which the full shift applies; smaller offsets scale it down (0 = always full, toward -right).")]
        public float latFull = 0.25f;

        // unity:o3v3-integrate 2026-12-03 (owner 22:45 "verify that its positioning looks natural without changing the approved opening
        // camera"): optional RECENTRE of the O3 visual onto the hidden v5 mascot position. recentreLocal = (O3 centre - v5 centre) in the
        // local space of recentreBone, measured at assembly; after the opening shot (exactly 0 for s <= rs0, smoothstep to rs1) the holders
        // move by -recentreLocal (rotated with the bone), weighted per runner axis (lateral / forward / up). recentreBone null = off (old builds).
        public Transform recentreBone;
        public Vector3 recentreLocal;
        public float rs0 = 12f, rs1 = 20f, rLat = 1f, rFwd = 0f, rUp = 0f;

        public float CurrentOffset { get; private set; }
        public Vector3 CurrentRecentre { get; private set; }

        public float RecentreFactor(float s)
        {
            if (s <= rs0) return 0f;
            float t = Mathf.Clamp01((s - rs0) / Mathf.Max(1e-3f, rs1 - rs0));
            return t * t * (3f - 2f * t);
        }

        public float Factor(float s)
        {
            if (s <= s0) return 0f;
            float t = Mathf.Clamp01((s - s0) / Mathf.Max(1e-3f, s1 - s0));
            return t * t * (3f - 2f * t);
        }

        void Apply()
        {
            if (runner == null || holders == null) return;
            float k = Factor(runner.Distance);
            float dir = latFull > 0f ? -Mathf.Clamp(runner.Lateral / latFull, -1f, 1f) : -1f;
            CurrentOffset = shift * k * dir;
            Vector3 w = runner.transform.right * CurrentOffset;
            CurrentRecentre = Vector3.zero;
            if (recentreBone != null)
            {
                float kr = RecentreFactor(runner.Distance);
                if (kr > 0f)
                {
                    Vector3 d = recentreBone.TransformVector(recentreLocal);
                    Transform rt = runner.transform;
                    CurrentRecentre = -kr * (rt.right * (Vector3.Dot(d, rt.right) * rLat) + rt.forward * (Vector3.Dot(d, rt.forward) * rFwd) + rt.up * (Vector3.Dot(d, rt.up) * rUp));
                    w += CurrentRecentre;
                }
            }
            foreach (var h in holders)
            {
                if (h == null) continue;
                h.localPosition = h.parent != null ? h.parent.InverseTransformVector(w) : w;
            }
        }

        void Update() { if (Application.isPlaying) Apply(); }
        void LateUpdate() { if (Application.isPlaying) Apply(); }
    }
}
