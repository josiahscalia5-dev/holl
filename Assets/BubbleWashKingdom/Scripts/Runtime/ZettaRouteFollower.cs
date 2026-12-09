using UnityEngine;

namespace BubbleWash
{
    // Zetta Stage 1 Play Mode rig (12-09): camera + the Zetta mascot ride the curved route (ZettaRoute); one lane shift (left / right) and one hop.
    public class ZettaRouteFollower : MonoBehaviour
    {
        public ZettaRouteDef route;
        public Transform cam, mascot;
        public float s0 = 10.4f, speed = 2.4f, t;
        public Vector3 camLocalPos; public Quaternion camLocalRot = Quaternion.identity;
        public float mascotAhead = 3f, mascotX, mascotY; public Quaternion mascotLocalRot = Quaternion.identity;
        public float laneAmp = 0.28f, laneT0 = 2.5f, laneT1 = 5.5f, camLane = 0.45f, jumpT = 6.4f, jumpDur = 0.8f, jumpH = 0.38f;
        public float LaneOffset(float tt) { return (tt > laneT0 && tt < laneT1) ? laneAmp * Mathf.Sin(2f * Mathf.PI * (tt - laneT0) / (laneT1 - laneT0)) : 0f; }
        public float Hop(float tt) { float u = (tt - jumpT) / jumpDur; return (u > 0f && u < 1f) ? jumpH * 4f * u * (1f - u) : 0f; }
        public float RouteS(float tt) { return s0 + speed * tt; }
        void Update() { t += Time.deltaTime; Apply(t); }
        public void Apply(float tt)
        {
            float s = RouteS(tt), lane = LaneOffset(tt);
            if (cam != null)
            {
                ZettaRoute.Eval(route, s + camLocalPos.z, out var p, out var tn, out var r);
                cam.SetPositionAndRotation(p + r * (camLocalPos.x + camLane * lane) + Vector3.up * camLocalPos.y, Quaternion.LookRotation(tn, Vector3.up) * camLocalRot);
            }
            if (mascot != null)
            {
                ZettaRoute.Eval(route, s + mascotAhead, out var pm, out var tm, out var rm);
                mascot.SetPositionAndRotation(pm + rm * (mascotX + lane) + Vector3.up * (mascotY + Hop(tt)), Quaternion.LookRotation(tm, Vector3.up) * mascotLocalRot);
            }
        }
    }
}
