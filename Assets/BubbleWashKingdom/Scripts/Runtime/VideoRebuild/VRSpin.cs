using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// Rotates selected child meshes of a placed scenery asset around a fixed world-space axis (VR_S1 opening screen: the giant
    /// striped wash roller turns on its gold axle while its arm and hub stay still). Lead 17a21286, 2026-11-30. Scenery only:
    /// no colliders, no gameplay state.
    /// </summary>
    public class VRSpin : MonoBehaviour
    {
        public Vector3 pivot;
        public Vector3 axis = Vector3.right;
        public float degreesPerSecond = 90f;
        public string[] childPrefixes = new string[0];

        Transform[] targets;
        Vector3 pivotLocal, axisLocal;

        void Awake()
        {
            pivotLocal = transform.InverseTransformPoint(pivot);
            axisLocal = transform.InverseTransformDirection(axis);
            var list = new System.Collections.Generic.List<Transform>();
            foreach (var t in GetComponentsInChildren<Transform>(true))
            {
                if (t == transform) continue;
                foreach (var p in childPrefixes)
                {
                    if (!string.IsNullOrEmpty(p) && t.name.StartsWith(p)) { list.Add(t); break; }
                }
            }
            targets = list.ToArray();
        }

        void Update()
        {
            if (targets == null || targets.Length == 0) return;
            float a = degreesPerSecond * Time.deltaTime;
            Vector3 p = transform.TransformPoint(pivotLocal), ax = transform.TransformDirection(axisLocal);
            for (int i = 0; i < targets.Length; i++) targets[i].RotateAround(p, ax, a);
        }
    }
}
