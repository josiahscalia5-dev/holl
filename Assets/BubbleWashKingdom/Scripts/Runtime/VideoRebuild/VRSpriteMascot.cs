using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// 2.5D hybrid TEST (owner brief 2026-12-05 ~15:48 "OPENING MASCOT: 2.5D HYBRID TEST"; scene-only, added by
    /// Captures/sprite_hybrid_1205/unity/sh_setup.cs to the isolated test scene Scenes/Private/BWK_Opening_SpriteHybridTest.unity;
    /// the working game and its protected scene are untouched).
    /// HIS approved standalone mascot art is drawn as a camera-facing WORLD-SPACE quad (BWK/SpriteMascot, unlit = his baked shading)
    /// that rides on the existing 3D movement root: the RunnerController, its colliders, lane changes, jumps and the 3D mascot's
    /// animation keep running unchanged; only the visible 3D mascot meshes stop drawing (Renderer.forceRenderingOff).
    /// The switch: useSprite = false shows the existing 3D mascot again (and hides the quad).
    /// Placement follows the 3D model: the quad's anchor is a point fixed in the model's space (so the runner's travel, lane drift,
    /// jump height, VRMascotTunnelShift and the model's sway all move it), its in-plane tilt follows the model's apparent roll on
    /// screen, and it always faces the camera (never seen edge-on). A single image cannot turn: when the camera would see the body
    /// from more than maxViewYaw off the calibrated view, or during the finishing turn, the 3D model is shown instead (autoFallback).
    /// No screen overlay, no colliders, no gameplay state.
    /// </summary>
    [DefaultExecutionOrder(200)]   // after RunnerController, MascotAnimatorDriver (50), VRMascotPose (60) and the camera rigs (100 / 110)
    [ExecuteAlways]
    public class VRSpriteMascot : MonoBehaviour
    {
        public RunnerController runner;
        [Tooltip("The 3D mascot model whose ROTATION the sprite follows (lean, sway, opening roll / yaw): runner Visual child SK_Mascot.")]
        public Transform model;
        [Tooltip("Where the sprite's anchor rides (the hidden 3D body's own holder, e.g. VR_O3_O3_Body_shift, which carries the Play Mode " +
                 "recentre + tunnel shift); null = model. anchorInModel is in this transform's space.")]
        public Transform anchorRef;
        [Tooltip("The visible 3D mascot renderers (hidden while the sprite shows).")]
        public Renderer[] mascotRenderers = new Renderer[0];
        public MeshRenderer spriteRenderer;
        public MeshRenderer shadowRenderer;
        [Tooltip("THE SWITCH: true = his approved art as a sprite, false = the existing 3D mascot.")]
        public bool useSprite = true;
        [Tooltip("While the sprite shows, the hidden 3D body keeps casting its REAL shadow (ShadowsOnly) where it cast one before.")]
        public bool keep3DShadow = true;
        [Tooltip("The 3D renderers' own shadow modes, recorded by the setup (restored whenever the 3D mascot shows).")]
        public UnityEngine.Rendering.ShadowCastingMode[] originalShadowModes = new UnityEngine.Rendering.ShadowCastingMode[0];
        [Tooltip("null = Camera.main")]
        public Camera viewCamera;

        [Header("Calibration (locked compare camera, opening pose)")]
        public Vector3 anchorInModel;
        [Tooltip("Anchor height as a fraction of the sprite height, measured from the quad's bottom edge.")]
        public float anchorV = 0.5f;
        public float worldHeight = 1f;
        [Tooltip("Quad width / height (the texture's aspect).")]
        public float aspect = 1f;
        [Tooltip("In-plane tilt at the calibrated view, degrees counter-clockwise on screen.")]
        public float rollOffset;
        [Tooltip("The model's apparent roll on screen at calibration (degrees, counter-clockwise).")]
        public float refApparentRoll;
        [Tooltip("How much of the model's roll change (sway, lean) the sprite copies.")]
        public float rollFollow = 1f;
        [Tooltip("Horizontal angle between the model's forward and the camera's view of it at calibration (degrees).")]
        public float refViewYaw;
        [Tooltip("The camera the calibration was made with (its baseline is refViewYaw); every other camera's baseline is its own first " +
                 "view of him, so the fallback measures how far a camera ORBITS around him (what exposes a flat card), not the fixed " +
                 "difference between the art's three-quarter angle and a camera that sits straight behind him.")]
        public Camera calibrationCamera;

        [Header("Seat in the water")]
        [Tooltip("Lowers him into the water along the slide's up direction (m), so the water hides his lower body like a swimmer.")]
        public float sinkM = 0f;
        [Tooltip("In the outer lanes his VISUAL moves this far toward the slide centre (m) so he never seems to ride on the pink rail; gameplay unchanged.")]
        public float railInwardM = 0f;
        [Tooltip("|Lateral| (m) where the inward shift starts; full at a lane centre (0.9 m).")]
        public float railInwardFrom = 0.45f;

        [Header("Breathing (restrained)")]
        public float breatheAmp = 0.012f;
        public float breatheHz = 0.33f;

        [Header("Single-image limit")]
        public bool autoFallback = true;
        [Tooltip("Max |view yaw - refViewYaw| before the 3D model takes over (degrees).")]
        public float maxViewYawDelta = 40f;

        [Header("Contact shadow")]
        public float shadowWidth = 0.8f;
        public float shadowDepth = 0.55f;
        public float shadowLift = 0.012f;
        public float shadowAlpha = 0.35f;
        [Tooltip("How much the contact shadow fades at 1.2 m jump height (0.7 = the original; lower keeps it visible in jumps).")]
        public float airShadowFade = 0.7f;

        public float ViewYaw { get; private set; }
        public float ViewYawDelta { get; private set; }
        public float AppliedRoll { get; private set; }
        public bool ShowingSprite { get; private set; }
        public Vector3 AnchorWorld { get; private set; }
        public Vector3 BottomWorld { get; private set; }

        float clock;
        readonly System.Collections.Generic.Dictionary<int, float> baseYaw = new System.Collections.Generic.Dictionary<int, float>();
        /// <summary>The first view this camera had of him (the fallback's reference), NaN if it never looked.</summary>
        public float BaselineYaw(Camera cam) => cam != null && baseYaw.TryGetValue(cam.GetInstanceID(), out var b) ? b : float.NaN;
        bool shownState = true, firstApply = true;
        MaterialPropertyBlock shadowBlock;
        static readonly int FadeId = Shader.PropertyToID("_Fade");

        void OnDisable() { SetShown(false, true); }

        void LateUpdate()
        {
            var cam = viewCamera != null ? viewCamera : Camera.main;
            if (cam == null) return;
            Apply(cam, Application.isPlaying ? Time.deltaTime : 0f);
        }

        /// <summary>Apparent roll of a world 'up' direction on screen (degrees, counter-clockwise), seen along the ray f.</summary>
        public static float ApparentRoll(Camera cam, Vector3 upWorld, Vector3 viewRay)
        {
            Vector3 camUp = Vector3.ProjectOnPlane(cam.transform.up, viewRay).normalized;
            Vector3 camRight = Vector3.Cross(viewRay, camUp).normalized;   // left-handed: right = forward x up... (see below)
            // Unity is left-handed: Cross(forward, up) points LEFT, so flip it
            camRight = -camRight;
            Vector3 u = Vector3.ProjectOnPlane(upWorld, viewRay);
            return Mathf.Atan2(-Vector3.Dot(u, camRight), Vector3.Dot(u, camUp)) * Mathf.Rad2Deg;
        }

        /// <summary>Horizontal (runner-up) angle between the model's forward and the direction from the camera to the anchor.</summary>
        public static float HorizontalViewYaw(Vector3 modelForward, Vector3 viewRay, Vector3 up)
        {
            Vector3 a = Vector3.ProjectOnPlane(modelForward, up), b = Vector3.ProjectOnPlane(viewRay, up);
            if (a.sqrMagnitude < 1e-8f || b.sqrMagnitude < 1e-8f) return 0f;
            return Vector3.SignedAngle(b.normalized, a.normalized, up);
        }

        /// <summary>
        /// The sprite's anchor (= the centre of his art at anchorV) for the CURRENT model / runner pose, independent of any camera.
        /// pass604cam 2026-12-07: extracted unchanged from Apply so BWKPhoneFollowCamera can frame the visible character before this
        /// component (order 200) places the quad.
        /// </summary>
        public Vector3 ComputeAnchor()
        {
            Vector3 up = runner != null ? runner.transform.up : Vector3.up;
            var aRef = anchorRef != null ? anchorRef : model;
            Vector3 anchor = aRef != null ? aRef.TransformPoint(anchorInModel) : transform.position;
            anchor -= up * sinkM;
            if (runner != null && railInwardM != 0f)
            {
                float lat = runner.Lateral, k = Mathf.Clamp01((Mathf.Abs(lat) - railInwardFrom) / Mathf.Max(0.05f, 0.9f - railInwardFrom));
                anchor -= runner.transform.right * (Mathf.Sign(lat) * railInwardM * k);
            }
            return anchor;
        }

        public void Apply(Camera cam, float dt)
        {
            clock += dt;
            Vector3 up = runner != null ? runner.transform.up : Vector3.up;
            Vector3 anchor = ComputeAnchor();
            Vector3 ray = anchor - cam.transform.position;
            if (ray.sqrMagnitude < 1e-6f) return;
            ray.Normalize();
            Vector3 mFwd = model != null ? model.forward : (runner != null ? runner.transform.forward : Vector3.forward);
            ViewYaw = HorizontalViewYaw(mFwd, ray, up);
            int cid = cam.GetInstanceID();
            if (!baseYaw.TryGetValue(cid, out float baseline))
            {
                baseline = (calibrationCamera != null && cam == calibrationCamera) ? refViewYaw : ViewYaw;
                baseYaw[cid] = baseline;
            }
            ViewYawDelta = Mathf.DeltaAngle(baseline, ViewYaw);
            bool turning = runner != null && runner.FinishTurning;
            bool show = useSprite && !(autoFallback && (Mathf.Abs(ViewYawDelta) > maxViewYawDelta || turning));
            SetShown(show, firstApply);
            firstApply = false;
            if (!show) return;

            float appRoll = ApparentRoll(cam, model != null ? model.up : up, ray);
            float roll = rollOffset + rollFollow * Mathf.DeltaAngle(refApparentRoll, appRoll);
            AppliedRoll = roll;
            Vector3 camUp = Vector3.ProjectOnPlane(cam.transform.up, ray).normalized;
            Vector3 sUp = Quaternion.AngleAxis(roll, ray) * camUp;      // + = counter-clockwise on screen (left-handed, ray into the screen)
            float b = breatheAmp * Mathf.Sin(2f * Mathf.PI * breatheHz * clock);
            Vector3 bottom = anchor - sUp * (anchorV * worldHeight);
            AnchorWorld = anchor; BottomWorld = bottom;
            if (spriteRenderer != null)
            {
                var t = spriteRenderer.transform;
                t.SetPositionAndRotation(bottom, Quaternion.LookRotation(ray, sUp));   // quad faces the camera (its -Z side is the front)
                t.localScale = Vector3.one;
                var ls = new Vector3(worldHeight * aspect * (1f - 0.5f * b), worldHeight * (1f + b), 1f);
                // lossy-scale independent: undo the parent's scale
                var ps = t.parent != null ? t.parent.lossyScale : Vector3.one;
                t.localScale = new Vector3(ls.x / Mathf.Max(1e-5f, Mathf.Abs(ps.x)), ls.y / Mathf.Max(1e-5f, Mathf.Abs(ps.y)), 1f / Mathf.Max(1e-5f, Mathf.Abs(ps.z)));
            }
            if (shadowRenderer != null && runner != null)
            {
                Vector3 ground = runner.transform.position - up * runner.Height;
                Vector3 onWater = anchor - up * Vector3.Dot(anchor - ground, up) + up * shadowLift;
                var st = shadowRenderer.transform;
                st.SetPositionAndRotation(onWater, Quaternion.LookRotation(Vector3.ProjectOnPlane(runner.transform.forward, up).normalized, up));
                float k = 1f - 0.55f * Mathf.Clamp01(runner.Height / 1.2f);
                var ps = st.parent != null ? st.parent.lossyScale : Vector3.one;
                st.localScale = new Vector3(shadowWidth * k / Mathf.Max(1e-5f, Mathf.Abs(ps.x)), 1f, shadowDepth * k / Mathf.Max(1e-5f, Mathf.Abs(ps.z)));
                if (shadowBlock == null) shadowBlock = new MaterialPropertyBlock();
                shadowRenderer.GetPropertyBlock(shadowBlock);
                shadowBlock.SetFloat(FadeId, shadowAlpha * (1f - airShadowFade * Mathf.Clamp01(runner.Height / 1.2f)));
                shadowRenderer.SetPropertyBlock(shadowBlock);
            }
        }

        void SetShown(bool sprite, bool force)
        {
            if (!force && sprite == shownState) { ShowingSprite = sprite; return; }
            shownState = sprite; ShowingSprite = sprite;
            if (spriteRenderer != null) spriteRenderer.enabled = sprite;
            if (shadowRenderer != null) shadowRenderer.enabled = sprite;
            for (int i = 0; i < mascotRenderers.Length; i++)
            {
                var r = mascotRenderers[i]; if (r == null) continue;
                var orig = i < originalShadowModes.Length ? originalShadowModes[i] : UnityEngine.Rendering.ShadowCastingMode.Off;
                if (!sprite) { r.forceRenderingOff = false; if (i < originalShadowModes.Length) r.shadowCastingMode = orig; }
                else if (keep3DShadow && orig != UnityEngine.Rendering.ShadowCastingMode.Off) { r.forceRenderingOff = false; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly; }
                else r.forceRenderingOff = true;
            }
        }

        /// <summary>Puts every 3D mascot renderer back exactly as it was (the setup calls this before saving the scene).</summary>
        public void Restore3D() { SetShown(false, true); }
    }
}
