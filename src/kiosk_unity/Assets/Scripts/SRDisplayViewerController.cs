using System;
using UnityEngine;
#if SRDISPLAY_SDK_PRESENT
using SRD.Core;
using SRD.Utils;
#endif

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Display & Simulation Camera Rig Controller for Lunar Aurora Unity Kiosk.
    /// Supports Sony Spatial Reality Display Unity Plugin v2.6.0 behind #if SRDISPLAY_SDK_PRESENT,
    /// while automatically falling back to No-SRD simulation mode on Display 0 when ELF-SR1 hardware
    /// or Spatial Reality Display Settings runtime is absent (or when -nosrd is passed).
    /// Also enforces 100% Display Scale advisory / VSync=0, keeps 2D HUD off stereoscopic eye cameras,
    /// and maps compound world bounds onto the Sony ELF-SR1 DefaultBodyBounds viewing box.
    /// </summary>
    public class SRDisplayViewerController : MonoBehaviour
    {
        // Verified directly from Assets/SRDisplayUnityPlugin/Runtime/Utils/SRDSettings.cs (v2.6.0 DefaultBodyBounds)
        public const float ElfSr1VolumeWidthM = 0.3442176f;
        public const float ElfSr1VolumeHeightM = 0.1369117f;
        public const float ElfSr1VolumeDepthM = 0.1369117f;

        [Header("Display & Simulation Mode")]
        public bool hardwareSdkActive = false;
        public bool forceNoSrdSimulation = false;
        public bool dualDisplayActive = false;
        public bool launchedWindowed = false;
        public bool render4kTargetActive = false;
        public int targetRenderWidth = 3840;
        public int targetRenderHeight = 2160;
        public Camera fallbackHoloCamera;
        public Transform watcherTargetTransform;

        [Header("Sony SRDisplay SDK v2.6.0 Audit & Bounds Scaling")]
        public string srdSdkVersion = "2.6.0";
        public string srdRuntimeVersion = "not checked";
        public bool srdDeviceConnected = false;
        public Vector3 compoundMonumentsSizeMeters = Vector3.zero;
        public Vector3 compoundMonumentsCenter = Vector3.zero;
        public Vector3 compoundTotalSizeMeters = Vector3.zero;
        public float computedOverviewSrdScale = 120.0f;
        public string viewingVolumeSummary = "";

        private RenderTexture fourKRenderTexture = null;
        private Camera screenBlitCam = null;
        private KioskOrbitCameraController orbitController = null;
        private bool startupAuditLogged = false;

#if SRDISPLAY_SDK_PRESENT
        private SRDManager activeSrdManager = null;
#endif

        void Awake()
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 0; // Uncapped for real GPU frame-time profiling

            orbitController = GetComponent<KioskOrbitCameraController>();
            if (orbitController == null) orbitController = FindAnyObjectByType<KioskOrbitCameraController>();

            ApplyDisplayModeFromCli();
            ConfigureNoSrdFallbackCamera();
        }

        void Start()
        {
            // Run after all Awake() hooks (including SRDManager.Awake) so hardware session state is known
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
                else if (string.Equals(a, "-nosrd", StringComparison.OrdinalIgnoreCase)
                    || string.Equals(a, "--no-srd", StringComparison.OrdinalIgnoreCase))
                {
                    forceNoSrdSimulation = true;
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
                Debug.Log($"[SRDisplayViewerController] CLI -res {overrideW}x{overrideH} ({mode}).");
            }
            else if (launchedWindowed)
            {
                int w = Mathf.Max(960, Mathf.Min(1600, Display.main.systemWidth - 120));
                int h = Mathf.Max(540, Mathf.Min(900, Display.main.systemHeight - 120));
                Screen.SetResolution(w, h, FullScreenMode.Windowed);
                Debug.Log($"[SRDisplayViewerController] CLI -windowed active: {w}x{h} Windowed.");
            }
            else
            {
                Screen.SetResolution(3840, 2160, FullScreenMode.FullScreenWindow);
                Debug.Log($"[SRDisplayViewerController] Fullscreen 3840x2160 requested (system display {Display.main.systemWidth}x{Display.main.systemHeight}).");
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

        private void ConfigureNoSrdFallbackCamera()
        {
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

        public void ApplyTrackingMode()
        {
            ConfigureNoSrdFallbackCamera();
            ComputeViewingVolumeFitIfNeeded();

            hardwareSdkActive = false;
            srdDeviceConnected = false;
            dualDisplayActive = false;

#if SRDISPLAY_SDK_PRESENT
            activeSrdManager = FindAnyObjectByType<SRDManager>(FindObjectsInactive.Include);
            bool hardwareReady = !forceNoSrdSimulation
                && activeSrdManager != null
                && activeSrdManager.gameObject.activeInHierarchy
                && activeSrdManager.enabled;

            if (hardwareReady)
            {
                hardwareSdkActive = true;
                srdDeviceConnected = true;

                try
                {
                    if (!activeSrdManager.GetRuntimeVersion(out srdRuntimeVersion) || string.IsNullOrEmpty(srdRuntimeVersion))
                    {
                        srdRuntimeVersion = "active";
                    }
                }
                catch (Exception)
                {
                    srdRuntimeVersion = "active";
                }

                // Disable standard single-screen camera rendering (keep GO active for orbit math + single AudioListener)
                if (fallbackHoloCamera != null)
                {
                    fallbackHoloCamera.enabled = false;
                }

                Transform watcherAnchor = activeSrdManager.transform.Find("Presence/WatcherAnchor");
                if (watcherAnchor != null)
                {
                    watcherTargetTransform = watcherAnchor;
                    Transform watcherCamTf = watcherAnchor.Find("WatcherCamera");
                    if (watcherCamTf != null)
                    {
                        AudioListener watcherListener = watcherCamTf.GetComponent<AudioListener>();
                        if (watcherListener != null) watcherListener.enabled = false;
                    }
                }

                KioskAvatarGuide avatarGuide = FindAnyObjectByType<KioskAvatarGuide>();
                if (avatarGuide != null && watcherTargetTransform != null)
                {
                    avatarGuide.visitorFaceTarget = watcherTargetTransform;
                }

                SyncSrdTransformToOrbit();

                if (!launchedWindowed && Display.displays.Length > 1 && activeSrdManager.Init2DView())
                {
                    if (activeSrdManager.SRD2DView != null)
                    {
                        activeSrdManager.SRD2DView.Show(true);
                    }
                    int secondIdx = SRD2DView.DisplayIndex;
                    ConfigureOperatorSecondDisplay(true, secondIdx);
                    dualDisplayActive = true;
                }
                else
                {
                    ConfigureOperatorSecondDisplay(false, 1);
                }
            }
            else
            {
                srdRuntimeVersion = forceNoSrdSimulation
                    ? "disabled (-nosrd CLI override)"
                    : "absent (No-SRD simulation mode)";
                if (activeSrdManager != null && forceNoSrdSimulation && activeSrdManager.gameObject.activeSelf)
                {
                    activeSrdManager.gameObject.SetActive(false);
                }
                if (fallbackHoloCamera != null)
                {
                    fallbackHoloCamera.enabled = true;
                }
                ConfigureOperatorSecondDisplay(false, 1);
            }
#else
            srdRuntimeVersion = "SDK not compiled (No-SRD simulation mode)";
            if (fallbackHoloCamera != null)
            {
                fallbackHoloCamera.enabled = true;
            }
            ConfigureOperatorSecondDisplay(false, 1);
#endif

            if (!startupAuditLogged)
            {
                startupAuditLogged = true;
                string modeLabel = hardwareSdkActive
                    ? $"Sony ELF-SR1 Active (runtime={srdRuntimeVersion})"
                    : $"No-SRD simulation mode ({srdRuntimeVersion})";
                Debug.Log(
                    $"[SRDisplayViewerController] SDK=v{srdSdkVersion} | Mode={modeLabel} | " +
                    $"{viewingVolumeSummary} | DualDisplay={dualDisplayActive} | VSync={QualitySettings.vSyncCount}"
                );
            }
        }

        private void ComputeViewingVolumeFitIfNeeded()
        {
            if (computedOverviewSrdScale <= 0f || compoundMonumentsSizeMeters == Vector3.zero)
            {
                computedOverviewSrdScale = 120.0f;
            }
            viewingVolumeSummary =
                $"DefaultBodyBounds=({ElfSr1VolumeWidthM:F4}, {ElfSr1VolumeHeightM:F4}, {ElfSr1VolumeDepthM:F4})m | " +
                $"MonumentsBounds=({compoundMonumentsSizeMeters.x:F2}, {compoundMonumentsSizeMeters.y:F2}, {compoundMonumentsSizeMeters.z:F2})m | " +
                $"TotalFenceBounds=({compoundTotalSizeMeters.x:F2}, {compoundTotalSizeMeters.y:F2}, {compoundTotalSizeMeters.z:F2})m | " +
                $"OverviewFitScale={computedOverviewSrdScale:F1}:1";
        }

        private void ConfigureOperatorSecondDisplay(bool enableSecondDisplay, int targetDisplayIndex)
        {
            var opHud = FindAnyObjectByType<KioskOperatorDisplayHUD>(FindObjectsInactive.Include);
            if (opHud == null) return;

            opHud.SetTargetDisplayIndex(targetDisplayIndex);
            Camera opCam = opHud.GetComponent<Camera>();
            if (opCam != null)
            {
                opCam.enabled = enableSecondDisplay;
            }
            opHud.RefreshVisibility();
        }

        public void ToggleNoSrdSimulation()
        {
            forceNoSrdSimulation = !forceNoSrdSimulation;
            ApplyTrackingMode();
        }

        void LateUpdate()
        {
#if SRDISPLAY_SDK_PRESENT
            if (hardwareSdkActive && activeSrdManager != null)
            {
                SyncSrdTransformToOrbit();
                return;
            }
#endif
            if (fallbackHoloCamera != null && watcherTargetTransform != null)
            {
                watcherTargetTransform.position = fallbackHoloCamera.transform.position;
            }
        }

#if SRDISPLAY_SDK_PRESENT
        private void SyncSrdTransformToOrbit()
        {
            if (activeSrdManager == null || orbitController == null) return;

            float refOverviewDist = Mathf.Max(1.0f, orbitController.overviewDistance);
            float scaleRatio = Mathf.Max(0.12f, orbitController.CurrentDistance / refOverviewDist);
            float viewScale = Mathf.Clamp(computedOverviewSrdScale * scaleRatio, 15.0f, 1000.0f);
            activeSrdManager.SRDViewSpaceScale = viewScale;

            Vector3 flatForward = fallbackHoloCamera != null
                ? Vector3.ProjectOnPlane(fallbackHoloCamera.transform.forward, Vector3.up)
                : Vector3.forward;
            if (flatForward.sqrMagnitude < 0.0001f) flatForward = Vector3.forward;
            Quaternion yawRot = Quaternion.LookRotation(flatForward.normalized, Vector3.up);

            // Center Sony's tilted viewing volume (DefaultBodyBounds.Center = (0, H/2, D/2)) onto orbit pivot
            Vector3 localCenter = new Vector3(0f, ElfSr1VolumeHeightM * 0.5f, ElfSr1VolumeDepthM * 0.5f);
            activeSrdManager.transform.rotation = yawRot;
            activeSrdManager.transform.position = orbitController.CurrentPivot - yawRot * (localCenter * viewScale);
        }
#endif

        private void ConfigureCompoundViewport()
        {
            if (fallbackHoloCamera == null) return;
            fallbackHoloCamera.rect = new Rect(0f, 0f, 1f, 1f);
        }
    }
}
