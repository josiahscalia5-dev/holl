using Unity.Cinemachine;
using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// pass604cam (owner 2026-12-07 ~16:55: "Make the actual mobile gameplay camera your highest priority ... My actual playable mobile screen
    /// must match my approved original, not just the separate evaluation camera"). NEW-BEGINNING TEST SCENE ONLY (added by
    /// BWKIntroInstaller to Scenes/Private/BWK_Opening_SpriteHybridTest.unity; the main game scene never has it, so RunnerCameraRig stays the
    /// game camera there).
    ///
    /// The live gameplay camera keeps HIS frame-68 phone framing for the whole run instead of gliding back to the far follow camera:
    ///  - rotation = his frame-68 camera rotation expressed relative to the track frame at the start distance, carried along the track
    ///    (plus a small bank with the slide's roll);
    ///  - lens = his vertical FOV (47.034 deg, cover-corrected for screens wider than 9:16 exactly like the intro video);
    ///  - position = solved every frame from the VISIBLE character (VRSpriteMascot anchor): his art's centre lands at <see cref="targetScreen"/>
    ///    (frame 68: 0.50 / 0.50) and his art (pom top -> sole bottom) is <see cref="targetHeightFrac"/> of the screen height (frame 68: 0.522).
    ///    Lateral / height follow the anchor through short SmoothDamps (lane changes swing him a little, then he re-centres; swim bob is
    ///    filtered; jumps are followed <see cref="jumpFollow"/>), the along-track distance follows exactly.
    ///  - No lag: the CinemachineBrain is switched to ManualUpdate while this component is enabled and updated at the END of this
    ///    LateUpdate (order 130: after RunnerCameraRig 100, CameraDirector 110, BWKStartCameraHandover 120, before VRSpriteMascot 200 /
    ///    VRSpriteRig 210, which face his art to this final camera). Off-cycle vcam writes (GameManager.Start -> PlayIntro crane snap, the
    ///    hand-over's Begin) can no longer reach the screen. The rig / hand-over still run; their pose is simply replaced.
    ///  - Finale: when the runner finishes, the RunnerCameraRig's celebration framing takes over again (blend <see cref="finaleRelease"/> s).
    /// Capture code (Play Mode tests render in a coroutine BEFORE LateUpdate) calls <see cref="SyncForCapture"/> right before rendering, so
    /// the saved frame shows exactly the camera a phone would show for the runner's current state.
    /// </summary>
    [DefaultExecutionOrder(130)]
    public class BWKPhoneFollowCamera : MonoBehaviour
    {
        public RunnerController runner;
        public RunnerCameraRig rig;
        [Tooltip("His visible character (the anchor the framing is solved for). Null = runner root + fallbackAnchorHeight.")]
        public VRSpriteMascot sprite;
        public float fallbackAnchorHeight = 0.84f;

        [Header("His frame-68 camera (installer: work/cam68v2_use.json)")]
        [Tooltip("Track distance at which the reference rotation was measured (json s_start).")]
        public float refTrackDistance = 13.692f;
        [Tooltip("World yaw / pitch of his frame-68 camera (Euler(pitch, yaw, 0), roll 0).")]
        public float refYawDeg = -5.61f;
        public float refPitchDeg = 9.79f;
        [Tooltip("Vertical FOV of his frame (full 720 px height; same for the 16:9 frame and the 9:16 phone window).")]
        public float vfovDeg = 47.034f;
        [Tooltip("World position of his frame-68 camera (json pos). Used once, at the first live frame, to align the runner (alignRunnerAtStart).")]
        public Vector3 refPosition = new Vector3(1.1573f, 1.1601f, 12.9503f);
        [Tooltip("At the first live frame, move the runner (track distance + lateral, once) so his VISIBLE art sits exactly where frame 68 has it " +
                 "in front of refPosition. The Play Mode anchor differs from the edit-mode rig calibration (w15_ns68v2: ~0.3 m further, ~0.2 m left), " +
                 "so without this the character-solved camera lands ~0.3 m off his camera and the near scenery (door ring, coins) shifts.")]
        public bool alignRunnerAtStart = true;
        [Tooltip("Larger corrections are refused (warning) - something else is wrong then.")]
        public float maxAlignMetres = 1.0f;

        [Header("His framing (measured on frame 68, phone window x 437..842)")]
        [Tooltip("Screen position of the CENTRE of his art (pom top .. sole bottom, arm .. arm): x 0..1 left->right, y 0..1 TOP->bottom. " +
                 "Frame 68 (rig cut 1:1 from it, quad x 420..860 / y 150..570 of 1280 x 720): art x 448.5..829 -> 0.4975 of the 437..842 window, y 168..556 -> 0.5028.")]
        public Vector2 targetScreen = new Vector2(0.4975f, 0.5028f);
        [Tooltip("His art from pom top to sole bottom as a fraction of the screen height (frame 68: rig art 388 px of 720 = 0.539; the quad = 420 / 720 = 0.583, " +
                 "exactly what the f68 rig calibration matched at his camera: 630 of 1080 px).")]
        public float targetHeightFrac = 0.539f;
        [Tooltip("Never closer to his art centre than this (m) - the camera can never enter the mascot.")]
        public float minDistance = 1.2f;

        [Header("Art extent inside the sprite quad (local x -0.5..0.5 -> u 0..1, y 0..1 from the bottom); derived from VRSpriteRig.parts at start")]
        public bool deriveArtFromRig = true;
        public float artLeftU = 28f / 440f, artRightU = 409f / 440f;
        public float artBottomV = 1f - 406f / 420f, artTopV = 1f - 18f / 420f;

        [Header("Follow")]
        [Range(0f, 1f)] public float lateralFollow = 1f;
        public float lateralSmooth = 0.15f;
        [Tooltip("Smoothing of his resting height / along-track offset (filters the swim bob so the camera does not bob with him).")]
        public float restSmooth = 0.3f;
        [Range(0f, 1f)] public float jumpFollow = 0.7f;
        public float jumpSmooth = 0.1f;
        [Range(0f, 1f)] public float bankFactor = 0.35f;
        public float maxDutch = 8f;
        public float dutchSmooth = 0.3f;

        [Header("Keep him fully in frame (owner 12-08: no camera swing, pom / soles never leave the screen)")]
        [Tooltip("Upper bound for the lateral smoothing (the scene's serialized lateralSmooth 0.15 lagged ~0.6 m behind a lane change).")]
        public float lateralSmoothMax = 0.06f;
        [Tooltip("While he changes lanes / jumps the camera eases back so his art is this fraction of the screen height (at rest: targetHeightFrac).")]
        public float movingHeightFrac = 0.38f;
        [Tooltip("Lateral speed (m/s) that counts as a full lane change for the ease-back.")]
        public float moveLatSpeedRef = 2.5f;
        [Tooltip("Jump height (m) that counts as a full jump for the ease-back.")]
        public float moveJumpRef = 0.3f;
        public float moveInSmooth = 0.06f, moveOutSmooth = 0.45f;
        [Tooltip("Screen margin kept free around his art (fraction of the half screen) when the follow lag is clamped.")]
        public float frameMargin = 0.03f;

        [Header("Boost (speed feel, his size held)")]
        public float boostFovKickDeg = 3f;
        public float boostSmooth = 0.35f;

        [Header("Finale")]
        public float finaleRelease = 1.2f;

        [Header("Debug (read only)")]
        [SerializeField] float lastDistanceToArt;
        [SerializeField] float lastVfov;

        public float LastDistanceToArt => lastDistanceToArt;
        public float LastVfov => lastVfov;
        public float Weight => weight;

        Camera outputCamera;
        CinemachineBrain brain;
        CinemachineBrain.UpdateMethods brainPrev;
        bool brainSwitched, haveState, relReady, aligned;
        Quaternion relRot = Quaternion.identity;
        float sLat, sUp, sFwd, sJump, latV, upV, fwdV, jumpV, dutch, dutchV, boostW, boostV, moveW, moveV, pLat;
        float weight = 1f, lastLateral, lastDist;
        RunnerState lastState;

        static float Smooth(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }

        void Reset()
        {
            if (runner == null) runner = FindFirstObjectByType<RunnerController>();
            if (rig == null) rig = FindFirstObjectByType<RunnerCameraRig>();
            if (sprite == null) sprite = FindFirstObjectByType<VRSpriteMascot>();
        }

        void OnEnable()
        {
            haveState = false;
            relReady = false;
            outputCamera = Camera.main;
            brain = outputCamera != null ? outputCamera.GetComponent<CinemachineBrain>() : null;
            if (brain != null && brain.UpdateMethod != CinemachineBrain.UpdateMethods.ManualUpdate)
            {
                brainPrev = brain.UpdateMethod;
                brain.UpdateMethod = CinemachineBrain.UpdateMethods.ManualUpdate;
                brainSwitched = true;
            }
        }

        void OnDisable()
        {
            if (brain != null && brainSwitched) brain.UpdateMethod = brainPrev;
            brainSwitched = false;
        }

        void Start()
        {
            if (deriveArtFromRig && sprite != null)
            {
                var r = sprite.GetComponent<VRSpriteRig>();
                if (r != null && r.parts != null && r.parts.Length > 0 && r.spriteSizePx.x > 1f && r.spriteSizePx.y > 1f)
                {
                    float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
                    foreach (var p in r.parts)
                    {
                        x0 = Mathf.Min(x0, p.boxPx.x); y0 = Mathf.Min(y0, p.boxPx.y);
                        x1 = Mathf.Max(x1, p.boxPx.z); y1 = Mathf.Max(y1, p.boxPx.w);
                    }
                    artLeftU = x0 / r.spriteSizePx.x; artRightU = x1 / r.spriteSizePx.x;
                    artTopV = 1f - y0 / r.spriteSizePx.y; artBottomV = 1f - y1 / r.spriteSizePx.y;   // px y down -> quad v up
                }
            }
            Debug.Log(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "[BWKPhoneFollowCamera] on: art u {0:F3}..{1:F3} v {2:F3}..{3:F3}; target centre ({4:F3},{5:F3}) height {6:F3}; vfov {7:F3}; ref yaw {8:F2} pitch {9:F2} at s {10:F3}; brain {11}",
                artLeftU, artRightU, artBottomV, artTopV, targetScreen.x, targetScreen.y, targetHeightFrac, vfovDeg, refYawDeg, refPitchDeg, refTrackDistance,
                brain == null ? "none" : brain.UpdateMethod.ToString()));
        }

        bool Ready => runner != null && runner.track != null;

        void EnsureRel()
        {
            if (relReady || !Ready) return;
            TrackFrame f0 = runner.track.Evaluate(refTrackDistance);
            relRot = Quaternion.Inverse(f0.FlatRotation) * Quaternion.Euler(refPitchDeg, refYawDeg, 0f);
            relReady = true;
        }

        float Aspect()
        {
            if (rig != null) return rig.CurrentAspect();
            var c = outputCamera != null ? outputCamera : Camera.main;
            return c != null ? c.aspect : (float)Screen.width / Mathf.Max(1, Screen.height);
        }

        Vector3 AnchorNow()
        {
            if (sprite != null) return sprite.ComputeAnchor();
            return runner.transform.position + runner.transform.up * fallbackAnchorHeight;
        }

        /// <summary>Art centre offset from the sprite anchor in the quad plane (m): x right, y up.</summary>
        Vector2 ArtCentreOffset()
        {
            if (sprite == null) return Vector2.zero;
            float h = sprite.worldHeight, w = h * sprite.aspect;
            return new Vector2(((artLeftU + artRightU) * 0.5f - 0.5f) * w, ((artTopV + artBottomV) * 0.5f - sprite.anchorV) * h);
        }

        float ArtHeight() => sprite != null ? sprite.worldHeight * Mathf.Max(0.05f, artTopV - artBottomV) : 0.818f;

        /// <summary>Computes the phone pose for the runner's current state. advance = step the smoothing by dt (LateUpdate);
        /// false = reuse the smoothed offsets (capture sync). Returns the vcam rotation WITHOUT dutch (Cinemachine adds Lens.Dutch).</summary>
        void Compute(float dt, bool advance, bool snap, out Vector3 pos, out Quaternion rot, out float fov, out float dutchOut)
        {
            EnsureRel();
            TrackFrame f = runner.track.Evaluate(runner.Distance);
            Vector3 a = AnchorNow() - f.position;
            float aLat = Vector3.Dot(a, f.flatRight), aUp = Vector3.Dot(a, f.flatUp), aFwd = Vector3.Dot(a, f.forward);
            float h = runner.Height;
            float targetLat = aLat * lateralFollow, targetUp = aUp - h, targetJump = h * jumpFollow;
            float boostTarget = runner.Boosting && runner.State == RunnerState.Running ? 1f : 0f;
            float dutchTarget = Mathf.Clamp(-f.roll * bankFactor, -maxDutch, maxDutch);
            float latSpeed = advance && dt > 0f && !snap ? Mathf.Abs(aLat - pLat) / dt : 0f;
            float moveTarget = Mathf.Max(Mathf.Clamp01(latSpeed / Mathf.Max(0.1f, moveLatSpeedRef)), Mathf.Clamp01(h / Mathf.Max(0.05f, moveJumpRef)));
            if (snap)
            {
                sLat = targetLat; sUp = targetUp; sFwd = aFwd; sJump = targetJump; latV = upV = fwdV = jumpV = 0f;
                dutch = dutchTarget; dutchV = 0f; boostW = boostTarget; boostV = 0f;
                moveW = moveTarget; moveV = 0f; pLat = aLat;
            }
            else if (advance && dt > 0f)
            {
                moveW = Mathf.SmoothDamp(moveW, moveTarget, ref moveV, moveTarget > moveW ? moveInSmooth : moveOutSmooth, Mathf.Infinity, dt);
                pLat = aLat;
                sLat = Mathf.SmoothDamp(sLat, targetLat, ref latV, Mathf.Min(lateralSmooth, lateralSmoothMax), Mathf.Infinity, dt);
                sUp = Mathf.SmoothDamp(sUp, targetUp, ref upV, restSmooth, Mathf.Infinity, dt);
                sFwd = Mathf.SmoothDamp(sFwd, aFwd, ref fwdV, restSmooth, Mathf.Infinity, dt);
                sJump = Mathf.SmoothDamp(sJump, targetJump, ref jumpV, jumpSmooth, Mathf.Infinity, dt);
                dutch = Mathf.SmoothDamp(dutch, dutchTarget, ref dutchV, dutchSmooth, Mathf.Infinity, dt);
                boostW = Mathf.SmoothDamp(boostW, boostTarget, ref boostV, boostSmooth, Mathf.Infinity, dt);
            }

            // lens: his vertical FOV, narrowed like the intro video for screens wider than his clip (cover crop), plus the boost kick
            float aspect = Aspect();
            float baseFov = BWKStartCameraHandover.CoverVfov(vfovDeg, aspect < 1f ? 9f / 16f : 16f / 9f, aspect);
            float kick = boostFovKickDeg * boostW;
            fov = baseFov + kick;
            dutchOut = dutch;

            rot = f.FlatRotation * relRot;
            // distance along the ray that gives his art targetHeightFrac of the screen with the CURRENT lens: during a boost the wider lens
            // stretches the tunnel while this push-in keeps his size (dolly-zoom, like RunnerCameraRig.boostSizeHold).
            // Owner 12-08: while he changes lanes / jumps the camera eases back to movingHeightFrac (at rest exactly his frame-68 size).
            float tanV = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
            float heightFrac = Mathf.Lerp(targetHeightFrac, Mathf.Min(targetHeightFrac, movingHeightFrac), Mathf.Clamp01(moveW));
            float dist = ArtHeight() / (Mathf.Max(0.05f, heightFrac) * 2f * tanV);
            dist = Mathf.Max(minDistance, dist);
            // never let the follow lag push his art out of the screen: clamp the lateral / vertical lag to the free margin
            if (sprite != null)
            {
                float artHalfW = 0.5f * Mathf.Abs(artRightU - artLeftU) * sprite.worldHeight * sprite.aspect, artHalfH = 0.5f * ArtHeight();
                float allowLat = Mathf.Max(0f, tanV * aspect * dist * (1f - frameMargin) - artHalfW);
                float allowUp = Mathf.Max(0f, tanV * dist * (1f - frameMargin) - artHalfH);
                sLat = Mathf.Clamp(sLat, aLat - allowLat, aLat + allowLat);
                float vo = aUp - (sUp + sJump);
                if (vo > allowUp) sJump += vo - allowUp; else if (vo < -allowUp) sJump += vo + allowUp;
            }
            Vector3 followed = f.position + f.flatRight * sLat + f.flatUp * (sUp + sJump) + f.forward * sFwd;
            Vector2 off = ArtCentreOffset();
            Vector3 artCentre = followed + rot * new Vector3(off.x, off.y, 0f);
            Vector3 dirCam = new Vector3((2f * targetScreen.x - 1f) * tanV * aspect, (1f - 2f * targetScreen.y) * tanV, 1f).normalized;
            pos = artCentre - rot * dirCam * dist;
            lastDistanceToArt = dist;
            lastVfov = fov;
        }

        bool NeedsSnap()
        {
            if (!haveState) return true;
            if (runner.State != RunnerState.Running) return true;                     // waiting / intro: always exact
            if (lastState != RunnerState.Running) return true;                        // first live frame after the hand-over
            if (Mathf.Abs(runner.Distance - lastDist) > 3f || Mathf.Abs(runner.Lateral - lastLateral) > 0.35f) return true;   // teleport
            return false;
        }

        /// <summary>
        /// Once per run, at the first live frame: moves the runner (track distance + lateral) so his art centre lands where frame 68 shows it,
        /// i.e. on the ray through targetScreen of his camera (refPosition, refYaw / refPitch, vfov) at the distance that gives targetHeightFrac.
        /// Two iterations (the rail-inward visual shift depends on the lateral). The vertical residual cannot be moved by the runner: the
        /// character-solved camera then sits that much higher / lower than his camera (logged).
        /// </summary>
        void MaybeAlign()
        {
            if (aligned || !alignRunnerAtStart || sprite == null || runner.State != RunnerState.Running || (haveState && lastState == RunnerState.Running)) return;
            aligned = true;
            float aspect = Aspect();
            float fov = BWKStartCameraHandover.CoverVfov(vfovDeg, aspect < 1f ? 9f / 16f : 16f / 9f, aspect);
            float tanV = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
            float dist = Mathf.Max(minDistance, ArtHeight() / (Mathf.Max(0.05f, targetHeightFrac) * 2f * tanV));
            Quaternion rRef = Quaternion.Euler(refPitchDeg, refYawDeg, 0f);
            Vector3 dirCam = new Vector3((2f * targetScreen.x - 1f) * tanV * aspect, (1f - 2f * targetScreen.y) * tanV, 1f).normalized;
            Vector3 want = refPosition + rRef * dirCam * dist;
            Vector2 off = ArtCentreOffset();
            Vector3 before = runner.transform.position;
            float s0 = runner.Distance, l0 = runner.Lateral, up = 0f, total = 0f;
            for (int it = 0; it < 2; it++)
            {
                TrackFrame f = runner.track.Evaluate(runner.Distance);
                Vector3 have = AnchorNow() + rRef * new Vector3(off.x, off.y, 0f);
                Vector3 d = want - have;
                float ds = Vector3.Dot(d, f.forward), dl = Vector3.Dot(d, f.flatRight);
                up = Vector3.Dot(d, f.flatUp);
                if (it == 0) total = new Vector2(ds, dl).magnitude;
                if (total > maxAlignMetres)
                {
                    Debug.LogWarning(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                        "[BWKPhoneFollowCamera] start alignment refused: {0:F3} m (> {1:F2}) - runner stays at s {2:F3} lateral {3:F3}", total, maxAlignMetres, s0, l0));
                    return;
                }
                runner.TeleportTo(runner.Distance + ds, runner.Lateral + dl, runner.Height);
            }
            Debug.Log(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "[BWKPhoneFollowCamera] start alignment: runner s {0:F3} -> {1:F3}, lateral {2:F3} -> {3:F3} (lane {4}), moved {5:F3} m; art centre vertical residual {6:F3} m (camera that much {7} than his)",
                s0, runner.Distance, l0, runner.Lateral, runner.Lane, Vector3.Distance(before, runner.transform.position), up, up > 0f ? "lower" : "higher"));
        }

        void LateUpdate()
        {
            try
            {
                if (!Ready || rig == null) return;
                if (runner.State == RunnerState.Waiting) aligned = false;   // a new run (loop restart) aligns again
                MaybeAlign();
                float dt = Time.deltaTime;
                bool finished = runner.State == RunnerState.Finished;
                weight = finished ? Mathf.MoveTowards(weight, 0f, dt / Mathf.Max(0.05f, finaleRelease)) : 1f;
                bool snap = NeedsSnap();
                Compute(dt, true, snap, out var pos, out var rot, out var fov, out var du);
                haveState = true; lastState = runner.State; lastDist = runner.Distance; lastLateral = runner.Lateral;
                if (weight <= 0f) return;   // the rig's finale framing (written at order 100) stays untouched
                Transform ct = rig.transform;
                var vcam = rig.vcam;
                if (weight >= 1f)
                {
                    ct.SetPositionAndRotation(pos, rot);
                    if (vcam != null) { vcam.Lens.FieldOfView = fov; vcam.Lens.Dutch = du; }
                }
                else
                {
                    float w = Smooth(weight);
                    ct.SetPositionAndRotation(Vector3.Lerp(ct.position, pos, w), Quaternion.Slerp(ct.rotation, rot, w));
                    if (vcam != null) { vcam.Lens.FieldOfView = Mathf.Lerp(vcam.Lens.FieldOfView, fov, w); vcam.Lens.Dutch = Mathf.Lerp(vcam.Lens.Dutch, du, w); }
                }
            }
            finally
            {
                // exactly once per frame, after every writer of the vcam: the Unity camera shows THIS frame's pose (no 1-2 frame lag)
                if (brain != null && brainSwitched && brain.isActiveAndEnabled) brain.ManualUpdate();
            }
        }

        /// <summary>
        /// Capture tools / Play Mode tests (they render before LateUpdate): puts the Unity camera (and the vcam) on the pose a phone would
        /// render for the runner's CURRENT state, without stepping any smoothing. Returns false if nothing was written.
        /// </summary>
        public bool SyncForCapture()
        {
            if (!isActiveAndEnabled || !Ready || rig == null || weight <= 0f) return false;
            MaybeAlign();
            bool snap = NeedsSnap();
            var keepLat = sLat; var keepUp = sUp; var keepFwd = sFwd; var keepJump = sJump; var keepDutch = dutch; var keepBoost = boostW;
            Compute(0f, false, snap, out var pos, out var rot, out var fov, out var du);
            if (snap) { sLat = keepLat; sUp = keepUp; sFwd = keepFwd; sJump = keepJump; dutch = keepDutch; boostW = keepBoost; }   // LateUpdate decides for itself
            if (weight < 1f) return false;
            rig.transform.SetPositionAndRotation(pos, rot);
            if (rig.vcam != null) { rig.vcam.Lens.FieldOfView = fov; rig.vcam.Lens.Dutch = du; }
            var cam = outputCamera != null ? outputCamera : Camera.main;
            if (cam == null) return false;
            cam.transform.SetPositionAndRotation(pos, Mathf.Abs(du) > 1e-4f ? rot * Quaternion.AngleAxis(du, Vector3.forward) : rot);
            cam.fieldOfView = fov;
            return true;
        }

        /// <summary>
        /// Measurement for tests: screen rectangle (viewport, x 0..1 left->right, y 0..1 TOP->bottom) of his art (pom top .. sole bottom,
        /// arm .. arm) on the sprite quad as currently placed, seen from <paramref name="cam"/>. False if the sprite is hidden / missing.
        /// </summary>
        public bool MeasureArt(Camera cam, out Rect r)
        {
            r = default;
            if (cam == null || sprite == null || sprite.spriteRenderer == null || !sprite.ShowingSprite) return false;
            var t = sprite.spriteRenderer.transform;
            float xmin = float.MaxValue, xmax = float.MinValue, ymin = float.MaxValue, ymax = float.MinValue;
            for (int i = 0; i < 4; i++)
            {
                float u = (i & 1) == 0 ? artLeftU : artRightU, v = (i & 2) == 0 ? artBottomV : artTopV;
                Vector3 vp = cam.WorldToViewportPoint(t.TransformPoint(new Vector3(u - 0.5f, v, 0f)));
                if (vp.z <= 0f) return false;
                xmin = Mathf.Min(xmin, vp.x); xmax = Mathf.Max(xmax, vp.x);
                ymin = Mathf.Min(ymin, 1f - vp.y); ymax = Mathf.Max(ymax, 1f - vp.y);
            }
            r = Rect.MinMaxRect(xmin, ymin, xmax, ymax);
            return true;
        }
    }
}
