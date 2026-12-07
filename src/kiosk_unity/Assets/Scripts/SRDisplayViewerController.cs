using System;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Display & Simulation Camera Rig Controller for Lunar Aurora Unity Kiosk.
    /// Defaults to 3840x2160 FullScreenWindow (standalone build target), with "-windowed"
    /// (or "--windowed") to launch windowed during development.
    /// Runs strictly in "No-SRD simulation mode" because Sony plugin is not installed.
    /// </summary>
    public class SRDisplayViewerController : MonoBehaviour
    {
        [Header("Display & Simulation Mode")]
        public bool hardwareSdkActive = false;
        public bool forceNoSrdSimulation = true;
        public bool dualDisplayActive = false;
        public bool launchedWindowed = false;
        public Camera fallbackHoloCamera;
        public Transform watcherTargetTransform;

        void Awake()
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 0; // Uncapped for real GPU frame-time profiling

            ApplyDisplayModeFromCli();

            if (!launchedWindowed && Display.displays.Length > 1)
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

        private void ApplyDisplayModeFromCli()
        {
            string[] args = Environment.GetCommandLineArgs();
            launchedWindowed = false;
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-windowed", StringComparison.OrdinalIgnoreCase)
                    || string.Equals(args[i], "--windowed", StringComparison.OrdinalIgnoreCase))
                {
                    launchedWindowed = true;
                    break;
                }
            }

            if (launchedWindowed)
            {
                int w = Mathf.Max(960, Mathf.Min(1600, Display.main.systemWidth - 120));
                int h = Mathf.Max(540, Mathf.Min(900, Display.main.systemHeight - 120));
                Screen.SetResolution(w, h, FullScreenMode.Windowed);
                Debug.Log($"[SRDisplayViewerController] CLI -windowed active: {w}x{h} Windowed (No-SRD simulation mode).");
            }
            else
            {
                Screen.SetResolution(3840, 2160, FullScreenMode.FullScreenWindow);
                Debug.Log("[SRDisplayViewerController] Default display mode: 3840x2160 FullScreenWindow (No-SRD simulation mode). Pass -windowed for dev.");
            }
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
                ConfigureCompoundViewport();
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
            if (fallbackHoloCamera.GetComponent<KioskOrbitCameraController>() != null)
            {
                fallbackHoloCamera.nearClipPlane = 0.25f;
                fallbackHoloCamera.farClipPlane = 260.0f;
                fallbackHoloCamera.fieldOfView = 45.0f;
            }
        }
    }
}
