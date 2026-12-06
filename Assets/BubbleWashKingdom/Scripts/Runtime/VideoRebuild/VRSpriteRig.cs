using System.Collections.Generic;
using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// 2.5D hybrid TEST, step 2 (owner 2026-12-05 ~17:31: "he looks like a static image being transported ... avoid moving the entire flat
    /// image as one rigid object"; isolated test scene only). HIS approved art, cut into 8 layers (foot_L, foot_R, arm_L, arm_R, body, tail,
    /// hat, pom; Captures/sprite_hybrid_1205/rig/segment_rig.py - at rest they re-composite to his art exactly), is rebuilt every frame as
    /// ONE articulated mesh on the VRSpriteMascot quad: arms swim, feet kick, the body bobs / squashes / shifts its weight / leans into
    /// curves and lane changes, stretches on take-off, tucks its arms up in the air, squashes on landing; the hat lags the body and the pom
    /// swings on a spring (secondary motion), the tail wags. Every pose is driven by the real RunnerController state (speed, steer, curve,
    /// jump height, take-off / landing / lane-change events) - nothing is keyframed or faked.
    /// Depth: each part sits at its own depth and the body is a rounded (pillow) shape, but every vertex is moved ALONG ITS OWN VIEW RAY, so
    /// the camera sees exactly his art while the depth buffer gets a rounded body (curved water line, correct overlap with splash / foam).
    /// </summary>
    [DefaultExecutionOrder(210)]   // after VRSpriteMascot (200) has placed the quad for this frame
    [ExecuteAlways]
    [RequireComponent(typeof(VRSpriteMascot))]
    public class VRSpriteRig : MonoBehaviour
    {
        [System.Serializable]
        public class Part
        {
            public string name;
            public int parent = -1;
            public Vector4 boxPx;      // x0, y0, x1, y1 in sprite px (y down)
            public Vector2 pivotPx;
            public Vector4 atlasPx;    // x0, y0, x1, y1 in atlas px (y down)
            public float depthM;       // + = away from the camera
            public Vector2Int grid = new Vector2Int(2, 2);
        }

        public Part[] parts = new Part[0];
        [Tooltip("BWK/SpriteMascot material with the rig atlas (used while the rig is on) and the single-image material (restored when it is off).")]
        public Material rigMaterial, flatMaterial;
        public Vector2 spriteSizePx = new Vector2(1017, 1179);
        public Vector2 atlasSizePx = new Vector2(2048, 2048);
        public Vector4 bodyEllipsePx = new Vector4(446, 842, 408, 284);
        [Tooltip("How far the body's centre bulges toward the camera (m) - depth only, the image is unchanged.")]
        public float bodyPillowM = 0.22f;
        public bool animate = true;

        [Header("Swim (grounded)")]
        public float strokeHz = 1.35f;
        public float strokeHzPerMps = 0.03f;
        public float armSwingDeg = 24f;
        public float armLSwingDeg = 18f;
        public float kickHz = 3.1f;
        public float kickDeg = 13f;
        public float kickLiftPx = 6f;
        public float bobPx = 8f;
        public float weightShiftDeg = 3.2f;
        public float tailWagDeg = 7f;

        [Header("Lean (curves / lane changes)")]
        public float steerLeanDeg = 11f;
        public float curveLeanDeg = 6f;
        public float steerArmRaiseDeg = 22f;
        public float bodyShiftPx = 14f;

        [Header("Jump / landing")]
        public float airArmRaiseDeg = 38f;
        public float airFeetDangleDeg = 16f;
        public float takeoffStretch = 2.4f;
        public float landingSquash = 3.4f;

        [Header("Secondary motion")]
        public float hatStiffness = 95f, hatDamping = 9f, hatFollow = 1.15f;
        public float pomStiffness = 55f, pomDamping = 5.5f, pomGain = 0.9f;
        [Tooltip("Pom spring kicks (deg/s) on take-off / landing (were 3.5 / 4.5: about 1 deg, invisible).")]
        public float pomJumpKick = 3.5f, pomLandKick = 4.5f;

        [Header("Water line (character specialist 2026-12-06)")]
        [Tooltip("Height (m) of the soft water line above the runner's water surface; the setup measures it from the opening pose. Follows the water, so in jumps nothing is clipped.")]
        public float waterLiftM = 0f;
        public float waterClipFrac = 0.035f, waterFeatherM = 0.035f;
        [Tooltip("The thin water stream crossing the tail (row 11): wobble, and it collapses while airborne.")]
        public float streamWobbleDeg = 7f;

        public float SquashNow => squash;
        public float PomAngleNow => pomAng;

        VRSpriteMascot sm;
        MeshFilter mf;
        Mesh mesh;
        readonly List<Vector3> verts = new List<Vector3>();
        readonly List<Vector2> uvs = new List<Vector2>();
        readonly List<int> tris = new List<int>();
        int builtFor = -1;
        float strokePh, kickPh, clock;
        float squash, squashVel;
        float hatAng, hatVel, pomAng, pomVel;
        float lastBodyAng, lastBobV, lastBob;
        float airBlend, steerSm, curveSm;
        bool subscribed;
        MaterialPropertyBlock mpb;
        static readonly int WaterPointId = Shader.PropertyToID("_WaterPoint"), WaterNormalId = Shader.PropertyToID("_WaterNormal");

        void OnEnable()
        {
            sm = GetComponent<VRSpriteMascot>();
            if (sm != null && sm.spriteRenderer != null && rigMaterial != null) sm.spriteRenderer.sharedMaterial = rigMaterial;
            Subscribe(true);
        }

        void OnDisable()
        {
            Subscribe(false);
            if (sm != null && sm.spriteRenderer != null && origMesh != null)
            {
                var f = sm.spriteRenderer.GetComponent<MeshFilter>();
                if (f != null) f.sharedMesh = origMesh;
            }
            if (sm != null && sm.spriteRenderer != null && flatMaterial != null) sm.spriteRenderer.sharedMaterial = flatMaterial;
        }

        Mesh origMesh;

        void Subscribe(bool on)
        {
            if (sm == null || sm.runner == null || !Application.isPlaying) return;
            if (on && !subscribed) { sm.runner.Jumped += OnJump; sm.runner.Landed += OnLand; subscribed = true; }
            if (!on && subscribed) { sm.runner.Jumped -= OnJump; sm.runner.Landed -= OnLand; subscribed = false; }
        }

        void OnJump() { squashVel += takeoffStretch; pomVel += pomJumpKick; }
        void OnLand() { squashVel -= landingSquash; pomVel -= pomLandKick; hatVel -= 1.2f; }

        void LateUpdate()
        {
            if (sm == null) sm = GetComponent<VRSpriteMascot>();
            var cam = sm.viewCamera != null ? sm.viewCamera : Camera.main;
            if (cam == null) return;
            Step(Application.isPlaying ? Mathf.Min(Time.deltaTime, 0.05f) : 0f);
            Build(cam);
        }

        /// <summary>Re-poses and rebuilds the mesh for a given camera now (capture code calls this after VRSpriteMascot.Apply).</summary>
        public void BuildFor(Camera cam) { if (cam != null) Build(cam); }

        void Step(float dt)
        {
            if (!animate || dt <= 0f) return;
            var r = sm != null ? sm.runner : null;
            float speed = r != null ? r.Speed : 0f;
            bool running = r != null && r.State == RunnerState.Running;
            bool air = r != null && !r.Grounded;
            clock += dt;
            float hz = running ? strokeHz + strokeHzPerMps * speed : strokeHz * 0.6f;
            strokePh += dt * 2f * Mathf.PI * hz;
            kickPh += dt * 2f * Mathf.PI * (running ? kickHz : kickHz * 0.5f);
            airBlend = Mathf.MoveTowards(airBlend, air ? 1f : 0f, dt * (air ? 6f : 9f));
            steerSm = Mathf.Lerp(steerSm, r != null ? r.Steer : 0f, 1f - Mathf.Exp(-10f * dt));
            curveSm = Mathf.Lerp(curveSm, r != null ? r.CurveSteer : 0f, 1f - Mathf.Exp(-5f * dt));
            // squash / stretch spring (impulses on take-off / landing)
            squashVel += (-140f * squash - 11f * squashVel) * dt;
            squash = Mathf.Clamp(squash + squashVel * dt, -0.13f, 0.11f);
            // hat follows the body roll with lag; pom swings on a spring driven by the head's motion
            float bodyAng = BodyAngle();
            float bob = BobPx();
            float bodyAngVel = (bodyAng - lastBodyAng) / dt; lastBodyAng = bodyAng;
            float bobV = (bob - lastBob) / dt; lastBob = bob;
            float bobA = (bobV - lastBobV) / dt; lastBobV = bobV;
            hatVel += (hatStiffness * (bodyAng * hatFollow - hatAng) - hatDamping * hatVel) * dt;
            hatAng = Mathf.Clamp(hatAng + hatVel * dt, bodyAng - 4f, bodyAng + 4f);
            float drive = -0.012f * bodyAngVel * pomGain + 0.0009f * bobA * pomGain;
            pomVel += (-pomStiffness * pomAng - pomDamping * pomVel + drive * 60f) * dt;
            pomAng = Mathf.Clamp(pomAng + pomVel * dt, -22f, 22f);
        }

        float BodyAngle()   // degrees, + = counter-clockwise on screen (y up)
        {
            float a = weightShiftDeg * Mathf.Sin(strokePh) * (1f - airBlend);
            a += -steerSm * steerLeanDeg - curveSm * curveLeanDeg;
            return a;
        }

        float BobPx() => bobPx * Mathf.Sin(2f * strokePh + 0.6f) * (1f - airBlend);

        // ---- mesh
        void EnsureMesh()
        {
            if (sm == null || sm.spriteRenderer == null) return;
            if (mf == null) mf = sm.spriteRenderer.GetComponent<MeshFilter>();
            if (mesh == null)
            {
                if (mf != null && mf.sharedMesh != null && mf.sharedMesh.name != "VRSpriteRigMesh") origMesh = mf.sharedMesh;
                mesh = new Mesh { name = "VRSpriteRigMesh", hideFlags = HideFlags.DontSave };
                mesh.MarkDynamic();
            }
            if (mf != null && mf.sharedMesh != mesh) mf.sharedMesh = mesh;
            // the rig mesh's UVs address the ATLAS: never draw it with the single-image material (whatever order it was enabled in)
            if (rigMaterial != null && sm.spriteRenderer.sharedMaterial != rigMaterial) sm.spriteRenderer.sharedMaterial = rigMaterial;
        }

        // 2D affine (pixel space, y UP, origin = sprite bottom-left) per part
        struct Aff { public float a, b, c, d, tx, ty; public Vector2 Mul(Vector2 p) => new Vector2(a * p.x + b * p.y + tx, c * p.x + d * p.y + ty); }
        static Aff Compose(Aff m, Aff n) => new Aff { a = m.a * n.a + m.b * n.c, b = m.a * n.b + m.b * n.d, c = m.c * n.a + m.d * n.c, d = m.c * n.b + m.d * n.d, tx = m.a * n.tx + m.b * n.ty + m.tx, ty = m.c * n.tx + m.d * n.ty + m.ty };
        static Aff About(Vector2 pivot, float deg, float sx, float sy, Vector2 move)
        {
            float r = deg * Mathf.Deg2Rad, c = Mathf.Cos(r), s = Mathf.Sin(r);
            // T(pivot + move) * R * S * T(-pivot)
            var m = new Aff { a = c * sx, b = -s * sy, c = s * sx, d = c * sy };
            m.tx = pivot.x + move.x - (m.a * pivot.x + m.b * pivot.y);
            m.ty = pivot.y + move.y - (m.c * pivot.x + m.d * pivot.y);
            return m;
        }

        Vector2 Up(Vector2 px) => new Vector2(px.x, spriteSizePx.y - px.y);   // sprite px (y down) -> y up

        void Build(Camera cam)
        {
            if (parts == null || parts.Length == 0 || sm == null || !sm.ShowingSprite) return;
            EnsureMesh();
            if (mesh == null) return;
            var qt = sm.spriteRenderer.transform;
            float W = spriteSizePx.x, H = spriteSizePx.y;
            // ---- pose per part (pixel space, y up)
            var aff = new Aff[parts.Length];
            var done = new bool[parts.Length];
            float air = airBlend, bob = BobPx(), bodyAng = BodyAngle();
            float sy = 1f + squash, sx = 1f - 0.6f * squash;
            float shift = -steerSm * bodyShiftPx;
            // pose in DEPENDENCY order (parents before children); the mesh below is still built in draw order (back to front)
            for (int pass = 0; pass < parts.Length; pass++)
            for (int i = 0; i < parts.Length; i++)
            {
                var p = parts[i];
                if (done[i] || (p.parent >= 0 && !done[p.parent])) continue;
                done[i] = true;
                var piv = Up(p.pivotPx);
                float deg = 0f, psx = 1f, psy = 1f; Vector2 mv = Vector2.zero;
                switch (p.name)
                {
                    case "body":
                        deg = bodyAng; psx = sx; psy = sy; mv = new Vector2(shift, bob + air * 10f); break;
                    case "hat":   // the hat never deforms: it cancels the body's squash / stretch and only lags, bobs and tilts
                        deg = hatAng - bodyAng; psx = 1f / sx; psy = 1f / sy;
                        mv = new Vector2(0f, Mathf.Min(1.5f, -0.35f * bob * (1f - air) + air * 1.5f) - Mathf.Max(0f, -squash) * 40f); break;
                    case "pom":
                        deg = pomAng; psy = 1f + 0.35f * Mathf.Max(0f, -squash) * -1f + 0.25f * Mathf.Max(0f, squash); break;
                    // doggy paddle: the arms alternate (right up while left down); in a lane change the outside arm rises for balance;
                    // in the air both arms go up and flutter
                    case "arm_R":
                        deg = armSwingDeg * Mathf.Sin(strokePh) * (1f - air) - steerSm * steerArmRaiseDeg * 0.5f
                              + air * (airArmRaiseDeg + 12f * Mathf.Sin(clock * 2f * Mathf.PI * 4f)); break;
                    case "arm_L":
                        deg = armLSwingDeg * Mathf.Sin(strokePh) * (1f - air) - steerSm * steerArmRaiseDeg * 0.5f
                              - air * (airArmRaiseDeg * 0.8f + 10f * Mathf.Sin(clock * 2f * Mathf.PI * 4f + 1f)); break;
                    case "stream":   // HIS thin water stream at the tail: it flickers like running water and is gone in the air
                    {
                        float k = Mathf.Max(0.001f, 1f - air);
                        deg = streamWobbleDeg * Mathf.Sin(clock * 2f * Mathf.PI * 3.1f) + 3f * Mathf.Sin(clock * 2f * Mathf.PI * 7.3f);
                        psx = k * (1f + 0.06f * Mathf.Sin(clock * 2f * Mathf.PI * 5.2f)); psy = k * (1f + 0.10f * Mathf.Sin(clock * 2f * Mathf.PI * 4.1f + 1f));
                        break;
                    }
                    case "tail":   // a round puff: it wiggles (moves), it does not spin its fur texture
                        mv = new Vector2(tailWagDeg * 0.7f * Mathf.Sin(clock * 2f * Mathf.PI * 2.2f), 2.5f * Mathf.Sin(clock * 2f * Mathf.PI * 4.4f)); break;
                    case "foot_L":
                        deg = kickDeg * Mathf.Sin(kickPh) * (1f - air) - air * airFeetDangleDeg;
                        mv = new Vector2(shift * 0.6f, kickLiftPx * Mathf.Max(0f, Mathf.Sin(kickPh)) * (1f - air) - air * 10f + bob * 0.3f); break;
                    case "foot_R":
                        deg = kickDeg * Mathf.Sin(kickPh + Mathf.PI) * (1f - air) + air * airFeetDangleDeg;
                        mv = new Vector2(shift * 0.6f, kickLiftPx * Mathf.Max(0f, Mathf.Sin(kickPh + Mathf.PI)) * (1f - air) - air * 10f + bob * 0.3f); break;
                }
                var local = About(piv, animate ? deg : 0f, animate ? psx : 1f, animate ? psy : 1f, animate ? mv : Vector2.zero);
                aff[i] = p.parent >= 0 ? Compose(aff[p.parent], local) : local;
            }
            // ---- vertices: pixel (y up) -> quad local (x -0.5..0.5, y 0..1), then pushed along the view ray by the part depth (+ body pillow)
            verts.Clear(); uvs.Clear(); tris.Clear();
            Vector3 camPos = cam.transform.position;
            var ex = bodyEllipsePx;
            for (int i = 0; i < parts.Length; i++)
            {
                var p = parts[i];
                int gx = Mathf.Max(1, p.grid.x), gy = Mathf.Max(1, p.grid.y);
                int baseV = verts.Count;
                for (int y = 0; y <= gy; y++)
                    for (int x = 0; x <= gx; x++)
                    {
                        float u = (float)x / gx, v = (float)y / gy;
                        // sprite px (y down) of this grid point
                        float spx = Mathf.Lerp(p.boxPx.x, p.boxPx.z, u), spy = Mathf.Lerp(p.boxPx.w, p.boxPx.y, v);
                        Vector2 q = aff[i].Mul(Up(new Vector2(spx, spy)));
                        var lp = new Vector3(q.x / W - 0.5f, q.y / H, 0f);
                        // every part rides on the body's rounded surface (taken at its rest position) plus its own layer offset, so the
                        // parts in front (tail, hat, pom) always stay in front of the bulging body and the ones behind (arms, feet) behind it
                        float nx = (spx - ex.x) / ex.z, ny = (spy - ex.y) / ex.w;
                        float dz = p.depthM - bodyPillowM * Mathf.Sqrt(Mathf.Max(0f, 1f - nx * nx - ny * ny));
                        Vector3 wp = qt.TransformPoint(lp);
                        if (Mathf.Abs(dz) > 1e-5f)
                        {
                            Vector3 ray = wp - camPos; float dist = ray.magnitude;
                            if (dist > 0.05f) wp = camPos + ray * ((dist + dz) / dist);
                        }
                        verts.Add(qt.InverseTransformPoint(wp));
                        float au = Mathf.Lerp(p.atlasPx.x, p.atlasPx.z, u) / atlasSizePx.x;
                        float av = 1f - Mathf.Lerp(p.atlasPx.w, p.atlasPx.y, v) / atlasSizePx.y;
                        uvs.Add(new Vector2(au, av));
                    }
                for (int y = 0; y < gy; y++)
                    for (int x = 0; x < gx; x++)
                    {
                        int i0 = baseV + y * (gx + 1) + x, i1 = i0 + 1, i2 = i0 + gx + 1, i3 = i2 + 1;
                        tris.Add(i0); tris.Add(i2); tris.Add(i1); tris.Add(i1); tris.Add(i2); tris.Add(i3);
                    }
            }
            mesh.Clear();
            mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetTriangles(tris, 0, false);
            mesh.RecalculateNormals();
            mesh.bounds = new Bounds(new Vector3(0f, 0.5f, 0f), new Vector3(2.5f, 2.5f, 4f));
            // soft water line: a world plane on the runner's water surface (+ waterLiftM)
            if (sm.runner != null)
            {
                Vector3 up = sm.runner.transform.up;
                Vector3 ground = sm.runner.transform.position - up * sm.runner.Height;
                if (mpb == null) mpb = new MaterialPropertyBlock();
                sm.spriteRenderer.GetPropertyBlock(mpb);
                mpb.SetVector(WaterPointId, ground + up * waterLiftM);
                mpb.SetVector(WaterNormalId, up);
                sm.spriteRenderer.SetPropertyBlock(mpb);
            }
            builtFor = Time.frameCount;
        }
    }
}
