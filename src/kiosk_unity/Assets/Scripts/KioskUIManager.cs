using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Interactive Compound UI, Side Fact/Photo Panel, LAN Sync Status & 30s Frame-Time Counter.
    /// - Labels strictly honest: "No-SRD simulation mode" & "Stylised model by Team Lunar Aurora, not survey-accurate".
    /// - Fly-to buttons for Overview, 5 Rathas stops, and 3 sculpted animal monoliths.
    /// - Illustrative NOAA sun date & time slider.
    /// - Works completely offline with an explicit Offline Badge when backend is unreachable.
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

        private KioskMonumentTarget selectedMonument = null;
        private string dateEditBuffer = "2027-01-11";
        private Rect leftPanelRect;
        private Rect rightPanelRect;
        private Rect topBarRect;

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
        private GUIStyle badgeOnlineStyle;
        private GUIStyle badgeOfflineStyle;
        private GUIStyle factBoxStyle;
        private GUIStyle panelBoxStyle;
        private Texture2D solidPanelTex;
        private Texture2D solidFactTex;
        private bool stylesInitialized = false;

        private string captureDirArg = "";
        private string captureTagArg = "run";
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
            }
            if (networkBridge != null)
            {
                networkBridge.OnPhoneFocusChanged += HandlePhoneFocusChanged;
            }
            // Start cleanly on compound overview (can fly to Stops 1..5 immediately)
            if (orbitCamera != null)
            {
                orbitCamera.SnapToOverview();
            }
            if (!string.IsNullOrEmpty(captureDirArg))
            {
                StartCoroutine(CaptureAfterDelay($"kiosk_{captureTagArg}_overview.png", 1.8f));
            }
        }

        void OnDestroy()
        {
            if (orbitCamera != null) orbitCamera.OnMonumentClicked -= HandleViewportMonumentClicked;
            if (networkBridge != null) networkBridge.OnPhoneFocusChanged -= HandlePhoneFocusChanged;
        }

        private bool IsScreenPointOverPanel(Vector2 inputPos)
        {
            if (!showHud) return false;
            // Convert Input.mousePosition (bottom-left) to GUI coords (top-left)
            Vector2 guiPos = new Vector2(inputPos.x, Screen.height - inputPos.y);
            if (topBarRect.Contains(guiPos) || leftPanelRect.Contains(guiPos)) return true;
            if (selectedMonument != null && rightPanelRect.Contains(guiPos)) return true;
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

                Debug.Log(
                    $"[PERF_30S] gpu={SystemInfo.graphicsDeviceName} | res={Screen.width}x{Screen.height} | " +
                    $"samples={last30sSamples} | mean_ms={last30sMeanMs:F2} | p95_ms={last30sP95Ms:F2} | mean_fps={(1000.0f / Mathf.Max(0.01f, last30sMeanMs)):F1}"
                );

                windowFrameMs.Clear();
                windowElapsedSec = 0f;
            }
        }

        private void HandleHotkeys()
        {
            if (Input.GetKeyDown(KeyCode.Alpha0) || Input.GetKeyDown(KeyCode.Space)) SelectOverview();
            if (Input.GetKeyDown(KeyCode.Alpha1)) SelectStop(1, true);
            if (Input.GetKeyDown(KeyCode.Alpha2)) SelectStop(2, true);
            if (Input.GetKeyDown(KeyCode.Alpha3)) SelectStop(3, true);
            if (Input.GetKeyDown(KeyCode.Alpha4)) SelectStop(4, true);
            if (Input.GetKeyDown(KeyCode.Alpha5)) SelectStop(5, true);
            if (Input.GetKeyDown(KeyCode.Alpha6)) SelectById("lion");
            if (Input.GetKeyDown(KeyCode.Alpha7)) SelectById("elephant");
            if (Input.GetKeyDown(KeyCode.Alpha8)) SelectById("nandi");
            if (Input.GetKeyDown(KeyCode.H)) showHud = !showHud;
            if (Input.GetKeyDown(KeyCode.F12)) CaptureScreenshotNow("manual");
        }

        public void SelectOverview()
        {
            selectedMonument = null;
            if (orbitCamera != null) orbitCamera.FlyToOverview();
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
            if (orbitCamera != null) orbitCamera.FlyToTarget(target);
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
            if (orbitCamera != null) orbitCamera.FlyToTarget(target);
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
            // Fly smoothly to phone-selected stop WITHOUT echoing a POST back
            SelectStop(stopStep, false);
            if (!string.IsNullOrEmpty(captureDirArg))
            {
                if (activeCaptureRoutine != null) StopCoroutine(activeCaptureRoutine);
                activeCaptureRoutine = StartCoroutine(CaptureAfterDelay($"kiosk_{captureTagArg}_stop{stopStep}.png", 2.4f));
            }
        }

        private IEnumerator CaptureAfterDelay(string filename, float delaySec)
        {
            yield return new WaitForSecondsRealtime(delaySec);
            yield return new WaitForEndOfFrame();
            Directory.CreateDirectory(captureDirArg);
            string fullPath = Path.Combine(captureDirArg, filename);
            ScreenCapture.CaptureScreenshot(fullPath);
            Debug.Log($"[KioskUIManager] Saved auto-capture screenshot to {fullPath}");
        }

        public void CaptureScreenshotNow(string label)
        {
            string dir = Path.Combine(Application.dataPath, "..", "Screenshots");
            Directory.CreateDirectory(dir);
            string path = Path.Combine(dir, $"kiosk_{label}_{DateTime.Now:yyyyMMdd_HHmmss}.png");
            ScreenCapture.CaptureScreenshot(path);
            Debug.Log($"[KioskUIManager] Saved screenshot to {path}");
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

            solidPanelTex = MakeSolidTex(new Color(0.04f, 0.07f, 0.12f, 0.88f));
            solidFactTex = MakeSolidTex(new Color(0.10f, 0.15f, 0.24f, 0.94f));

            headerStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = true, fontSize = 14 };
            headerStyle.normal.textColor = Color.white;
            labelStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = true, fontSize = 12 };
            labelStyle.normal.textColor = new Color(0.92f, 0.95f, 0.98f, 1f);
            smallMutedStyle = new GUIStyle(GUI.skin.label) { richText = true, wordWrap = true, fontSize = 11 };
            smallMutedStyle.normal.textColor = new Color(0.84f, 0.89f, 0.94f, 1f);
            badgeOnlineStyle = new GUIStyle(GUI.skin.box) { richText = true, alignment = TextAnchor.MiddleCenter, fontSize = 11 };
            badgeOfflineStyle = new GUIStyle(GUI.skin.box) { richText = true, alignment = TextAnchor.MiddleCenter, fontSize = 11 };
            panelBoxStyle = new GUIStyle(GUI.skin.box) { padding = new RectOffset(10, 10, 8, 8) };
            panelBoxStyle.normal.background = solidPanelTex;
            factBoxStyle = new GUIStyle(GUI.skin.box) { richText = true, wordWrap = true, alignment = TextAnchor.UpperLeft, fontSize = 11, padding = new RectOffset(8, 8, 6, 6) };
            factBoxStyle.normal.background = solidFactTex;
            factBoxStyle.normal.textColor = new Color(0.94f, 0.96f, 0.99f, 1f);
        }

        void OnGUI()
        {
            if (!showHud) return;
            EnsureStyles();

            float scale = Mathf.Clamp(Screen.width / 1440.0f, 0.85f, 1.8f);
            Matrix4x4 prevMatrix = GUI.matrix;
            GUI.matrix = Matrix4x4.TRS(Vector3.zero, Quaternion.identity, new Vector3(scale, scale, 1f));
            float vw = Screen.width / scale;
            float vh = Screen.height / scale;

            // 1. Top Telemetry & Frame Time Bar
            topBarRect = new Rect(14f * scale, 12f * scale, (vw - 28f) * scale, 48f * scale);
            Rect topLocal = new Rect(14f, 12f, vw - 28f, 44f);
            GUI.backgroundColor = Color.white;
            GUI.Box(topLocal, GUIContent.none, panelBoxStyle);
            GUILayout.BeginArea(new Rect(topLocal.x + 10f, topLocal.y + 8f, topLocal.width - 20f, 32f));
            GUILayout.BeginHorizontal();

            GUILayout.Label("<b><color=#f4c430>LUNAR AURORA • Pancha Rathas Kiosk</color></b>  <color=#cfd8dc>No-SRD simulation mode</color>", headerStyle, GUILayout.Width(480f));

            bool focusUp = networkBridge != null && networkBridge.focusSyncOnline;
            bool telUp = networkBridge != null && networkBridge.backendConnected;
            string syncStatus = focusUp
                ? $"<color=#00e676><b>LAN SYNC: ONLINE</b> (seq {networkBridge.lastFocusSeq} • {networkBridge.lastFocusSource})</color>"
                : "<color=#ffab40><b>SERVER OFFLINE (LOCAL MODE)</b></color>";
            GUILayout.Label(syncStatus, labelStyle, GUILayout.Width(285f));

            string perfText = last30sSamples > 0
                ? $"<color=#00e5ff><b>{latestFrameMs:F1} ms ({latestFps:F0} FPS)</b> | 30s Avg: {last30sMeanMs:F2} ms | P95: {last30sP95Ms:F2} ms</color>"
                : $"<color=#00e5ff><b>{latestFrameMs:F1} ms ({latestFps:F0} FPS)</b> | Sampling 30s ({windowFrameMs.Count})...</color>";
            GUILayout.Label(perfText, labelStyle);

            GUILayout.EndHorizontal();
            GUILayout.EndArea();

            // 2. Left Interactive Control Panel (Fly-To + Illustrative NOAA Slider)
            float leftW = 305f;
            float leftH = Mathf.Min(vh - 78f, 650f);
            leftPanelRect = new Rect(14f * scale, 66f * scale, leftW * scale, leftH * scale);
            Rect leftLocal = new Rect(14f, 66f, leftW, leftH);
            GUI.backgroundColor = Color.white;
            GUILayout.BeginArea(leftLocal, panelBoxStyle);

            DrawControlSidebar(telUp);

            GUILayout.EndArea();

            // 3. Right Side Panel (Active Monument Facts, Sourced Link & Commons Photo)
            if (selectedMonument != null)
            {
                float rightW = 335f;
                float rightH = Mathf.Min(vh - 78f, 665f);
                rightPanelRect = new Rect((vw - rightW - 14f) * scale, 66f * scale, rightW * scale, rightH * scale);
                Rect rightLocal = new Rect(vw - rightW - 14f, 66f, rightW, rightH);
                GUI.backgroundColor = Color.white;
                GUILayout.BeginArea(rightLocal, panelBoxStyle);
                DrawMonumentSidePanel(selectedMonument);
                GUILayout.EndArea();
            }

            GUI.backgroundColor = Color.white;
            GUI.matrix = prevMatrix;
        }

        private void DrawControlSidebar(bool telUp)
        {
            GUILayout.Label("<b><color=#00e5ff>Compound Fly-To & Orbit</color></b>", labelStyle);
            GUILayout.Label("<color=#b0bec5>Drag to orbit • Scroll to zoom • Click any monument</color>", smallMutedStyle);

            GUILayout.Space(4);
            if (GUILayout.Button("0. Compound Overview [Space]", GUILayout.Height(26))) SelectOverview();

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
                GUI.backgroundColor = active ? new Color(0.15f, 0.55f, 0.72f, 0.95f) : new Color(0.12f, 0.18f, 0.28f, 0.9f);
                if (GUILayout.Button(stopLabels[step - 1], GUILayout.Height(25))) SelectStop(step, true);
            }

            GUI.backgroundColor = new Color(0.10f, 0.16f, 0.24f, 0.9f);
            GUILayout.Space(4);
            GUILayout.Label("<b><color=#f4c430>Animal Monoliths (Straight-line fallback)</color></b>", smallMutedStyle);
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Lion [6]", GUILayout.Height(23))) SelectById("lion");
            if (GUILayout.Button("Elephant [7]", GUILayout.Height(23))) SelectById("elephant");
            if (GUILayout.Button("Nandi? [8]", GUILayout.Height(23))) SelectById("nandi");
            GUILayout.EndHorizontal();

            GUILayout.Space(8);
            GUILayout.Label("<b><color=#f4c430>Illustrative NOAA Sun Indicator</color></b>", labelStyle);
            if (noaaLighting != null)
            {
                string srcBadge = telUp ? "<color=#00e676>ONLINE NOAA</color>" : "<color=#ffab40>LOCAL NOAA FALLBACK</color>";
                GUILayout.Label($"Source: {srcBadge} (illustrative only)", smallMutedStyle);
                GUILayout.Label($"Elev <b>{noaaLighting.EffectiveElevationDeg:F1}°</b> | Azim <b>{noaaLighting.EffectiveAzimuthDeg:F1}°</b> (CW from N)", smallMutedStyle);

                GUILayout.BeginHorizontal();
                GUILayout.Label("Date:", smallMutedStyle, GUILayout.Width(38));
                dateEditBuffer = GUILayout.TextField(dateEditBuffer, 10, GUILayout.Width(90));
                if (GUILayout.Button("Apply", GUILayout.Width(55))) noaaLighting.SetSolarDateTime(dateEditBuffer, noaaLighting.simulatedHour, true);
                if (GUILayout.Button("Jan 11", GUILayout.Width(60)))
                {
                    dateEditBuffer = "2027-01-11";
                    noaaLighting.SetSolarDateTime(dateEditBuffer, noaaLighting.simulatedHour, true);
                }
                GUILayout.EndHorizontal();

                GUILayout.BeginHorizontal();
                GUILayout.Label($"IST: <b>{Mathf.FloorToInt(noaaLighting.simulatedHour):00}:{(Mathf.RoundToInt((noaaLighting.simulatedHour % 1f) * 60f)):00}</b>", smallMutedStyle, GUILayout.Width(72));
                float newHr = GUILayout.HorizontalSlider(noaaLighting.simulatedHour, 6.0f, 18.0f);
                if (Mathf.Abs(newHr - noaaLighting.simulatedHour) > 0.05f)
                {
                    noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, newHr, true);
                }
                GUILayout.EndHorizontal();

                GUILayout.BeginHorizontal();
                if (GUILayout.Button("09:00")) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 9.0f, true);
                if (GUILayout.Button("12:00")) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 12.0f, true);
                if (GUILayout.Button("17:15 Sunset")) noaaLighting.SetSolarDateTime(noaaLighting.simulatedDate, 17.25f, true);
                GUILayout.EndHorizontal();
            }

            GUILayout.Space(8);
            GUI.backgroundColor = new Color(0.08f, 0.13f, 0.22f, 0.92f);
            string urlDisplay = networkBridge != null ? networkBridge.backendBaseUrl : "http://localhost:8000";
            GUILayout.Label($"<color=#90a4ae>Backend: {urlDisplay}\nGPU: {SystemInfo.graphicsDeviceName}</color>", smallMutedStyle);
            GUILayout.Label("<color=#ffca28><b>Stylised model by Team Lunar Aurora, not survey-accurate</b>\nNo-SRD simulation mode</color>", smallMutedStyle);

            if (GUILayout.Button("Save Screenshot [F12]", GUILayout.Height(22))) CaptureScreenshotNow("hud");
        }

        private void DrawMonumentSidePanel(KioskMonumentTarget m)
        {
            GUILayout.BeginHorizontal();
            string titlePrefix = m.stopStep > 0 ? $"Stop {m.stopStep}/5: " : "";
            GUILayout.Label($"<b><color=#f4c430>{titlePrefix}{m.displayName}</color></b>", headerStyle);
            if (GUILayout.Button("X", GUILayout.Width(26), GUILayout.Height(22))) SelectOverview();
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
                float availW = 305f;
                float aspect = (float)m.cardPhotoTexture.height / Mathf.Max(1, m.cardPhotoTexture.width);
                float imgH = Mathf.Clamp(availW * aspect, 110f, 195f);
                Rect imgRect = GUILayoutUtility.GetRect(availW, imgH, GUILayout.ExpandWidth(false));
                GUI.DrawTexture(imgRect, m.cardPhotoTexture, ScaleMode.ScaleToFit);
                GUILayout.Label($"<color=#b0bec5><i>Photo: {m.photoCredit}</i></color>", smallMutedStyle);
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
                if (GUILayout.Button("Open Source Link in Browser", GUILayout.Height(24)))
                {
                    Application.OpenURL(m.sourceUrl);
                }
            }

            GUILayout.FlexibleSpace();
            GUILayout.Label($"<color=#ffca28><b>{m.modelAttribution}</b>\nNo-SRD simulation mode</color>", smallMutedStyle);
        }
    }
}
