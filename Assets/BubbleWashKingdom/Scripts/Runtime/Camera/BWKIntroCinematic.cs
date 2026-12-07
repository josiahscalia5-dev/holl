using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using UnityEngine.Video;

namespace BubbleWash
{
    /// <summary>
    /// NEW START (owner GO 2026-12-07 14:28, step S4 of Captures/umodeler_1207/newstart_2p83/NEW_START_2p83s_EVALUATION.md):
    /// his own approved Google Flow video, frames 0..68 (0 -> 2.833 s), plays full screen as the intro; gameplay is held (runner waiting,
    /// swipe input off, GameManager's opening crane not started) until the LAST frame (= his frame 68) is on screen; then the run starts,
    /// <see cref="BWKStartCameraHandover"/> puts the live camera exactly on the frame-68 camera, and the held last video frame
    /// cross-dissolves (~0.35 s) into the live 3D view while the runner already moves.
    /// - Clip choice by the gameplay camera's aspect (RunnerCameraRig.CurrentAspect: respects ForcedAspect / aspectOverride of the tests):
    ///   portrait -> the 9:16 reframed clip (ends exactly on his frame-68 centre window x 437..842), landscape -> the 16:9 clip.
    /// - Shown 'envelope' (cover, centred) on a full-screen overlay canvas; the hand-over FOV is corrected for the crop
    ///   (<see cref="BWKStartCameraHandover.CoverVfov"/>).
    /// - No black / game flash: a poster of the clip's frame 0 covers the screen from Awake until the video's first frame is decoded
    ///   (the video is shown only after Prepare completes and frame 0 arrived).
    /// - Only active when this component is in the scene (the isolated test scene); without it nothing changes.
    /// Video files contain his private art: Assets/BubbleWashKingdom/Art/Projected/Intro/ (gitignored).
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class BWKIntroCinematic : MonoBehaviour
    {
        [Header("Scene references (installer fills them)")]
        public GameManager gameManager;
        public RunnerController runner;
        public RunnerCameraRig rig;
        public BWKStartCameraHandover handover;

        [Header("His video 0 -> 2.833 s (frames 0..68)")]
        public VideoClip clipPortrait;     // intro_9x16.mp4 (720x1280)
        public VideoClip clipLandscape;    // intro_16x9.mp4 (1280x720)
        public Texture2D posterPortrait;   // frame 0 of the 9:16 clip
        public Texture2D posterLandscape;  // frame 0 of the 16:9 clip
        [Tooltip("Index of the hand-over frame inside the clip (his frame 68 = the clip's last frame).")]
        public int handoverFrame = 68;

        [Header("Behaviour")]
        public bool autoPlay = true;
        [Tooltip("Off by default (owner: his whole intro is shown).")]
        public bool skipOnTap = false;
        public bool playAudio = true;
        public float dissolveSeconds = 0.35f;
        [Tooltip("No first video frame after this long (decoder problem) -> intro skipped, the game starts normally.")]
        public float prepareTimeout = 6f;
        public int overlaySortingOrder = 1000;

        /// <summary>Tests set this BEFORE loading the scene, then call <see cref="Play"/> when their recording starts.</summary>
        public static bool DeferAutoPlay;

        public enum Phase { Idle, Preparing, Playing, Dissolving, Done }
        public Phase State { get; private set; } = Phase.Idle;
        public bool IsPortrait { get; private set; }
        public Canvas OverlayCanvas => canvas;
        /// <summary>Current overlay picture (poster, video or held frame) and its alpha; null when the overlay is hidden.</summary>
        public Texture OverlayTexture => canvas != null && canvas.enabled ? image.texture : null;
        public float OverlayAlpha => image != null ? image.color.a : 0f;

        VideoPlayer player;
        Canvas canvas;
        RawImage image;
        AspectRatioFitter fitter;
        RenderTexture held;
        SwipeInput input;
        bool inputWasEnabled, handedOver, sawFirstFrame;
        float gmIntro, gmBlend, playStart;
        VideoClip clip;

        void Awake()
        {
            if (gameManager == null) gameManager = FindFirstObjectByType<GameManager>();
            if (runner == null && gameManager != null) runner = gameManager.runner;
            if (rig == null) rig = FindFirstObjectByType<RunnerCameraRig>();
            if (handover == null) handover = GetComponent<BWKStartCameraHandover>();
            float aspect = rig != null ? rig.CurrentAspect() : (float)Screen.width / Mathf.Max(1, Screen.height);
            IsPortrait = aspect < 1f;
            clip = IsPortrait ? clipPortrait : clipLandscape;
            if (clip == null || gameManager == null || runner == null)
            {
                Debug.LogWarning("[BWKIntroCinematic] clip / GameManager / runner missing - intro disabled, normal start");
                State = Phase.Done; enabled = false; return;
            }
            // Hold gameplay: GameManager.Start (opening crane + runner.Begin) must not run before the hand-over. Awake of every scene
            // object runs before any Start, and Start is only called for enabled behaviours, so disabling it here holds it.
            gameManager.enabled = false;
            input = runner.input;
            if (input != null) { inputWasEnabled = input.enabled; input.enabled = false; }
            BuildOverlay();
            image.texture = IsPortrait ? posterPortrait : posterLandscape;
            SetAspect(IsPortrait ? 9f / 16f : 16f / 9f);
            canvas.enabled = image.texture != null;
        }

        void Start()
        {
            if (State == Phase.Done) return;
            if (autoPlay && !DeferAutoPlay) Play();
        }

        void BuildOverlay()
        {
            var go = new GameObject("IntroOverlay", typeof(RectTransform), typeof(Canvas));
            go.transform.SetParent(transform, false);
            canvas = go.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = overlaySortingOrder;
            var ig = new GameObject("Video", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
            ig.transform.SetParent(go.transform, false);
            var rt = (RectTransform)ig.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = Vector2.zero;
            image = ig.GetComponent<RawImage>();
            image.raycastTarget = false;
            image.color = Color.white;
            fitter = ig.GetComponent<AspectRatioFitter>();
            fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;   // cover the screen, centred crop
        }

        void SetAspect(float a) { if (fitter != null) fitter.aspectRatio = a; }

        /// <summary>Starts the intro (prepares the decoder first; the poster stays up meanwhile).</summary>
        public void Play()
        {
            if (State != Phase.Idle) return;
            State = Phase.Preparing;
            playStart = Time.time;
            player = gameObject.AddComponent<VideoPlayer>();
            player.playOnAwake = false;
            player.source = VideoSource.VideoClip;
            player.clip = clip;
            player.renderMode = VideoRenderMode.APIOnly;          // frames read from player.texture
            player.isLooping = false;
            player.waitForFirstFrame = true;
            player.skipOnDrop = !GameManager.CaptureMode;         // capture runs step game time: never skip his frames there
            player.timeUpdateMode = VideoTimeUpdateMode.GameTime; // follows Time.time (Time.captureFramerate in recordings)
            bool audio = playAudio && !GameManager.CaptureMode && clip.audioTrackCount > 0;
            player.audioOutputMode = audio ? VideoAudioOutputMode.Direct : VideoAudioOutputMode.None;
            player.prepareCompleted += OnPrepared;
            player.errorReceived += OnError;
            player.frameReady += OnFrame;
            player.loopPointReached += OnEnd;
            player.Prepare();
        }

        void OnPrepared(VideoPlayer vp)
        {
            if (State != Phase.Preparing) return;
            vp.sendFrameReadyEvents = true;
            State = Phase.Playing;
            vp.Play();
        }

        void OnFrame(VideoPlayer vp, long frame)
        {
            if (handedOver) return;
            if (!sawFirstFrame)
            {
                sawFirstFrame = true;
                image.texture = vp.texture;          // only now (prepared + a decoded frame): no black flash
                if (vp.width > 0 && vp.height > 0) SetAspect((float)vp.width / vp.height);
                canvas.enabled = true;
            }
            else if (image.texture != vp.texture) image.texture = vp.texture;
            if (frame >= handoverFrame || (vp.frameCount > 0 && frame >= (long)vp.frameCount - 1)) HandOver(vp);
        }

        void OnEnd(VideoPlayer vp) { if (!handedOver && sawFirstFrame) HandOver(vp); }   // a skipped last frame still ends the intro

        void OnError(VideoPlayer vp, string message)
        {
            Debug.LogWarning("[BWKIntroCinematic] video error: " + message + " - intro skipped, normal start");
            Abort();
        }

        void Update()
        {
            if (State == Phase.Preparing || (State == Phase.Playing && !sawFirstFrame))
            {
                if (Time.time - playStart > prepareTimeout) { Debug.LogWarning("[BWKIntroCinematic] no video frame after " + prepareTimeout + " s - intro skipped"); Abort(); }
                return;
            }
            if (State == Phase.Playing && skipOnTap && TappedThisFrame() && player != null && player.texture != null) HandOver(player);
        }

        static bool TappedThisFrame()
        {
            var ts = Touchscreen.current;
            if (ts != null && ts.primaryTouch.press.wasPressedThisFrame) return true;
            var m = Mouse.current;
            return m != null && m.leftButton.wasPressedThisFrame;
        }

        /// <summary>Freezes the last frame, starts the run with the frame-68 camera and dissolves into the live view.</summary>
        void HandOver(VideoPlayer vp)
        {
            if (handedOver) return;
            handedOver = true;
            vp.sendFrameReadyEvents = false;
            Texture src = vp.texture;
            if (src != null)
            {
                held = new RenderTexture(src.width, src.height, 0, RenderTextureFormat.ARGB32) { name = "IntroHeldFrame" };
                Graphics.Blit(src, held);
                image.texture = held;
            }
            vp.Pause();

            // live camera exactly on frame 68 (FOV corrected for the cover crop), then the glide into the rig
            float screenAspect = rig != null ? rig.CurrentAspect() : (float)Screen.width / Mathf.Max(1, Screen.height);
            float clipAspect = vp.width > 0 && vp.height > 0 ? (float)vp.width / vp.height : (IsPortrait ? 9f / 16f : 16f / 9f);
            if (handover != null) handover.Begin(BWKStartCameraHandover.CoverVfov(handover.camVfovDeg, clipAspect, screenAspect));

            // gameplay on: the runner moves from this frame on; GameManager's own flow resumes with a zero-length crane
            // (its runner.Begin() a few frames later is a no-op; RunStarted / HUD / celebration / loop keep working)
            runner.Begin();
            if (input != null) input.enabled = inputWasEnabled;
            gmIntro = gameManager.introDuration; gmBlend = gameManager.blendToGameplay;
            gameManager.introDuration = 0f; gameManager.blendToGameplay = 0f;
            gameManager.enabled = true;   // its Start (RunIntro) runs now, with the zero durations above
            StartCoroutine(Dissolve());
        }

        IEnumerator Dissolve()
        {
            State = Phase.Dissolving;
            float d = Mathf.Max(0.01f, dissolveSeconds), t = 0f;
            while (t < d)
            {
                t += Time.deltaTime;
                float x = Mathf.Clamp01(t / d);
                image.color = new Color(1f, 1f, 1f, 1f - x * x * (3f - 2f * x));
                yield return null;
            }
            canvas.enabled = false;
            image.texture = null;
            if (player != null) { player.Stop(); Destroy(player); player = null; }
            if (held != null) { held.Release(); Destroy(held); held = null; }
            State = Phase.Done;
            // GameManager.RunIntro has read the zero durations long ago (2 frames after the hand-over); restore them for a loop restart
            float wait = handover != null ? handover.glideSeconds : 0f;
            yield return new WaitForSeconds(Mathf.Max(0f, wait - d) + 0.2f);
            gameManager.introDuration = gmIntro; gameManager.blendToGameplay = gmBlend;
        }

        void Abort()
        {
            if (State == Phase.Done) return;
            State = Phase.Done;
            if (player != null) { player.Stop(); Destroy(player); player = null; }
            if (canvas != null) canvas.enabled = false;
            if (input != null) input.enabled = inputWasEnabled;
            gameManager.enabled = true;   // normal start (opening crane + run) from the runner's start distance
        }

        void OnDestroy()
        {
            if (held != null) { held.Release(); Destroy(held); }
        }

        /// <summary>
        /// Play Mode recordings render the gameplay camera into a RenderTexture, which never contains a Screen Space Overlay canvas.
        /// This blends the current overlay (cover-cropped, alpha) into a frame that was already read back (sRGB bytes, RGBA32).
        /// CPU blend in sRGB space: matches the screen within the dissolve's ~0.35 s up to a small gamma difference. Test use only.
        /// </summary>
        public bool CompositeInto(Texture2D frame)
        {
            Texture ov = OverlayTexture;
            float a = OverlayAlpha;
            if (ov == null || a <= 0.002f || frame == null) return false;
            int w = frame.width, h = frame.height;
            // cover crop of the overlay texture into the frame's aspect (centred)
            float fa = (float)w / h, ta = (float)ov.width / Mathf.Max(1, ov.height);
            Vector2 scale = Vector2.one, offset = Vector2.zero;
            if (ta > fa) { scale.x = fa / ta; offset.x = (1f - scale.x) * 0.5f; } else { scale.y = ta / fa; offset.y = (1f - scale.y) * 0.5f; }
            var tmp = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Graphics.Blit(ov, tmp, scale, offset);
            var prev = RenderTexture.active;
            RenderTexture.active = tmp;
            var ovTex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            ovTex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            ovTex.Apply(false);
            RenderTexture.active = prev;
            RenderTexture.ReleaseTemporary(tmp);
            var dst = frame.GetPixels32();
            var src = ovTex.GetPixels32();
            int ai = Mathf.RoundToInt(Mathf.Clamp01(a) * 256f);
            for (int i = 0; i < dst.Length; i++)
            {
                var s = src[i]; var o = dst[i];
                dst[i] = new Color32((byte)(o.r + (((s.r - o.r) * ai) >> 8)), (byte)(o.g + (((s.g - o.g) * ai) >> 8)), (byte)(o.b + (((s.b - o.b) * ai) >> 8)), 255);
            }
            frame.SetPixels32(dst);
            frame.Apply(false);
            Destroy(ovTex);
            return true;
        }
    }
}
