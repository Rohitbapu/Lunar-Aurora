using System;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Display & Simulation Camera Rig Controller for Lunar Aurora Unity Kiosk.
    /// Defaults to 3840x2160 FullScreenWindow (and creates a real 3840x2160 offscreen RenderTexture
    /// when -4k-rt is passed or when host physical panel is capped below 4K for true 4K profiling),
    /// plus "-windowed" or "-res WxH" for development & multi-resolution QA.
    /// Runs strictly in "No-SRD simulation mode" because Sony plugin is not installed.
    /// </summary>
    public class SRDisplayViewerController : MonoBehaviour
    {
        [Header("Display & Simulation Mode")]
        public bool hardwareSdkActive = false;
        public bool forceNoSrdSimulation = true;
        public bool dualDisplayActive = false;
        public bool launchedWindowed = false;
        public bool render4kTargetActive = false;
        public int targetRenderWidth = 3840;
        public int targetRenderHeight = 2160;
        public Camera fallbackHoloCamera;
        public Transform watcherTargetTransform;

        private RenderTexture fourKRenderTexture = null;
        private Camera screenBlitCam = null;

        void Awake()
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 0; // Uncapped for real GPU frame-time profiling

            ApplyDisplayModeFromCli();

            if (!launchedWindowed && Display.displays.Length > 1 && hardwareSdkActive)
            {
                Display.displays[1].Activate();
                dualDisplayActive = true;
            }
            else
            {
                var opHud = FindAnyObjectByType<KioskOperatorDisplayHUD>();
                if (opHud != null)
                {
                    Camera opCam = opHud.GetComponent<Camera>();
                    if (opCam != null) opCam.enabled = false;
                }
            }

            ApplyTrackingMode();
        }

        void OnDestroy()
        {
            if (fourKRenderTexture != null)
            {
                if (fallbackHoloCamera != null && fallbackHoloCamera.targetTexture == fourKRenderTexture)
                {
                    fallbackHoloCamera.targetTexture = null;
                }
                fourKRenderTexture.Release();
                Destroy(fourKRenderTexture);
                fourKRenderTexture = null;
            }
            if (screenBlitCam != null)
            {
                Destroy(screenBlitCam.gameObject);
                screenBlitCam = null;
            }
        }

        private void ApplyDisplayModeFromCli()
        {
            string[] args = Environment.GetCommandLineArgs();
            launchedWindowed = false;
            bool force4kRt = false;
            int overrideW = 0;
            int overrideH = 0;

            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i] ?? "";
                if (string.Equals(a, "-windowed", StringComparison.OrdinalIgnoreCase)
                    || string.Equals(a, "--windowed", StringComparison.OrdinalIgnoreCase))
                {
                    launchedWindowed = true;
                }
                else if (string.Equals(a, "-4k-rt", StringComparison.OrdinalIgnoreCase))
                {
                    force4kRt = true;
                }
                else if (string.Equals(a, "-res", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    string[] parts = (args[i + 1] ?? "").ToLowerInvariant().Split('x');
                    if (parts.Length == 2 && int.TryParse(parts[0], out int pw) && int.TryParse(parts[1], out int ph))
                    {
                        overrideW = Mathf.Clamp(pw, 800, 3840);
                        overrideH = Mathf.Clamp(ph, 600, 2160);
                    }
                }
            }

            if (overrideW > 0 && overrideH > 0)
            {
                FullScreenMode mode = launchedWindowed ? FullScreenMode.Windowed : FullScreenMode.FullScreenWindow;
                Screen.SetResolution(overrideW, overrideH, mode);
                Debug.Log($"[SRDisplayViewerController] CLI -res {overrideW}x{overrideH} ({mode}, No-SRD simulation mode).");
            }
            else if (launchedWindowed)
            {
                int w = Mathf.Max(960, Mathf.Min(1600, Display.main.systemWidth - 120));
                int h = Mathf.Max(540, Mathf.Min(900, Display.main.systemHeight - 120));
                Screen.SetResolution(w, h, FullScreenMode.Windowed);
                Debug.Log($"[SRDisplayViewerController] CLI -windowed active: {w}x{h} Windowed (No-SRD simulation mode).");
            }
            else
            {
                Screen.SetResolution(3840, 2160, FullScreenMode.FullScreenWindow);
                Debug.Log($"[SRDisplayViewerController] Fullscreen 3840x2160 requested (system display {Display.main.systemWidth}x{Display.main.systemHeight}, No-SRD simulation mode).");
            }

            // If a real 4K render pass is requested on a sub-4K monitor, prepare a 3840x2160 camera RT
            if (force4kRt && Display.main.systemWidth < 3840)
            {
                render4kTargetActive = true;
                targetRenderWidth = 3840;
                targetRenderHeight = 2160;
                Debug.Log("[SRDisplayViewerController] 4K RenderTexture pass (3840x2160) enabled for GPU load profiling on sub-4K panel.");
            }
        }

        public RenderTexture Ensure4KRenderTexture()
        {
            if (!render4kTargetActive) return null;
            if (fourKRenderTexture == null)
            {
                fourKRenderTexture = new RenderTexture(targetRenderWidth, targetRenderHeight, 24, RenderTextureFormat.DefaultHDR);
                fourKRenderTexture.name = "Compound4KProfilerRT";
                fourKRenderTexture.Create();
            }
            return fourKRenderTexture;
        }

        public string GetEffectiveResolutionLabel()
        {
            if (render4kTargetActive)
            {
                return $"3840x2160 (4K-RT over {Screen.width}x{Screen.height} panel)";
            }
            return $"{Screen.width}x{Screen.height}";
        }

        public void ApplyTrackingMode()
        {
#if SRDISPLAY_SDK_PRESENT
            Debug.Log("[SRDisplayViewerController] SRDISPLAY_SDK_PRESENT defined; check docs/sony_srd_integration_todo.md.");
#endif
            hardwareSdkActive = false;
            if (fallbackHoloCamera == null) fallbackHoloCamera = Camera.main;
            if (fallbackHoloCamera != null)
            {
                fallbackHoloCamera.gameObject.SetActive(true);
                fallbackHoloCamera.allowHDR = true;
                fallbackHoloCamera.depthTextureMode |= DepthTextureMode.DepthNormals;
                ConfigureCompoundViewport();
                if (render4kTargetActive)
                {
                    RenderTexture rt = Ensure4KRenderTexture();
                    fallbackHoloCamera.targetTexture = rt;
                    if (screenBlitCam == null)
                    {
                        var blitGo = new GameObject("DisplayBlitCamera_4KRT");
                        screenBlitCam = blitGo.AddComponent<Camera>();
                        screenBlitCam.cullingMask = 0;
                        screenBlitCam.clearFlags = CameraClearFlags.Nothing;
                        screenBlitCam.depth = 50;
                        var relay = blitGo.AddComponent<Kiosk4KBlitRelay>();
                        relay.source4kTexture = rt;
                    }
                }
            }
        }

        public void ToggleNoSrdSimulation()
        {
            forceNoSrdSimulation = !forceNoSrdSimulation;
            ApplyTrackingMode();
        }

        void Update()
        {
            if (fallbackHoloCamera != null && watcherTargetTransform != null)
            {
                watcherTargetTransform.position = fallbackHoloCamera.transform.position;
            }
        }

        private void ConfigureCompoundViewport()
        {
            if (fallbackHoloCamera == null) return;
            fallbackHoloCamera.rect = new Rect(0f, 0f, 1f, 1f);
        }
    }
}
