using UnityEngine;

namespace BubbleWash
{
    // Zetta Stage 1 route (12-09): straight along +Z up to zStart, then a smooth LEFT arc (radius, turnDeg), then straight.
    // Route frame at arc length s: centreline pos (tunnel axis height 0), tangent, right; up = +Y. Shared by ZettaS1Proof (editor) and ZettaRouteFollower (Play Mode).
    [System.Serializable]
    public struct ZettaRouteDef { public float zStart, radius, turnDeg; }

    public static class ZettaRoute
    {
        public static void Eval(ZettaRouteDef d, float s, out Vector3 pos, out Vector3 tan, out Vector3 right)
        {
            if (s <= d.zStart || d.radius <= 0f) { pos = new Vector3(0f, 0f, s); tan = Vector3.forward; right = Vector3.right; return; }
            float u = s - d.zStart, arc = d.radius * d.turnDeg * Mathf.Deg2Rad, phi = Mathf.Min(u, arc) / d.radius;
            float c = Mathf.Cos(phi), sn = Mathf.Sin(phi);
            pos = new Vector3(-d.radius + d.radius * c, 0f, d.zStart + d.radius * sn);
            tan = new Vector3(-sn, 0f, c); right = new Vector3(c, 0f, sn);
            if (u > arc) pos += tan * (u - arc);
        }
        public static Vector3 Map(ZettaRouteDef d, Vector3 local) { Eval(d, local.z, out var p, out _, out var r); return p + r * local.x + Vector3.up * local.y; }
        public static Quaternion Rot(ZettaRouteDef d, float s) { Eval(d, s, out _, out var t, out _); return Quaternion.LookRotation(t, Vector3.up); }
    }
}
