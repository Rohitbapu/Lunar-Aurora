using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Interactive Compound UI, Side Fact/Photo Panel, Guided Tour, Idle Attract Indicator,
    /// Clickable 3D Viewport Pins, LAN Sync Timestamping & 30s GPU Frame-Time Counter.
    /// - Clean 1920x1080 & 3840x2160 scaling (~1280x720 virtual grid, readable at 3m viewing distance).
    /// - Labels strictly honest: "No-SRD simulation mode" & "Stylised model by Team Lunar Aurora, not survey-accurate".
    /// </summary>
    public class KioskUIManager : MonoBehaviour
    {
        [Header("Scene Controllers")]
        public SRDisplayViewerController srDisplayController;
        public KioskOrbitCameraController orbitCamera;
        public KioskNoaaLightingController noaaLighting;
        public KioskNetworkBridge networkBridge;
        public KioskMonumentTarget[] monumentTargets = new KioskMonumentTarget[0];

        [Header("HUD State")]
        public bool showHud = true;
        public bool showOperatorPanel = true;
        public bool showViewportPins = true;

        public KioskMonumentTarget SelectedMonument => selectedMonument;
        private KioskMonumentTarget selectedMonument = null;
        private string dateEditBuffer = "2027-01-11";
        private Rect leftPanelRect;
        private Rect rightPanelRect;
        private Rect topBarRect;
        private Rect bannerRect;
        private readonly List<Rect> viewportPinRects = new List<Rect>(12);

        // Real unscaled 30-second frame-time profiler window
        private readonly List<float> windowFrameMs = new List<float>(4096);
        private float windowElapsedSec = 0f;
        private float latestFrameMs = 16.6f;
        private float latestFps = 60.0f;
        private float last30sMeanMs = 0f;
        private float last30sP95Ms = 0f;
        private int last30sSamples = 0;

        private GUIStyle headerStyle;
        private GUIStyle labelStyle;
        private GUIStyle smallMutedStyle;
        private GUIStyle factBoxStyle;
        private GUIStyle panelBoxStyle;
        private GUIStyle buttonStyle;
        private GUIStyle pinButtonStyle;
        private GUIStyle pinWarnButtonStyle;
        private GUIStyle bannerStyle;
        private Texture2D solidPanelTex;
        private Texture2D solidFactTex;
        private Texture2D solidPinTex;
        private Texture2D solidPinWarnTex;
        private Texture2D solidBannerTex;
        private bool stylesInitialized = false;

        private string captureDirArg = "";
        private string captureTagArg = "run";
        private bool tourCaptureArg = false;
        private bool captureOverviewArg = true;
        private Coroutine activeCaptureRoutine = null;

        void Awake()
        {
            if (orbitCamera == null) orbitCamera = FindAnyObjectByType<KioskOrbitCameraController>();
            if (noaaLighting == null) noaaLighting = FindAnyObjectByType<KioskNoaaLightingController>();
            if (networkBridge == null) networkBridge = FindAnyObjectByType<KioskNetworkBridge>();
            if (srDisplayController == null) srDisplayController = FindAnyObjectByType<SRDisplayViewerController>();

            if (monumentTargets == null || monumentTargets.Length == 0)
            {
                monumentTargets = FindObjectsByType<KioskMonumentTarget>();
            }

            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i] ?? "";
                if (string.Equals(a, "-capture-dir", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    captureDirArg = (args[i + 1] ?? "").Trim();
                }
                else if (string.Equals(a, "-capture-tag", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    captureTagArg = (args[i + 1] ?? "run").Trim();
                }
                else if (string.Equals(a, "-tour-capture", StringComparison.OrdinalIgnoreCase))
                {
                    tourCaptureArg = true;
                }
                else if (string.Equals(a, "-no-overview-capture", StringComparison.OrdinalIgnoreCase))
                {
                    captureOverviewArg = false;
                }
            }
        }

        void Start()
        {
            if (noaaLighting != null)
            {
                dateEditBuffer = noaaLighting.simulatedDate;
            }
            if (orbitCamera != null)
            {
                orbitCamera.isScreenPointOverUi = IsScreenPointOverPanel;
                orbitCamera.OnMonumentClicked += HandleViewportMonumentClicked;
                orbitCamera.OnGuidedTourStepArrived += HandleGuidedTourStepArrived;
                orbitCamera.OnGuidedTourStopped += HandleGuidedTourStopped;
                orbitCamera.SnapToOverview();
            }
            if (networkBridge != null)
            {
                networkBridge.OnPhoneFocusChanged += HandlePhoneFocusChanged;
            }

            if (tourCaptureArg)
            {
                StartCoroutine(RunGuidedTourCaptureRoutine());
            }
            else if (!string.IsNullOrEmpty(captureDirArg) && captureOverviewArg)
            {
                StartCoroutine(CaptureAfterDelay($"kiosk_{captureTagArg}_overview.png", 1.8f));
            }
        }

        void OnDestroy()
        {
            if (orbitCamera != null)
            {
                orbitCamera.OnMonumentClicked -= HandleViewportMonumentClicked;
                orbitCamera.OnGuidedTourStepArrived -= HandleGuidedTourStepArrived;
                orbitCamera.OnGuidedTourStopped -= HandleGuidedTourStopped;
            }
            if (networkBridge != null)
            {
                networkBridge.OnPhoneFocusChanged -= HandlePhoneFocusChanged;
            }
        }

        private IEnumerator RunGuidedTourCaptureRoutine()
        {
            yield return new WaitForSecondsRealtime(1.0f);
            if (orbitCamera != null)
            {
                orbitCamera.StartGuidedTour(2.8f);
            }
            // Wait long enough for Stop 1 arrival + transition mid-flight toward Stop 2
            yield return new WaitForSecondsRealtime(3.4f);
            if (!string.IsNullOrEmpty(captureDirArg))
            {
                yield return new WaitForEndOfFrame();
                CaptureToDir($"kiosk_{captureTagArg}_guided_midflight.png");
            }
        }

        private bool IsScreenPointOverPanel(Vector2 inputPos)
        {
            if (!showHud) return false;
            if (srDisplayController != null && srDisplayController.hardwareSdkActive) return false;
            Vector2 guiPos = new Vector2(inputPos.x, Screen.height - inputPos.y);
            if (topBarRect.Contains(guiPos) || leftPanelRect.Contains(guiPos)) return true;
            if (selectedMonument != null && rightPanelRect.Contains(guiPos)) return true;
            if (bannerRect.width > 0f && bannerRect.Contains(guiPos)) return true;
            for (int i = 0; i < viewportPinRects.Count; i++)
            {
                if (viewportPinRects[i].Contains(guiPos)) return true;
            }
            return false;
        }

        void Update()
        {
            UpdateFrameTimeCounter();
            HandleHotkeys();
        }

        private void UpdateFrameTimeCounter()
        {
            float dtMs = Time.unscaledDeltaTime * 1000.0f;
            if (dtMs <= 0.01f || dtMs > 5000f) return;

            latestFrameMs = Mathf.Lerp(latestFrameMs, dtMs, 0.12f);
            latestFps = latestFrameMs > 0.01f ? 1000.0f / latestFrameMs : 0f;

            windowFrameMs.Add(dtMs);
            windowElapsedSec += Time.unscaledDeltaTime;

            if (windowElapsedSec >= 30.0f && windowFrameMs.Count > 10)
            {
                float sum = 0f;
                for (int i = 0; i < windowFrameMs.Count; i++) sum += windowFrameMs[i];
                last30sMeanMs = sum / windowFrameMs.Count;

                List<float> sorted = new List<float>(windowFrameMs);
                sorted.Sort();
                int p95Idx = Mathf.Clamp(Mathf.CeilToInt(0.95f * sorted.Count) - 1, 0, sorted.Count - 1);
                last30sP95Ms = sorted[p95Idx];
                last30sSamples = sorted.Count;

                string resLabel = srDisplayController != null ? srDisplayController.GetEffectiveResolutionLabel() : $"{Screen.width}x{Screen.height}";
                Debug.Log(
                    $"[PERF_30S] gpu={SystemInfo.graphicsDeviceName} | res={resLabel} | " +
                    $"samples={last30sSamples} | mean_ms={last30sMeanMs:F2} | p95_ms={last30sP95Ms:F2} | mean_fps={(1000.0f / Mathf.Max(0.01f, last30sMeanMs)):F1}"
                );

                windowFrameMs.Clear();
                windowElapsedSec = 0f;
            }
        }

        private void HandleHotkeys()
        {
            if (Input.GetKeyDown(KeyCode.Escape) && orbitCamera != null && orbitCamera.IsGuidedTourActive)
            {
                orbitCamera.StopGuidedTour();
                return;
            }
            if (Input.GetKeyDown(KeyCode.T))
            {
                ToggleGuidedTour();
                return;
            }
            if (Input.GetKeyDown(KeyCode.Alpha0) || Input.GetKeyDown(KeyCode.Space)) { CancelGuidedTourIfActive(); SelectOverview(); }
            if (Input.GetKeyDown(KeyCode.Alpha1)) { CancelGuidedTourIfActive(); SelectStop(1, true); }
            if (Input.GetKeyDown(KeyCode.Alpha2)) { CancelGuidedTourIfActive(); SelectStop(2, true); }
            if (Input.GetKeyDown(KeyCode.Alpha3)) { CancelGuidedTourIfActive(); SelectStop(3, true); }
            if (Input.GetKeyDown(KeyCode.Alpha4)) { CancelGuidedTourIfActive(); SelectStop(4, true); }
            if (Input.GetKeyDown(KeyCode.Alpha5)) { CancelGuidedTourIfActive(); SelectStop(5, true); }
            if (Input.GetKeyDown(KeyCode.Alpha6)) { CancelGuidedTourIfActive(); SelectById("lion"); }
            if (Input.GetKeyDown(KeyCode.Alpha7)) { CancelGuidedTourIfActive(); SelectById("elephant"); }
            if (Input.GetKeyDown(KeyCode.Alpha8)) { CancelGuidedTourIfActive(); SelectById("nandi"); }
            if (Input.GetKeyDown(KeyCode.H)) showHud = !showHud;
            if (Input.GetKeyDown(KeyCode.M)) showViewportPins = !showViewportPins;
            if (Input.GetKeyDown(KeyCode.F12)) CaptureScreenshotNow("manual");
        }

        private void CancelGuidedTourIfActive()
        {
            if (orbitCamera != null)
            {
                orbitCamera.RegisterUserActivity(true);
            }
        }

        public void ToggleGuidedTour()
        {
            if (orbitCamera == null) return;
            if (orbitCamera.IsGuidedTourActive)
            {
                orbitCamera.StopGuidedTour();
            }
            else
            {
                orbitCamera.StartGuidedTour(5.5f);
            }
        }

        private void HandleGuidedTourStepArrived(KioskMonumentTarget target, int stepNumber)
        {
            selectedMonument = target;
            if (networkBridge != null && stepNumber >= 1 && stepNumber <= 5)
            {
                networkBridge.PostFocusUpdate(stepNumber);
            }
        }

        private void HandleGuidedTourStopped()
        {
            // Leave current target view cleanly in manual orbit
        }

        public void SelectOverview()
        {
            selectedMonument = null;
            if (orbitCamera != null)
            {
                orbitCamera.RegisterUserActivity(true);
                orbitCamera.FlyToOverview();
            }
        }

        public KioskMonumentTarget FindStopTarget(int step)
        {
            if (monumentTargets == null) return null;
            foreach (KioskMonumentTarget t in monumentTargets)
            {
                if (t != null && t.stopStep == step) return t;
            }
            return null;
        }

        public KioskMonumentTarget FindTargetById(string id)
        {
            if (monumentTargets == null) return null;
            foreach (KioskMonumentTarget t in monumentTargets)
            {
                if (t != null && string.Equals(t.monumentId, id, StringComparison.OrdinalIgnoreCase)) return t;
            }
            return null;
        }

        public void SelectStop(int step, bool postFocusToBackend)
        {
            KioskMonumentTarget target = FindStopTarget(step);
            if (target == null) return;
            selectedMonument = target;
            if (orbitCamera != null)
            {
                orbitCamera.RegisterUserActivity(false);
                orbitCamera.FlyToTarget(target);
            }
            if (postFocusToBackend && networkBridge != null)
            {
                networkBridge.PostFocusUpdate(step);
            }
        }

        public void SelectById(string id)
        {
            KioskMonumentTarget target = FindTargetById(id);
            if (target == null) return;
            selectedMonument = target;
            if (orbitCamera != null)
            {
                orbitCamera.RegisterUserActivity(true);
                orbitCamera.FlyToTarget(target);
            }
            if (networkBridge != null && target.linkedStopStep >= 1 && target.linkedStopStep <= 5)
            {
                networkBridge.PostFocusUpdate(target.linkedStopStep);
            }
        }

        private void HandleViewportMonumentClicked(KioskMonumentTarget clicked)
        {
            if (clicked == null) return;
            selectedMonument = clicked;
            if (networkBridge != null)
            {
                int focusStep = clicked.stopStep >= 1 && clicked.stopStep <= 5 ? clicked.stopStep : clicked.linkedStopStep;
                if (focusStep >= 1 && focusStep <= 5)
                {
                    networkBridge.PostFocusUpdate(focusStep);
                }
            }
        }

        private void HandlePhoneFocusChanged(int stopStep, FocusStateResponse state)
        {
            if (orbitCamera != null) orbitCamera.RegisterUserActivity(true);
            SelectStop(stopStep, false);
            if (!string.IsNullOrEmpty(captureDirArg) && !tourCaptureArg)
            {
                if (activeCaptureRoutine != null) StopCoroutine(activeCaptureRoutine);
                activeCaptureRoutine = StartCoroutine(CaptureAfterDelay($"kiosk_{captureTagArg}_stop{stopStep}.png", 2.4f));
            }
        }

        private IEnumerator CaptureAfterDelay(string filename, float delaySec)
        {
            yield return new WaitForSecondsRealtime(delaySec);
            yield return new WaitForEndOfFrame();
            CaptureToDir(filename);
        }

        private void CaptureToDir(string filename)
        {
            Directory.CreateDirectory(captureDirArg);
            string fullPath = Path.Combine(captureDirArg, filename);
            int superSize = Screen.width < 3840 ? Mathf.Max(1, Mathf.RoundToInt(3840f / Mathf.Max(1, Screen.width))) : 1;
            ScreenCapture.CaptureScreenshot(fullPath, superSize);
            Debug.Log($"[KioskUIManager] Saved screenshot (superSize={superSize}, base={Screen.width}x{Screen.height}) to {fullPath}");
        }

        public void CaptureScreenshotNow(string label)
        {
            string dir = Path.Combine(Application.dataPath, "..", "Screenshots");
            Directory.CreateDirectory(dir);
            string path = Path.Combine(dir, $"kiosk_{label}_{DateTime.Now:yyyyMMdd_HHmmss}.png");
            int superSize = Screen.width < 3840 ? Mathf.Max(1, Mathf.RoundToInt(3840f / Mathf.Max(1, Screen.width))) : 1;
            ScreenCapture.CaptureScreenshot(path, superSize);
            Debug.Log($"[KioskUIManager] Saved manual screenshot to {path}");
        }

        private static Texture2D MakeSolidTex(Color col)
        {
            var tex = new Texture2D(1, 1, TextureFormat.RGBA32, false);
            tex.SetPixel(0, 0, col);
            tex.Apply();
            return tex;
        }

        private void EnsureStyles()
        {
            if (stylesInitialized) return;
            stylesInitialized = true;

            solidPanelTex = MakeSolidTex(new Color(0.04f, 0.07f, 0.13f, 0.90f));
            solidFactTex = MakeSolidTex(new Color(0.09f, 0.14f, 0.23f, 0.94f));
            solidPinTex = MakeSolidTex(new Color(0.05f, 0.09f, 0.16f, 0.86f));
            solidPinWarnTex = MakeSolidTex(new Color(0.28f, 0.11f, 0.05f, 0.90f));
            solidBannerTex = MakeSolidTex(new Color(0.04f, 0.12f, 0.20f, 0.92f));

            headerStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = false, fontSize = 14, fontStyle = FontStyle.Bold };
            headerStyle.normal.textColor = Color.white;

            labelStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = true, fontSize = 12 };
            labelStyle.normal.textColor = new Color(0.94f, 0.96f, 0.99f, 1f);

            smallMutedStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = true, fontSize = 11 };
            smallMutedStyle.normal.textColor = new Color(0.86f, 0.91f, 0.96f, 1f);

            panelBoxStyle = new GUIStyle(GUI.skin.box) { padding = new RectOffset(10, 10, 8, 8) };
            panelBoxStyle.normal.background = solidPanelTex;

            factBoxStyle = new GUIStyle(GUI.skin.box) { richText = true, wordWrap = true, alignment = TextAnchor.UpperLeft, fontSize = 12, padding = new RectOffset(9, 9, 6, 6) };
            factBoxStyle.normal.background = solidFactTex;
            factBoxStyle.normal.textColor = new Color(0.95f, 0.97f, 1.0f, 1f);

            buttonStyle = new GUIStyle(GUI.skin.button) { fontSize = 12, fontStyle = FontStyle.Bold, wordWrap = false };

            pinButtonStyle = new GUIStyle(GUI.skin.box) { richText = true, fontSize = 11, fontStyle = FontStyle.Bold, alignment = TextAnchor.MiddleCenter, padding = new RectOffset(7, 7, 3, 3) };
            pinButtonStyle.normal.background = solidPinTex;
            pinButtonStyle.normal.textColor = new Color(0.96f, 0.98f, 1.0f, 1f);

            pinWarnButtonStyle = new GUIStyle(pinButtonStyle);
            pinWarnButtonStyle.normal.background = solidPinWarnTex;
            pinWarnButtonStyle.normal.textColor = new Color(1.0f, 0.85f, 0.45f, 1f);

            bannerStyle = new GUIStyle(GUI.skin.box) { richText = true, fontSize = 13, fontStyle = FontStyle.Bold, alignment = TextAnchor.MiddleCenter, padding = new RectOffset(14, 14, 6, 6) };
            bannerStyle.normal.background = solidBannerTex;
            bannerStyle.normal.textColor = new Color(0.95f, 0.98f, 1.0f, 1f);
        }

        void OnGUI()
        {
            if (!showHud) return;
            if (srDisplayController != null && srDisplayController.hardwareSdkActive) return;
            EnsureStyles();

            // Consistent ~1280x720 virtual grid across 1920x1080 (1.5x) and 3840x2160 (3.0x)
            float scale = Mathf.Clamp(Mathf.Min(Screen.width / 1280.0f, Screen.height / 720.0f), 0.90f, 3.0f);
            Matrix4x4 prevMatrix = GUI.matrix;
            GUI.matrix = Matrix4x4.TRS(Vector3.zero, Quaternion.identity, new Vector3(scale, scale, 1f));
            float vw = Screen.width / scale;
            float vh = Screen.height / scale;

            // 1. Top Bar: Brand, Honest No-SRD label, LAN SYNC Status + Last-Update Time, GPU & Res
            topBarRect = new Rect(12f * scale, 10f * scale, (vw - 24f) * scale, 48f * scale);
            Rect topLocal = new Rect(12f, 10f, vw - 24f, 46f);
            GUI.backgroundColor = Color.white;
            GUI.Box(topLocal, GUIContent.none, panelBoxStyle);
            GUILayout.BeginArea(new Rect(topLocal.x + 10f, topLocal.y + 10f, topLocal.width - 20f, 30f));
            GUILayout.BeginHorizontal();

            bool srdActive = srDisplayController != null && srDisplayController.hardwareSdkActive;
            string displayTag = srdActive ? "<color=#00e676>(Sony ELF-SR1)</color>" : "<color=#cfd8dc>(No-SRD sim)</color>";
            GUILayout.Label($"<color=#f4c430>LUNAR AURORA • Pancha Rathas Kiosk</color> {displayTag}", headerStyle, GUILayout.Width(435f));

            bool focusUp = networkBridge != null && networkBridge.focusSyncOnline;
            bool telUp = networkBridge != null && networkBridge.backendConnected;
            string syncTimeStr = (networkBridge != null && !string.IsNullOrEmpty(networkBridge.lastFocusLocalTime))
                ? networkBridge.lastFocusLocalTime
                : "never";
            string syncStatus = focusUp
                ? $"<color=#00e676><b>LAN SYNC: ONLINE</b> (seq {networkBridge.lastFocusSeq} • {networkBridge.lastFocusSource} • {syncTimeStr})</color>"
                : $"<color=#ffab40><b>LAN SYNC: OFFLINE</b> (Local Mode • last {syncTimeStr})</color>";
            GUILayout.Label(syncStatus, labelStyle, GUILayout.Width(370f));

            string resShort = srDisplayController != null && srDisplayController.render4kTargetActive
                ? "3840x2160 (4K-RT)"
                : $"{Screen.width}x{Screen.height}";
            string gpuShort = (SystemInfo.graphicsDeviceName ?? "GPU").Replace("NVIDIA GeForce ", "");
            string perfText = last30sSamples > 0
                ? $"<color=#00e5ff><b>{latestFrameMs:F1}ms ({latestFps:F0} FPS)</b> | Avg {last30sMeanMs:F2}ms P95 {last30sP95Ms:F2}ms [{gpuShort} {resShort}]</color>"
                : $"<color=#00e5ff><b>{latestFrameMs:F1}ms ({latestFps:F0} FPS)</b> [{gpuShort} {resShort}] • 30s ({windowFrameMs.Count})</color>";
            GUILayout.Label(perfText, smallMutedStyle);

            GUILayout.EndHorizontal();
            GUILayout.EndArea();

            // 2. Left Interactive Control Sidebar (Fixed width readable at 3m; no overlap at 1080p/4K)
            float leftW = 290f;
            float leftH = Mathf.Min(vh - 74f, 636f);
            leftPanelRect = new Rect(12f * scale, 62f * scale, leftW * scale, leftH * scale);
            Rect leftLocal = new Rect(12f, 62f, leftW, leftH);
            GUI.backgroundColor = Color.white;
            GUILayout.BeginArea(leftLocal, panelBoxStyle);
            DrawControlSidebar(telUp);
            GUILayout.EndArea();

            // 3. Clickable 3D Monument Markers (in overview / attract mode so Lion, Elephant & Nandi? are unmistakably marked)
            viewportPinRects.Clear();
            if (showViewportPins && (selectedMonument == null || (orbitCamera != null && orbitCamera.IsAttractModeActive)))
            {
                DrawViewportMarkers(vw, vh, scale, leftW, selectedMonument != null ? 318f : 0f);
            }

            // 4. Right Monument Side Panel (Active Stop/Sculpture Facts, Attribution & Commons Photo)
            if (selectedMonument != null)
            {
                float rightW = 318f;
                float rightH = Mathf.Min(vh - 74f, 636f);
                rightPanelRect = new Rect((vw - rightW - 12f) * scale, 62f * scale, rightW * scale, rightH * scale);
                Rect rightLocal = new Rect(vw - rightW - 12f, 62f, rightW, rightH);
                GUI.backgroundColor = Color.white;
                GUILayout.BeginArea(rightLocal, panelBoxStyle);
                DrawMonumentSidePanel(selectedMonument);
                GUILayout.EndArea();
            }
            else
            {
                rightPanelRect = Rect.zero;
            }

            // 5. Guided Tour / Idle Attract Status Banner (Center Top under Top Bar, never overlaps Left/Right panels)
            bannerRect = Rect.zero;
            if (orbitCamera != null && (orbitCamera.IsGuidedTourActive || orbitCamera.IsAttractModeActive))
            {
                float rightOffset = selectedMonument != null ? 330f : 12f;
                float openW = vw - (leftW + 24f) - rightOffset;
                float bw = Mathf.Min(560f, Mathf.Max(340f, openW - 12f));
                float bx = leftW + 18f + (openW - bw) * 0.5f;
                Rect bLocal = new Rect(bx, 62f, bw, 38f);
                bannerRect = new Rect(bLocal.x * scale, bLocal.y * scale, bLocal.width * scale, bLocal.height * scale);
                if (orbitCamera.IsGuidedTourActive)
                {
                    GUI.Box(
                        bLocal,
                        $"<color=#00e5ff>GUIDED TOUR • Stop {orbitCamera.GuidedTourCurrentIndex}/5</color>  <color=#cfd8dc>({orbitCamera.GuidedTourStepRemainingSec:F1}s • Phone synced • Esc/Click stops)</color>",
                        bannerStyle
                    );
                }
                else
                {
                    GUI.Box(
                        bLocal,
                        "<color=#f4c430>ATTRACT MODE (Idle auto-orbit)</color>  <color=#cfd8dc>Drag, scroll, or press 1–5 to inspect</color>",
                        bannerStyle
                    );
                }
            }

            GUI.backgroundColor = Color.white;
            GUI.matrix = prevMatrix;
        }

        private void DrawViewportMarkers(float vw, float vh, float scale, float leftPanelW, float rightPanelW)
        {
            Camera cam = srDisplayController != null && srDisplayController.fallbackHoloCamera != null
                ? srDisplayController.fallbackHoloCamera
                : Camera.main;
            if (cam == null || monumentTargets == null) return;

            var placedPins = new List<Rect>(monumentTargets.Length);
            for (int i = 0; i < monumentTargets.Length; i++)
            {
                KioskMonumentTarget m = monumentTargets[i];
                if (m == null) continue;

                Vector3 offsetUp = new Vector3(0f, m.stopStep > 0 ? 3.5f : 1.8f, 0f);
                if (m.stopStep == 1) offsetUp = new Vector3(0.4f, 4.3f, 1.4f);
                else if (m.stopStep == 2) offsetUp = new Vector3(0.2f, 3.6f, -0.6f);
                else if (string.Equals(m.monumentId, "lion", StringComparison.OrdinalIgnoreCase)) offsetUp = new Vector3(-0.8f, 1.4f, 0.2f);
                else if (string.Equals(m.monumentId, "elephant", StringComparison.OrdinalIgnoreCase)) offsetUp = new Vector3(0f, 2.3f, 0f);
                else if (string.Equals(m.monumentId, "nandi", StringComparison.OrdinalIgnoreCase)) offsetUp = new Vector3(0f, 1.6f, 0f);

                Vector3 anchor = m.GetFocusWorldPosition() + offsetUp;
                Vector3 sp = cam.WorldToScreenPoint(anchor);
                if (sp.z <= 0.5f) continue;

                float camW = Mathf.Max(1f, cam.pixelWidth);
                float camH = Mathf.Max(1f, cam.pixelHeight);
                float lx = (sp.x / camW) * vw;
                float ly = ((camH - sp.y) / camH) * vh;
                if (lx < leftPanelW + 28f || lx > vw - rightPanelW - 28f || ly < 66f || ly > vh - 36f) continue;

                string shortTag = m.stopStep > 0
                    ? $"{m.stopStep}. {m.displayName.Replace(" Ratha", "")}"
                    : (m.placementVerified ? m.monumentId.ToUpperInvariant() : "NANDI? (UNVERIFIED)");

                bool warn = !m.placementVerified;
                GUIStyle style = warn ? pinWarnButtonStyle : pinButtonStyle;
                float pw = warn ? 156f : (m.stopStep > 0 ? 126f : 86f);
                float ph = 24f;

                Rect pr = new Rect(lx - pw * 0.5f, ly - ph * 0.5f, pw, ph);
                // De-conflict vertically if two pins overlap on overview projection
                for (int tries = 0; tries < 6; tries++)
                {
                    bool hit = false;
                    for (int p = 0; p < placedPins.Count; p++)
                    {
                        Rect expanded = new Rect(placedPins[p].x - 4f, placedPins[p].y - 3f, placedPins[p].width + 8f, placedPins[p].height + 6f);
                        if (pr.Overlaps(expanded)) { hit = true; break; }
                    }
                    if (!hit) break;
                    pr.y += (tries % 2 == 0) ? -28f * (tries / 2 + 1) : 28f * (tries / 2 + 1);
                }

                placedPins.Add(pr);
                viewportPinRects.Add(new Rect(pr.x * scale, pr.y * scale, pr.width * scale, pr.height * scale));

                if (GUI.Button(pr, shortTag, style))
                {
                    if (m.stopStep > 0) SelectStop(m.stopStep, true);
                    else SelectById(m.monumentId);
                }
            }
        }

        private void DrawControlSidebar(bool telUp)
        {
            GUILayout.Label("<b><color=#00e5ff>Compound Navigation</color></b>", labelStyle);
            GUILayout.Label("<color=#b0bec5>Drag orbit • Scroll zoom • Click monument</color>", smallMutedStyle);

            GUILayout.Space(4);
            bool tourActive = orbitCamera != null && orbitCamera.IsGuidedTourActive;
            GUI.backgroundColor = tourActive ? new Color(0.75f, 0.22f, 0.16f, 0.96f) : new Color(0.08f, 0.52f, 0.36f, 0.96f);
            string tourBtnText = tourActive ? "STOP GUIDED TOUR [Esc]" : "GUIDED TOUR (Stops 1–5) [T]";
            if (GUILayout.Button(tourBtnText, buttonStyle, GUILayout.Height(28)))
            {
                ToggleGuidedTour();
            }

            GUI.backgroundColor = new Color(0.14f, 0.21f, 0.32f, 0.95f);
            if (GUILayout.Button("0. Compound Overview [Space]", buttonStyle, GUILayout.Height(24)))
            {
                SelectOverview();
            }

            string[] stopLabels = {
                "1. Draupadi Ratha (OSM)",
                "2. Arjuna Ratha (OSM)",
                "3. Nakula-Sahadeva (OSM)",
                "4. Bhima Ratha (OSM)",
                "5. Dharmaraja Ratha (OSM)"
            };
            for (int step = 1; step <= 5; step++)
            {
                bool active = selectedMonument != null && selectedMonument.stopStep == step;
                GUI.backgroundColor = active ? new Color(0.14f, 0.54f, 0.72f, 0.96f) : new Color(0.12f, 0.18f, 0.28f, 0.92f);
                if (GUILayout.Button(stopLabels[step - 1], buttonStyle, GUILayout.Height(24)))
                {
                    CancelGuidedTourIfActive();
                    SelectStop(step, true);
                }
            }

            GUI.backgroundColor = new Color(0.12f, 0.17f, 0.26f, 0.92f);
            GUILayout.Space(4);
            GUILayout.Label("<b><color=#f4c430>Monolithic Sculptures</color></b>", smallMutedStyle);
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Lion [6]", buttonStyle, GUILayout.Height(23))) SelectById("lion");
            if (GUILayout.Button("Elephant [7]", buttonStyle, GUILayout.Height(23))) SelectById("elephant");
            if (GUILayout.Button("Nandi? [8]", buttonStyle, GUILayout.Height(23))) SelectById("nandi");
            GUILayout.EndHorizontal();

            GUILayout.Space(6);
            GUILayout.Label("<b><color=#f4c430>Illustrative NOAA Sun Indicator</color></b>", labelStyle);
            if (noaaLighting != null)
            {
                string srcBadge = telUp ? "<color=#00e676>ONLINE NOAA</color>" : "<color=#ffab40>LOCAL NOAA FALLBACK</color>";
                GUILayout.Label($"Source: {srcBadge} (illustrative)", smallMutedStyle);
                GUILayout.Label($"Elev <b>{noaaLighting.EffectiveElevationDeg:F1}°</b> | Azim <b>{noaaLighting.EffectiveAzimuthDeg:F1}°</b> (CW N)", smallMutedStyle);

                GUILayout.BeginHorizontal();
                GUILayout.Label("Date:", smallMutedStyle, GUILayout.Width(36));
                dateEditBuffer = GUILayout.TextField(dateEditBuffer, 10, GUILayout.Width(86));
                if (GUILayout.Button("Apply", buttonStyle, GUILayout.Width(52))) noaaLighting.SetSolarDateTime(dateEditBuffer, noaaLighting.simulatedHour, true);
                if (GUILayout.Button("Jan 11", buttonStyle, GUILayout.Width(58)))
                {
                    dateEditBuffer = "2027-01-11";
                    noaaLighting.SetSolarDateTime(dateEditBuffer, noaaLighting.simulatedHour, true);
                }
                GUILayout.EndHorizontal();

                GUILayout.BeginHorizontal();
                GUILayout.Label($"IST: <b>{Mathf.FloorToInt(noaaLighting.simulatedHour):00}:{(Mathf.RoundToInt((noaaLighting.simulatedHour % 1f) * 60f)):00}</b>", smallMutedStyle, GUILayout.Width(68));
                float newHr = GUILayout.HorizontalSlider(noaaLighting.simulatedHour, 6.0f, 18.0f);
                if (Mathf.Abs(newHr - noaaLighting.simulatedHour) > 0.05f)
                {
                    noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, newHr, true);
                }
                GUILayout.EndHorizontal();

                GUILayout.BeginHorizontal();
                if (GUILayout.Button("09:00", buttonStyle)) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 9.0f, true);
                if (GUILayout.Button("12:00", buttonStyle)) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 12.0f, true);
                if (GUILayout.Button("17:15 Sunset", buttonStyle)) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 17.25f, true);
                GUILayout.EndHorizontal();
            }

            GUILayout.FlexibleSpace();
            GUI.backgroundColor = new Color(0.10f, 0.15f, 0.24f, 0.94f);
            string urlDisplay = networkBridge != null ? networkBridge.backendBaseUrl : "http://localhost:8000";
            GUILayout.Label($"<color=#b0bec5>Backend: {urlDisplay}\nIdle attract: 30s | Pins: [M]</color>", smallMutedStyle);
            GUILayout.Label("<color=#ffca28><b>Stylised model by Team Lunar Aurora, not survey-accurate</b></color>", smallMutedStyle);

            if (GUILayout.Button("Save Screenshot [F12]", buttonStyle, GUILayout.Height(22))) CaptureScreenshotNow("hud");
        }

        private void DrawMonumentSidePanel(KioskMonumentTarget m)
        {
            GUILayout.BeginHorizontal();
            string titlePrefix = m.stopStep > 0 ? $"Stop {m.stopStep}/5: " : "";
            GUILayout.Label($"<color=#f4c430>{titlePrefix}{m.displayName}</color>", headerStyle);
            if (GUILayout.Button("X", buttonStyle, GUILayout.Width(28), GUILayout.Height(24))) SelectOverview();
            GUILayout.EndHorizontal();

            GUILayout.Label($"<color=#00e5ff>{m.eraText}</color>", smallMutedStyle);

            if (!m.placementVerified || !m.coordVerified)
            {
                string warnCol = !m.placementVerified ? "#ff6e40" : "#ffca28";
                GUILayout.Label($"<color={warnCol}><b>{m.placementNote}</b></color>", smallMutedStyle);
            }
            else
            {
                GUILayout.Label($"<color=#80cbc4>{m.placementNote}</color>", smallMutedStyle);
            }

            GUILayout.Space(4);
            if (m.cardPhotoTexture != null)
            {
                float availW = 294f;
                float aspect = (float)m.cardPhotoTexture.height / Mathf.Max(1, m.cardPhotoTexture.width);
                float imgH = Mathf.Clamp(availW * aspect, 100f, 178f);
                Rect imgRect = GUILayoutUtility.GetRect(availW, imgH, GUILayout.ExpandWidth(false));
                GUI.DrawTexture(imgRect, m.cardPhotoTexture, ScaleMode.ScaleToFit);
                GUILayout.Label($"<color=#cfd8dc><i>Photo: {m.photoCredit}</i></color>", smallMutedStyle);
            }
            else
            {
                GUILayout.Box($"<i>{m.photoCredit}</i>", factBoxStyle);
            }

            GUILayout.Space(4);
            GUILayout.Label("<b><color=#00e5ff>Sourced Architectural & Historical Facts:</color></b>", smallMutedStyle);
            if (m.facts != null)
            {
                for (int i = 0; i < m.facts.Length; i++)
                {
                    GUILayout.Box($"• {m.facts[i]}", factBoxStyle);
                }
            }

            if (!string.IsNullOrEmpty(m.sourceUrl))
            {
                GUILayout.Label($"<color=#cfd8dc>Source: {m.sourceUrl}</color>", smallMutedStyle);
                if (GUILayout.Button("Open Source Link in Browser", buttonStyle, GUILayout.Height(24)))
                {
                    Application.OpenURL(m.sourceUrl);
                }
            }

            GUILayout.FlexibleSpace();
            bool srdModeActive = srDisplayController != null && srDisplayController.hardwareSdkActive;
            string modeDesc = srdModeActive ? "Sony ELF-SR1 Hardware" : "No-SRD simulation mode";
            GUILayout.Label($"<color=#ffca28><b>{m.modelAttribution}</b> • {modeDesc}</color>", smallMutedStyle);
        }
    }
}
