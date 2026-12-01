using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// Lifts a hanging scenery asset out of the play path once the run starts (VR_S1 opening screen: the giant wash roller hangs exactly
    /// where the owner's approved 0.00 s frame shows it, then its gold arm raises it so the 1.45 m mascot and the rear gameplay camera
    /// pass underneath instead of through the bristles). Lead 17a21286, 2026-11-30. Scenery only: no colliders, no gameplay state.
    /// </summary>
    public class VRLift : MonoBehaviour
    {
        public Vector3 lift = new Vector3(0f, 0.85f, 0f);
        public float duration = 0.35f;

        GameManager gm;
        Vector3 basePos;
        float t;

        void Start()
        {
            gm = FindFirstObjectByType<GameManager>();
            basePos = transform.position;
        }

        void Update()
        {
            if (gm == null || !gm.RunStarted || t >= 1f) return;
            t = Mathf.Min(1f, t + Time.deltaTime / Mathf.Max(0.01f, duration));
            float e = t * t * (3f - 2f * t);
            transform.position = basePos + lift * e;
        }
    }
}
